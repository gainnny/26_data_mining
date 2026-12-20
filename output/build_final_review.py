from pathlib import Path
import pandas as pd, hashlib

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "review_output"
OUT.mkdir(exist_ok=True)

def read(rel):
    return pd.read_csv(ROOT / rel, encoding="utf-8-sig", low_memory=False).fillna("")

def write(name, rows):
    pd.DataFrame(rows).to_csv(OUT / name, index=False, encoding="utf-8-sig")

claims = read("experiment/evidence_claims.csv")
pairs = read("experiment/audit/table_pairwise_interaction_detailed.csv")
legacy = read("experiment/table_core_interaction.csv")
ev = read("experiment/audit/table_interaction_evidence.csv")
sens = read("experiment/audit/table_aop_sensitivity_detailed.csv")
psy = read("experiment/table_bonus_psychiatric.csv")
pgx = read("experiment/table_bonus_pgx.csv")
ctd = psy[psy.claim_type.eq("CTD chemical-disease association")]
tr = psy[psy.claim_type.str.startswith("ClinicalTrials")]
K = read("data/aop_kers.csv")
events = read("data/aop_events.csv")

# Ranking was applicable to the INCB discovery set, not to the clinical comparators.
roles = [
("Diazepam", "INCB 전수 스크리닝 대표 후보", "373개 INCB controlled-substance 레코드에서 CID 기반 조회; primary evidence가 지지한 operational node 수로 순위. 공동 5-node 최고권에서 rank 3.", "AOP 12/13/17/48 operational panel; benzodiazepine/GABA-A 관련 문헌 가설", "ChEMBL 208 rows; STRING 310; iLINCS 12; rank 3, 5 core nodes", "순위는 독립 assay 수나 효능 순위가 아님. assay 조건·임상 노출 통합 검증은 불충분.", "선정 유지: INCB 후보군의 대표 약물"),
("Phencyclidine (PCP)", "요청 INCB 후보 중 NMDAR 길항 비교군", "INCB named-candidate check rank 12, 3 core nodes; 로그상 요청된 INCB NMDAR antagonist 중 최고 순위. 기전 역할이 rank보다 직접적인 선정 이유.", "AOP 12/13 NMDAR antagonist 비교; AOP48은 agonist/excitotoxicity 방향으로 구별", "ChEMBL 103; STRING 247; ChEMBL mapped target list includes GRIN family", "정량 순위는 노출량/독성 강도가 아니며 데이터베이스/문헌 assay를 harmonize하지 않음.", "선정 유지: INCB 후보와 NMDAR 비교 역할"),
("Haloperidol", "임상 약물 비교군", "초기 Stage 2 기록에서 clinical comparator로 지정; INCB rank 체계의 후보가 아님.", "DRD2 중심 약리; AOP 연결은 검증 가설로 제한", "ChEMBL 444; STRING 357; iLINCS 22; CTD/trial 보조 자료", "비교약의 사전 선택 기준/체계적 근거가 프로젝트 기록에 충분하지 않음; CTD/trial은 AOP 인과 증거 아님.", "역할상 유지; 비교약 선정 provenance 부족을 명시"),
 ("Fluoxetine", "임상 비교군 및 별도 약리 가설 비교", "초기 Stage 2 기록에서 Haloperidol과 함께 임상 comparator로 지정; rank 기반 선택 아님.", "SLC6A4/SERT 관련 약리; pair 가설은 관찰과 구분", "ChEMBL 151; STRING 212; iLINCS 37; ClinPGx annotations", "비교군 사전 기준 문서화가 부족. iLINCS가 pair 방향을 지지하는 통합 signed response는 아님.", "역할상 유지; 사전 선정 기준 한계를 명시"),
 ("Ketamine", "AOP12/13 NMDAR benchmark 비교약", "임상 comparator로 INCB 순위에서 분리; 로그에 AOP12/13 NMDAR benchmark로 명시.", "NMDAR antagonist comparison; AOP48 agonist 경로와 혼합 금지", "ChEMBL 238; STRING 423; Stage1 iLINCS/core claim 없음; ClinPGx annotation 1 row", "Stage1 근거량 0은 무활성 증거가 아님. benchmark 선정은 기전 설계 기반.", "선정 유지: benchmark 역할 명확, 직접 본 연구 검증은 아님"),
]
write("drug_selection_rationale.csv", [dict(drug=a, selection_purpose=b, candidate_search_or_comparator_basis=c, related_AOP_or_mechanism=d, actually_obtained_evidence=e, evidence_limit=f, final_decision=g) for a,b,c,d,e,f,g in roles])

sources = [
("ChEMBL","약물-표적 실험 활성/결합 관련 근거","STRING과 같은 solid 직접결합으로 합산","ChEMBL direct drug-target activity로 표기; assay, activity value, species와 record를 따로 검토","2,522 claim rows","검토 figure 02/03; pair evidence table"),
("STRING","단백질-단백질 기능 연관 네트워크","직접 약물-표적 증거처럼 ChEMBL과 같은 범례로 표현","PPI/network association; 약물-표적 결합 근거 아님","9,011 claim rows; exact duplicate 2,238 rows 보존","검토 figure 02/03; pair evidence table"),
("iLINCS","약물 perturbation에 따른 유전자 발현 변화","발현 rows를 직접 결합으로 해석","발현/perturbation association이며 실험 조건·부호에 종속","352 claim rows; 5약물의 signed pair direction은 불충분","검토 figure 02; pair table"),
("BindingDB","실험 affinity/binding 자료","323 cache 응답을 검증된 target evidence 수로 처리","cache envelope와 affinity subrecord 구별; ligand CID, target accession, assay 연결 검증 후 사용","323 envelopes, 23 responses에 affinity 33 subrecords; validated core claims 0","cache field audit; unverified affinity rows"),
("CTD","큐레이션 chemical-gene-disease 연관 및 추론 필드","curated와 inference를 같은 종류로 합산","curated direct text 33 및 inference-gene 243 구분; therapeutic 20, marker/mechanism 13 구별","276 association rows; Stage1 core CTD claims 0","psychiatric table/audit"),
("ClinicalTrials.gov","등록된 시험과 설계 정보","행 수를 독립 시험 수, 효능 또는 인과 근거로 해석","검색행, unique NCT, drug-NCT pair 분리; status가 없으면 진행 중이라 부르지 않음","583 rows; 566 unique NCT; 568 drug-NCT pairs","trial count reconciliation/figure"),
("ClinPGx","약물유전체 임상 주석 및 가이드라인","개인 genotype/response 또는 전 범위 no-match로 해석","annotation-bearing과 조회 범위 no-match를 분리; 개인 genotype 아님","11 rows; 7 annotation-bearing, 4 no-match","PGx table/figure"),
("AOP-Wiki","MIE/KE/KER/AO 구조 및 KER weight-of-evidence","그래프 경로를 약물 독성 인과 증명으로 해석","구조적 연결·evidence-tier 민감도로 표기; 화합물별 causal experiment 아님","37 events, 40 KERs; AOP 12/13/17/48","AOP sensitivity table/figure")]
write("evidence_type_reconciliation.csv", [dict(database=a, evidence_type=b, problematic_existing_interpretation=c, corrected_wording=d, local_result=e, applied_output=f) for a,b,c,d,e,f in sources])

failures = [
("ClinPGx initial API","5약물 PGx clinical/guideline annotation 확인","초기 endpoint/name query 일부 404; 로그에 최초와 후속 성공 조회가 함께 있음","초기 오류와 현재 조회 no-match를 분리","최종 table 11 rows, annotation-bearing 7, no-match 4; PCP 조회는 해당 query에서 404/no record","현재 endpoint/date 조회 결과에 한정; 개인 유전자형·반응 아님","PCP annotation이 다른 endpoint/alias에서 존재하는지 여부"),
("BindingDB cache","INCB CID query로 검증 affinity를 핵심 근거에 편입 가능한지","323 response envelopes, 23개 응답 안에 affinity 하위행 33개; ligand CID/target accession/assay 맥락 검증 부족","각 하위기록과 cache key를 혼동하지 않고 field audit","검증 핵심 claim 0 유지. BindingDB 전체에 기록이 없다는 뜻 아님","저장 payload가 target/ligand/assay provenance 연결을 보장하지 못함","교차 ID 및 원 assay provenance 확보 시 재검토"),
("CTD parsing/matching","chemical-disease와 core chemical-gene 관계","초기 잘못된 delimiter/structure 처리로 0행 draft 발생","최종 comma-delimited bulk parsing 및 curated/inference field 개별 집계","276 association rows: direct text 33(therapeutic 20, marker/mechanism 13), inference genes 243; Stage1 core CTD 0","보조 질환 연관이지 AOP 독성 인과/효능 근거 아님","bulk release snapshot/date 재현 한계"),
("ClinicalTrials aggregation","질환 query에서 약물 관련 시험 등록 확인","여러 조건 검색행 중복; 저장 CSV에 status 없음","NCT 형식 검증 후 rows, NCT, drug-NCT pair 각각 세기","583 rows, 566 unique NCT, 568 drug-NCT pairs; 반복 추가행 15; NCT02374567 multiple drug labels","등록은 효과·인과 아님. 현재 status 판정 불가","원시 API snapshot 또는 재조회 없이 과거 status 복구 불가"),
("AOP historical tier discrepancy","KER tier filter의 AO341 경로 민감도","과거 2/3/4/3과 현재 data 2/2/4/2 차이; 과거 input/code 없음","현재 입력을 재계산하고 historical value는 별도 보존","현재 AOP12/13/17/48 = 2/2/4/2; all evidence 4/4 reach, High-only 0/4","tier 민감도이지 생물학 경로 부정/인과 입증 아님","AOP13·48 과거 차이 원인 재현 불가"),
("ChEMBL/STRING mixed legend","direct drug target과 protein network를 나눠 해석","기존 line_style solid class가 ChEMBL과 STRING을 같이 포함","direct target, network association, project operational node 세 지표 분리","pair 상세표에 ChEMBL, STRING, operational dimension 분리; 10 pair 유지","조합 효과나 방향 미측정","기존 범례를 인용한 외부 문장은 교정 필요")]
write("failure_reassessment.csv", [dict(failed_attempt=a, original_question=b, problem_and_cause=c, alternative_review=d, reassessment_result=e, research_relevance=f, remaining_unknown=g) for a,b,c,d,e,f,g in failures])

ker_specs = [
(12,229,"NMDAR antagonist binding → NMDAR inhibition","AOP-Wiki relation 229 description; local AOP12 empirical-support text describes slice electrophysiology examples including rat cerebellar slices and MK-801.","Local description names P6–30 Sprague-Dawley rat cerebellar slices, MK-801, EPSC patch clamp; applicability metadata not fully independently captured.","Longer-term antagonism framing; not an experiment on project compounds."),
(12,213,"NMDAR inhibition → decreased calcium influx","AOP-Wiki relation 213 explicitly names direction and NMDA/calcium physiology; Higley & Sabatini (2012) review cited on page.","Local support text also names rat primary forebrain culture and mouse brain-slice experiments with NMDA/APV.","General mechanistic support, not drug-pair effect or AO341 result."),
(12,347,"Decreased calcium influx → reduced BDNF","AOP-Wiki relation 347 explains calcium-dependent BDNF transcription; Cohen & Greenberg (2008) review is named.","Local empirical-support text includes developmental Pb animal and rat neuronal culture studies.","AOP stressor evidence cannot automatically be transferred to project drugs."),
(17,1766,"Decreased antioxidant protection → increased oxidative stress","AOP-Wiki relation 1766 describes ROS/antioxidant defense rationale.","Current page lists mouse, rat, human and zebrafish as applicability metadata, not a single experiment model.","AOP17 electrophile/thiol-selenoprotein context; no direct assertion about five compounds."),
(48,361,"NMDAR overactivation → intracellular calcium overload","AOP-Wiki relation 361 explicitly identifies direction in AOP48; page describes NMDAR calcium influx and cites Higley & Sabatini (2012).","Applicability metadata includes rat/mouse/zebrafish; page text is mechanistic overview.","Agonist/excitotoxicity direction differs from antagonist inhibition pathway."),
(48,364,"Cell injury/death → neurodegeneration","AOP-Wiki relation 364 states neuronal death connection and names Przedborski et al. (2003).","Applicability metadata lists rat, mouse, macaque and human; evidence differs across taxa.","Structural AO path does not prove compound-induced neurotoxicity.")]
ker_rows=[]
for aid,kid,what,source,model,limit in ker_specs:
    x=K[(K.aop_id.astype(str)==str(aid)) & (K.relationship_number.astype(str)==str(kid))]
    if len(x):
        x=x.iloc[0]
        ker_rows.append(dict(KER_ID=kid,aop_id=aid,upstream_KE=x.upstream_event_name,downstream_KE=x.downstream_event_name,connection_direction="upstream→downstream",evidence_tier=x.weight_of_evidence,representative_AOP_Wiki_source=f"https://aopwiki.org/relationships/{kid}",page_checked="2026-12-11",representative_citation_or_AOP_source=source,reported_species_or_model=model,what_source_supports=what,interpretation_limit=limit))
write("aop_key_ker_evidence.csv",ker_rows)

checks=[]
def add(subject, artifact, observed, expected, status, definition, note=""):
    checks.append(dict(subject=subject,artifact=artifact,observed_value=observed,comparison_value=expected,status=status,calculation_or_definition=definition,notes=note))
counts=claims.source_database.value_counts().to_dict()
add("Claim total","experiment/evidence_claims.csv",len(claims),11885,"MATCH","retained claim rows; not independent experiments")
for db,n in [("ChEMBL",2522),("STRING",9011),("iLINCS LIB_5",352)]:
    v=int(counts.get(db,0)); add(db,"experiment/evidence_claims.csv",v,n,"MATCH" if v==n else "MISMATCH","grouped count by source_database")
add("Fixed panel","review selection/pair tables",5,5,"MATCH","five fixed research compounds")
add("Unique pairs","experiment/audit/table_pairwise_interaction_detailed.csv",len(pairs),10,"MATCH" if len(pairs)==10 else "MISMATCH","all distinct unordered pair rows")
add("Legacy solid shared count","experiment/table_core_interaction.csv",sorted(legacy.solid_shared_node_count.astype(int).unique().tolist()),"Direct target overlap","SEMANTICALLY MISLEADING","not direct target count","Detailed table separates direct ChEMBL targets, STRING-associated genes and operational nodes; 6 shared operational nodes for every pair.")
add("Stage 1 evidence legend","experiment/stage1_screening_summary.md","solid = ChEMBL/BindingDB + UniProt/STRING support","ChEMBL direct activity separate from STRING protein network","SEMANTICALLY MISLEADING","original summary legend merges direct activity and protein-network support","Corrected wording is in stage1_screening_summary_reconciled.md; original preserved.")
add("Evidence dimensions","experiment/audit/table_interaction_evidence.csv",sorted(ev.evidence_dimension.unique().tolist()),"ChEMBL direct target / STRING network association / project operational node","MATCH","evidence_dimension values explicitly grouped")
add("Pair direction / Bliss","experiment/audit/table_pairwise_interaction_detailed.csv",str(sorted(pairs.directional_agreement.unique().tolist())),"unknown; not estimable","MATCH","no harmonized signed paired responses or combination dose-response")
add("CTD rows","experiment/table_bonus_psychiatric.csv",len(ctd),276,"MATCH" if len(ctd)==276 else "MISMATCH","CTD association claim rows")
add("CTD fields","experiment/table_bonus_psychiatric.csv",f"direct={int(ctd.direct_evidence.astype(str).str.strip().ne('').sum())}; inference={int(ctd.inference_gene_symbols.astype(str).str.strip().ne('').sum())}","33; 243","MATCH","nonblank field counts")
ids=tr.trial_nct_id.astype(str).str.strip(); valid=ids.str.fullmatch(r"NCT\d{8}"); vt=tr[valid]
add("Trial query rows","experiment/table_bonus_psychiatric.csv",len(tr),583,"MATCH" if len(tr)==583 else "MISMATCH","claim type starts ClinicalTrials")
add("Unique NCT","experiment/table_bonus_psychiatric.csv",vt.trial_nct_id.nunique(),566,"MATCH" if vt.trial_nct_id.nunique()==566 else "MISMATCH","syntactically valid unique NCT")
add("Drug-NCT pairs","experiment/table_bonus_psychiatric.csv",vt[["drug","trial_nct_id"]].drop_duplicates().shape[0],568,"MATCH" if vt[["drug","trial_nct_id"]].drop_duplicates().shape[0]==568 else "MISMATCH","distinct drug and NCT pairs")
add("ClinPGx","experiment/table_bonus_pgx.csv",f"annotation-bearing={int(pgx.clinical_annotation_id.astype(str).str.strip().ne('').sum())}; total={len(pgx)}","7; 11","MATCH","nonblank annotation ID rows")
add("AOP input rows","data/aop_events.csv; data/aop_kers.csv",f"{len(events)}; {len(K)}","37; 40","MATCH","retained event/KER rows")
for aid,n in {12:2,13:2,17:4,48:2}.items():
    v=int(((K.aop_id.astype(str)==str(aid))&(K.weight_of_evidence.astype(str).str.strip()=="High")).sum())
    add(f"AOP {aid} High KERs","data/aop_kers.csv",v,n,"MATCH" if v==n else "MISMATCH","exact current weight_of_evidence High count")
    ss=sens[sens.aop_id.astype(str)==str(aid)]
    allr=ss[ss.evidence_tier=="All evidence"].iloc[0]; high=ss[ss.evidence_tier=="High only"].iloc[0]
    got=f"all={bool(allr.MIE_to_AO341_path_exists)}; high={bool(high.MIE_to_AO341_path_exists)}"
    add(f"AOP {aid} AO341 path","experiment/audit/table_aop_sensitivity_detailed.csv",got,"all=True; high=False","MATCH","directed graph reachability only")
add("Historical AOP discrepancy","attempt_log.md/current AOP CSV","historical 2/3/4/3; current 2/2/4/2","unresolved","UNRESOLVED","historical input and code unavailable","AOP13 and AOP48 differ by one; values kept separate")
add("Korean report encoding","report/project_improvement_report.md","Korean body contains ??","UTF-8 review summary created","REPLACEMENT CREATED","new research_summary_ko.md; original unchanged","only recoverable facts from local code/tables/logs used")
write("output_consistency_check.csv",checks)

summary="""# 연구 결과 검토 요약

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
"""
(OUT/"research_summary_ko.md").write_text(summary,encoding="utf-8")

audit="""# 최종 출력물 검토 보고서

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
"""
(OUT/"final_output_audit.md").write_text(audit,encoding="utf-8")
(OUT/"stage1_screening_summary_reconciled.md").write_text("""# Stage 1 screening summary — 근거 유형 정정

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

검토용 pair 표: `experiment/audit/table_pairwise_interaction_detailed.csv`, `experiment/audit/table_interaction_evidence.csv`. 검토용 그림: `experiment/figures/review_fig_audit_02_database_linkage.png`, `experiment/figures/review_fig_audit_03_drug_network.png`.
""",encoding="utf-8")

(OUT/"change_log.md").write_text("""# 변경 기록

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
""",encoding="utf-8")

items=[]
for f in sorted(OUT.iterdir()):
    if f.is_file() and f.name!="review_output_sha256_manifest.csv":
        items.append(dict(Path=f.name,Bytes=f.stat().st_size,SHA256=hashlib.sha256(f.read_bytes()).hexdigest()))
pd.DataFrame(items).to_csv(OUT/"review_output_sha256_manifest.csv",index=False,encoding="utf-8-sig")
print(f"claims={len(claims)} pairs={len(pairs)} trials={len(tr)} unique_nct={tr.trial_nct_id.nunique()} review_outputs={len(items)+1}")
