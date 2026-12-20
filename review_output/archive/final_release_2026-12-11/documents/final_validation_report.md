# 최종 보완 검증 보고

## 실행한 검증
격리 validator를 실행했고, 입력은 원 프로젝트 CSV와 기존 그림이었다. validator 산출물은 `validation_runs\run_20261211_171627_575556`에만 기록했다. 기존 84개 파일의 SHA-256을 재대조한 결과 불일치 0개다.

## 해결 완료
- 고정 5종과 10 pair 유지.
- ChEMBL/STRING의 독립된 DB 출처를 그림에 반영하고 두 DB 간 화살표 제거.
- BindingDB 33행의 로컬 구조 대조와 외부 확인을 구분. 5개 구조 일치 중 외부 확인은 Haloperidol human α2B Ki 480 nM 행 한 건뿐이다. target accession/assay context가 부족해 핵심 검증 근거로 승격하지 않았다.
- Stage 1에서 5 core node 동점 4개를 표시하고 Diazepam rank 3을 단독 primary score 순위로 표현하지 않았다. PCP rank 12 및 NMDAR 비교 역할 유지.
- 새 한글 문서를 UTF-8로 저장하고 확인 불가능한 원문을 추정하지 않았다.

## 부분 해결
BindingDB에서 Diazepam 2 rat 및 Haloperidol 3 human 후보의 구조 일치를 확인했지만 외부 링크로 확인된 항목은 1건이다. 초기 3 comparator와 현재 5종 패널의 전개는 마스터 계획서 v2와 Stage 1 기록에 근거해 설명했으며 계획을 효과 입증으로 해석하지 않았다.

## 미해결
과거 AOP High 2/3/4/3은 원 입력·코드가 없어 재현할 수 없다. 현재 2/2/4/2와 별도로 보존했다. 병용 실험이 없어 상승·길항·가산 효과, Bliss 또는 약물별 인과 AOP 효과를 검증하지 않았다.

수치 재계산 결과: `validation_runs\run_20261211_171627_575556/experiment/audit/numerical_validation.md`. 최종 산출물 간 점검: `tables/output_consistency_check_final.csv`.


## Recalculated numerical checks
- Evidence claim rows: 11,885 = ChEMBL 2,522 + STRING 9,011 + iLINCS 352.
- Fixed study panel: 5 drugs; pairwise rows: 10.
- AOP input: 37 events and 40 KERs; current High KER counts for AOP 12/13/17/48: 2/2/4/2. All-tier AO 341 reachability: 4/4; High-only: 0/4. Historical 2/3/4/3 remains separate and unresolved.
- ClinicalTrials.gov: 583 query rows, 566 unique NCT IDs, 568 drug-NCT pairs. CTD: 276 rows; direct-evidence text 33; inference-gene rows 243. ClinPGx: 11 rows, 7 annotation-bearing and 4 query-scope no-match.
- BindingDB: 33 affinity subrecords, 5 local exact-structure matches (2 Diazepam rat, 3 Haloperidol human), 1 external corroboration (Haloperidol human alpha-2B Ki 480 nM); no row accepted as validated core evidence because cached target accession and assay context are absent.
- Original source manifest: 84 files, 0 SHA-256 mismatches. The final-version manifest is independently generated and verified.
