# Final three-source API recheck (2026-12-18)

All results below are separate review artifacts under `experiment/revised/`. Existing `data/` and root-level `experiment/*.csv` were read only.

## ClinicalTrials.gov API v2

- Before: 566 unique NCT IDs; no `overallStatus` in the retained project summary.
- After: status returned for 566/566 IDs; 0 missing and 0 request errors.
- Status counts: COMPLETED 312; UNKNOWN 74; RECRUITING 63; TERMINATED 42; WITHDRAWN 30; NOT_YET_RECRUITING 22; ACTIVE_NOT_RECRUITING 14; ENROLLING_BY_INVITATION 6; SUSPENDED 2; APPROVED_FOR_MARKETING 1.
- Files: `clinicaltrials_overall_status_revised.csv` (per NCT) and `clinicaltrials_overall_status_summary_revised.csv` (counts).

## BindingDB REST API

- Before: 23 cached query responses / 33 affinity subrecords; `target_accession` and `assay_context` blank.
- After: all 23 queries replayed without API errors; 33/33 exact cached target/species/affinity subrecords matched current REST results. REST responses did not provide target accession or assay context: 0 populated, 33 still missing for each field.
- Files: `bindingdb_rest_recheck_revised.csv`, `bindingdb_rest_recheck_summary_revised.csv`, and `bindingdb_rest_responses_revised.jsonl`.

## ClinPGx REST API

- Before: PCP lookup was recorded as no match (404) for the queried name.
- After: `data/chemical?name=phencyclidine` returned ClinPGx chemical `PA128406980`, with PubChem CID 6468 and generic aliases including PCP and `1-(1-Phenylcyclohexyl)piperidine`. Direct lookups for `PCP` and the IUPAC alias still returned no chemical record. Clinical annotation and guideline annotation lookups for all three names returned no matches (0 records; 404 no-result responses).
- Disposition: the chemical itself is listed under canonical name `phencyclidine`; PCP has no matching clinical or guideline PGx annotation in the queried ClinPGx API scope as of retrieval. Do not describe the chemical as wholly absent from ClinPGx.
- Files: `clinpgx_pcp_alias_recheck_revised.csv` and `clinpgx_pcp_alias_recheck_summary_revised.csv`.

## Downstream count impact

- A revision bundle can add the ClinicalTrials status fields/counts and corrected ClinPGx chemical-versus-annotation distinction. Existing trial totals and drug-combination evidence counts do not change.
- BindingDB validated core evidence remains 0; target accession and assay context remain unavailable, so its count does not increase.
- No evidence count changes for the current English figures. If a trial-status panel is added, it can use the 10 status categories above; current existing plots have no status-count values to replace.
