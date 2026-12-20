# 작업 단계 진행 로그 (2026-12-11)

## PHASE 1. 기존 프로젝트 진단 — 완료

- 수행: 전체 파일 구조, 수집/정제 코드, 기존 표, AOP 데이터, 캐시, 그림, 실행 로그와 의존 흐름 조사.
- 생성: `initial_project_audit.md`.
- 주요 발견: `evidence_claims.csv`의 STRING 9,011행과 ChEMBL 2,522행이 기존 그림 범례에서 같은 solid 의미로 묶임; `chemical_universe.csv`에 중복 접미 컬럼 존재; trial 행/고유 NCT 집계 혼동 가능; 재현 가능한 기존 그림 코드 일부 부재.
- 원본 변경: 없음.

## PHASE 2. 다중 DB 연결 검증 — 로컬 산출물 점검 완료, 외부 재조회 미완료

- 수행: 기존 claim 레코드, source IDs/URLs, CID, UniProt accession, BindingDB 캐시, CTD/ClinicalTrials/ClinPGx/AOP 산출물의 존재와 최종 반영 여부 확인.
- 생성: `database_connection_audit.csv`, `integrated_database_evidence.csv`.
- 결과: 11,885 claim rows 중 ChEMBL 2,522, STRING 9,011, iLINCS 352. BindingDB 캐시 323 query 응답은 있으나 final core claim은 0이며 유효 측정값이 검증된 것은 아님. CTD 276 psychiatric association rows, Stage 1 core CTD claims 0.
- 미해결: 원시 API 응답/릴리스 스냅샷 부재로 ChEMBL, STRING, UniProt, PubChem 등 교차 DB 식별자 연결을 새로 독립 검증하지 못함.

## PHASE 3. 약물 조합 분석 — 재계산 완료, 방향/병용 효과 미추정

- 수행: 고정 5종의 10개 조합에 대해 ChEMBL 직접 표적 유전자와 STRING 네트워크 유전자 중첩을 분리 계산하고 공통 operational node를 보존.
- 생성: `table_pairwise_interaction_detailed.csv`, `table_interaction_evidence.csv`, `interaction_analysis.md`.
- 결과: 기존 표의 모든 조합은 6개 공통 operational node를 보고함. 새 표는 노드 수를 상호작용 강도로 해석하지 않음. 양쪽 약물의 방향성이 표준화된 발현값, Bliss 병용 농도-반응은 원자료에 없어 NA.
- 미해결: 같은 논문/실험의 DB 간 중복 제거 불가; 병용 실험 데이터 없음.

## PHASE 4. AOP 및 과학 근거 — 구조 분석 완료, KER 원문 검토 부분 완료

- 수행: AOP별 event membership, KER ID/방향/근거 tier 및 all-vs-High 그래프 도달성 재계산. MIE의 숫자 event ID가 없는 경우 공식 event name으로 그래프 노드 보완.
- 생성: `table_aop_ker_audit.csv`, `table_aop_sensitivity_detailed.csv`, `aop_network_validation.md`, `claim_evidence_matrix.csv`.
- 결과: 전체 KER에서는 AOP 12/13/17/48 모두 AO 341 경로가 존재하고, High-only에서는 모두 소실됨. AOP48의 event 구성을 다른 AOP의 KE381/385/386과 동일하다고 가정하지 않음.
- 불일치: 현재 `data/aop_kers.csv` 기준 High KER 수는 AOP 12/13/17/48 순서로 2/2/4/2이나 기존 attempt log는 2/3/4/3이라고 기록. 이전 원본 스냅샷이 없어 AOP 13과 48의 한 건 차이를 소급 판정할 수 없음.
- 근거 확인: 약물 기전/BDNF 문헌 초록과 AOP-Wiki 공개 기록을 확인해 출처 행렬에 기록. 전체 KER별 원문 citation·종·모델 검토는 남음.

## PHASE 5. 정신질환 및 약물유전체 — 로컬 집계 완료, 해석 한계 기록

- 수행: CTD 직접 evidence 문자열과 inference gene 필드를 분리 집계; ClinicalTrials.gov 행 수와 고유 NCT를 구분; ClinPGx annotations와 no-match 행 수 점검.
- 생성: `table_psychiatric_trial_audit.csv`.
- 결과: CTD 276행(직접 evidence 문자열 33, inference gene 포함 243); 임상시험 583 drug-condition 행, 566 고유 NCT 및 568 drug-NCT 조합. ClinPGx 표 11행 중 annotation-bearing 7, no-match 4.
- 미해결: 저장된 임상시험 표에는 study status가 보존되지 않아 상태 재집계 불가. 등록 수는 효과 근거로 취급하지 않음. 개인 유전자형 없음.

## PHASE 6. 시각화 — 완료

- 생성: `fig_audit_01_source_flow.png`부터 `fig_audit_07_psychiatric_trials.png`까지 7종. 새 파일명으로 저장하여 기존 4개 그림을 보존.
- 생성 코드: `generate_audit_figures.py`; 모든 표/그림은 기존 또는 새 CSV에서 계산.
- 제한: 데이터 흐름 그림에는 Stage 1 실행 로그의 323 query entity 수와 행 단위 고유 CID 수가 일치하지 않는 점을 별도 표시.

## PHASE 7. 자동 숫자 검산 및 재현 — 로컬 검산 완료

- 스크립트: `validate_project.py`; 그림 스크립트: `generate_audit_figures.py`.
- 검증: 두 스크립트 구문 컴파일 및 실행 성공. 핵심 claim/DB/pair/AOP/CTD/trial/ClinPGx 표 수치와 7개 그림을 생성.
- 수치 불일치와 제약: trial의 583은 검색 조건별 행이며 고유 NCT 566; AOP High KER 기존 로그와 현재 행별 합계의 차이는 미해결; CID row-vs-unique 집계 차이 명시.
- 남은 작업: 날짜 고정 원시 API 스냅샷 수집 후 DB 매핑과 KER 인용 검증, trial status 추가 수집, 기존 claim assay-level 단위/중복 감사.


## FINAL RECONCILIATION ADDENDUM (2026-12-11)

- Reconciled ClinicalTrials rows: 583 stored query rows, 566 valid unique NCT IDs, 568 unique drug-NCT pairs; 15 within-pair repeated rows, 0 missing/malformed NCT IDs. NCT02374567 occurs under three drug labels.
- Current AOP source CSV High-tier counts remain 2/2/4/2 for AOP 12/13/17/48. Historical 2/3/4/3 discrepancy remains unresolved because the earlier input/code state is unavailable.
- BindingDB cache has 323 response envelopes and 33 affinity subrecords in 23 responses. Ligand mapping/target accession/assay context are insufficient for validated core evidence; 0 retained core claims.
- Exact duplicate rows in integrated evidence: ChEMBL 673; STRING 2,238; iLINCS 0. Preserved without removal; not interpreted as independent experiments.
- Added reconciliation script/tables and seven reviewed plots under new `review_fig_audit_*` filenames. Original audit figures retained and SHA-256 verified. Updated report: `report/project_improvement_report.md`.
