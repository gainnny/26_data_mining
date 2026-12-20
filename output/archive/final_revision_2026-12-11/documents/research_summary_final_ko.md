# 데이터마이닝 프로젝트 최종 검증 요약

## 고정 연구 범위
약물은 Diazepam, Phencyclidine (PCP), Haloperidol, Fluoxetine, Ketamine 5종이며 10개 pair를 유지한다. 핵심 AOP는 12, 13, 17, 48이고 주요 AO는 341이다.

## 초기 3종 계획과 현재 5종 패널
마스터 계획서 v2 W14에는 Ketamine, Haloperidol, Fluoxetine의 초기 심층 비교 구상이 기록되어 있다. Ketamine은 AOP 12/13의 NMDAR benchmark, Haloperidol과 Fluoxetine은 계획상 임상 비교약 및 별도 약리 가설 비교군이다. 이후 Stage 1에서 선정한 Diazepam과 NMDAR 기전 비교 후보 PCP를 더해 현재 5종·10 pair로 확장했다. 계획 및 연구 가설은 약물별 인과 효과의 입증과 구분한다.

## Stage 1 순위 해석
Clonazepam, Lorazepam, Diazepam, Nitrazepam은 모두 5개 primary core node로 동점이다. 순차 순위 1–4는 direct-binding-node 수, functional claims, claim count 등 후속 정렬을 반영한다. 따라서 Diazepam rank 3은 primary score에서 단독 3위 성능을 뜻하지 않는다. PCP는 rank 12, 3 nodes이며 NMDAR 기전 비교 역할로 포함되었다.

## 데이터베이스 및 pair 해석
ChEMBL 약물-표적 활성, STRING 단백질 네트워크, iLINCS 발현 변화는 독립된 근거 유형이다. DB 간 화살표는 제거하고 각각을 별도 출처로 표시했다. pair 표는 operational node, ChEMBL 직접 표적, STRING 네트워크 연관, iLINCS 발현 연관을 분리한다. 병용 농도-반응 자료가 없으므로 상승·길항·가산 효과나 Bliss 점수는 산출하지 않는다.

## BindingDB
323 cache envelope 중 23 응답에서 33 affinity 하위 기록을 확인했다. 로컬 구조 대조가 일치한 기록은 Diazepam 2건(rat), Haloperidol 3건(human)이다. 외부 확인 표시는 Haloperidol human α2B adrenergic receptor Ki 480 nM 한 행에만 부여했다. 나머지 네 일치 기록은 캐시 대조 결과이며 동일한 외부 링크로 검증하지 않았다. 모든 캐시 기록에서 표적 accession과 assay context가 부족하므로 핵심 검증 근거로 인정하지 않았다.

## AOP 및 보조 결과
현재 High KER 수는 AOP 12/13/17/48 순서로 2/2/4/2이며 전체 근거 경로는 4/4, High-only는 0/4다. 과거 기록 2/3/4/3은 별도 이력으로 보존하며 옛 입력·코드 부재로 현재 수치와 재현·대체하지 않았다. ClinicalTrials.gov 검색행/NCT/pair는 583/566/568이며 등록 자료는 효능 증거가 아니다. CTD는 direct-evidence text 33행과 inference-gene 243행으로 구분한다. ClinPGx는 기록 조회 11행 중 annotation-bearing 7행 및 조회 범위 내 no-match 4행이며 개인 유전자형 결과가 아니다.

## 한글 문서 복구 범위
기존 `report/project_improvement_report.md`는 물음표 손실로 한글 원문을 복구할 수 없다. 이 요약은 보존된 CSV, 코드, 계획서, 실행 기록으로 확인되는 사실만 UTF-8로 작성했다. 확인할 수 없는 원문은 추정해 복원하지 않았다.
