# 연구 결과 검토 요약

## 연구 범위와 선정 논리
고정 연구군은 Diazepam, Phencyclidine (PCP), Haloperidol, Fluoxetine, Ketamine 5종과 10개 조합이다. Diazepam은 INCB 전수 스크리닝 rank 3, 5 core nodes의 대표 후보이다. PCP는 rank 12, 3 nodes이며 요청된 INCB 약물 가운데 NMDAR 길항 비교 역할로 선정됐다. Haloperidol과 Fluoxetine은 초기 설계상 임상 비교약이지만 사전 포함 기준 기록은 불충분하다. Ketamine은 INCB 순위가 아닌 AOP 12/13 NMDAR benchmark 역할이다. 근거와 한계는 `drug_selection_rationale.csv`에 정리했다.

## 근거 유형과 약물 조합
claim table은 11,885행(ChEMBL 2,522, STRING 9,011, iLINCS 352)이다. ChEMBL은 약물-표적 활성, STRING은 단백질 기능 네트워크, iLINCS는 perturbation 발현 근거다. 이 행 수는 독립 실험 수가 아니다. 기존 `solid_shared_node_count`는 직접 표적 중복으로 읽을 수 없다. 상세표는 ChEMBL 표적, STRING 네트워크, operational node를 분리한다. 모든 10 pair에서 operational node는 6개지만 이는 효과 크기나 실제 독성 상호작용이 아니다. 방향을 harmonize한 response와 병용 용량-반응 자료가 없어 방향, 상승·길항·가산 및 Bliss는 판단할 수 없다.

## AOP 민감도
현재 CSV에서 AOP 12/13/17/48의 High KER 수는 2/2/4/2다. 전체 근거 그래프는 네 경로 모두 AO 341까지 연결되지만 High-only는 모두 단절된다. 이는 Moderate/Low 관계 포함 여부에 대한 경로 민감도이지 인과성 또는 경로의 참·거짓을 입증하지 않는다. 과거 로그의 2/3/4/3은 원본 입력/코드가 없어 AOP 13·48 차이를 해결할 수 없으므로 이력으로 남긴다. 대표 KER 검토는 `aop_key_ker_evidence.csv`에 둔다.

## 보조 결과와 자료 확보 한계
CTD 276행에는 curated direct-evidence 33행과 inference-gene 243행이 있어 구분했다. ClinicalTrials는 검색 행 583, 고유 NCT 566, drug-NCT pair 568이다. 등록은 효능·인과 증거가 아니며 저장 자료에는 시험 status가 없다. ClinPGx는 11행 중 annotation-bearing 7, 조회 범위 no-match 4이며 개인 유전자형 분석이 아니다. BindingDB는 323 cache envelope 중 23응답에서 33 affinity subrecord를 찾았지만 ligand-CID, target accession, assay 연결을 검증하지 못해 validated core evidence 0으로 둔다. 이는 전체 데이터베이스에 기록이 없다는 뜻이 아니다.

## 완성도 판단
기존 원본을 보존하고 주요 숫자 및 근거 혼합 문제는 바로잡아 검토 가능하게 했다. 그러나 비교약 사전 선정 기준, API 원시 snapshot, 40 KER 전체 원문 검토, 과거 AOP filter state는 복원되지 않았다. 최종 출력물은 **추가 보완 필요**다. 제출 보고서에 이 검토 내용을 반영하고, 가능하면 Haloperidol/Fluoxetine 선정의 원래 계획 근거를 확인해야 한다.
