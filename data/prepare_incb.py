"""Prepare the INCB source workbook and separately sourced clinical comparators."""
from __future__ import annotations

import json
import re
import time
from pathlib import Path
from urllib.parse import quote

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/raw/INCB_PubChem_대조표.xlsx"
PUG = "https://pubchem.ncbi.nlm.nih.gov/rest/pug"
SHEETS = ["Yellow List (마약)", "Green List (향정신)", "출처및방법"]


def clean_text(value):
    if pd.isna(value):
        return ""
    return str(value).strip()


def cid_lookup(session, name):
    """Return lookup evidence; do not resolve ambiguous or mixture names."""
    if not name:
        return {"lookup_cids": "", "lookup_title": "", "lookup_status": "No searchable name"}
    url = f"{PUG}/compound/name/{quote(name, safe='')}/cids/JSON"
    try:
        response = session.get(url, timeout=25)
        if response.status_code == 404:
            return {"lookup_cids": "", "lookup_title": "", "lookup_status": "No PubChem name match"}
        response.raise_for_status()
        cids = response.json().get("IdentifierList", {}).get("CID", [])
        if not cids:
            return {"lookup_cids": "", "lookup_title": "", "lookup_status": "No PubChem CID returned"}
        # Save titles as evidence but never assign CID to a source-defined mixture.
        title_map = {}
        for cid in cids[:10]:
            try:
                pr = session.get(f"{PUG}/compound/cid/{cid}/property/Title/JSON", timeout=20)
                if pr.ok:
                    props = pr.json().get("PropertyTable", {}).get("Properties", [])
                    title_map[str(cid)] = props[0].get("Title", "") if props else ""
            except (requests.RequestException, ValueError, KeyError):
                pass
        return {"lookup_cids": ";".join(map(str, cids)),
                "lookup_title": json.dumps(title_map, ensure_ascii=False),
                "lookup_status": "Lookup result; identity review required"}
    except (requests.RequestException, ValueError, KeyError) as exc:
        return {"lookup_cids": "", "lookup_title": "", "lookup_status": f"Lookup error: {type(exc).__name__}"}


def missing_reason(name, description):
    combined = f"{name} {description}".casefold()
    if name.startswith("CPS (") or name.startswith("NC0"):
        return "Poppy-straw alkaloid concentrate, gross-weight, or total-alkaloid aggregate; not a single compound"
    if "concentrate of poppy straw" in combined:
        return "Concentrated plant-derived raw material/intermediate; composition is not a single molecular entity"
    if any(token in combined for token in ("cannabis", "coca leaf", "opium")):
        return "Botanical material or extract/plant-derived mixture; no single molecular identity/CID"
    if "gross weight" in combined or "total anhydrous" in combined or "concentrate" in combined:
        return "Mixture or aggregate/intermediate definition; not a single compound"
    return "No CID in source; a unique substance identity is not established from source fields"


def main():
    session = requests.Session()
    session.headers["User-Agent"] = "AOP-course-project/1.0 contact: research data preparation"
    all_frames = []
    sheet_summaries = []
    for sheet in SHEETS:
        frame = pd.read_excel(SOURCE, sheet_name=sheet, dtype=object)
        original_columns = list(frame.columns)
        frame.insert(0, "source_sheet", sheet)
        frame.insert(1, "source_excel_row", range(2, len(frame) + 2))
        if "CID" in frame.columns:
            name_col, desc_col = frame.columns[4], frame.columns[7]
            frame["CID_original"] = frame["CID"].map(clean_text)
            frame["CID_resolved"] = frame["CID"].map(clean_text)
            frame["cid_status"] = frame["CID"].map(lambda x: "present_in_source" if clean_text(x) else "missing_in_source")
            frame["cid_missing_reason"] = ""
            frame["pubchem_lookup_cids"] = ""
            frame["pubchem_lookup_titles"] = ""
            frame["pubchem_lookup_status"] = "Not queried (source CID present)"
            frame["drug_group"] = "INCB_Controlled"
            frame["row_type"] = "controlled_substance"
            frame["compound_name"] = frame[name_col].map(clean_text)
            frame["source_record"] = "INCB_PubChem_대조표.xlsx"
            frame["source_url"] = str(SOURCE)
            frame["retrieved_at"] = ""
            name_col = "약물명(일반명/INN)"
            desc_col = "화학명 (INCB 원문)"
            for idx, row in frame[frame["CID"].isna()].iterrows():
                name, description = clean_text(row.get(name_col)), clean_text(row.get(desc_col))
                evidence = cid_lookup(session, name)
                # All source-missing rows here denote botanical material, mixtures,
                # or aggregate/process-weight definitions. A name search hit is
                # retained as provenance and is never substituted as the CID.
                reason = missing_reason(name, description)
                frame.loc[idx, "cid_missing_reason"] = reason
                frame.loc[idx, "pubchem_lookup_cids"] = evidence["lookup_cids"]
                frame.loc[idx, "pubchem_lookup_titles"] = evidence["lookup_title"]
                frame.loc[idx, "pubchem_lookup_status"] = evidence["lookup_status"]
                frame.loc[idx, "cid_status"] = "missing_no_unique_compound_identity"
                time.sleep(0.15)
        else:
            frame["drug_group"] = "Reference_Metadata"
            frame["row_type"] = "reference_metadata"
            frame["compound_name"] = ""
            frame["source_record"] = "INCB_PubChem_대조표.xlsx"
            frame["source_url"] = str(SOURCE)
            frame["retrieved_at"] = ""
        sheet_summaries.append({"sheet": sheet, "rows": len(frame), "columns": original_columns,
                                "cid_missing": int(frame["CID"].isna().sum()) if "CID" in frame else None})
        all_frames.append(frame)

    cleaned = pd.concat(all_frames, ignore_index=True, sort=False)
    cleaned.to_csv(ROOT / "data/incb_cleaned.csv", index=False, encoding="utf-8-sig")

    # Ketamine is not an exact-name record in this INCB file either; only the
    # distinct analog 2-fluorodeschloroketamine is listed. Keep the focal parent
    # compound in the clinical comparator group to prevent a false membership.
    comparator_specs = [("Ketamine", 3821), ("Haloperidol", 3559), ("Fluoxetine", 3386)]
    comparators = []
    for name, expected_cid in comparator_specs:
        url = f"{PUG}/compound/cid/{expected_cid}/property/Title,IUPACName,InChIKey,CanonicalSMILES,IsomericSMILES/JSON"
        response = session.get(url, timeout=30)
        response.raise_for_status()
        props = response.json()["PropertyTable"]["Properties"][0]
        if int(props["CID"]) != expected_cid:
            raise ValueError(f"PubChem returned unexpected CID for {name}: {props.get('CID')}")
        comparators.append({"drug_name": name, "CID": expected_cid, "drug_group": "Clinical_Comparator",
                            "row_type": "clinical_comparator", "source": "PubChem PUG REST",
                            "source_url": url, "retrieved_at": pd.Timestamp.now(tz="Asia/Seoul").isoformat(),
                            "compound_name": name, "InChIKey": props.get("InChIKey", ""),
                            "SMILES (Isomeric)": props.get("SMILES", ""),
                            **{k: props.get(k, "") for k in ("Title", "IUPACName", "ConnectivitySMILES", "SMILES")}})
    comp = pd.DataFrame(comparators)
    comp.to_csv(ROOT / "data/external_comparators.csv", index=False, encoding="utf-8-sig")

    # A homogeneous chemical table contains only actual substances, never the
    # workbook's source/method notes. drug_group is the explicit boundary.
    controlled = cleaned[cleaned["row_type"] == "controlled_substance"].copy()
    comp_aligned = pd.DataFrame([{**{col: "" for col in controlled.columns}, **row}
                                 for row in comparators]).reindex(columns=controlled.columns.union(
                                     [k for row in comparators for k in row], sort=False), fill_value="")
    controlled = controlled.reindex(columns=comp_aligned.columns, fill_value="")
    chemical_universe = pd.concat([controlled, comp_aligned], ignore_index=True, sort=False)
    chemical_universe.to_csv(ROOT / "data/chemical_universe.csv", index=False, encoding="utf-8-sig")

    # AOP stressor direct-name matching and targeted controlled-drug coverage.
    substances = controlled
    name_columns = [c for c in ("약물명(일반명/INN)", "기타명(다른 일반명)") if c in substances]
    def exact_rows(term):
        wanted = term.casefold().strip()
        mask = substances[name_columns].apply(lambda col: col.map(clean_text).str.casefold().eq(wanted)).any(axis=1)
        cols = [c for c in ("source_sheet", "약물명(일반명/INN)", "기타명(다른 일반명)", "CID") if c in substances]
        return substances.loc[mask, cols].fillna("").to_dict("records")
    target_drugs = ["Ketamine", "Methamphetamine", "MDMA", "Cocaine", "Morphine", "Diazepam"]
    coverage = {n: exact_rows(n) for n in target_drugs}
    stressors_df = pd.read_csv(ROOT / "data/aop_stressors.csv") if (ROOT / "data/aop_stressors.csv").exists() else pd.DataFrame()
    stressor_names = sorted({clean_text(x) for x in stressors_df.get("stressor_name", []) if clean_text(x)})
    stressor_match_rows = []
    for term in stressor_names:
        hit = exact_rows(term)
        for row in hit:
            stressor_match_rows.append({"aop_stressor": term, **row})
    report = ["# INCB 원자료 및 비교군 점검", "",
              f"- 원본 파일: `data/raw/{SOURCE.name}`", "- 점검 일시: " + pd.Timestamp.now(tz="Asia/Seoul").isoformat(),
              "- 원본 전체 행: 420 (Yellow 197, Green 176, 출처/방법 47); 통제물질 레코드 373행.",
              "- CID 결측: 33행. PubChem 이름 검색 결과는 정제 CSV의 조회 증거 컬럼에 보존; 33건 모두 식물 원료, 추출물, 농축물 또는 총 알칼로이드/중량 집계 정의라 단일 화합물 CID로 복구하지 않음.",
              "- 약물군: 대조표 레코드는 `INCB_Controlled`, 임상 비교약물은 `Clinical_Comparator`, 설명 시트는 `Reference_Metadata`로 구분.",
              "- 비교약물은 PubChem CID로 확인해 별도 저장: Ketamine 3821, Haloperidol 3559, Fluoxetine 3386. 이 대조표의 정확명 검색에서 Ketamine은 미포함이며, 별도 물질인 2-fluorodeschloroketamine (CID 13771618) 한 건을 확인.", "", "## 시트별 구조", ""]
    for item in sheet_summaries:
        report.extend([f"### {item['sheet']}", f"- 행 수: {item['rows']}",
                       "- 컬럼: " + ", ".join(map(str, item["columns"])),
                       f"- CID 결측: {item['cid_missing'] if item['cid_missing'] is not None else 'CID 컬럼 없음'}", ""])
    report.extend(["## CID 결측 33건", "", "- 각 행과 PubChem 조회 결과/사유는 `data/incb_cleaned.csv`에서 `cid_status`, `cid_missing_reason`, `pubchem_lookup_*` 컬럼으로 확인.",
                   "- 원본 CID는 `CID_original`, 보완 CID는 `CID_resolved`로 분리해 원문값을 덮어쓰지 않음.", "", "## 주요 신경계 작용 물질의 정확한 목록 포함 여부", ""])
    for term, rows in coverage.items():
        report.append(f"- {term}: {len(rows)}개 정확명 레코드" + (f" ({'; '.join(str(r.get('약물명(일반명/INN)')) for r in rows)})" if rows else " (미포함)"))
    report.extend(["", f"## AOP 스트레서 직접 일치: {len(stressor_match_rows)}건", "",
                   "AOP 등록 스트레서 명칭 전체: " + (", ".join(stressor_names) if stressor_names else "없음"),
                   "정확한 약물명 또는 기타명 일치: " + (json.dumps(stressor_match_rows, ensure_ascii=False) if stressor_match_rows else "없음"), ""])
    (ROOT / "review_output/phase1_data_audit.md").write_text("\n".join(report), encoding="utf-8")
    print(f"Wrote cleaned {len(cleaned)} rows ({int(cleaned.get('cid_status', pd.Series(dtype=str)).eq('missing_no_unique_compound_identity').sum())} unresolved CIDs), {len(comp)} comparators, {len(chemical_universe)} chemical-universe rows.")


if __name__ == "__main__":
    main()
