# Numerical validation (2026-12-11)

## Recalculated checks

- INCB normalized rows: 420; controlled rows 373; unresolved CID rows 33; controlled unique nonblank CID values 321. This counts distinct source-resolved CID strings, not standardized chemical structures.
- Chemical universe rows: 376; concatenation contains duplicate suffixed schema columns.
- Evidence claims: 11885 = {"ChEMBL": 2522, "STRING": 9011, "iLINCS LIB_5": 352}.
- Fixed panel claim rows: {"DIAZEPAM": 530, "Fluoxetine": 400, "Haloperidol": 823, "Ketamine": 661, "PHENCYCLIDINE": 350}.
- Pair rows: 10; expected 5 choose 2 = 10.
- Existing common-node count distribution across pairs: {"6": 10}; intersection across all five compounds is 0 and is a different measure.
- AOP events/KERs: 37/40; IDs [12, 13, 17, 48]; event-ID counts {"12": 8, "13": 10, "17": 10, "48": 9}.
- Psychiatry rows: 859 = 276 CTD + 583 trial drug-condition rows. Unique NCTs 566; distinct drug-NCT pairs 568.
- CTD direct-evidence text rows 33; rows with inference genes 243. These fields may coexist and require claim-type interpretation.
- ClinPGx table rows 11; annotation-bearing rows 7; explicit no-match rows 4.
- New audit figures present: 7.

## Reconciliation

| Measure | Prior reported | Recalculated | Result |
|---|---:|---:|---|
| Evidence claims | 11,885 | 11885 | Match |
| ChEMBL | 2,522 | 2522 | Match |
| STRING | 9,011 | 9011 | Match |
| iLINCS | 352 | 352 | Match |
| Drug pairs | 10 | 10 | Match |
| AOP KERs | 40 | 40 | Match |
| CTD + trial rows | 859 | 859 | Match |
| Trial query-condition rows | 583 | 583 | Match; not unique NCTs |
| CTD rows | 276 | 276 | Match |

All-vs-High results are in `table_aop_sensitivity_detailed.csv`. The current KER rows contain High tiers AOP 12/13/17/48 = 2/2/4/2; the prior attempt log states 2/3/4/3. AOP 13 and 48 differ by one, pending reconciliation against the missing archived source snapshot. Figure values are read from CSVs by `generate_audit_figures.py`. ChEMBL assay deduplication/units and source-level API refresh remain follow-up items. Missing evidence remains NA, not a biological zero.
