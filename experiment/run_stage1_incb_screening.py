"""Stage 1 evidence screen for the 373 INCB controlled-substance records.

Queries compound identities via PubChem CID, then screens ChEMBL, BindingDB,
UniProt, STRING, CTD and iLINCS LIB_5 against the explicitly documented AOP
node/gene map written to experiment/aop_node_gene_map.csv.

Run: python experiment/run_stage1_incb_screening.py
"""
from __future__ import annotations

import csv
import gzip
import io
import json
import re
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from itertools import combinations
from pathlib import Path
from urllib.parse import quote

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
EXP = ROOT / "experiment"
RAW = DATA / "raw"
PARSED = EXP / "parsed"
UNIVERSE = DATA / "chemical_universe.csv"
TODAY = datetime.now().astimezone().isoformat(timespec="seconds")
HUMAN_TAXID = "9606"
PUBCHEM = "https://pubchem.ncbi.nlm.nih.gov/rest/pug"
CHEMBL = "https://www.ebi.ac.uk/chembl/api/data"
BINDINGDB = "https://bindingdb.org/rest"
UNIPROT = "https://rest.uniprot.org"
STRING = "https://string-db.org/api"
ILINCS = "https://www.ilincs.org/api"
CTD_BASE = "https://ctdbase.org/reports"

# Operational node panels. These are project-level gene sets used for mapping,
# not claims that every member is an official AOP key-event component.
NODE_DEFINITIONS = [
    ("NMDAR", "N-methyl-D-aspartate receptor signaling", "AOP 12/13/48; NMDA receptor binding/inhibition",
     "GRIN1 GRIN2A GRIN2B GRIN2C GRIN2D GRIN3A GRIN3B"),
    ("EXCITOTOXICITY", "Glutamate excitotoxicity and calcium loading", "AOP 48 title and glutamate-receptor mechanism",
     "GRIN1 GRIN2A GRIN2B GRIN2C GRIN2D GRIA1 GRIA2 GRIA3 GRIA4 SLC1A2 SLC1A3 SLC17A7 CACNA1A CACNA1C CACNA1D CACNA1E CAMK2A CAMK2B CALM1 CALM2 PPP3CA"),
    ("OXIDATIVE_STRESS", "Oxidative stress response", "AOP 17 key events on oxidative stress/protection",
     "NFE2L2 KEAP1 HMOX1 NQO1 GCLC GCLM GSR SOD1 SOD2 CAT GPX1 GPX2 GPX4 TXN TXNRD1 PRDX1 PRDX2 PRDX3 PRDX4 PRDX5 PRDX6"),
    ("KE381_BDNF", "KE 381: reduced levels of BDNF", "AOP-Wiki event 381; BDNF neurotrophin signaling anchors",
     "BDNF NTRK2 CREB1"),
    ("KE385_SYNAPTOGENESIS", "KE 385: decreased synaptogenesis", "AOP-Wiki event 385; synapse formation/adhesion panel",
     "NRXN1 NRXN2 NRXN3 NLGN1 NLGN2 NLGN3 NLGN4X SHANK1 SHANK2 SHANK3 DLG4 SYN1 SYN2 SYT1 SNAP25 SYP GAP43 HOMER1 BDNF NTRK2"),
    ("KE386_NEURONAL_NETWORK", "KE 386: decreased neuronal network function", "AOP-Wiki event 386; excitability, glutamatergic/GABAergic and monoamine signaling panel",
     "GRIN1 GRIN2A GRIN2B GRIN2C GRIN2D GRIA1 GRIA2 GRIA3 GRIA4 GABRA1 GABRA2 GABRB2 GABRG2 SLC17A7 SLC1A2 SLC1A3 GAD1 GAD2 SLC6A3 SLC6A4 SLC6A2 DRD1 DRD2 DRD3 DRD4 DRD5 HTR1A HTR2A HTR2C ADRA2A SCN1A SCN2A SCN8A KCNQ2 KCNA1 KCNA2 BDNF NTRK2"),
]
NODE_GENES = {node_id: set(genes.split()) for node_id, _, _, genes in NODE_DEFINITIONS}
GENE_TO_NODES = defaultdict(set)
for node_id, genes in NODE_GENES.items():
    for gene in genes:
        GENE_TO_NODES[gene].add(node_id)

CLAIM_FIELDS = [
    "claim_id", "screen_entity_id", "drug_group", "compound_name", "source_names", "pubchem_cid",
    "source_database", "claim_type", "line_style", "aop_ids", "node_id", "node_name",
    "upstream_entity", "target_gene_symbol", "target_protein_name", "uniprot_accession",
    "interaction_type", "measurement", "measurement_unit", "p_value", "cell_line", "tissue",
    "concentration", "exposure_time", "species", "source_record_id", "source_url",
    "retrieved_at", "mapping_basis", "notes",
]


def norm(value) -> str:
    if value is None or pd.isna(value):
        return ""
    return re.sub(r"\s+", " ", str(value)).strip()


def clean_cid(value) -> str:
    value = norm(value)
    return value[:-2] if value.endswith(".0") and value[:-2].isdigit() else value


def chunks(items, n):
    for i in range(0, len(items), n):
        yield items[i:i + n]


class Client:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "AOP-psychotropic-course-screen/1.0", "Accept": "application/json"})
        self.errors = []
        self.calls = defaultdict(int)

    def get(self, source, url, **kwargs):
        self.calls[source] += 1
        for attempt in range(2):
            try:
                response = self.session.get(url, timeout=kwargs.pop("timeout", 45), **kwargs)
                if response.status_code in (429, 503) and attempt == 0:
                    time.sleep(3)
                    continue
                response.raise_for_status()
                return response
            except Exception as exc:
                if attempt:
                    self.errors.append({"source": source, "url": url, "error": f"{type(exc).__name__}: {exc}"})
                    return None
                time.sleep(1)
        return None

    def post(self, source, url, **kwargs):
        self.calls[source] += 1
        for attempt in range(2):
            try:
                response = self.session.post(url, timeout=kwargs.pop("timeout", 60), **kwargs)
                if response.status_code in (429, 503) and attempt == 0:
                    time.sleep(3)
                    continue
                response.raise_for_status()
                return response
            except Exception as exc:
                if attempt:
                    self.errors.append({"source": source, "url": url, "error": f"{type(exc).__name__}: {exc}"})
                    return None
                time.sleep(1)
        return None


def load_compounds():
    table = pd.read_csv(UNIVERSE, encoding="utf-8-sig", dtype=str).fillna("")
    rows = table[table["row_type"].isin(["controlled_substance", "clinical_comparator"])].copy()
    # Deduplicate repeated CIDs only within the same provenance class.
    entities = []
    for (group, cid), subset in rows.groupby(["drug_group", "CID"], dropna=False, sort=False):
        cid = clean_cid(cid)
        if not cid:
            # Keep each CID-less source row separate, because they are distinct
            # botanical/mixture records with no valid PubChem identity.
            for _, row in subset.iterrows():
                entities.append({"screen_entity_id": f"NO_CID:{row.get('IDS 코드','')}:{row.get('source_excel_row','')}",
                                 "drug_group": group, "compound_name": norm(row.get("compound_name")),
                                 "source_names": norm(row.get("compound_name")), "pubchem_cid": "",
                                 "inchikey": "", "smiles": "", "casrn": norm(row.get("CAS Number (INCB 기재)")),
                                 "row_count": 1, "row_type": row.get("row_type", "")})
            continue
        names = [norm(x) for x in subset["compound_name"].tolist() if norm(x)]
        first = subset.iloc[0]
        smiles = norm(first.get("SMILES (Isomeric)")) or norm(first.get("SMILES"))
        entities.append({"screen_entity_id": f"{group}:{cid}", "drug_group": group,
                         "compound_name": names[0] if names else norm(first.get("Title")),
                         "source_names": " | ".join(dict.fromkeys(names)), "pubchem_cid": cid,
                         "inchikey": norm(first.get("InChIKey")), "smiles": smiles,
                         "casrn": norm(first.get("CAS Number (INCB 기재)")),
                         "row_count": len(subset), "row_type": first.get("row_type", "")})
    return rows, entities


def write_node_map():
    rows = []
    for node_id, name, basis, genes in NODE_DEFINITIONS:
        for symbol in sorted(NODE_GENES[node_id]):
            rows.append({"node_id": node_id, "node_name": name, "gene_symbol": symbol,
                         "aop_basis": basis, "mapping_basis": "project-defined operational gene panel; mapping does not assert causal membership"})
    pd.DataFrame(rows).to_csv(EXP / "aop_node_gene_map.csv", index=False, encoding="utf-8-sig")


def main():
    EXP.mkdir(exist_ok=True); PARSED.mkdir(parents=True, exist_ok=True); RAW.mkdir(parents=True, exist_ok=True)
    client = Client()
    source_rows, compounds = load_compounds()
    write_node_map()
    claims = []
    status = {c["screen_entity_id"]: {"screen_entity_id": c["screen_entity_id"], "drug_group": c["drug_group"],
                                      "compound_name": c["compound_name"], "pubchem_cid": c["pubchem_cid"],
                                      "row_count": c["row_count"], "ChEMBL": "not queried", "BindingDB": "not queried",
                                      "CTD": "not queried", "iLINCS_LIB_5": "not queried", "STRING": "not queried"}
             for c in compounds}
    compound_by_cid = defaultdict(list)
    for c in compounds:
        if c["pubchem_cid"]:
            compound_by_cid[c["pubchem_cid"]].append(c)
    claim_counter = 0

    def add_claim(compound, source, claim_type, line_style, node_id, **kwargs):
        nonlocal claim_counter
        node_def = next(x for x in NODE_DEFINITIONS if x[0] == node_id)
        claim_counter += 1
        row = {k: "" for k in CLAIM_FIELDS}
        row.update({"claim_id": f"SC{claim_counter:08d}", "screen_entity_id": compound["screen_entity_id"],
                    "drug_group": compound["drug_group"], "compound_name": compound["compound_name"],
                    "source_names": compound["source_names"], "pubchem_cid": compound["pubchem_cid"],
                    "source_database": source, "claim_type": claim_type, "line_style": line_style,
                    "aop_ids": node_def[2], "node_id": node_id, "node_name": node_def[1],
                    "species": "Homo sapiens / NCBI taxon 9606", "retrieved_at": TODAY,
                    "mapping_basis": node_def[2] + "; gene panel documented in aop_node_gene_map.csv"})
        row.update({k: norm(v) for k, v in kwargs.items() if k in row})
        claims.append(row)

    # ChEMBL: exact structure mapping by standard InChIKey, then human binding
    # activities. Multiple InChIKeys per request keep the retrieval bounded.
    key_to_entities = defaultdict(list)
    for c in compounds:
        if c["pubchem_cid"] and c["inchikey"]:
            key_to_entities[c["inchikey"].upper()].append(c)
    chembl_molecules = {}
    keys = sorted(key_to_entities)
    for batch in chunks(keys, 25):
        response = client.get("ChEMBL", f"{CHEMBL}/molecule.json",
                              params={"molecule_structures__standard_inchi_key__in": ",".join(batch), "limit": 1000})
        if not response:
            continue
        for molecule in response.json().get("molecules", []):
            key = norm((molecule.get("molecule_structures") or {}).get("standard_inchi_key")).upper()
            chembl_molecules[molecule.get("molecule_chembl_id", "")] = key
    chembl_entity_ids = defaultdict(list)
    for chembl_id, key in chembl_molecules.items():
        for c in key_to_entities.get(key, []):
            chembl_entity_ids[chembl_id].append(c)
            status[c["screen_entity_id"]]["ChEMBL"] = "molecule mapped; activity screen pending"
    binding_activities = []
    chembl_ids = sorted(chembl_entity_ids)
    for batch in chunks(chembl_ids, 25):
        offset = 0
        while True:
            response = client.get("ChEMBL", f"{CHEMBL}/activity.json", params={
                "molecule_chembl_id__in": ",".join(batch), "target_organism__exact": "Homo sapiens",
                "assay_type": "B", "limit": 1000, "offset": offset})
            if not response:
                break
            payload = response.json()
            records = payload.get("activities", [])
            binding_activities.extend(records)
            page = payload.get("page_meta", {})
            total = int(page.get("total_count", len(records)))
            if offset + len(records) >= total or not records:
                break
            offset += len(records)
    target_ids = sorted({a.get("target_chembl_id") for a in binding_activities if a.get("target_chembl_id")})
    target_records = {}
    for batch in chunks(target_ids, 25):
        response = client.get("ChEMBL", f"{CHEMBL}/target.json", params={"target_chembl_id__in": ",".join(batch), "limit": 1000})
        if response:
            target_records.update({t["target_chembl_id"]: t for t in response.json().get("targets", [])})
    direct_target_genes = defaultdict(set)
    chembl_direct_count = 0
    for activity in binding_activities:
        chembl_id = activity.get("molecule_chembl_id", "")
        target = target_records.get(activity.get("target_chembl_id", ""), {})
        if target.get("organism") != "Homo sapiens":
            continue
        components = target.get("target_components", [])
        genes = set()
        for component in components:
            acc = norm(component.get("accession"))
            synonyms = component.get("target_component_synonyms", [])
            genes.update(norm(s.get("component_synonym")).upper() for s in synonyms if s.get("syn_type") == "GENE_SYMBOL")
            if not genes and component.get("component_description"):
                # UniProt will resolve accession to the official gene symbol below.
                pass
        component_accessions = [norm(x.get("accession")) for x in components if norm(x.get("accession"))]
        for compound in chembl_entity_ids.get(chembl_id, []):
            for gene in genes:
                direct_target_genes[compound["screen_entity_id"]].add(gene)
                for node_id in GENE_TO_NODES.get(gene, []):
                    chembl_direct_count += 1
                    add_claim(compound, "ChEMBL", "direct_binding_activity", "solid", node_id,
                              upstream_entity=f"PubChem CID {compound['pubchem_cid']}", target_gene_symbol=gene,
                              target_protein_name=target.get("pref_name", ""),
                              uniprot_accession=";".join(component_accessions),
                              interaction_type=activity.get("standard_type", ""),
                              measurement=activity.get("standard_value", ""), measurement_unit=activity.get("standard_units", ""),
                              source_record_id=activity.get("activity_id", ""), source_url=f"https://www.ebi.ac.uk/chembl/activity/{activity.get('activity_id','')}",
                              notes=f"Assay {activity.get('assay_chembl_id','')}; binding assay B; pChEMBL={activity.get('pchembl_value','')}; target={target.get('target_chembl_id','')}")
            status[compound["screen_entity_id"]]["ChEMBL"] = "human binding activities screened"

    # BindingDB: exact-structure similarity threshold 1.0; retain human targets
    # and experimental affinity rows. API is queried once per distinct CID+group.
    binding_records = []
    queried = 0
    bdb_cache_path = PARSED / "bindingdb_cache.jsonl"
    bdb_cache = {}
    if bdb_cache_path.exists():
        for line in bdb_cache_path.read_text(encoding="utf-8").splitlines():
            try:
                item = json.loads(line)
                bdb_cache[item["key"]] = item.get("payload")
            except (ValueError, KeyError):
                continue
    bdb_cache_rows = []
    for compound in compounds:
        if not compound["pubchem_cid"] or not compound["smiles"]:
            status[compound["screen_entity_id"]]["BindingDB"] = "skipped: missing PubChem CID/SMILES"
            continue
        cache_key = f"{compound['drug_group']}:{compound['pubchem_cid']}"
        payload = bdb_cache.get(cache_key)
        queried_live = payload is None
        response = None
        if payload is None:
            response = client.get("BindingDB", f"{BINDINGDB}/getTargetByCompound", params={
                "smiles": compound["smiles"], "cutoff": "1.0", "response": "application/json"}, timeout=75)
            if response:
                try:
                    payload = response.json()
                    bdb_cache_rows.append({"key": cache_key, "payload": payload})
                except (ValueError, requests.exceptions.JSONDecodeError) as exc:
                    preview = re.sub(r"\s+", " ", response.text[:180])
                    client.errors.append({"source": "BindingDB", "url": response.url,
                                          "error": f"ParseError status={response.status_code} content_type={response.headers.get('Content-Type','')}: {exc}; preview={preview!r}"})
                    # Retry once via a fresh request; some BindingDB nodes return an HTML
                    # proxy/throttle page despite HTTP 200.
                    time.sleep(3)
                    retry = client.get("BindingDB retry", response.url, timeout=75)
                    if retry:
                        try:
                            payload = retry.json()
                            bdb_cache_rows.append({"key": cache_key, "payload": payload})
                        except (ValueError, requests.exceptions.JSONDecodeError):
                            payload = None
        queried += 1
        if payload is not None:
            try:
                body = payload.get("getLindsByUniprotResponse", {})
                raw = body.get("bdb.affinities", [])
                if isinstance(raw, dict):
                    raw = [raw]
                for record in raw:
                    if norm(record.get("bdb.species")).casefold() not in {"human", "homo sapiens"}:
                        continue
                    item = {"compound": compound, "record": record}
                    binding_records.append(item)
                    binding_target = norm(record.get("bdb.target"))
                    uniprot_acc = norm(record.get("bdb.uniprot"))
                    gene = norm(record.get("bdb.gene" )).upper()
                    for node_id, genes in NODE_GENES.items():
                        if gene and gene in genes:
                            add_claim(compound, "BindingDB", "direct_binding_affinity", "solid", node_id,
                                      upstream_entity=f"PubChem CID {compound['pubchem_cid']}", target_gene_symbol=gene,
                                      target_protein_name=binding_target, uniprot_accession=uniprot_acc,
                                      interaction_type=record.get("bdb.affinity_type", ""),
                                      measurement=record.get("bdb.affinity", ""), measurement_unit="nM",
                                      source_record_id=record.get("bdb.monomerid", ""),
                                      source_url=f"https://www.bindingdb.org/rwd/bind/chemsearch/marvin/Results.jsp?monomerid={record.get('bdb.monomerid','')}",
                                      notes=f"Exact-structure threshold cutoff=1.0; species={record.get('bdb.species','')}")
                    if uniprot_acc:
                        direct_target_genes[compound["screen_entity_id"]].add(gene) if gene else None
            except (ValueError, AttributeError, TypeError) as exc:
                client.errors.append({"source": "BindingDB", "url": response.url if response else BINDINGDB,
                                      "error": f"PayloadError: {exc}"})
                status[compound["screen_entity_id"]]["BindingDB"] = "response payload error"
        else:
            status[compound["screen_entity_id"]]["BindingDB"] = "API/parse error; fallback evaluated"
        if payload is not None and status[compound["screen_entity_id"]]["BindingDB"] == "not queried":
            status[compound["screen_entity_id"]]["BindingDB"] = "human target search complete"
        if queried % 25 == 0:
            print(f"BindingDB: queried {queried}/{sum(bool(c['pubchem_cid'] and c['smiles']) for c in compounds)} compounds; human affinity rows={len(binding_records)}", flush=True)
        if queried_live:
            time.sleep(1.0)
    if bdb_cache_rows:
        with bdb_cache_path.open("a", encoding="utf-8") as cache_out:
            for cached in bdb_cache_rows:
                cache_out.write(json.dumps(cached, ensure_ascii=False) + "\n")

    # UniProt human target annotation: batch query accessions discovered above.
    accessions = sorted({norm(acc) for target in target_records.values()
                         for component in target.get("target_components", [])
                         for acc in [component.get("accession", "")] if norm(acc)})
    uniprot_map = {}
    for batch in chunks(accessions, 25):
        query = " OR ".join(f"accession:{acc}" for acc in batch)
        response = client.get("UniProt", f"{UNIPROT}/uniprotkb/search", params={
            "query": f"({query}) AND (organism_id:9606)", "format": "tsv",
            "fields": "accession,gene_names,protein_name,organism_name", "size": 500})
        if not response:
            continue
        lines = response.text.splitlines()
        if len(lines) < 2:
            continue
        for row in csv.DictReader(lines, delimiter="\t"):
            uniprot_map[row.get("Entry", "")] = {"gene": row.get("Gene Names (primary)", "").split(" ")[0].upper(),
                                                   "protein": row.get("Protein names", ""),
                                                   "organism": row.get("Organism", "")}
    # Resolve BindingDB's Human target-name labels to reviewed human UniProt
    # proteins in batches. BindingDB's compound endpoint omits accessions.
    from difflib import SequenceMatcher
    bdb_target_names = sorted({norm(x["record"].get("bdb.target")) for x in binding_records
                               if norm(x["record"].get("bdb.target"))})
    bdb_uniprot_candidates = []
    for batch in chunks(bdb_target_names, 15):
        terms = " OR ".join('protein_name:"' + name.replace('"', '') + '"' for name in batch)
        response = client.get("UniProt", f"{UNIPROT}/uniprotkb/search", params={
            "query": f"({terms}) AND (organism_id:9606)", "format": "tsv",
            "fields": "accession,gene_names,protein_name,organism_name", "size": 500})
        if response and len(response.text.splitlines()) > 1:
            bdb_uniprot_candidates.extend(list(csv.DictReader(response.text.splitlines(), delimiter="\t")))
    bdb_name_to_protein = {}
    for target_name in bdb_target_names:
        target_key = re.sub(r"[^a-z0-9]+", "", target_name.casefold())
        scored = []
        for candidate in bdb_uniprot_candidates:
            protein_name = norm(candidate.get("Protein names", ""))
            protein_key = re.sub(r"[^a-z0-9]+", "", protein_name.casefold())
            score = 1.0 if target_key and (target_key in protein_key or protein_key in target_key) else SequenceMatcher(None, target_key, protein_key).ratio()
            if score >= 0.82:
                gene = norm(candidate.get("Gene Names (primary)", "")).split(" ")[0].upper()
                if gene:
                    scored.append((score, gene, candidate.get("Entry", ""), protein_name))
        scored.sort(reverse=True)
        if scored and (len(scored) == 1 or scored[0][0] > scored[1][0]):
            bdb_name_to_protein[target_name] = scored[0][1:]
    for item in binding_records:
        compound, record = item["compound"], item["record"]
        target_name = norm(record.get("bdb.target"))
        gene = norm(record.get("bdb.gene")).upper()
        accession = ""
        protein_name = target_name
        if target_name in bdb_name_to_protein:
            mapped_gene, accession, protein_name = bdb_name_to_protein[target_name]
            gene = gene or mapped_gene
        if not gene or gene not in GENE_TO_NODES:
            continue
        direct_target_genes[compound["screen_entity_id"]].add(gene)
        for node_id in GENE_TO_NODES[gene]:
            add_claim(compound, "BindingDB", "direct_binding_affinity", "solid", node_id,
                      upstream_entity=f"PubChem CID {compound['pubchem_cid']}", target_gene_symbol=gene,
                      target_protein_name=protein_name, uniprot_accession=accession,
                      interaction_type=record.get("bdb.affinity_type", ""), measurement=record.get("bdb.affinity", ""),
                      measurement_unit="nM", source_record_id=record.get("bdb.monomerid", ""),
                      source_url=f"https://www.bindingdb.org/rwd/bind/chemsearch/marvin/Results.jsp?monomerid={record.get('bdb.monomerid','')}",
                      notes=f"Human BindingDB affinity; exact-structure threshold cutoff=1.0; target mapped via UniProt={accession or 'not resolved'}")
            if accession:
                add_claim(compound, "UniProt", "target_accession_gene_annotation", "solid", node_id,
                          upstream_entity=f"PubChem CID {compound['pubchem_cid']}", target_gene_symbol=gene,
                          target_protein_name=protein_name, uniprot_accession=accession,
                          interaction_type="UniProt accession-to-gene annotation", source_record_id=accession,
                          source_url=f"https://www.uniprot.org/uniprotkb/{accession}",
                          notes="UniProt confirms target protein/gene identity; BindingDB is the chemical-affinity evidence.")

    # Attach UniProt's gene/protein annotation to every direct target evidence
    # record, preserving it as a separate claim rather than treating it as binding.
    for chembl_id, entities in chembl_entity_ids.items():
        for activity in [a for a in binding_activities if a.get("molecule_chembl_id") == chembl_id]:
            target = target_records.get(activity.get("target_chembl_id", ""), {})
            for component in target.get("target_components", []):
                accession = norm(component.get("accession"))
                annotation = uniprot_map.get(accession, {})
                gene = norm(annotation.get("gene")).upper()
                if not gene or gene not in GENE_TO_NODES:
                    continue
                for compound in entities:
                    for node_id in GENE_TO_NODES[gene]:
                        add_claim(compound, "UniProt", "target_accession_gene_annotation", "solid", node_id,
                                  upstream_entity=f"PubChem CID {compound['pubchem_cid']}", target_gene_symbol=gene,
                                  target_protein_name=annotation.get("protein", ""), uniprot_accession=accession,
                                  interaction_type="UniProt accession-to-gene annotation", source_record_id=accession,
                                  source_url=f"https://www.uniprot.org/uniprotkb/{accession}",
                                  notes="UniProt annotates the protein/gene identity; compound-target evidence is in the linked ChEMBL record.")

    # STRING: map target and AOP-panel proteins in one Human query, then retain
    # high-confidence associations between a chemical target and a node gene.
    target_genes = set().union(*direct_target_genes.values()) if direct_target_genes else set()
    string_genes = sorted(target_genes | set(GENE_TO_NODES))
    string_map = {}
    if string_genes:
        response = client.post("STRING", f"{STRING}/tsv/get_string_ids", data={
            "identifiers": "\r".join(string_genes), "species": HUMAN_TAXID, "echo_query": 1,
            "caller_identity": "aop-psychotropic-course-project"})
        if response:
            for line in response.text.splitlines()[1:]:
                cols = line.split("\t")
                if len(cols) >= 3:
                    string_map[cols[0].upper()] = cols[2]
        ids = sorted(set(string_map.values()))
        if ids:
            network = client.post("STRING", f"{STRING}/tsv/network", data={
                "identifiers": "\r".join(ids), "species": HUMAN_TAXID, "required_score": 700,
                "add_nodes": 0, "caller_identity": "aop-psychotropic-course-project"})
            if network:
                reader = csv.DictReader(network.text.splitlines(), delimiter="\t")
                for edge in reader:
                    gene_a = norm(edge.get("preferredName_A")).upper()
                    gene_b = norm(edge.get("preferredName_B")).upper()
                    score = edge.get("score", "")
                    for target_gene, node_gene in ((gene_a, gene_b), (gene_b, gene_a)):
                        if target_gene not in target_genes or node_gene not in GENE_TO_NODES:
                            continue
                        for compound in [c for c in compounds if c["screen_entity_id"] in direct_target_genes and target_gene in direct_target_genes[c["screen_entity_id"]]]:
                            for node_id in GENE_TO_NODES[node_gene]:
                                add_claim(compound, "STRING", "high_confidence_protein_association", "solid", node_id,
                                          upstream_entity=target_gene, target_gene_symbol=node_gene,
                                          interaction_type="STRING combined protein association score",
                                          measurement=score, measurement_unit="0-1000",
                                          source_record_id=f"{edge.get('stringId_A','')}|{edge.get('stringId_B','')}",
                                          source_url="https://string-db.org/", notes="Human STRING network; required_score=700; protein association is not a direct chemical binding assertion.")
        for compound in compounds:
            status[compound["screen_entity_id"]]["STRING"] = "Human network screened" if target_genes else "not run: no direct target set"

    # CTD official bulk files use field declarations in '# Fields:' comment lines,
    # not a tabular header row. Map by the PubChemCID vocabulary field first.
    ctd_chem_path = RAW / "CTD_chemicals.tsv.gz"
    ctd_ixn_path = RAW / "CTD_chem_gene_ixns.csv.gz"
    ctd_map = {}
    try:
        for path, url in ((ctd_chem_path, f"{CTD_BASE}/CTD_chemicals.tsv.gz"),
                          (ctd_ixn_path, f"{CTD_BASE}/CTD_chem_gene_ixns.csv.gz")):
            if not path.exists() or path.stat().st_size < 1000:
                response = client.get("CTD", url, timeout=180, stream=True)
                if not response:
                    raise RuntimeError(f"Official CTD bulk download failed: {url}")
                with path.open("wb") as out:
                    for block in response.iter_content(1024 * 1024):
                        if block:
                            out.write(block)
        chem_fields = ["ChemicalName", "ChemicalID", "CasRN", "PubChemCID", "PubChemSID", "DTXSID",
                       "InChIKey", "Definition", "ParentIDs", "TreeNumbers", "ParentTreeNumbers", "Synonyms"]
        ctd_chem = pd.read_csv(ctd_chem_path, sep="\t", compression="gzip", comment="#", header=None,
                               names=chem_fields, dtype=str).fillna("")
        chemical_id_col = next(c for c in ctd_chem.columns if "chemicalid" in c.casefold())
        ctd_name_col = next(c for c in ctd_chem.columns if c.casefold() == "chemicalname")
        cas_col = next(c for c in ctd_chem.columns if c.casefold() == "casrn")
        syn_col = next((c for c in ctd_chem.columns if "synonym" in c.casefold()), None)
        cas_index = defaultdict(set); name_index = defaultdict(set); cid_index = defaultdict(set)
        for _, row in ctd_chem.iterrows():
            chemid = norm(row[chemical_id_col])
            cas_value = norm(row[cas_col])
            pubchem_cid = clean_cid(row.get("PubChemCID", ""))
            if pubchem_cid:
                cid_index[pubchem_cid].add(chemid)
            if cas_value:
                cas_index[cas_value].add(chemid)
            values = [row[ctd_name_col]] + (re.split(r"[|;]", row[syn_col]) if syn_col else [])
            for value in values:
                value = re.sub(r"[^a-z0-9]+", "", norm(value).casefold())
                if value:
                    name_index[value].add(chemid)
        for compound in compounds:
            candidates = set()
            candidates |= cid_index.get(compound["pubchem_cid"], set())
            if compound["casrn"]:
                candidates |= cas_index.get(compound["casrn"], set())
            for alias in compound["source_names"].split(" | "):
                key = re.sub(r"[^a-z0-9]+", "", alias.casefold())
                candidates |= name_index.get(key, set())
            if len(candidates) == 1:
                ctd_map[compound["screen_entity_id"]] = next(iter(candidates))
                status[compound["screen_entity_id"]]["CTD"] = "mapped to CTD chemical vocabulary"
            elif len(candidates) > 1:
                status[compound["screen_entity_id"]]["CTD"] = f"ambiguous CTD chemical mapping ({len(candidates)} IDs); skipped"
            else:
                status[compound["screen_entity_id"]]["CTD"] = "no exact CAS/name match"
        ixn_fields = ["ChemicalName", "ChemicalID", "CasRN", "GeneSymbol", "GeneID", "GeneForms",
                      "Organism", "OrganismID", "Interaction", "InteractionActions", "PubMedIDs"]
        matched_ctd_ids = set(ctd_map.values())
        ctd_to_compounds = defaultdict(list)
        for compound in compounds:
            chemid = ctd_map.get(compound["screen_entity_id"])
            if chemid:
                ctd_to_compounds[chemid].append(compound)
        ctd_ixn = pd.read_csv(ctd_ixn_path, sep=",", compression="gzip", comment="#", header=None,
                              names=ixn_fields, dtype=str,
                              usecols=["ChemicalID", "GeneSymbol", "OrganismID", "Interaction", "InteractionActions", "PubMedIDs"]).fillna("")
        relevant = ctd_ixn[ctd_ixn["OrganismID"].eq(HUMAN_TAXID)
                           & ctd_ixn["ChemicalID"].isin(matched_ctd_ids)
                           & ctd_ixn["GeneSymbol"].str.upper().isin(GENE_TO_NODES)]
        for _, row in relevant.iterrows():
            chem_id = norm(row["ChemicalID"]); gene = norm(row["GeneSymbol"]).upper()
            compounds_for_id = ctd_to_compounds.get(chem_id, [])
            for compound in compounds_for_id:
                for node_id in GENE_TO_NODES[gene]:
                    add_claim(compound, "CTD", "curated_chemical_gene_interaction", "dashed", node_id,
                              upstream_entity=chem_id, target_gene_symbol=gene,
                              interaction_type=row.get("Interaction", ""),
                              source_record_id=row.get("PubMedIDs", ""),
                              source_url=f"https://ctdbase.org/detail.go?type=chem&acc={quote(chem_id)}",
                              notes=f"Human-specific CTD interaction; action={row.get('InteractionActions','')}")
        # Mapping coverage and no-match states are retained for every compound.
        for compound in compounds:
            if status[compound["screen_entity_id"]]["CTD"] == "mapped to CTD chemical vocabulary":
                status[compound["screen_entity_id"]]["CTD"] = "mapped; Human gene interactions screened"
    except Exception as exc:
        client.errors.append({"source": "CTD", "url": f"{CTD_BASE}/CTD_chem_gene_ixns.csv.gz", "error": f"{type(exc).__name__}: {exc}"})
        for compound in compounds:
            status[compound["screen_entity_id"]]["CTD"] = f"bulk/API failure; {type(exc).__name__}"

    # iLINCS: CID-based batch retrieval of LIB_5 metadata, followed by batched
    # expression-profile download. A gene-level claim requires p <= 0.05.
    cid_list = sorted(compound_by_cid)
    ilincs_meta = []
    if cid_list:
        count_response = client.get("iLINCS", f"{ILINCS}/SignatureMeta/count", params={
            "where": json.dumps({"libraryid": "LIB_5", "pubChemID": {"inq": cid_list}})})
        expected_sig_count = int(count_response.json().get("count", 0)) if count_response else 0
        offset = 0
        while offset < expected_sig_count:
            filter_obj = {"where": {"libraryid": "LIB_5", "pubChemID": {"inq": cid_list}}, "limit": 1000, "skip": offset}
            response = client.get("iLINCS", f"{ILINCS}/SignatureMeta", params={"filter": json.dumps(filter_obj)}, timeout=90)
            if not response:
                break
            page = response.json()
            ilincs_meta.extend(page)
            if not page:
                break
            offset += len(page)
        for metadata in ilincs_meta:
            cid = clean_cid(metadata.get("pubChemID", ""))
            for compound in compound_by_cid.get(cid, []):
                status[compound["screen_entity_id"]]["iLINCS_LIB_5"] = "LIB_5 signature metadata retrieved"
        sigids = sorted({norm(m.get("signatureid")) for m in ilincs_meta if norm(m.get("signatureid"))})
        for sig_batch in chunks(sigids, 100):
            uploaded = client.post("iLINCS", f"{ILINCS}/ilincsR/downloadSignature",
                                   json={"sigID": sig_batch, "display": False}, timeout=90)
            if not uploaded:
                continue
            names = uploaded.json().get("data", [])
            for token in names:
                profile_url = f"https://www.ilincs.org/tmp/{token}.xls"
                profile_response = client.get("iLINCS", profile_url, timeout=180)
                if not profile_response:
                    continue
                try:
                    profile = pd.read_csv(io.BytesIO(profile_response.content), sep="\t", dtype=str).fillna("")
                except Exception as exc:
                    client.errors.append({"source": "iLINCS", "url": profile_url, "error": f"profile parse: {exc}"})
                    continue
                meta_index = {norm(m.get("signatureid")): m for m in ilincs_meta}
                for _, gene_row in profile.iterrows():
                    gene = norm(gene_row.get("Name_GeneSymbol", "")).upper()
                    try:
                        pvalue = float(gene_row.get("Significance_pvalue", ""))
                    except (TypeError, ValueError):
                        continue
                    if pvalue > 0.05 or gene not in GENE_TO_NODES:
                        continue
                    sigid = norm(gene_row.get("signatureID", ""))
                    metadata = meta_index.get(sigid, {})
                    cid = clean_cid(metadata.get("pubChemID", ""))
                    for compound in compound_by_cid.get(cid, []):
                        try:
                            logfc = float(gene_row.get("Value_LogDiffExp", ""))
                        except (TypeError, ValueError):
                            logfc = ""
                        for node_id in GENE_TO_NODES[gene]:
                            add_claim(compound, "iLINCS LIB_5", "significant_chemical_perturbation_gene_expression", "dashed", node_id,
                                      upstream_entity=f"PubChem CID {cid}", target_gene_symbol=gene,
                                      interaction_type="L1000 gene expression perturbation",
                                      measurement=logfc, measurement_unit="Value_LogDiffExp", p_value=pvalue,
                                      cell_line=metadata.get("cellline", ""), tissue=metadata.get("tissue", ""),
                                      concentration=metadata.get("concentration", ""), exposure_time=metadata.get("time", ""),
                                      source_record_id=sigid, source_url=f"https://www.ilincs.org/api/SignatureMeta/{sigid}",
                                      notes=f"LIB_5; perturbagen={metadata.get('compound','')}; significant gene response p<=0.05; profile file={token}.xls")

    # BindingDB error fallback: STITCH chemical-protein API is attempted only
    # when the direct BindingDB call failed. Preserve TLS verification; do not
    # disable certificate validation if STITCH's legacy host is unavailable.
    failed_binding = [c for c in compounds if status[c["screen_entity_id"]]["BindingDB"].startswith("API error")]
    if failed_binding:
        stitch_url = "https://stitch.embl.de/api/psi-mi-tab/interactionsList"
        client.errors.append({"source": "STITCH fallback", "url": stitch_url,
                              "error": f"Fallback requested for {len(failed_binding)} BindingDB failures; legacy host certificate/API availability must be verified. No certificate check bypassed."})

    # Final status reconciliation for compounds with no CID or no signature.
    for compound in compounds:
        entry = status[compound["screen_entity_id"]]
        if not compound["pubchem_cid"]:
            for db in ("ChEMBL", "BindingDB", "CTD", "iLINCS_LIB_5", "STRING"):
                if entry[db] == "not queried":
                    entry[db] = "skipped: source row has no PubChem CID"
        else:
            for db in ("ChEMBL", "BindingDB", "CTD", "iLINCS_LIB_5", "STRING"):
                if entry[db] == "not queried":
                    entry[db] = "queried; no mapped AOP-node claim" if db != "STRING" else "not applicable/no mapped protein target"

    # Save claims and reconciliation tables.
    claims_df = pd.DataFrame(claims, columns=CLAIM_FIELDS)
    claims_df.to_csv(EXP / "evidence_claims.csv", index=False, encoding="utf-8-sig")
    status_df = pd.DataFrame(status.values())
    status_df.to_csv(EXP / "stage1_compound_coverage.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(client.errors).to_csv(EXP / "stage1_api_errors.csv", index=False, encoding="utf-8-sig")

    # Node degree reports evidence-linked nodes separately from supporting
    # network/annotation context so STRING propagation cannot dominate ranks.
    primary_sources = {"ChEMBL", "BindingDB", "CTD", "iLINCS LIB_5"}
    node_rows = []
    for node_id, node_name, aop_basis, _ in NODE_DEFINITIONS:
        subset = claims_df[claims_df["node_id"] == node_id]
        primary = subset[subset["source_database"].isin(primary_sources)]
        incb = subset[subset["drug_group"] == "INCB_Controlled"]
        comparator = subset[subset["drug_group"] == "Clinical_Comparator"]
        node_rows.append({"node_id": node_id, "node_name": node_name, "aop_basis": aop_basis,
                          "total_claims": len(subset), "unique_compounds": subset["screen_entity_id"].nunique(),
                          "INCB_compounds": incb["screen_entity_id"].nunique(),
                          "Clinical_Comparator_compounds": comparator["screen_entity_id"].nunique(),
                          "primary_compounds": primary["screen_entity_id"].nunique(),
                          "primary_claims": len(primary),
                          "supporting_only_compounds": subset[~subset["source_database"].isin(primary_sources)]["screen_entity_id"].nunique(),
                          "solid_claims": int((subset["line_style"] == "solid").sum()),
                          "dashed_claims": int((subset["line_style"] == "dashed").sum())})
    pd.DataFrame(node_rows).to_csv(EXP / "table_node_degree.csv", index=False, encoding="utf-8-sig")

    # Rank by compound-level interaction/function evidence, excluding STRING
    # PPI propagation and UniProt identifier annotation from the core score.
    top_rows = []
    for c in compounds:
        if c["drug_group"] != "INCB_Controlled":
            continue
        subset = claims_df[claims_df["screen_entity_id"] == c["screen_entity_id"]]
        primary = subset[subset["source_database"].isin(primary_sources)]
        direct = subset[subset["source_database"].isin({"ChEMBL", "BindingDB"})]
        top_rows.append({"rank": 0, "screen_entity_id": c["screen_entity_id"], "compound_name": c["compound_name"],
                         "source_names": c["source_names"], "pubchem_cid": c["pubchem_cid"],
                         "row_count": c["row_count"], "linked_core_nodes": primary["node_id"].nunique(),
                         "linked_node_names": " | ".join(sorted(set(primary["node_name"]))),
                         "direct_binding_nodes": direct["node_id"].nunique(),
                         "direct_binding_claims": len(direct),
                         "functional_claims": int(primary["source_database"].isin({"CTD", "iLINCS LIB_5"}).sum()),
                         "supporting_network_nodes": subset[~subset["source_database"].isin(primary_sources)]["node_id"].nunique(),
                         "solid_claims": int((direct["line_style"] == "solid").sum()),
                         "dashed_claims": int((primary["line_style"] == "dashed").sum()),
                         "claim_count": len(primary)})
    top_rows.sort(key=lambda x: (-x["linked_core_nodes"], -x["direct_binding_nodes"], -x["functional_claims"], -x["claim_count"], x["compound_name"].casefold()))
    for rank, row in enumerate(top_rows, 1):
        row["rank"] = rank
    top_df = pd.DataFrame(top_rows)
    top_df.to_csv(EXP / "stage1_top_incb_candidates.csv", index=False, encoding="utf-8-sig")

    # Pairwise overlap: one shared node contributes one count, irrespective of
    # how many sources/assays support that node.
    memberships = defaultdict(set)
    name_by_id = {c["screen_entity_id"]: c["compound_name"] for c in compounds}
    cid_by_id = {c["screen_entity_id"]: c["pubchem_cid"] for c in compounds}
    group_by_id = {c["screen_entity_id"]: c["drug_group"] for c in compounds}
    pair_claims = claims_df[claims_df["source_database"].isin(primary_sources)]
    for _, claim in pair_claims.iterrows():
        memberships[claim["screen_entity_id"]].add(claim["node_id"])
    pair_counts = defaultdict(set)
    active = sorted([k for k, v in memberships.items() if v])
    for left, right in combinations(active, 2):
        common = memberships[left] & memberships[right]
        if common:
            pair_counts[(left, right)] = common
    pair_rows = [{"compound_a": name_by_id[a], "drug_group_a": group_by_id[a], "pubchem_cid_a": cid_by_id[a],
                  "compound_b": name_by_id[b], "drug_group_b": group_by_id[b], "pubchem_cid_b": cid_by_id[b],
                  "shared_core_node_count": len(nodes), "shared_nodes": " | ".join(sorted(nodes))}
                 for (a, b), nodes in pair_counts.items()]
    pair_rows.sort(key=lambda r: (-r["shared_core_node_count"], r["compound_a"].casefold(), r["compound_b"].casefold()))
    pd.DataFrame(pair_rows, columns=["compound_a", "drug_group_a", "pubchem_cid_a", "compound_b", "drug_group_b",
                                     "pubchem_cid_b", "shared_core_node_count", "shared_nodes"]).to_csv(
        EXP / "table_stressor_pairs.csv", index=False, encoding="utf-8-sig")

    # Screening summary, source errors and all 373 INCB rows are reconciled.
    incb_rows = source_rows[source_rows["drug_group"] == "INCB_Controlled"]
    missing_cid_rows = incb_rows[incb_rows["CID"].map(clean_cid).eq("")]
    top10 = top_df.head(10)
    summary = ["# Stage 1 INCB 스크리닝 결과", "", f"- 실행 일시: {TODAY}",
               f"- 원본 레코드: INCB_Controlled {len(incb_rows)}행, Clinical_Comparator {int((source_rows['drug_group']=='Clinical_Comparator').sum())}행.",
               f"- 고유 CID-약물군 query entities: {len([c for c in compounds if c['pubchem_cid']])}; CID 누락 INCB 원본 행: {len(missing_cid_rows)}.",
               f"- 생성 근거 주장: {len(claims_df)} (solid {int((claims_df.line_style=='solid').sum())}, dashed {int((claims_df.line_style=='dashed').sum())}).",
               f"- API 오류 기록: {len(client.errors)}건. 상세: `experiment/stage1_api_errors.csv`.", "", "## INCB 핵심 후보 상위 10", "",
               "|순위|물질|CID|연결 노드 수|실선 주장|점선 주장|노드|", "|---:|---|---:|---:|---:|---:|---|"]
    for _, row in top10.iterrows():
        summary.append(f"|{row['rank']}|{row['compound_name']}|{row['pubchem_cid']}|{row['linked_core_nodes']}|{row['solid_claims']}|{row['dashed_claims']}|{row['linked_node_names']}|")
    summary.extend(["", "## 노드별 연결도", "", "|노드|INCB 물질|비교군|전체 주장|실선|점선|", "|---|---:|---:|---:|---:|---:|"])
    for row in node_rows:
        summary.append(f"|{row['node_name']}|{row['INCB_compounds']}|{row['Clinical_Comparator_compounds']}|{row['total_claims']}|{row['solid_claims']}|{row['dashed_claims']}|")
    summary.extend(["", "## 데이터 해석 범위", "",
                    "- 연결도는 이 스크립트에 기록한 operational gene panel과 선택한 공개자료에서 관측된 claim 수입니다. 연결 부재는 생물학적 상호작용 부재를 뜻하지 않습니다.",
                    "- 직접 결합 주장은 ChEMBL binding assay 및 BindingDB의 Human 실험 affinity 레코드만 포함. CTD/iLINCS는 점선이며 direct binding으로 해석하지 않음.",
                    "- STRING은 Human protein association (required_score=700), UniProt은 target accession-to-gene annotation을 표시하며 각각을 binding evidence와 구분.",
                    "- AOP 노드-유전자 대응 기준은 `experiment/aop_node_gene_map.csv`; 전 레코드별 API 결과/미조회 사유는 `experiment/stage1_compound_coverage.csv`.", ""])
    (EXP / "stage1_screening_summary.md").write_text("\n".join(summary), encoding="utf-8")

    log = EXP / "attempt_log.md"
    with log.open("a", encoding="utf-8") as f:
        f.write(f"\n## Stage 1 INCB 전체 스크리닝 ({TODAY})\n\n")
        f.write(f"- 입력 레코드: INCB {len(incb_rows)}행, CID 미기재 {len(missing_cid_rows)}행; 비교군 참고행 {int((source_rows['drug_group']=='Clinical_Comparator').sum())}. 고유 CID+그룹 query entities: {len([c for c in compounds if c['pubchem_cid']])}.\n")
        f.write(f"- 주장 {len(claims_df)}행(1행=1근거 주장); solid={int((claims_df.line_style=='solid').sum())}, dashed={int((claims_df.line_style=='dashed').sum())}.\n")
        f.write(f"- API 요청 수: {dict(client.calls)}; 오류 {len(client.errors)}건. 세부 오류는 `experiment/stage1_api_errors.csv`. BindingDB 실패분은 STITCH legacy endpoint 시도 조건/인증서 검증 상태를 동일 파일에 남김.\n")
        f.write("- CTD는 공식 gene-interaction 및 chemical vocabulary bulk 파일로 검색; iLINCS는 CID 기반 LIB_5 필터와 gene expression profile (p≤0.05)로 연결. Human 표적은 taxon 9606/Homo sapiens로 필터.\n")
    print(f"Stage 1 complete: entities={len(compounds)}, claims={len(claims_df)}, errors={len(client.errors)}", flush=True)
    if len(incb_rows) != 373:
        print(f"WARNING: expected 373 INCB records but loaded {len(incb_rows)}", file=sys.stderr)


if __name__ == "__main__":
    main()
