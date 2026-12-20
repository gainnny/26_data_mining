# 최종 출력물 검토 보고서

검토일 2026-12-11. 프로젝트 구조는 `data/`, `experiment/`, `report/`, `skill/`이다. Git 메타데이터가 없어 commit history 비교는 불가하다. 변경 전 파일 84개 경로/크기/SHA-256은 `prechange_sha256_manifest.csv`에 기록했다. 새 검토 산출물만 별도 `review_output/`에 만들고 기존 원본은 덮어쓰지 않았다.

## 구조 및 실행 흐름
`data/prepare_incb.py`와 `data/collect_aop.py`가 입력 및 AOP 자료를 준비한다. `experiment/run_stage1_incb_screening.py`는 INCB universe를 ChEMBL, STRING, iLINCS, BindingDB, CTD 등에 연결한다. `experiment/build_stage2.py`는 고정 약물 pair와 AOP sensitivity를 만든다. `experiment/run_phase3.py`는 psychiatric CTD, ClinicalTrials.gov, ClinPGx 보조 분석이다. attempt log, 기존 보고서, 수집 테이블과 감사 산출물은 프로젝트에 보존되어 있다. 일부 API raw snapshots/release pin은 없다.

## 핵심 검증 결과
- 약물 5종 및 10 pair 유지. claims 11,885행: ChEMBL 2,522, STRING 9,011, iLINCS 352. 행 수를 독립 실험 수로 해석하지 않는다.
- ChEMBL 직접 drug-target activity, STRING protein network, iLINCS expression perturbation, BindingDB affinity 측정, CTD curated/inferred, 임상 등록, ClinPGx 주석, AOP 구조 근거를 분리했다. 기존 solid 범례는 ChEMBL과 STRING을 함께 묶어 직접 결합처럼 읽힐 위험이 있다.
- `table_core_interaction.csv`의 `solid_shared_node_count`는 직접 target 중복이 아니다. 세부표에서 ChEMBL target, STRING associated gene, operational node, KE operational node가 구별된다. 모든 pair의 operational node 6개는 공통 독성 크기나 실제 결합효과가 아니다. signed response/조합 dose-response가 없어 방향, 상승/길항/가산, Bliss는 판단 불가다.
- Diazepam은 INCB rank 3/5 nodes, PCP는 rank 12/3 nodes이며 NMDAR 기전 비교 역할이 있다. Haloperidol/Fluoxetine은 초기부터 임상 comparator로 설정, Ketamine은 AOP12/13 NMDAR benchmark. 이 선정기준은 서로 다르며 comparator 사전 선정 기록은 미흡하다.
- CTD 276행 direct evidence 33 및 inference gene 243 분리; direct-text의 therapeutic 20 및 marker/mechanism 13 구분. ClinicalTrials 583 query rows, 566 unique NCT, 568 drug-NCT pairs. 시험 등록은 효과/인과 증거가 아니다. 최종 저장 표에 status가 없어 현재 진행 상태는 말할 수 없다.
- ClinPGx 11행 중 7 annotation-bearing, 4 query-scope no-match. 초기 endpoint 문제와 후속 조회 분리. BindingDB 323 cache envelopes 및 33 affinity subrecords를 재점검했으나 근거 연결 불충분으로 검증 core evidence 0. BindingDB 전체 무기록을 의미하지 않는다.
- 현재 High KER count는 AOP 12/13/17/48 순서로 2/2/4/2. 역사 로그 2/3/4/3은 입력·코드가 없어 과거값으로 보존. 전체 graph에서 AO341 4/4 도달, High-only 0/4. 이는 evidence-tier 민감도이며 인과성 증명이 아니다. KER 대표 6개를 공개 AOP-Wiki 관계 페이지와 대조했다.
- `report/project_improvement_report.md` 한글 본문에 `??`가 존재한다. 파일을 보존하고 로컬 스크립트·CSV·기록으로 확인되는 내용만 새 UTF-8 `research_summary_ko.md`에 작성했다. 재읽기 및 Korean Unicode 검증을 수행한다.

## 산출물 일관성
기존 주요 그림과 audit 그림은 보존된다. 기존 `review_fig_audit_*.png`를 검토판으로 유지한다. 데이터 흐름 그림은 query entity 및 CID row/unique 수 차이를 별도 표시한다. 검토 CSV와 수치 정의는 `output_consistency_check.csv`에 연결했다. Stage1 요약의 line style 혼합은 `stage1_screening_summary_reconciled.md`에 교정 문구로 별도 작성했다.

## 미해결 항목
- 고정 release와 raw API snapshot이 부족해 과거 ChEMBL/STRING 및 일부 live API 응답을 완전 재현할 수 없다.
- BindingDB affinity subrecord를 검증 가능한 ligand, target, assay와 연결할 자료가 부족하다.
- AOP 13/48의 과거 High-count 차이는 구버전 source/code 부재로 해결 불가.
- 40 KER 전체를 원문 검토하지 않았다. 대표 KER의 현재 AOP-Wiki 설명과 방향·tier를 확인했으나 독립 연구 전수 평가는 아니다.
- Haloperidol/Fluoxetine comparator 사전 기준은 프로젝트에서 찾지 못했다. ClinicalTrials status snapshot과 개인 genotype도 없다.

전체 판단: 논리 혼합 및 핵심 수치 문제는 보완했고 원본은 보존했다. 그러나 comparator provenance와 외부 snapshot 한계가 남아 제출물 완성도는 **추가 보완 필요**다.


## Addendum: master-plan and revised submission outputs (2026-12-11)

Downloads?? ??? ??? ?? `final_project_master_plan_2026_2-v2(2).html`? ?? ???. ?? ?? base? `final_project_master_plan_2026_2-v2.html` W14? ????. ? ???? ?? ?? ??? ? ?? Ketamine/Haloperidol/Fluoxetine? ??? NMDAR benchmark, same-direction toxicity, KE381/385 opposite-direction ??? ?? ??. ??? ?? ?? ??? ?? ???? ??? ????. ??? ??? ????, ??? ??? ??? ?? ???. ?? ??? `study_design_transition_revised.md`? `drug_selection_rationale_revised.csv`? ????.

Stage 1 ? Stage 2 ?? ??? ?? ?? ?? core interaction ??? ChEMBL? STRING? solid node? ?? ??. ??? audit table? ?? source-specific???, ?? Stage 2 ??? figure? ??? ??? ?? ???. ? ??? ???? ???, source? ??? pair table? revision figures? ????. 10 pair ?? ?? ???? ChEMBL, STRING, operational node counts? ????. iLINCS shared gene-symbol overlap? ?? ?? ???? ?? signature/??/?? ?? ?? ??? ??? ???? ????.

`experiment/revised/`?? revised selection, pair evidence, AOP sensitivity, CTD/trial summary, ClinPGx summary, database linkage? representative KER table? ??. `report/figures/`? revised ??? ?? ??? ??? ?? ????. ?? ?? ?? ??? `revision_status.md`? ??.
\n\n## BindingDB reassessment update (2026-12-11)\nThe original cache audit found no complete ligand-CID/target-accession/assay triplet. Follow-up exact-structure matching recovered two rat Diazepam and three human Haloperidol affinity candidates from 33 cached subrecords; a BindingDB search-index result corroborates the Haloperidol alpha-2B Ki 480 nM record. These are traceable exploratory leads, not core validated claims, because cached target accessions and assay context are absent. PCP had no subrecord in this query cache. The current-cache finding does not establish absence from BindingDB as a whole. Details: experiment/revised/bindingdb_subrecord_review_revised.csv.