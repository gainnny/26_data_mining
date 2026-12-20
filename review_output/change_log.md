# 변경 기록

|파일|내용/이유|원본 보존|
|---|---|---|
|`prechange_sha256_manifest.csv`|변경 전 84개 파일의 상대경로, 크기, SHA-256|예|
|`drug_selection_rationale.csv`|다섯 약물의 서로 다른 역할, selection basis, 실제 근거 및 한계|예|
|`evidence_type_reconciliation.csv`|여덟 database 근거 유형과 교정 표현|예|
|`failure_reassessment.csv`|ClinPGx, BindingDB, CTD, trial, AOP, evidence legend 문제의 대체검토 및 연구적 의미|예|
|`aop_key_ker_evidence.csv`|대표 KER 여섯 건의 공개 출처, 방향, tier, 설명/model 범위|예|
|`output_consistency_check.csv`|코드 입력 CSV와 감사 결과 간 수치·의미 대조|예|
|`final_output_audit.md`|프로젝트 구조, 검증 결과, 미해결 사항 통합|예|
|`research_summary_ko.md`|깨진 한국어 문서 대신 복구 가능한 사실로 만든 UTF-8 요약|예; 기존 파일 미수정|
|`stage1_screening_summary_reconciled.md`|Stage1 summary의 ChEMBL/STRING 혼합 문구를 근거 유형별로 교정|예; 기존 요약 미수정|
|`build_final_review.py`|검토용 산출물 생성 코드|예; source read-only|

외부 API 재수집과 기존 분석 재작성은 하지 않았다. 기존 분석·그림·CSV는 그대로 두고 검토 전용 디렉터리에 새 산출물을 만들었다.


## ?? ??? (??? ?? ? ?? ?? ???)

- `review_output/build_revision_bundle.py`: ??? ????? Stage 1/2 ??? ??? ??? CSV/?? ??. ?? ?? ?? ??? ?? ??.
- `review_output/study_design_transition_revised.md`: ?? 3??? ?? ?? 5?/10 pair? ??? ?? ? ??? ?? ??.
- `review_output/drug_selection_rationale_revised.csv`: ??? ?? ??, ?? ??, ?? ???, ????? ?? ? ?? ??/?? ??.
- `review_output/failure_reassessment_revised.csv`: ? ?? ?? ??? ?????/????? ???????? ????? ?? ?????? ??.
- `experiment/revised/*.csv`: source-specific 10 pair ???, AOP sensitivity, ????/???? ??, ClinPGx ??, DB ?? ??, ?? KER ??? ? ???? ??.
- `report/figures/fig_*_revised.png`: Stage 1, pair evidence, database flow, AOP ?? ???, CTD/trial, ClinPGx ???? ?? ??. ? ??? ??.
- `review_output/revision_status.md`: ??/?? ??/??? ??? ?? ?? ??.


## BindingDB targeted reassessment (2026-12-11)
- Added `experiment/revised/bindingdb_subrecord_review_revised.csv` and reproducible `review_output/reassess_bindingdb.py`.
- Reparsed all 33 cached affinity subrecords; RDKit canonical structure crosswalk against the local chemical universe matched 2 Diazepam records and 3 Haloperidol records. Diazepam matches are rat; Haloperidol matches are human with Ki values 5000, 480, and 4670 nM. PCP has no returned affinity subrecord in this cached query.
- The cache fields still lack target accessions and assay context. BindingDB indexed result identifies the Haloperidol monomer and corroborates the human alpha-2B Ki 480 nM entry, but does not provide complete assay provenance for all three rows. These remain exploratory leads and are not promoted to core evidence.
- Updated BindingDB row in revised failure table and database linkage table; original cache, analysis results, and figures remain unchanged.

## Stage 1 figure and consistency record update (2026-12-11)
- Revised `report/figures/fig_stage1_screening_revised.png` to show Diazepam at screen rank 3 and PCP at rank 12, marked as an NMDAR comparison candidate. The initial top-10-only version omitted PCP and could make its inclusion look like a rank-cutoff result. Original figure remains unchanged.
- Added revised-output comparisons to `review_output/output_consistency_check.csv` for the 10-pair table, pair reconciliation, BindingDB candidate review, Stage 1 figure, and AOP sensitivity table.
