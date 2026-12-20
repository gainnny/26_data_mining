"""Read-only reconciliation of AOP tiers, trial IDs, and BindingDB cache.

Writes only new audit outputs; does not modify source tables or existing figures.
Run from the project root: python experiment/audit/reconcile_unresolved.py
"""
from pathlib import Path
import json
import re
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
A = ROOT / "experiment" / "audit"
K = pd.read_csv(ROOT / "data" / "aop_kers.csv", low_memory=False).fillna("")
P = pd.read_csv(ROOT / "experiment" / "table_bonus_psychiatric.csv", low_memory=False).fillna("")
T = P[P.claim_type.str.startswith("ClinicalTrials")].copy()

rows = []
for aid, g in K.groupby("aop_id"):
    for tier in ["High", "Moderate", "Low", "", "(missing)"]:
        n = int((g.weight_of_evidence.astype(str).str.strip() == tier).sum()) if tier != "(missing)" else int((g.weight_of_evidence.astype(str).str.strip() == "").sum())
        if n:
            rows.append({"aop_id": int(aid), "evidence_tier": tier or "Missing", "KER_count": n,
                         "basis": "Rows in current data/aop_kers.csv; no deduplication; exact weight_of_evidence field"})
pd.DataFrame(rows).to_csv(A / "aop_tier_reconciliation.csv", index=False, encoding="utf-8-sig")

ids = T.trial_nct_id.astype(str).str.strip()
valid = ids.str.fullmatch(r"NCT\d{8}")
valid_t = T.loc[valid].copy()
per_drug = valid_t.groupby("drug").agg(rows=("trial_nct_id", "size"), unique_NCT=("trial_nct_id", "nunique")).reset_index()
cross = valid_t.groupby("trial_nct_id").drug.nunique()
overall = [
    {"measure": "ClinicalTrials query-result rows", "value": len(T), "unit": "rows", "rule": "Rows with claim_type beginning ClinicalTrials in table_bonus_psychiatric.csv"},
    {"measure": "Missing NCT identifier", "value": int((ids == "").sum()), "unit": "rows", "rule": "Blank trial_nct_id"},
    {"measure": "Malformed nonblank NCT identifier", "value": int(((ids != "") & ~valid).sum()), "unit": "rows", "rule": "Nonblank value failing ^NCT\\d{8}$"},
    {"measure": "Valid unique NCT IDs", "value": valid_t.trial_nct_id.nunique(), "unit": "NCT IDs", "rule": "Exact identifier deduplication after NCT format check"},
    {"measure": "Valid distinct drug-NCT pairs", "value": valid_t[["drug", "trial_nct_id"]].drop_duplicates().shape[0], "unit": "drug-NCT pairs", "rule": "Deduplicate exact drug and NCT pair"},
    {"measure": "Rows repeated within drug-NCT", "value": int(valid_t.duplicated(["drug", "trial_nct_id"]).sum()), "unit": "extra rows", "rule": "Row count minus distinct drug-NCT pairs"},
    {"measure": "NCTs linked to multiple drugs", "value": int((cross > 1).sum()), "unit": "NCT IDs", "rule": "Count NCT IDs with >1 distinct drug label"},
    {"measure": "Additional drug-NCT links beyond unique NCTs", "value": int(valid_t[["drug", "trial_nct_id"]].drop_duplicates().shape[0] - valid_t.trial_nct_id.nunique()), "unit": "links", "rule": "Distinct drug-NCT pairs minus unique NCT IDs"},
]
for r in per_drug.to_dict("records"):
    overall.append({"measure": f"{r['drug']} valid trial rows", "value": int(r["rows"]), "unit": "rows", "rule": "Rows in stored query table"})
    overall.append({"measure": f"{r['drug']} unique NCTs", "value": int(r["unique_NCT"]), "unit": "NCT IDs", "rule": "Exact NCT deduplication within drug"})
pd.DataFrame(overall).to_csv(A / "clinicaltrials_count_reconciliation.csv", index=False, encoding="utf-8-sig")
per_drug.to_csv(A / "clinicaltrials_by_drug_reconciliation.csv", index=False, encoding="utf-8-sig")

cache = ROOT / "experiment" / "parsed" / "bindingdb_cache.jsonl"
cache_rows = []
affinity_rows = []
for line in cache.read_text(encoding="utf-8").splitlines():
    z = json.loads(line); payload = z.get("payload", {}).get("getLindsByUniprotResponse", {})
    hits = payload.get("bdb.hit")
    aff = payload.get("bdb.affinities")
    aff = aff if isinstance(aff, list) else []
    cache_rows.append({"cache_key": z.get("key", ""), "payload_present": bool(payload), "bdb_hit_value": hits,
                       "affinity_records": len(aff),
                       "smiles_present": bool(payload.get("bdb.smile")), "inchi_present": bool(payload.get("bdb.inchi")),
                       "ligand_CID_in_record": False,
                       "target_accession_in_record": False,
                       "assay_context_in_record": False,
                       "interpretation": "Response envelope; cache key is query label, not verified ligand ID"})
    for a in aff:
        affinity_rows.append({"cache_key": z.get("key", ""), "BindingDB_monomer_ID": a.get("bdb.monomerid", ""),
                              "ligand_CID_in_record": a.get("bdb.cid", ""), "ligand_SMILES": a.get("bdb.smiles", ""),
                              "target_name": a.get("bdb.target", ""), "target_accession": a.get("bdb.uniprot", ""),
                              "species": a.get("bdb.species", ""), "affinity_type": a.get("bdb.affinity_type", ""),
                              "affinity_value": a.get("bdb.affinity", ""),
                              "assay_context": a.get("bdb.assay", ""),
                              "core_evidence_validation": "Unverified: ligand-CID crosswalk, target accession and assay context not present in cached row"})
pd.DataFrame(cache_rows).to_csv(A / "bindingdb_cache_field_audit.csv", index=False, encoding="utf-8-sig")
pd.DataFrame(affinity_rows).to_csv(A / "bindingdb_affinity_rows_unverified.csv", index=False, encoding="utf-8-sig")

print(f"AOP tier rows: {len(K)}; High by AOP: {K[K.weight_of_evidence == 'High'].groupby('aop_id').size().to_dict()}")
print(f"Trials: rows={len(T)}, valid unique NCT={valid_t.trial_nct_id.nunique()}, drug-NCT={valid_t[['drug','trial_nct_id']].drop_duplicates().shape[0]}, missing={(ids=='').sum()}, malformed={((ids!='') & ~valid).sum()}")
print(f"BindingDB: cache responses={len(cache_rows)}, payloads={sum(r['payload_present'] for r in cache_rows)}, affinity records={len(affinity_rows)} in {sum(r['affinity_records'] > 0 for r in cache_rows)} responses; validated core evidence=0")
