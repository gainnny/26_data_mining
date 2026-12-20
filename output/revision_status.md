# 수정판 확인 및 문제별 상태

## 해결

- **선정 사실과 연구 가설 분리:** 마스터 계획서 v2에서 초기 3종(Ketamine, Haloperidol, Fluoxetine), Ketamine의 AOP12/13 NMDAR benchmark 역할, Haloperidol additive/synergistic toxicity 가설, Fluoxetine KE381/385 반대 방향 가설을 확인했다. 수정 선정표에 계획서의 사실과 실험적으로 입증된 내용의 경계를 기록했다.
- **10개 pair 근거 유형 분리:** ChEMBL 표적 활성, STRING network gene, iLINCS expression gene, 프로젝트 operational node를 source-specific claim 행에서 다시 교집합 계산했다. 10/10 pair가 앞선 detailed table의 ChEMBL·STRING·operational counts와 일치한다. 기존 `solid_shared_node_count=6`은 직접 약물표적 중복이 아니다.
- **현재 임상·정신질환 집계:** 583 query rows, 566 valid unique NCT, 568 drug-NCT pair, pair 내 반복행 15를 현재 저장 표에서 검산했다. CTD의 276행 중 direct-text 33(therapeutic 20, marker/mechanism 13)과 inference-gene 243을 구분했다.
- **AOP 현재 수치:** 현재 KER CSV로 High count 2/2/4/2, all evidence path 4/4, High-only path 0/4를 재현했다. AOP12/13 antagonist 방향과 AOP48 agonist/overactivation 방향을 수정 그림에서 분리했다.
- **오해를 만드는 그림 및 CSV:** Stage 1, DB 연결, pair comparison, Stage 2 AOP, psychiatric/trial, ClinPGx 그림을 `_revised` 파일로 만들었다. 원 그림은 보존했다.

## 부분 해결

- **ClinPGx:** annotation-bearing 7행과 조회 범위 no-match 4행을 구분했다. 주석은 일반적인 대사·약물유전체 맥락을 제공하지만 개인 genotype/phenotype을 설명하지 않는다. PCP의 404/no-match는 조회 범위에 한정된다.
- **BindingDB:** 323 response envelope, 23개 응답의 33 affinity subrecord를 다시 검사했다. 일부 필드와 subrecord 존재는 확인했지만 ligand-CID, target accession, assay 연결을 완성하지 못해 검증 핵심 근거 0으로 유지했다. 전체 데이터베이스의 부재 결론은 내리지 않는다.
- **AOP 문헌 활용:** 대표 KER 6개를 current AOP-Wiki relationship pages와 기존 로컬 설명에 대조했다. 관계 방향·WoE·모델 메타데이터·한계를 표에 연결했지만 40개 전체 원문 및 각 개별 연구 전수 평가는 하지 않았다.
- **3종에서 5종으로의 설계 변화:** 초기 계획의 세 comparator를 유지하고, 이후 INCB Stage 1 screening에서 Diazepam과 PCP를 보태 5종·10 pair로 확장한 흐름을 기록했다. PCP의 NMDAR comparator 근거는 설계상 기전 가설이며 약물별 causal AOP evidence가 아니다.
- **정신질환/임상시험 가치:** 검색 및 disease context는 약물 연구 맥락을 제시하지만 임상 효과·인과성·현재 진행 상태를 설명하지 않는다. status snapshot이 없어 진행 중 시험수는 복원하지 못한다.

## 미해결

- 과거 AOP High count 2/3/4/3의 구 입력/코드/필터를 찾지 못해 현재 2/2/4/2와의 차이는 해결되지 않았다.
- Haloperidol/Fluoxetine의 계획서 가설을 실험적으로 검증할 signed matched expression 및 병용 농도-반응 자료가 없어 synergy/antagonism/additivity/Bliss를 추정할 수 없다.
- 입력에 명시된 `final_project_master_plan_2026_2-v2(2).html` 정확한 파일명은 Downloads에서 발견되지 않았다. 동일 base의 `final_project_master_plan_2026_2-v2.html`에서 계획 내용을 확인했다.
- 저장된 trial rows에는 current status/history가 없으며, PGx에는 개인 유전자형이 없다.

## 수정판 산출물

수정 CSV는 `experiment/revised/`에, 검토용 PNG는 `report/figures/*_revised.png`에 있다. 재생성 스크립트는 `review_output/build_revision_bundle.py`이다. 생성 명령: `python review_output/build_revision_bundle.py` (프로젝트 루트에서). 입력 원자료 및 기존 결과는 읽기만 한다.


### BindingDB reassessment
**Partly resolved.** The cached subrecords are not empty: exact-structure crosswalk recovers two rat Diazepam and three human Haloperidol candidate affinity rows. A public BindingDB indexed record corroborates Haloperidol alpha-2B Ki 480 nM. Missing cached target accession and assay metadata still prevent full assay-level validation; no candidate is counted as a core direct-target claim. See `experiment/revised/bindingdb_subrecord_review_revised.csv`.

### Resolution classification
- **Resolved:** fixed five-drug/ten-pair scope and pair-row reconciliation; source-specific ChEMBL, STRING and iLINCS overlap definitions; ClinicalTrials row/NCT/pair counts; CTD direct-text versus inference-gene counts; current AOP High counts and all-tier versus High-only reachability.
- **Partly resolved:** selection roles are grounded in the located master-plan v2 and screening records, while some scientific comparator assumptions remain hypotheses; BindingDB candidate rows have exact-structure/species context but lack complete assay provenance; ClinPGx interpretation is bounded to 11 recorded query rows; trial status and outcomes are not present.
- **Unresolved:** historical AOP High counts 2/3/4/3 cannot be reproduced without the old input/code snapshot; drug-pair additivity/synergy/antagonism and compound-specific causal AOP effects are not established by these data.
