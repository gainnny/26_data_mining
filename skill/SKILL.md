---
name: incb-polypharmacy-neurotoxicity-report
description: Generate a concise, reproducible English academic DOCX report (report/report.docx, target 10–12 pages, max 15 pages) integrating INCB controlled-substance screening, multi-database evidence (PubChem, ChEMBL, STRING, iLINCS, AOP-Wiki, CTD, ClinicalTrials.gov, ClinPGx), and pair-level neurotoxicity/psychiatric framing.
---

# INCB Multi-Database Neurotoxicity & Polypharmacy Report Generation Skill

This document defines **internal execution rules** for writing and running a Python script that generates `report/report.docx`.
**Critical:** Never print rule text, workflow notes, placeholder remarks (e.g., `— see text`, `OK`, `TODO`, `Target 5`), or a **`Self-Check Results`** section anywhere inside the DOCX (body, tables, captions, headers, or footers). Print self-check results **only in chat/terminal output**.

---

## 1. Deliverable & Execution Rules

1. **Fresh Script & Execution:** Do not reuse an old report script or previous `report/report.docx`. Write a new script from scratch and execute it directly.
2. **Direct Data Loading (No Hardcoding):** Read verified metrics directly from `experiment/validation_summary.json` and the revised CSV/JSON outputs in code rather than hardcoding numbers to bypass key-name errors. If a key name differs from expectation, inspect and map the actual key.
3. **Output Path:** Save **only `report/report.docx`** inside `report/`. Keep scripts, logs, and temporary files outside `report/`.
4. **Language, Font & Conciseness (Bonus-Point Priority):**
   - Write the **entire report in concise academic English** (body text, headings, tables, captions, references).
   - **Font lock:** Use `Calibri` consistently across all body runs, headings, tables, and captions (**`10.5 pt`** body text fixed, **`8.5 pt`** tables and captions).
   - **Length Control:** Target **10–12 pages** (strictly **≤ 15 pages** when rendered to PDF). Prefer compact tables and visuals over prose; keep paragraphs to 2–3 tight sentences (≤ 80 words per paragraph). Do **not** pad with repetitive disclaimers.
5. **Read-Only Inputs:** Keep `data/`, raw downloads, and completed analysis/validation artifacts strictly read-only.
6. **Error Reporting:** If `python-docx` or execution fails, report the exact error message without claiming success.
7. **Uninterrupted Completion:** Resolve minor formatting ambiguities autonomously using these rules and complete `report/report.docx`.
8. **Recommended Runtime Setting:** Designed for `solar-pro-4` with **`reasoning_effort: high`**. (Do **not** mention LLM model names or reasoning-effort settings inside the DOCX.)

---

## 2. Layout, Table & Figure Rules

1. **Page 1 Composition:** Place the concise title, a compact 4-row `Executive Summary` table (`8.5 pt`, **strictly 1–2 lines / ~20–25 words per row**), and `fig_project_pipeline_overview.png` (width 85–95%, max height `3.3 inch`) together on Page 1, followed by **one** explicit page break.
2. **Natural Flow:** Do **not** insert forced page breaks (`page_break_before=True`) after Page 1. Avoid chaining `keep_with_next` across multiple paragraphs or tables to prevent large bottom-of-page gaps.
3. **Tables (Exactly 5 Data Tables + 1 Page-1 Summary Table; No Duplicates):**
   - Keep cell text concise (noun phrases/key metrics, **≤ 2 lines per cell**). In **Tables 1 and 4**, trim prose that already appears in body text; keep only essential keys, counts, and decisions.
   - **Single caption only:** Place each **table caption once, directly below** the table. **Never** add a duplicate title line (`Table N. ...`) above any table (`Tables 1–5`).
   - Omit all-dash (`—`) rows and summarize them in one short sentence below the table.
   - Set explicit column widths and tight cell padding on **Tables 1 and 5** so long API URLs wrap cleanly without stretching pages.
   - Apply `cantSplit` and `tblHeader` to all tables.
   - Assert column-count consistency across all rows after generation.
   - Borderless `1×2` image-layout tables do **not** count toward the 5 data tables.
4. **Figures (Exactly 8 Active Figures from `experiment/figures/` in Strict Order 1→8):**
   - Exclude all files under `archive/`.
   - **Strict sequential numbering and placement:** Figures must appear strictly in order `Figure 1 → 2 → 3 → 4 → 5 → 6 → 7 → 8`. Place `Figure 2` and `Figure 3` in **Section 2**; place `Figure 4` inside **Section 3 (Stage 2 AOP Network & Evidence-Tier Sensitivity)** — never inside Section 2.
   - **No cropping / no distortion:** Never crop images with PIL. In `python-docx`, set **either** `width` **or** `height` (never both) to preserve the exact pixel aspect ratio; keep single images within `3.0–3.2 inch` height (pipeline `≤ 3.3 inch`).
   - **Conditional `1×2` pairing:** Only place two figures side by side in a borderless `1×2` table if both remain clearly readable at ~`3.0–3.2 inch` column width (square or mildly wide aspect ratio). If a figure is very wide (multi-panel chart with small labels, such as `Figure 3`, `Figure 5`, or `Figure 6`), switch that figure to standalone 1-column (`width 90–95%`, max height `3.0 inch`) to prevent unreadable text or clipping.
   - Set `keep_with_next=True` on every figure paragraph so images never detach from their captions.

---

## 3. Writing Style, Terminology & Strict Non-Misrepresentation Rules

1. **Tone:** Objective, matter-of-fact scientific English. Avoid promotional adjectives (`dramatic`, `groundbreaking`, `overwhelming`, `optimal`, `proven`, `conclusive`, `perfect`). Use calibrated verbs (`indicates`, `reflects`, `is consistent with`, `was observed`, `remains untested`).
2. **Abbreviations & Drug Names:**
   - First mention: `Phencyclidine (PCP)`; thereafter `PCP`.
   - Use consistent title case: `Diazepam`, `Haloperidol`, `Fluoxetine`, `Ketamine`.
   - Separate `claim row` ≠ independent experiment, `query-result row` ≠ unique study, and `NCT ID` ≠ `drug–NCT pair`. Always attach the exact denominator unit beside every count.
   - When referring to `PCP` rank 12 alongside the top-10 INCB candidates, write **`alongside the top-10 INCB candidates`** (never `among the top-10`).
3. **Prohibited Misinterpretations (Zero Tolerance):**
   - **BindingDB:** Always write **`33 affinity subrecords`** with **`0/33` target accession** and **`0/33` assay context**. Do not promote them to validated direct-target claims, and do **not** state that BindingDB lacks records globally. Never mix the legacy cache (`323` envelopes) with the revised REST re-query (`23` HTTP 200 envelopes).
   - **ChEMBL vs STRING vs iLINCS:** Never sum counts across databases into a composite "overlap score" or equate larger overlap counts with "stronger interaction" or "synergy."
     - `STRING` = protein functional association (`required_score=700`), **not** direct drug binding. Write `STRING (required_score=700)` — never invent version strings like `v11.x`.
     - `iLINCS` = context-dependent perturbation-associated expression (`LIB_5`), **not** signed directional synergy/antagonism.
   - **AOP Direction & Reachability:** Do **not** merge `AOP 12/13` (NMDAR **antagonist** direction) with `AOP 48` (NMDAR **overactivation** direction) as a single same-direction pathway. Frame `4/4` (all evidence) vs `0/4` (High-only) reachability to `AO 341` strictly as **tier-filtering structural sensitivity**, never as causal sufficiency or biological absence of a pathway. In `Table 2`'s `Total` row, write **`4/4 AOPs / 0/4 AOPs`** (explicit unit) — never bare `4/0`, which can be misread against the path sum (`1+3+2+2 = 8`).
   - **CTD Fields:** Report `33` rows with a direct-evidence-text field and `243` rows with an inference-gene field as **separate field-presence counts** (not mutually exclusive categories summing to 276).
   - **ClinicalTrials.gov:** Registration counts and `overallStatus` metadata (re-queried `2026-12-18`) represent research activity context, **not** clinical efficacy or toxicity outcomes.
   - **ClinPGx:** Separate PCP chemical object confirmation (`PA128406980`, `CID 6468`) from annotation results (`0` clinical, `0` guideline in the queried scope). Never generalize as "PCP is absent from ClinPGx."
   - **STITCH:** Do **not** list `STITCH` as an active evidence source (only a failed legacy endpoint attempt exists).
   - **Synergy / Concentration / Units:** Do not compute or claim Bliss excess, synergy/antagonism, or missing affinity/concentration units.
   - **No Fabricated Versions:** Where DB release or API snapshot versions were not preserved (PubChem, ChEMBL, BindingDB, STRING, iLINCS, AOP-Wiki, ClinPGx, UniProt), explicitly write `Not pinned` / `Not recorded` instead of inventing version numbers (e.g., never write `v11.x`).
4. **Forbidden Internal Identifiers (Zero Occurrence in DOCX):**
   - Folders/paths: `data/`, `experiment/`, `review_output/`, `archive/`, `report/`, `C:\Users`, local paths.
   - Extensions/filenames: `.gz`, `.jsonl`, `.xlsx`, `.csv`, `.json`, `.py`, `.png` (e.g., `validation_summary.json`, `bindingdb_rest_responses_revised.jsonl`, `table_aop_sensitivity_revised.csv`, `fig_stage1_screening_revised.png`).
   - Do **not** print image filenames as source notes below figures.
   - Database names, official public API documentation URLs, and `NCT` identifiers are allowed.

---

## 4. Verified Data & Denominators (Cross-Check Against `validation_summary.json`)

Cross-check all numbers against `experiment/validation_summary.json` and the project's revised/summary outputs without citing internal filenames in the DOCX.

1. **INCB Input & PubChem Resolution:**
   - Controlled-substance source rows: **`373`** (`INCB_Controlled`); separate comparators: **`3`**.
   - Missing/unmapped unique CID rows: **`33`** (retained in source inventory, **excluded** from CID-based joins/API queries; never imputed).
   - Source rows with nonblank CID: **`340`**, representing **`321`** unique nonblank controlled CIDs.
2. **Stage 1 Evidence Claims (Human Taxon `9606`):**
   - Total evidence claim rows: **`11,885`** = `ChEMBL` **`2,522`** (`673` exact duplicates retained in raw log) + `STRING` **`9,011`** (`2,238` exact duplicates retained) + `iLINCS/LIB_5` **`352`** (`0` exact duplicates). Note: claim rows ≠ independent experiments.
   - Initial Stage 1 ranking (distinct core nodes; **not** potency or toxicity rank): `Diazepam` **rank 3 / 5 nodes**; `PCP` named-check **rank 12 / 3 nodes**.
   - Focused 5 drugs (**10 pairs**): `Diazepam`, `Phencyclidine (PCP)`, `Haloperidol`, `Fluoxetine`, `Ketamine`.
   - Operational nodes: **`6`** (`NMDAR`, `excitotoxicity/calcium loading`, `oxidative stress`, `KE381 BDNF`, `KE385 synaptogenesis`, `KE386 neuronal network`). Across the revised pair table, all 10 pairs share `6` operational nodes and `3` KE-like operational labels (distinct from source-level gene overlap).
3. **BindingDB Verification (Separate from Core Claims):**
   - Revised REST re-query: **`23`** HTTP 200 responses (`0` errors), **`33`** affinity subrecords (`33/33` exact match on re-query).
   - Target accession confirmed: **`0/33`**; assay context confirmed: **`0/33`**. Excluded from validated direct-target core claims.
   - Legacy cache (for audit separation only, **never merge**): `323` response envelopes / `33` affinity subrecords.
4. **Stage 2 AOP-Wiki Structure & Sensitivity (`37` event rows, `40` KER rows):**
   - `AOP 12`: `8` events, `8` KERs, `2` High KERs → `AO 341` paths: **`1`** (all) / **`0`** (High-only)
   - `AOP 13`: `10` events, `11` KERs, `2` High KERs → `AO 341` paths: **`3`** (all) / **`0`** (High-only)
   - `AOP 17`: `10` events, `11` KERs, `4` High KERs → `AO 341` paths: **`2`** (all) / **`0`** (High-only)
   - `AOP 48`: `9` events, `10` KERs, `2` High KERs → `AO 341` paths: **`2`** (all) / **`0`** (High-only)
   - Overall `AO 341` reachability: **`4/4` AOPs** (all evidence) vs **`0/4` AOPs** (High-only).
   - Example KERs: AOP 12 `KER 229` (NMDAR antagonist binding → NMDAR inhibition, High), `KER 213` (NMDAR inhibition → reduced Ca²⁺ influx, Moderate); AOP 17 `KER 1766` (decreased oxidative-stress protection → increased oxidative stress, High); AOP 48 `KER 361` (NMDAR overactivation → intracellular Ca²⁺ overload, Moderate).
5. **Pair-Level Overlap (By Source Only; Never Sum):**
   - `Diazepam + PCP`: ChEMBL `5`, STRING `30`, iLINCS `0`
   - `Diazepam + Haloperidol`: ChEMBL `18`, STRING `57`, iLINCS `7`
   - `Diazepam + Fluoxetine`: ChEMBL `12`, STRING `47`, iLINCS `7`
   - `Diazepam + Ketamine`: ChEMBL `16`, STRING `55`, iLINCS `0`
   - `PCP + Haloperidol`: ChEMBL `7`, STRING `40`, iLINCS `0`
   - `PCP + Fluoxetine`: ChEMBL `5`, STRING `29`, iLINCS `0`
   - `PCP + Ketamine`: ChEMBL `12`, STRING `39`, iLINCS `0`
   - `Haloperidol + Fluoxetine`: ChEMBL `13`, STRING `47`, iLINCS `7`
   - `Haloperidol + Ketamine`: ChEMBL `18`, STRING `65`, iLINCS `0`
   - `Fluoxetine + Ketamine`: ChEMBL `12`, STRING `46`, iLINCS `0`
6. **Supplementary Psychiatric, Clinical & PGx Context:**
   - **CTD** (snapshot `2026-12-02`): Stage 1 core claims **`0`**; supplementary psychiatric table **`276`** association rows (`33` direct-evidence-text field present; `243` inference-gene field present).
   - **ClinicalTrials.gov API v2** (re-queried `2026-12-18`): **`583`** query-result rows, **`566`** unique valid NCT IDs (`566/566` status lookup OK), **`568`** drug–NCT pairs, **`15`** repeated additional rows.
     - Status breakdown (`n=566`): `COMPLETED 312`, `UNKNOWN 74`, `RECRUITING 63`, `TERMINATED 42`, `WITHDRAWN 30`, `NOT_YET_RECRUITING 22`, `ACTIVE_NOT_RECRUITING 14`, `ENROLLING_BY_INVITATION 6`, `SUSPENDED 2`, `APPROVED_FOR_MARKETING 1`.
   - **ClinPGx REST:** **`11`** records (`7` annotation-bearing, `4` no-match within queried scope). Re-query confirmed `PCP` chemical object **`PA128406980`** (`CID 6468`) with **`0`** clinical annotations and **`0`** guideline annotations in the queried scope.

---

## 5. Core Narrative Logic (Question → Evidence → Decision)

1. **Identity-First Filtering:** Retain all 373 INCB rows for auditability, but exclude 33 missing-CID rows from identity-dependent joins to prevent hallucinated mappings.
2. **Evidence-Tier Separation:** Keep direct bioactivity (`ChEMBL`), functional protein networks (`STRING`), and perturbation signatures (`iLINCS`) as distinct evidence layers rather than collapsing them into an unvalidated score.
3. **Mechanistic Framing vs Causal Proof:** Contrast `Diazepam` (rank 3), `PCP` (rank 12, NMDAR-antagonist framing), `Haloperidol` (clinical comparator; additive/synergistic toxicity remains a hypothesis), `Fluoxetine` (KE381/385 opposing-direction hypothesis unverified without signed data), and `Ketamine` (AOP 12/13 NMDAR benchmark).
4. **Combination/Polypharmacy Hypothesis:** Highlight high-overlap pairs within individual layers (e.g., `Diazepam + Haloperidol`, `Haloperidol + Ketamine`, and pairs sharing `7` iLINCS genes) as **hypothesis-generating candidates for future experimental follow-up**—clearly stating why synergy cannot be concluded without signed expression and combination concentration–response data.
5. **Individual Variability & Psychiatric Context:** Integrate `CTD`, `ClinicalTrials.gov`, and `ClinPGx` strictly as translational/pharmacogenomic context (including what annotations are absent in the queried scope) rather than proof of clinical efficacy or patient-level toxicity.

---

## 6. Fixed Report Structure & Tables (5 Data Tables Total)

Follow this **exact 8-section order**. Do **not** add `Self-Check Results`, `Limitations Summary`, or redundant wrap-up sections.

1. **[Page 1] `Executive Summary` Table** (4 compact rows, **~20–25 words / 1–2 lines each**) + `Figure 1` (`fig_project_pipeline_overview.png`) → **1 page break**.
   - `Objective & Scope`: Screen INCB controlled substances across multi-DB layers using 5 focal drugs (Diazepam, PCP, Haloperidol, Fluoxetine, Ketamine; 10 pairs).
   - `Data & Denominators`: 373 INCB rows (321 unique CIDs; 33 missing excluded). Stage 1: 11,885 claims (ChEMBL 2,522; STRING 9,011; iLINCS 352). BindingDB: 33 subrecords (0/33 context).
   - `Key Findings`: 6 operational nodes shared across all 10 pairs. AOP AO 341 reachable in 4/4 (all-evidence) vs 0/4 (High-only); high-overlap pairs are hypothesis-generating.
   - `Boundaries`: No cross-DB sum score, Bliss synergy, or clinical efficacy claims. DB versions unpinned unless dated (CTD 2026-12-02; trials 2026-12-18).
2. **Study Scope, Data Sources & Identity-Based Linkage** + **`Table 1`** (single caption **below** table only; include INCB, PubChem PUG REST, ChEMBL, BindingDB REST, STRING `(required_score=700)` — **no `v11.x`**, iLINCS/LIB_5, AOP-Wiki, CTD, ClinicalTrials.gov API v2, ClinPGx REST, UniProt REST; keep cells ≤ 2 lines; explicitly state `Not pinned` where versions were not archived; exclude STITCH as an active source).
3. **Stage 1 Multi-Database Screening & Evidence Layer Audit** + `Figure 2` (`fig_database_evidence_revised.png`) → `Figure 3` (`fig_stage1_screening_revised.png`, standalone 1-column recommended). Briefly note claim-row vs duplicate audit (`11,885` total), `PCP` rank 12 **`alongside the top-10 INCB candidates`**, and BindingDB separation (`23` revised / `33` subrecords, `0/33` accession & assay context).
4. **Stage 2 AOP Network & Evidence-Tier Sensitivity** + `Figure 4` (`fig_stage2_aop_network_revised.png`) + **`Table 2`** (single caption **below** table only; Events, KERs, High KERs, `AO 341 Paths (All / High-only)`, Direction; `Total` row uses **`4/4 AOPs / 0/4 AOPs`**) + `Figure 5` (`fig_pair_evidence_revised.png`, standalone 1-column recommended) + brief mention of representative KERs (`229`, `213`, `1766`, `361`) and distinct antagonist vs overactivation directions.
5. **Drug-Pair Overlap & Polypharmacy Hypothesis Generation** + **`Table 3`** (single caption **below** table only; `Drug Pair`, `ChEMBL Targets`, `STRING Proteins`, `iLINCS Genes`, `Key Note`; note `6` operational nodes / `3` KE-like labels separately in text; zero composite sum score).
6. **Psychiatric Context, Clinical Trials & Pharmacogenomics** + `Figure 6` (`fig_psychiatric_trials_revised.png`, standalone 1-column recommended) + `Figure 7` (`fig_clinicaltrials_status_revised.png`) + `Figure 8` (`fig_clinpgx_revised.png`, width 60–70%, centered) + concise summary of CTD (`276` rows: `33` direct text / `243` inference gene), ClinicalTrials (`566` unique NCTs across 10 statuses, `2026-12-18`), and ClinPGx (`7` annotation-bearing, `4` no-match, PCP `PA128406980` with `0` clinical/guideline annotations in scope).
7. **Analytical Exceptions, Data Gaps & Methodological Guardrails** + **`Table 4`** (single caption **below** table only; compact cells ≤ 2 lines, noun-phrase style: `#`, `Issue / Gap / Handling`, `Interpretive Impact` — covering ① 33 missing INCB CIDs, ② BindingDB legacy cache `323` vs revised `23`/`33` with `0/33` context, ③ AOP tier sensitivity `4/4 → 0/4`, ④ Non-additive DB overlaps & unmeasured synergy/direction).
8. **Reproducibility & Official References** + **`Table 5`** (single caption **below** table only; Database/API name, access/snapshot date if recorded, official URL only — no internal file paths or invented versions).

---

## 7. Active Figures (8 Total, Strict Order & Image-Accurate Captions)

Match every caption strictly to what is actually rendered inside the image:

1. `fig_project_pipeline_overview.png` — Page 1 standalone overview (INCB screening → DB linkage → AOP/pair analysis)
2. `fig_database_evidence_revised.png` — Evidence types per database and compound–target linkage paths
3. `fig_stage1_screening_revised.png` — Stage 1 claim volume by source and **top-10 INCB candidates plus Phencyclidine (PCP, rank 12)** *(do NOT write "among the focused five drugs")*
4. `fig_stage2_aop_network_revised.png` — **Three distinct mechanistic branches** (`AOP 12/13` antagonist, `AOP 48` agonist, `AOP 17` oxidative stress) *(do NOT write "five-drug evidence links")*
5. `fig_pair_evidence_revised.png` — Separate source-level overlaps (`ChEMBL` targets, `STRING` proteins, `iLINCS` genes, **and shared operational node labels**) across the 10 drug pairs
6. `fig_psychiatric_trials_revised.png` — CTD field presence and drug-level clinical trial registration counts
7. `fig_clinicaltrials_status_revised.png` — Distribution of 10 `overallStatus` categories across `566` unique NCTs
8. `fig_clinpgx_revised.png` — Annotation-bearing (`7`) vs queried-scope no-match (`4`) ClinPGx records

---

## 8. Post-Generation Automated Self-Check (Chat Output Only; Never Inside DOCX)

Re-open `report/report.docx` with Python and verify all items below, printing the pass/fail summary **only in chat**:

1. Single file `report/report.docx` exists in `report/`; PDF export is concise (target **10–12 pages**, strictly **≤ 15 pages**).
2. Entire report is written in **English** with locked `Calibri` font/sizing (`10.5 pt` body, `8.5 pt` tables/captions).
3. **Table layout check:** Exactly **5 data tables** (Tables 1–5, excluding Page-1 Executive Summary and `1×2` image layout tables), **zero duplicate titles above Tables 1–5** (captions appear once below each table), Page-1 Executive Summary rows are strictly concise (1–2 lines each), and `Table 2` `Total` row displays `4/4 AOPs / 0/4 AOPs`.
4. **Figure check:** All **8 active figures** embedded in strict sequential order (`Figure 1 → 2 → 3 → 4 → 5 → 6 → 7 → 8`), `Figure 4` located in Section 3 (not Section 2), exact aspect ratio (zero `archive/` images, zero cropping/clipping, no excessive bottom-of-page gaps), and Figure 3/4/5 captions strictly matching rendered content.
5. **Forbidden string & table check:** `0` matches for `data/`, `experiment/`, `review_output/`, `archive/`, `report/`, `.gz`, `.jsonl`, `.xlsx`, `.csv`, `.json`, `.py`, `.png`, `validation_summary`, `bindingdb_rest_responses`, `table_aop_sensitivity`, `Self-Check`, `TODO`, `see text`, **`v11.x`**, **`among the top-10`**, **`among the focused five drugs`**; and verify `STITCH` does **not** appear inside **Table 1** or **Table 5** as an active evidence source.
6. **Denominator & guardrail check:**
   - `373` INCB rows / `33` missing CID / `340` nonblank / `321` unique controlled CIDs
   - `11,885` claims = `2,522` + `9,011` + `352`
   - BindingDB revised `23` responses / `33` subrecords / `0/33` accession / `0/33` assay context (not mixed with `323` legacy cache)
   - AOP `AO 341`: `4/4 AOPs` (all) vs `0/4 AOPs` (High-only); Table 3 has `10` pairs with no composite sum score
   - CTD `276` rows (`33` direct text / `243` inference gene, not stated as mutually exclusive)
   - ClinicalTrials `583` query rows / `566` unique NCTs / `568` pairs / `15` repeats
   - ClinPGx `11` records (`7`/`4`), PCP `PA128406980` / `0` clinical / `0` guideline annotations
7. Final English grammar, spelling, spacing, and unit consistency check across all paragraphs and table cells.