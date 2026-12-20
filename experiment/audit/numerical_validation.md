# Numerical validation (2026-12-11; reconciled)

- Fixed panel: Diazepam, Phencyclidine (PCP), Haloperidol, Fluoxetine, Ketamine. Pair table: 10 distinct pairs.
- Evidence claims: 11,885 rows = ChEMBL 2,522 + STRING 9,011 + iLINCS LIB_5 352. These are claim rows, not unique independent experiments.
- Integrated evidence exact duplicate rows: ChEMBL 673, STRING 2,238, iLINCS 0. Retained in source-derived table; no silent deletion. Details: `integrated_evidence_duplicate_audit.csv`.
- AOP: 37 event rows and 40 KER rows. Direct current-table High-tier counts by AOP 12/13/17/48 = 2/2/4/2. Historical attempt log states 2/3/4/3; the historical source/code/filter state is unavailable, so this discrepancy remains unresolved and the values must not be mixed.
- ClinicalTrials stored query rows 583; valid unique NCT IDs 566; distinct drug-NCT pairs 568; repeated rows within drug-NCT 15; missing/malformed IDs 0. Three drug labels occur for NCT02374567, explaining why pair sum exceeds global unique NCT by two.
- BindingDB cache: 323 query envelopes; 23 responses contain 33 affinity subrecords. Ligand ID/CID crosswalk, target accession, and assay context are missing in the cached records; validated core evidence remains 0. This is not evidence that BindingDB contains no records.
- Figures: seven original `fig_audit` PNGs preserved by SHA-256; seven reviewed figures generated under `review_fig_audit` names.
- ClinicalTrials and CTD counts are registrations/associations, not efficacy evidence. All absent/unsupported directions and combination metrics remain NA.

Reproduction: `python experiment/audit/reconcile_unresolved.py` then `python experiment/audit/generate_review_figures.py` from project root. The validation script creates new audit files and the figure script writes new filenames.
