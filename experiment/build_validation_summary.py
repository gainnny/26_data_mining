#!/usr/bin/env python3
"""Extract exact BindingDB response checks used by the report validation."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "experiment" / "revised" / "bindingdb_rest_responses_revised.jsonl"
LEGACY_CACHE = ROOT / "experiment" / "parsed" / "bindingdb_cache.jsonl"
OUTPUT = ROOT / "experiment" / "validation_summary.json"


def main() -> None:
    raw = SOURCE.read_bytes()
    text = raw.decode("utf-8-sig")
    rows = [json.loads(line) for line in text.splitlines() if line.strip()]
    affinity_records = []
    status_counts: dict[str, int] = {}
    error_rows = 0
    payload_rows = 0
    for row in rows:
        status = str(row.get("http_status", ""))
        status_counts[status] = status_counts.get(status, 0) + 1
        error_rows += bool(row.get("error"))
        response = row.get("response") or {}
        payload = response.get("getLindsByUniprotResponse") or {}
        payload_rows += bool(payload)
        hits = payload.get("bdb.affinities") or []
        if isinstance(hits, dict):
            hits = [hits]
        for hit in hits:
            affinity_records.append(hit)

    target_accession_present = sum(bool(str(r.get("bdb.uniprot", "")).strip()) for r in affinity_records)
    assay_context_present = sum(bool(str(r.get("bdb.assay", "")).strip()) for r in affinity_records)
    legacy_raw = LEGACY_CACHE.read_bytes()
    legacy_rows = [json.loads(line) for line in legacy_raw.decode("utf-8-sig").splitlines() if line.strip()]
    legacy_affinities = []
    legacy_payload_rows = 0
    for row in legacy_rows:
        payload = (row.get("payload") or {}).get("getLindsByUniprotResponse") or {}
        legacy_payload_rows += bool(payload)
        hits = payload.get("bdb.affinities") or []
        if isinstance(hits, dict):
            hits = [hits]
        legacy_affinities.extend(hits)
    result = {
        "schema_version": 1,
        "generated_by": "experiment/build_validation_summary.py",
        "source_file": {
            "path": SOURCE.relative_to(ROOT).as_posix(),
            "bytes": len(raw),
            "data_rows": len(rows),
            "format": "JSON Lines; one response envelope per nonblank line",
            "sha256": hashlib.sha256(raw).hexdigest(),
            "top_level_fields": sorted({key for row in rows for key in row}),
            "nested_affinity_fields": sorted({key for record in affinity_records for key in record}),
        },
        "legacy_cache_not_used_for_current_report": {
            "path": LEGACY_CACHE.relative_to(ROOT).as_posix(),
            "bytes": len(legacy_raw),
            "data_rows": len(legacy_rows),
            "sha256": hashlib.sha256(legacy_raw).hexdigest(),
            "payload_present_rows": legacy_payload_rows,
            "affinity_subrecords": len(legacy_affinities),
            "purpose": "Input to experiment/audit/reconcile_unresolved.py historical cache-field audit; the current report's 23-response/33-subrecord check uses the revised response file above.",
        },
        "bindingdb_validation": {
            "response_envelopes": len(rows),
            "unique_cache_keys": len({str(row.get("cache_key", "")) for row in rows if row.get("cache_key")}),
            "http_status_counts": dict(sorted(status_counts.items())),
            "error_response_rows": error_rows,
            "payload_present_rows": payload_rows,
            "affinity_subrecords": len(affinity_records),
            "target_accession_present_subrecords": target_accession_present,
            "target_accession_missing_subrecords": len(affinity_records) - target_accession_present,
            "assay_context_present_subrecords": assay_context_present,
            "assay_context_missing_subrecords": len(affinity_records) - assay_context_present,
        },
        "calculation_basis": {
            "responses": "Parse each nonblank JSONL line as one cached response; count literal cache_key and http_status values.",
            "affinity_subrecords": "Count each object in response.getLindsByUniprotResponse['bdb.affinities']; normalize a single object to one record only if represented as an object.",
            "missing_fields": "For each affinity subrecord, count bdb.uniprot and bdb.assay as present only when the string value remains nonblank after strip(). No imputation or rounding.",
        },
    }
    if len(rows) != 23 or len(affinity_records) != 33:
        raise ValueError(f"Unexpected revised BindingDB counts: {len(rows)} responses, {len(affinity_records)} affinity subrecords")
    OUTPUT.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {OUTPUT.relative_to(ROOT)} ({OUTPUT.stat().st_size} bytes)")
    print(f"responses={len(rows)} affinity_subrecords={len(affinity_records)} target_accession_present={target_accession_present} assay_context_present={assay_context_present}")


if __name__ == "__main__":
    main()
