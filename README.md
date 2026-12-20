# Data Mining for Evidence-Aware Drug-Pair Screening

This project assembles a computational screening workflow for five selected compounds and their ten pairwise combinations. It brings together chemical screening, drug–target activity, protein-network context, perturbation records, and adverse outcome pathway (AOP) relationships to summarize evidence coverage and generate questions for further study.

## Study scope

The fixed compound set is diazepam, phencyclidine (PCP), haloperidol, fluoxetine, and ketamine. Selection roles vary: diazepam and PCP were identified in INCB screening; PCP also serves as an NMDAR-antagonist comparison, while ketamine is an AOP 12/13 benchmark. Haloperidol and fluoxetine serve as clinical comparators. Some archived records for the original rationale behind those comparator selections are incomplete, so the study distinguishes these roles when interpreting pair results.

## Data and analysis workflow

1. **Prepare the compound universe.** INCB records are cleaned, matched against named compounds and external comparators, and summarized for coverage. The selection rationale is kept with the screening outputs.
2. **Assemble evidence by source type.** ChEMBL drug–target activity, STRING protein-network context, and iLINCS perturbation-expression records are collected into a claim table. Their record counts are kept separate because they represent different evidence types.
3. **Connect compounds to AOP structure.** Drug-associated targets and genes are mapped to operational node–gene links, AOP key events, and key-event relationships (KERs). Network overlap and graph reachability summarize which evidence paths are represented.
4. **Compare compound pairs and evidence tiers.** Pairwise summaries report shared operational nodes and available evidence. AOP pathway connectivity is evaluated with all represented evidence tiers and with High-tier KERs alone to show sensitivity to tier selection.
5. **Reconcile supporting resources.** CTD curated and inferred records, ClinicalTrials registrations, ClinPGx annotations, and BindingDB responses are reviewed with their source-specific meanings and coverage.
6. **Audit and visualize.** Reconciliation tables, claim–evidence matrices, numerical checks, sensitivity analyses, and figures make the data preparation and interpretation traceable.

## Key results

| Metric | Result | Note |
|---|---:|---|
| Evidence claim records | 11,885 | ChEMBL 2,522; STRING 9,011; iLINCS 352 |
| Shared operational nodes | 6 for each of 10 pairs | Mapping summary, not a response magnitude |
| High-tier KERs (AOP 12/13/17/48) | 2 / 2 / 4 / 2 | Current AOP tables |
| CTD records | 276 | 33 curated direct-evidence; 243 inference-gene |
| ClinicalTrials retrieval | 583 rows; 566 unique NCT IDs; 568 drug–trial pairs | 566/566 overallStatus lookup OK (10 categories; research activity context only) |
| ClinPGx records | 11 | 7 annotation-bearing; 4 no-match within queried scope |
| BindingDB core evidence | 0 validated records | 33 affinity subrecords from 23 revised REST HTTP 200 responses (kept separate from legacy cache); linkage checks did not validate core-node evidence |

All four AOP graphs connect to AO 341 when all represented KER tiers are included; the High-only graphs are disconnected. This comparison shows how pathway connectivity changes with evidence-tier selection.

## Figures

The main figures in `experiment/figures/` include the project pipeline overview, revised stage-one screening summary, revised stage-two AOP network, pairwise evidence, and database evidence. They provide visual summaries of the screening and evidence structure and should be read alongside the tables and tier definitions.

## Repository map

The final reference outputs are in `report/` and `experiment/revised/`. Supporting materials are organized as follows:

- `data/`: compound universe, AOP event/KER/stressor tables, cleaned INCB data, and preparation scripts
- `experiment/`: screening, pairwise analysis, evidence tables, validation scripts, and figures
- `experiment/audit/`: source and numerical audits, evidence reconciliation, sensitivity tables, and review figures
- `output/`: review notes, revised rationale, audit materials, and Korean research summary
- `report/`: generated report and build script
- `skill/`: project-specific analysis guidance

## Interpretation

ChEMBL, STRING, iLINCS, CTD, ClinicalTrials, ClinPGx, BindingDB, and AOP KERs contribute distinct forms of evidence. Operational node–gene mappings and network connectivity organize relationships for screening; they do not assign official causal AOP membership. The available data support evidence coverage and pathway-sensitivity summaries. Signed expression direction and combination dose–response measurements are not part of the current pair analysis, so the pairwise node counts describe mapped evidence structure rather than pharmacological interaction magnitude.

## Reproducibility

Run scripts from the repository root and inspect each script's source and scope assumptions. `experiment/validation_summary.json`, audit tables, reconciliation notes, and change logs document key checks and revisions. External database contents and API results depend on query scope and retrieval date; saved project tables are the records used in the analyses summarized here.

