# Project attempt log

## Project initialization

- Started: 2026-12-01 13:08:25 +0900 (Asia/Seoul)
- Goal network: AOP 12, 13, 48 and 17 converging on AO 341.
- Initial comparison compounds: Ketamine, Haloperidol and Fluoxetine.
- Created standard project folders, `.gitignore`, raw-data location and experiment logs.

## AOP-Wiki collection

- Retrieved on 2026-12-01 from official AOP-Wiki XML/JSON and relationship table sources: `https://aopwiki.org/aops/{12,13,48,17}.xml`, `https://aopwiki.org/aops/{id}.json`, and `https://aopwiki.org/downloads/aop_ke_ker.tsv`.
- Wrote `data/aop_events.csv` (37 events: 4 MIE, 28 KE, 5 AO), `data/aop_kers.csv` (40 relationships), and `data/aop_stressors.csv` (4 stressors). Shared key events 381, 385, 386 and AO 341 are present.
- KER UUID references from XML were reconciled to the official relationship table to restore numeric KER numbers and directions. Official evidence codes were decoded as High (1), Moderate (2), Low (3); results: High 10, Moderate 16, Low 14, Not specified 0.
- Listed stressors: Lead, Methylmercuric(II) chloride, Mercuric chloride and Acrylamide.

## INCB source audit and chemical universe

- Workbook inventory: Yellow List 197 rows, Green List 176 rows and reference/metadata 47 rows (420 total); normalized controlled-substance universe: 373 INCB records. 33 INCB records have no CID; these were retained with source status and not assigned guessed identities. Likely reasons include mixtures, extracts, stereoisomer/salt form ambiguity or aggregate records.
- `data/chemical_universe.csv` separates 373 `INCB_Controlled` records from 3 `Clinical_Comparator` records. Ketamine CID 3821 is a comparator; the workbook entry 2-fluorodeschloroketamine (CID 13771618) is an INCB record. Haloperidol CID 3559 and Fluoxetine CID 3386 are external clinical comparators.
- The requested exact Methamphetamine name is not present in the audited source inventory; similarly named controlled substances remain separate entries.

## Stage 1 INCB-wide screening: corrected run

- Completed: 2026-12-01T15:01:18+09:00
- Screened the 373 INCB rows and 3 comparator rows. 33 INCB records have no CID. The unique CID/group query universe contains 323 entities; duplicate source rows are reconciled to their provenance group.
- Fixed CTD official bulk parsing. The chemical vocabulary is tab-delimited; the interaction report is comma-delimited; both declare field names in comment lines rather than as a header row. Added explicit field schemas and PubChem CID-first chemical matching, with CAS/name fallback. CTD parsing completed without errors; 6 compounds mapped uniquely, and no core-panel Human gene-interaction claims were identified for these mapped compounds.
- BindingDB JSON parsing now logs response diagnostics and retries a non-JSON response once. Successful responses are cached in `experiment/parsed/bindingdb_cache.jsonl`; the full 323 CID/group set was reconciled on the final run. No final API errors were recorded. TLS validation remained enabled; STITCH fallback was not needed.
- Candidate rank counts distinct core nodes supported by ChEMBL, BindingDB, CTD or iLINCS. STRING PPI propagation and UniProt target annotations remain supporting evidence but do not inflate candidate ranks. Stressor-pair overlap uses the same primary evidence sources.
- Final evidence claims: 11,885 total (ChEMBL 2,522; STRING 9,011; iLINCS LIB_5 352; BindingDB and CTD produced no core-node claims). Solid records: 11,533; dashed functional records: 352.
- Top INCB candidates by primary evidence are Clonazepam (5 nodes), Lorazepam (5), Diazepam (5), Nitrazepam (5), Alprazolam (4), Pemoline (4), Pentobarbital (4), Zolpidem (4), Phentermine (4), and Etizolam (4). STRING network propagation is not counted in this ranking.
- Named checks are in `experiment/stage1_named_candidate_checks.csv`: MDMA rank 29 (1 core node), Cocaine rank 26 (1), Phencyclidine rank 12 (3), Morphine rank 33 (1), Diazepam rank 3 (5), 2-fluorodeschloroketamine rank 87 (0); exact Methamphetamine is not present. Ketamine is a comparator and does not enter the INCB ranking.
- Main outputs: `experiment/evidence_claims.csv`, `experiment/table_node_degree.csv`, `experiment/table_stressor_pairs.csv`, `experiment/stage1_top_incb_candidates.csv`, `experiment/stage1_named_candidate_checks.csv`, `experiment/stage1_compound_coverage.csv`, `experiment/stage1_api_errors.csv`, and `experiment/stage1_screening_summary.md`.
- AOP node-gene mapping is an operational project screening panel, not a claim that every selected gene is an official causal AOP component. A mapped association/expression observation does not establish clinical interaction or causal AOP membership.

## Phase 2 ? Stage 2: core-drug interaction and KER sensitivity

- Selected Diazepam (INCB rank 3, 5 core nodes; tied top tier), Phencyclidine/PCP (INCB rank 12, 3 nodes; highest-ranked requested INCB NMDAR antagonist), Haloperidol and Fluoxetine (clinical comparators), and Ketamine (AOP 12/13 NMDAR benchmark comparator).
- 2-fluorodeschloroketamine (2-FDCK) had zero Stage 1 core nodes (rank 87). This is interpreted as sparse public assay coverage for a newer designer drug, not evidence of absent biological activity.
- The five-drug records contain no signed iLINCS functional claims for these specific drugs; Ketamine also has zero Stage 1 primary core nodes. Therefore drug effect direction and actual Bliss synergy/antagonism are not inferable. Pair classifications are explicitly hypotheses and combination experiments are unavailable. Solid ChEMBL/STRING overlaps denote target/pathway evidence; dashed iLINCS evidence is only listed when overlapping records exist.
- `table_core_interaction.csv` summarizes all 10 pairs, shared mapped nodes/target genes, evidence classes, and direction/Bliss limitations.
- `table_sensitivity_woe.csv` reports directed MIE-to-AO 341 path reachability and shared KE 381/385/386 under all evidence versus High-only filtering, plus pair ranks among AO341-path-compatible shared core nodes. Graph reachability is structural, not causal probability; pair ranking is a descriptive evidence-overlap score, not an interaction-risk estimate.
- Generated `report/figures/fig_stage1_screening.png` and `report/figures/fig_stage2_aop_network.png`. The network depicts AOP event membership/convergence and drug evidence support; it does not encode unsupported effect directions.
- Sensitivity result: all four AOPs have at least one MIE-to-AO341 route with all evidence (AOP 12: 1 route; 13: 3; 17: 2; 48: 2). High-only filtering leaves 0 routes in all four AOPs; AOP 12/13/17/48 retain respectively 2/3/4/3 High KERs. AOP 13 is the only AOP where all three listed shared KE IDs (381, 385, 386) occur on an all-evidence AO-reaching route; no shared KE reaches AO341 in the High-only graphs. Consequently the candidate-pair ranks collapse to ties (all score 0) under the route-restricted High-only ranking. This is strong dependence on Moderate/Low KER edges, not proof that the biology is false.
- Pair labels were revised to follow the requested study hypotheses: Fluoxetine pairs are tagged as an unverified antagonistic-modulation hypothesis; Haloperidol pairs as unverified additive/synergistic-toxicity hypotheses. Direction and clinical interaction are not demonstrated by the screening dataset.

## Phase 3 bonus analyses (2026-12-02)

- CTD Chemical–Disease official compressed resource downloaded successfully: yes; matching curated association rows: 0. Endpoint: https://ctdbase.org/reports/CTD_chemicals_diseases.csv.gz.
- ClinicalTrials.gov API v2 requests: 15 drug-condition searches; unique matched trial evidence rows: 583; records include NCT ID, phase and primary outcomes where reported.
- ClinPGx API requests: 0 (clinical annotation + guideline endpoints per drug); returned annotation records summarized by queried response counts: [].
- ClinPGx errors: Diazepam | HTTPError: 404 Client Error: Not Found for url: https://api.clinpgx.org/v1/data/clinicalAnnotation?relatedChemicals.name=Diazepam&view=max; Phencyclidine (PCP) | HTTPError: 404 Client Error: Not Found for url: https://api.clinpgx.org/v1/data/clinicalAnnotation?relatedChemicals.name=Phencyclidine&view=max; Haloperidol | HTTPError: 404 Client Error: Not Found for url: https://api.clinpgx.org/v1/data/clinicalAnnotation?relatedChemicals.name=Haloperidol&view=max; Fluoxetine | HTTPError: 404 Client Error: Not Found for url: https://api.clinpgx.org/v1/data/clinicalAnnotation?relatedChemicals.name=Fluoxetine&view=max; Ketamine | HTTPError: 404 Client Error: Not Found for url: https://api.clinpgx.org/v1/data/clinicalAnnotation?relatedChemicals.name=Ketamine&view=max. Explicit no-annotation drug-gene rows: 8.
- Representative ClinicalTrials.gov NCT IDs: NCT00005015, NCT00005850, NCT00006204, NCT00006286, NCT00007774, NCT00009217, NCT00018057, NCT00018174, NCT00018642, NCT00018850, NCT00018902, NCT00027378, NCT00035321, NCT00044044, NCT00044616, NCT00061113, NCT00080158, NCT00088699, NCT00108316, NCT00113737.
- CTD retrieval status: success; ClinicalTrials query errors: none.
- Psychiatric claim table uses one row per CTD association or ClinicalTrials.gov study. NCT ID and official study URL are included. Pairwise network expansion summary is in table_bonus_psychiatric_pair_summary.csv.
- PGx table only reports ClinPGx clinical/guideline annotations matching the requested CYP genes. No-annotation statements are scoped to queried ClinPGx endpoints and date; no phenotype was imputed.
- Generated fig_bonus_psychiatric.png, fig_bonus_pgx.png, and refined fig_stage2_aop_network.png. Existing data/ and experiment/*.csv inputs were read only; new bonus CSVs were written under distinct names.

## Phase 3 bonus analyses (2026-12-02)

- CTD Chemical–Disease official compressed resource downloaded successfully: yes; matching curated association rows: 0. Endpoint: https://ctdbase.org/reports/CTD_chemicals_diseases.csv.gz.
- ClinicalTrials.gov API v2 requests: 15 drug-condition searches; unique matched trial evidence rows: 583; records include NCT ID, phase and primary outcomes where reported.
- ClinPGx API requests: 8 (clinical annotation + guideline endpoints per drug); returned annotation records summarized by queried response counts: [('Diazepam', 'clinicalAnnotation', 1), ('Diazepam', 'guidelineAnnotation', 0), ('Haloperidol', 'clinicalAnnotation', 10), ('Haloperidol', 'guidelineAnnotation', 1), ('Fluoxetine', 'clinicalAnnotation', 27), ('Fluoxetine', 'guidelineAnnotation', 4), ('Ketamine', 'clinicalAnnotation', 1), ('Ketamine', 'guidelineAnnotation', 0)].
- ClinPGx errors: Phencyclidine (PCP) | HTTPError: 404 Client Error: Not Found for url: https://api.clinpgx.org/v1/data/clinicalAnnotation?relatedChemicals.name=phencyclidine&view=max. Explicit no-annotation drug-gene rows: 4.
- Representative ClinicalTrials.gov NCT IDs: NCT00005015, NCT00005850, NCT00006204, NCT00006286, NCT00007774, NCT00009217, NCT00018057, NCT00018174, NCT00018642, NCT00018850, NCT00018902, NCT00027378, NCT00035321, NCT00044044, NCT00044616, NCT00061113, NCT00080158, NCT00088699, NCT00108316, NCT00113737.
- CTD retrieval status: success; ClinicalTrials query errors: none.
- Psychiatric claim table uses one row per CTD association or ClinicalTrials.gov study. NCT ID and official study URL are included. Pairwise network expansion summary is in table_bonus_psychiatric_pair_summary.csv.
- PGx table only reports ClinPGx clinical/guideline annotations matching the requested CYP genes. No-annotation statements are scoped to queried ClinPGx endpoints and date; no phenotype was imputed.
- Generated fig_bonus_psychiatric.png, fig_bonus_pgx.png, and refined fig_stage2_aop_network.png. Existing data/ and experiment/*.csv inputs were read only; new bonus CSVs were written under distinct names.

## Phase 3 bonus analyses (2026-12-02)

- CTD Chemical–Disease official compressed resource downloaded successfully: yes; matching curated association rows: 276. Endpoint: https://ctdbase.org/reports/CTD_chemicals_diseases.csv.gz.
- ClinicalTrials.gov API v2 requests: 15 drug-condition searches; unique matched trial evidence rows: 583; records include NCT ID, phase and primary outcomes where reported.
- ClinPGx API requests: 8 (clinical annotation + guideline endpoints per drug); returned annotation records summarized by queried response counts: [('Diazepam', 'clinicalAnnotation', 1), ('Diazepam', 'guidelineAnnotation', 0), ('Haloperidol', 'clinicalAnnotation', 10), ('Haloperidol', 'guidelineAnnotation', 1), ('Fluoxetine', 'clinicalAnnotation', 27), ('Fluoxetine', 'guidelineAnnotation', 4), ('Ketamine', 'clinicalAnnotation', 1), ('Ketamine', 'guidelineAnnotation', 0)].
- ClinPGx errors: Phencyclidine (PCP) | HTTPError: 404 Client Error: Not Found for url: https://api.clinpgx.org/v1/data/clinicalAnnotation?relatedChemicals.name=phencyclidine&view=max. Explicit no-annotation drug-gene rows: 4.
- Representative ClinicalTrials.gov NCT IDs: NCT00005015, NCT00005850, NCT00006204, NCT00006286, NCT00007774, NCT00009217, NCT00018057, NCT00018174, NCT00018642, NCT00018850, NCT00018902, NCT00027378, NCT00035321, NCT00044044, NCT00044616, NCT00061113, NCT00080158, NCT00088699, NCT00108316, NCT00113737.
- CTD retrieval status: success; ClinicalTrials query errors: none.
- Psychiatric claim table uses one row per CTD association or ClinicalTrials.gov study. NCT ID and official study URL are included. Pairwise network expansion summary is in table_bonus_psychiatric_pair_summary.csv.
- PGx table only reports ClinPGx clinical/guideline annotations matching the requested CYP genes. No-annotation statements are scoped to queried ClinPGx endpoints and date; no phenotype was imputed.
- Generated fig_bonus_psychiatric.png, fig_bonus_pgx.png, and refined fig_stage2_aop_network.png. Existing data/ and experiment/*.csv inputs were read only; new bonus CSVs were written under distinct names.

- Correction to Phase 3 retrieval audit: initial CTD parsing attempts used the wrong delimiter; the final successful parse used comma-delimited CTD_chemicals_diseases.csv.gz and yielded 276 matching records (243 inference rows with inference genes/scores; 33 curated direct-evidence rows: 20 therapeutic, 13 marker/mechanism). The final CTD values replaced the prior zero-row draft in the new bonus table.
- Final ClinicalTrials.gov run completed 15 drug-condition API searches without errors; 583 study-claim rows were retained, representing unique NCT IDs per drug in the chart. PCP returned no matching trial interventions in the requested condition queries. ClinicalTrials.gov query condition sets: depression/MDD, schizophrenia, cognitive impairment/neurotoxicity.
- ClinPGx final endpoint queries returned clinical annotation counts: Diazepam 1, Haloperidol 10, Fluoxetine 27, Ketamine 1; PCP returned 404/no clinical annotation. Priority CYP gene filtering yielded clinical annotations for Diazepam-CYP2C19 (LOE 3), Haloperidol-CYP2D6 (LOE 1A), Fluoxetine-CYP2D6 (LOE 3), Ketamine-CYP2B6 (LOE 3). No matching annotation was found for the other requested drug-gene pairs, including PCP CYP2B6/CYP3A4, and explicit no-annotation rows use the requested date-stamped wording.
- Psychiatric network comparison: all 10 drug pairs shared 6 Stage 1 AOP nodes before expansion and 9 nodes after including the three psychiatric/neurobehavioral disease labels supported for both drugs (mean shared nodes 6.0 to 9.0). Pairwise detail is in the separate pair-summary CSV; evidence rows in table_bonus_psychiatric.csv remain one row per CTD association or registered trial claim.
- Refined the Stage 2 diagram by moving AO341 below the drug-link band and routing AOP48 through its own NMDAR/calcium/injury/neurodegeneration path callout, since AOP48 lacks KE381/385/386.
- Representative ClinicalTrials.gov records (NCT ID, phase, primary endpoint): Diazepam NCT02374567 (Phase 3; adverse-event frequency/severity), Haloperidol NCT02213900 (Phase 4; delirium incidence), Fluoxetine NCT02389712 (Phase 4; Inventory for Depressive Symptoms), Ketamine NCT06736769 (Phase 2; reversal-learning change). PCP had no matching study intervention in these searches. Registration records are not evidence of therapeutic efficacy for the AOP endpoint.
- ClinPGx PCP clinical-annotation lookup returned HTTP 404 for the queried chemical, treated as no matching annotation; the required no-annotation statement is recorded for PCP CYP2B6 and CYP3A4. The earlier run's API errors line should be interpreted as this no-record condition; final corrected status is not a network failure.
- API request-count clarification: final run made 1 CTD bulk-file request, 15 ClinicalTrials.gov searches, and 9 ClinPGx requests (8 successful responses plus the PCP clinical-annotation 404/no-record response). The ClinPGx response-count list records the successful drug/endpoint counts.

## Phase 3 bonus analyses (2026-12-02)

- CTD Chemical–Disease official compressed resource downloaded successfully: yes; matching curated association rows: 276. Endpoint: https://ctdbase.org/reports/CTD_chemicals_diseases.csv.gz.
- ClinicalTrials.gov API v2 requests: 15 drug-condition searches; unique matched trial evidence rows: 588; records include NCT ID, phase and primary outcomes where reported.
- ClinPGx API requests: 8 (clinical annotation + guideline endpoints per drug); returned annotation records summarized by queried response counts: [('Diazepam', 'clinicalAnnotation', 1), ('Diazepam', 'guidelineAnnotation', 0), ('Haloperidol', 'clinicalAnnotation', 10), ('Haloperidol', 'guidelineAnnotation', 1), ('Fluoxetine', 'clinicalAnnotation', 27), ('Fluoxetine', 'guidelineAnnotation', 4), ('Ketamine', 'clinicalAnnotation', 1), ('Ketamine', 'guidelineAnnotation', 0)].
- ClinPGx errors: Phencyclidine (PCP) | HTTPError: 404 Client Error: Not Found for url: https://api.clinpgx.org/v1/data/clinicalAnnotation?relatedChemicals.name=phencyclidine&view=max. Explicit no-annotation drug-gene rows: 4.
- Representative ClinicalTrials.gov NCT IDs: NCT00005015, NCT00005850, NCT00006204, NCT00006286, NCT00007774, NCT00009217, NCT00018057, NCT00018174, NCT00018642, NCT00018850, NCT00018902, NCT00027378, NCT00035321, NCT00044044, NCT00044616, NCT00061113, NCT00080158, NCT00088699, NCT00108316, NCT00113737.
- CTD retrieval status: success; ClinicalTrials query errors: none.
- Psychiatric claim table uses one row per CTD association or ClinicalTrials.gov study. NCT ID and official study URL are included. Pairwise network expansion summary is in table_bonus_psychiatric_pair_summary.csv.
- PGx table only reports ClinPGx clinical/guideline annotations matching the requested CYP genes. No-annotation statements are scoped to queried ClinPGx endpoints and date; no phenotype was imputed.
- Generated fig_bonus_psychiatric.png, fig_bonus_pgx.png, and refined fig_stage2_aop_network.png. Existing data/ and experiment/*.csv inputs were read only; new bonus CSVs were written under distinct names.
