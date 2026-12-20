---
name: incb-neurotoxicity-evidence-synthesis-report
description: Produce a concise, visual-first English academic DOCX report from the reconciled INCB neurotoxicity and drug-pair evidence outputs.
---

# INCB Neurotoxicity Evidence Synthesis Report

## Mission and Deliverable

Create one English-language academic report as a `.docx` file in the project `report/` folder. Use the reconciled outputs in `experiment/revised/` and the eight active figures in `experiment/figures/` as the reporting source of truth. Do not use images from `experiment/figures/archive/`. Do not regenerate upstream analyses or alter input, analysis, or figure artifacts while preparing the report.

Save the deliverable as `INCB_Neurotoxicity_Drug_Combination_Evidence_Synthesis.docx`. Keep it within 20 pages; target approximately 8–12 pages, including tables, figures, and references. Use an academic, objective tone and 11-point body text. The report itself must not mention this instruction file, the model, or the report-production process.

## Load Reconciled Evidence Outputs

Read the revised tables and summaries before drafting. Prefer the reconciled tables over historical notes and intermediate outputs. Use the fixed evidence figures listed under **Map Evidence Figures to the Report**. Read source-level counts as counts of their stated row or record units; do not add counts across databases with different units.

Verify each reported number against the reconciled table or the source-specific audit summary. When a requested value is not available, state that it was not retained or not measured. Do not fill gaps by inference. If a value differs from the required values below, investigate the reconciled output and explain the documented value; do not silently substitute a historical figure.

### Core quantitative facts

- Input panel: 373 INCB substances and 3 comparators. Thirty-three INCB source records lack a unique PubChem CID. The CID-resolved screening universe contains 340 source rows and 321 distinct nonblank controlled-substance CIDs; do not equate these units.
- Integrated evidence claims: ChEMBL 2,522 rows, including 673 exact duplicate rows; STRING 9,011 rows, including 2,238 exact duplicate rows; iLINCS/LIB_5 352 rows and 0 exact duplicate rows in the duplicate audit. Exact duplicates are retained in the source-derived claims table. Report duplicates explicitly and do not treat repeated rows as independent experiments.
- CTD: 276 chemical–disease association rows. The direct-evidence text field is populated in 33 rows; the inference-gene field is populated in 243 rows. These are separate field-presence counts; verify co-occurrence before describing them as mutually exclusive categories. Keep inferred associations out of primary validation and label them as exploratory hypothesis candidates.
- ClinicalTrials.gov: 583 drug/condition query-result rows, 566 unique NCT IDs, 568 distinct drug–NCT pairs, and 15 repeated extra rows within drug–NCT pairs. The status refresh returned `overallStatus` for all 566 NCT IDs, covering 10 categories. Trial registrations describe research activity and context; they do not establish efficacy or toxicity.
- ClinPGx: 11 query records, of which 7 are annotation-bearing and 4 are query-scope no-match records. PCP maps to the listed chemical object `PA128406980`; the refreshed query returned 0 clinical-annotation and 0 guideline-annotation records. Distinguish a listed chemical object from an annotation result.
- BindingDB: 33 affinity subrecords were reviewed across 23 cached responses. The refreshed REST responses supplied target accession in 0/33 and assay context in 0/33; both fields remain missing in all 33. Treat these records as exploratory context, not primary validation.
- AOP-Wiki: 37 event rows and 40 KER rows across AOPs 12, 13, 17, and 48. Per-AOP event/KER counts are 12: 8/8; 13: 10/11; 17: 10/11; 48: 9/10. Current High-tier KER counts are 2/2/4/2, respectively. AO 341 is reachable in the all-evidence graph for 4/4 AOPs and in the High-only graph for 0/4. Report graph reachability as structural evidence-tier sensitivity, not compound-specific causation.
- Pairwise analysis contains 10 pairs across Diazepam, PCP, Haloperidol, Fluoxetine, and Ketamine. The outputs report source-separated overlap measures. Signed direction is not established and Bliss synergy is not estimable from the available data.

## Apply a Visual-First Academic Layout

Use a clean academic DOCX layout with approximately 1-inch margins, readable heading hierarchy, consistent page numbers, and white space around tables and figures. Use a standard academic typeface such as Times New Roman or Aptos. Body text is 11 pt; table text may be 8.5–9 pt if required for legibility. Use English throughout.

The first page must include a concise title, a short abstract or purpose paragraph, and an **Executive Summary** table with exactly these four row labels: `Scope`, `Key Counts`, `Evidence Boundaries`, and `Actionable Output`. Place the pipeline overview figure immediately after or beside the executive summary when the layout permits.

Keep the narrative concise. Organize each result around **Question/Hypothesis → Quantitative Evidence → Cross-Validation → Interpretation Boundary**. Let the table or figure carry its numerical detail. Do not repeat a table’s or figure’s values verbatim in the prose; explain the pattern, evidence tier, comparison logic, or decision relevance in 2–4 sentences.

### Figure dimensions and captions

- Pipeline overview, database-linkage diagram, pairwise comparison, and AOP network: 85–100% of the text width (about 5.5–6.5 inches for a 6.5-inch text area).
- Single-distribution charts and auxiliary summaries: 60–75% of the text width (about 4.0–4.9 inches).
- Preserve each image’s aspect ratio. Center images. Do not stretch, crop, or add separate disclaimer text beneath them.
- Put each caption directly after its figure. Use this format: `Figure X. Concise title — one-line guide to axes, colors, or evidence tiers.` Keep the figure and caption together across page breaks (`keep_with_next` for the image and caption paragraphs; keep the caption paragraph together). Use 9–10 pt captions.
- Keep labels and legends that are part of the visualization. Do not add extra source notes, explanatory footers, caveats, or repeated numeric summaries below figures.

## Assemble the English Report

Use these named sections, adapting the wording only when needed for a smooth academic narrative:

1. **Executive Summary** — four-row summary table and main conclusion.
2. **Study Question and Analytical Scope** — INCB panel, three comparators, 33 records without unique CIDs, and the research question about cross-database mechanistic overlap.
3. **Data Sources and Record Linkage** — describe what each database contributes, its record unit, identifier linkage, and deduplication treatment. Explain why raw row counts cannot be summed and why source-specific evidence classes remain separate.
4. **AOP Evidence-Tier Sensitivity** — compare all-evidence and High-only graph reachability for AO 341. Separate pathway structure from drug-specific causal evidence.
5. **Psychiatric and Clinical Context** — keep CTD direct-text and inference-gene fields separate; summarize trial registrations and the 10 status categories as context; identify Haloperidol and Fluoxetine as comparators where relevant.
6. **Pharmacogenomic Context** — summarize the annotation-bearing and no-match query records. Explicitly report the PCP chemical mapping and zero returned annotations without implying that the chemical is absent from ClinPGx.
7. **Drug-Pair Overlap and Evidence Limits** — report all 10 pairs using ChEMBL and STRING columns separately, plus iLINCS and operational-node overlap where useful. State that these are database overlap candidates and that directionality, synergy, antagonism, and Bliss excess are not established.
8. **Exploratory Affinity Context** — keep BindingDB in a visually distinct exploratory subsection. Report the 33 subrecords and missing target-accession/assay-context fields; do not promote them into the primary validation count.
9. **Attempts, Issues, and Methodological Adjustments** — concise audit table and synthesis of what was corrected or bounded.
10. **Conclusions and Next Validation Steps** — identify overlap candidates as hypotheses for experimental follow-up, not confirmed interactions.
11. **Source Databases and Retrieval References** — database table, numbered references, and source URLs.

Do not add a long general background section. Limit the abstract to approximately 150 words. Prefer direct statements supported by the project evidence.

## Enforce Duplicate-Aware Database Counts

Include a **Database Record & Duplicate Summary Table** with these columns: `Database`, `Record unit and count`, `Exact duplicate rows`, `Evidence role/tier`, and `Use in synthesis`. Include separate rows for ChEMBL, STRING, iLINCS/LIB_5, CTD, ClinicalTrials.gov, ClinPGx, BindingDB, AOP-Wiki, and PubChem identity resolution as needed. Keep ChEMBL and STRING separate; never report a combined count or combined duplicate total. Explain that duplicates remain in the retained claims and are not independent experiments. Mark duplicate counts as `Not assessed` or `Not applicable` when the relevant audit did not calculate them; do not invent zeroes.

Include a **Source Databases & Retrieval Reference Table** with these columns: `Database`, `Official URL`, `Role`, `Inclusion and exclusion rule`, and `Retrieval date`. Use the official primary source URL and the retrieval date documented in the retained project records. If a standalone access date is unavailable, state `Not separately preserved`; do not infer one from a related table. Include the following source families where used:

| Source | Official URL / API documentation | Reporting role |
|---|---|---|
| PubChem PUG REST | https://pubchem.ncbi.nlm.nih.gov/docs/pug-rest | Chemical identity, CID mapping, and structure-level cross-reference |
| ChEMBL | https://www.ebi.ac.uk/chembl/api/data/ | Bioactivity and drug–target assay records |
| STRING | https://string-db.org/help/api/ | Protein functional-association network; not direct drug binding |
| iLINCS / LINCS | https://www.ilincs.org/ | Drug-perturbation expression records; do not infer a signed combination effect |
| CTD | https://ctdbase.org/ | Curated and inferred chemical–disease associations; separate fields and evidence types |
| ClinicalTrials.gov API v2 | https://clinicaltrials.gov/data-api/about-api | Trial query records and `statusModule.overallStatus` |
| ClinPGx | https://api.clinpgx.org/ and https://api.pharmgkb.org/swagger/ | Chemical, clinical-annotation, and guideline-annotation records |
| BindingDB | https://www.bindingdb.org/rwd/bind/BindingDBRESTfulAPI.jsp | Exploratory affinity subrecords; exclude from primary validation when target/assay context is absent |
| AOP-Wiki | https://aopwiki.org/info_pages/5 | AOP event and KER structure, including evidence tiers |
| UniProt, if discussed | https://www.uniprot.org/api-documentation/ | Protein accession and supporting protein annotation; distinguish from a direct drug-target assay |

Add further sources only if they appear in the reconciled evidence or are needed for a cited scientific claim. Prefer primary database documentation, peer-reviewed papers, government agencies, or recognized scientific bodies. Exclude blogs and uncited secondary claims. In-text citations and the reference list must be consistent. Cite each database’s official documentation for what its records mean; cite primary studies or authoritative sources for biological interpretation.

## Synthesize AOP WoE, Trial & PGx Tracks

Include an **AOP WoE Sensitivity Table** with four rows, one for each AOP, and columns `AOP`, `Event rows`, `KER rows`, `High-tier KERs`, `All-evidence AO 341 paths`, and `High-only AO 341 paths`. Use current counts only: events/KERs `8/8`, `10/11`, `10/11`, and `9/10`; High-tier KER counts `2`, `2`, `4`, and `2`; all-evidence path counts `1`, `3`, `2`, and `2`; High-only path counts `0`, `0`, `0`, and `0`. State the overall reachability as 4/4 versus 0/4. Do not mention prior count notes or unresolved historical inputs.

Explain that evidence-tier filtering changes structural reachability. Do not state that this establishes a causal drug-to-outcome pathway or that a disconnected High-only graph proves no biological pathway exists.

Use the psychiatric/trial and PGx figures to show context without implying a clinical outcome. For the trial-status figure, discuss status categories as registration metadata only. Keep CTD’s 33 direct-evidence-text rows and 243 inference-gene rows separately labeled; note that field counts may co-occur if supported by the source table.

## Assess Drug-Pair Overlap Boundaries

Include a **Top Drug-Pair Overlap & Evidence Limits Table** with all 10 pairs and, at minimum, columns for `Drug pair`, `Shared ChEMBL targets`, `Shared STRING-associated proteins`, `Shared iLINCS genes`, `Shared operational nodes`, and `Interpretation boundary`. Use the source-separated values below (ChEMBL / STRING / iLINCS); operational nodes are six for every pair, with three shared KE-like operational labels in the reconciled pair table:

| Drug pair | ChEMBL | STRING | iLINCS |
|---|---:|---:|---:|
| Diazepam + PCP | 5 | 30 | 0 |
| Diazepam + Haloperidol | 18 | 57 | 7 |
| Diazepam + Fluoxetine | 12 | 47 | 7 |
| Diazepam + Ketamine | 16 | 55 | 0 |
| PCP + Haloperidol | 7 | 40 | 0 |
| PCP + Fluoxetine | 5 | 29 | 0 |
| PCP + Ketamine | 12 | 39 | 0 |
| Haloperidol + Fluoxetine | 13 | 47 | 7 |
| Haloperidol + Ketamine | 18 | 65 | 0 |
| Fluoxetine + Ketamine | 12 | 46 | 0 |

Do not combine these values into a single overlap score: the sources have different evidence semantics and scales. Do not label the largest count as the strongest interaction. Explain that shared target, network, expression-associated, and operational-node records are different kinds of overlap. No harmonized signed direction or combination dose–response is available; therefore synergy, antagonism, and Bliss excess are not estimable.

## Document Attempts, Issues, and Adjustments

Include an **Attempts, Issues & Methodological Adjustments Table** with exactly these four columns: `Case`, `Finding`, `Lesson`, and `Resolution`. Use concise entries covering:

- CID resolution: 33 INCB source records lack a unique CID; retain as unresolved and exclude from identity-dependent joins.
- Exact duplicates: ChEMBL and STRING duplicate rows remain in the raw claim counts; report them source-by-source and avoid treating them as independent experiments.
- CTD interpretation: 33 direct-text rows and 243 inference-gene rows are distinct evidence fields; inferential rows remain exploratory.
- Trial result grain: distinguish query rows, unique NCT IDs, drug–NCT pairs, and repeated rows; statuses are registration metadata.
- ClinPGx PCP lookup: the canonical chemical object is listed, but the refreshed query returned no clinical or guideline annotation; scope the no-match statement to those endpoints and date.
- BindingDB context: 33 affinity subrecords were rechecked, but target accession and assay context remain absent; preserve as exploratory leads only.
- AOP tier sensitivity: all-evidence reachability and High-only reachability differ; interpret as structural sensitivity, not compound causality.
- Pairwise interpretation: ChEMBL, STRING, iLINCS, and operational-node overlaps are kept in separate columns; directional and synergy measures remain unassigned.

Do not include obsolete version comparisons, previous KER count notes, or claims about missing archival inputs.

## Map Evidence Figures to the Report

Use these eight active figures only. Include every figure once unless a figure is clearly redundant with a compact table; never substitute an archived version.

| Figure file | Placement | Width | Caption focus |
|---|---|---:|---|
| `fig_project_pipeline_overview.png` | Opening overview after the Executive Summary | 90–100% | Stages, parallel evidence tracks, integration, and interpretation boundary |
| `fig_database_evidence_revised.png` | Data Sources and Record Linkage | 90–100% | Database modalities and cross-source linkage routes |
| `fig_stage1_screening_revised.png` | Study Question and Analytical Scope | 60–75% | Claim-volume distribution and INCB candidate screen |
| `fig_stage2_aop_network_revised.png` | AOP Evidence-Tier Sensitivity | 85–100% | AOP branches and distinct evidence-tier reachability |
| `fig_pair_evidence_revised.png` | Drug-Pair Overlap and Evidence Limits | 85–100% | ChEMBL, STRING, iLINCS, and operational-node overlaps in separate panels |
| `fig_psychiatric_trials_revised.png` | Psychiatric and Clinical Context | 60–75% | CTD evidence fields and registration counts by drug |
| `fig_clinicaltrials_status_revised.png` | Psychiatric and Clinical Context | 60–75% | Distribution across 10 overall-status categories |
| `fig_clinpgx_revised.png` | Pharmacogenomic Context | 60–75% | Annotation-bearing and query-scope no-match records |

Do not reproduce numeric values in body text when they are already legible in the figure or table. Captions should orient the reader to the visual encoding, not add a second interpretation paragraph.

## Apply Interpretation and Content Boundaries

Keep primary evidence distinct from auxiliary or exploratory context:

- **Primary mechanistic evidence:** ChEMBL assay activity, STRING protein-network association, iLINCS perturbation-expression rows, and AOP event/KER structure, each with its own semantics.
- **Contextual evidence:** CTD chemical–disease associations, ClinicalTrials.gov registrations, and ClinPGx annotations. Do not present these as direct AOP validation.
- **Exploratory context:** BindingDB affinity records lacking target accession and assay context. Do not promote these records into a validated target count.
- A shared gene symbol or operational node is a linkage result, not proof that the source records refer to the same experiment, mechanism, direction, or causal chain.
- The report may identify combinations as candidates for experimental follow-up. It must not claim confirmed synergy, antagonism, neurotoxicity, clinical risk, or causality from database overlap alone.

Use concise limitations tied directly to an interpretation boundary; avoid repeated generic disclaimers. Do not mention unsourced data, blogs, or speculative mechanisms as established facts.

## Preserve Report Integrity

The DOCX must contain only English prose, tables, captions, figures, citations, and references. Do not expose local file names, folder paths, CSV/JSON names, code identifiers, or development notes in the report. These identifiers may be used internally to locate the approved inputs but must not appear in report text, tables, captions, headers, or footers.

Do not use phrases such as `Prior note 2/3/4/3`, `unresolved due to missing archival inputs`, or any equivalent historical discrepancy note. Do not write a source filename under a figure. Do not add one-line disclaimers beneath figures.

Before delivery, verify:

- One English `.docx` is saved in `report/`, with 20 pages or fewer.
- The first-page Executive Summary table has exactly the four requested row labels.
- All five required tables are present and readable.
- The eight active figures are mapped to the intended sections with preserved aspect ratios and captions attached to their images.
- ChEMBL and STRING counts and duplicate rows are separate; duplicate rows are described accurately.
- AOP figures and table report current counts `2/2/4/2`, all-evidence reachability `4/4`, and High-only reachability `0/4` only.
- Trial, CTD, ClinPGx, and BindingDB evidence is described at the correct record granularity and tier.
- All 10 drug pairs are represented without a combined overlap score or synergy call.
- No prohibited historical note, local path, file extension, unsupported causal statement, or figure footer appears in the report.
- Every scientific claim that goes beyond a direct table reading has an authoritative in-text citation and a matching reference entry.

Save only the final DOCX in the report folder; do not change the project’s data, reconciled evidence tables, figures, or analysis scripts.
