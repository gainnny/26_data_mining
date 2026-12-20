# Stage 1 screening summary — 근거 유형 정정

기존 `experiment/stage1_screening_summary.md`는 원본 보존을 위해 변경하지 않았다. 아래 교정 해석과 검토 그림을 함께 사용한다.

## 데이터베이스 결과

- `evidence_claims.csv`: 총 11,885 claim rows (ChEMBL 2,522; STRING 9,011; iLINCS LIB_5 352). claim 행은 독립 실험 수가 아니다.
- ChEMBL은 약물-표적 실험 활성 자료다. 각 활성 행은 assay/측정 조건을 확인해야 하며 모든 활성을 단순 결합 근거로 일반화할 수 없다.
- STRING은 단백질 간 기능 연관 네트워크 자료다. 약물-표적 직접결합 자료가 아니다.
- iLINCS는 perturbation-associated 발현 자료로 실험 조건과 부호에 종속된다.
- BindingDB cache는 323 query envelopes다. 23개 응답 안에 든 33 affinity subrecords는 ligand/target/assay 연결을 검증하지 못해 validated core claim에 포함하지 않는다.
- Stage 1 CTD core claim은 0이다. CTD psychiatric 보조표 276행은 curated direct evidence와 inference gene를 분리한다.

## 후보순위 및 그림 범례

INCB 후보 순위는 ChEMBL, BindingDB, CTD, iLINCS primary evidence가 지지한 distinct project core node 수를 사용한다. STRING propagation과 UniProt support는 점수를 높이지 않는다. 이 순위는 pharmacological strength나 독성 크기 순위가 아니다. Diazepam은 rank 3/5 nodes로 INCB 대표 후보, PCP는 rank 12/3 nodes이면서 NMDAR 비교 역할로 선택됐다. Haloperidol/Fluoxetine은 임상 comparator, Ketamine은 AOP12/13 NMDAR benchmark로 별도 역할을 갖는다.

검토 그림의 녹색 실선은 ChEMBL activity, 주황색은 STRING protein association, 보라색 점선은 iLINCS expression, 파란색 점선은 CTD/clinical query, 남색은 AOP structure를 나타낸다. 선은 evidence workflow/modality이지 식별자 간 인과 연결을 증명하지 않는다. ChEMBL과 STRING을 동일한 solid direct evidence로 합치지 않는다.

검토용 pair 표: `experiment/audit/table_pairwise_interaction_detailed.csv`, `experiment/audit/table_interaction_evidence.csv`. 검토용 그림: `report/figures/review_fig_audit_02_database_linkage.png`, `report/figures/review_fig_audit_03_drug_network.png`.
