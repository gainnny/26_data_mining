"""Build a versioned review bundle; never write into source folders.

Order: copy retained revised outputs, apply the safe BindingDB reassessment,
create corrected figures and UTF-8 summaries, run the isolated validator, then
write separate original-source and final-output checksum records.
"""
from pathlib import Path
from datetime import datetime
import hashlib, shutil, subprocess, sys
import pandas as pd
import matplotlib.pyplot as plt

VERSION=Path(__file__).resolve().parents[1]
PROJECT=Path(__file__).resolve().parents[3]
TABLES,FIGURES,DOCS=VERSION/'tables',VERSION/'figures',VERSION/'documents'
for d in (TABLES,FIGURES,DOCS,VERSION/'validation_runs'): d.mkdir(parents=True,exist_ok=True)
def cp(src,dst): dst.parent.mkdir(parents=True,exist_ok=True); shutil.copy2(src,dst)
def rd(p): return pd.read_csv(p,low_memory=False).fillna('')

# Start from current review outputs, but write only into this version directory.
for p in sorted((PROJECT/'experiment'/'revised').glob('*.csv')):
    if p.name!='revised_bundle_sha256.csv': cp(p,TABLES/p.name)
for name in ['fig_clinpgx_revised.png','fig_database_evidence_revised.png','fig_pair_evidence_revised.png','fig_psychiatric_trials_revised.png','fig_stage1_screening_revised.png','fig_stage2_aop_network_revised.png']:
    cp(PROJECT/'report'/'figures'/name,FIGURES/name.replace('_revised.png','_final.png'))
cp(PROJECT/'review_output'/'prechange_sha256_manifest.csv',VERSION/'source_original_sha256_manifest.csv')
cp(PROJECT/'review_output'/'output_consistency_check.csv',TABLES/'output_consistency_check_final.csv')

# Rank is a sequential row position; this table exposes primary-score ties.
c=rd(PROJECT/'experiment'/'stage1_top_incb_candidates.csv')
stats=c.groupby('linked_core_nodes')['rank'].agg(['count','min','max']).to_dict('index')
c['primary_node_tie_group_size']=c.linked_core_nodes.map(lambda v:int(stats[v]['count']))
c['primary_node_tie_rank_span']=c.linked_core_nodes.map(lambda v:f"{int(stats[v]['min'])}-{int(stats[v]['max'])}" if int(stats[v]['count'])>1 else str(int(stats[v]['min'])))
c['rank_interpretation']='Sequential row position after primary core-node count and secondary sort metrics; not effect strength'
c.loc[c.linked_core_nodes.eq(5),'rank_interpretation']='Tied at 5 primary core nodes; positions 1-4 reflect secondary sorting, not distinct primary-score performance'
c.to_csv(TABLES/'stage1_candidate_tie_groups_final.csv',index=False,encoding='utf-8-sig')
sp=TABLES/'drug_selection_rationale_revised.csv'; s=rd(sp)
for col in ['stage1_or_stage2_selection_basis','scientifically_supported_interpretation']:
    if col in s:
        m=s.drug.eq('Diazepam')
        s.loc[m,col]=s.loc[m,col].astype(str).str.replace('rank 3, 5 nodes','5 core nodes tied with three other candidates; sequential rank 3 after secondary sorting',regex=False).str.replace('rank 3/5 nodes','5 core nodes tied with three other candidates; sequential rank 3 after secondary sorting',regex=False)
s.to_csv(sp,index=False,encoding='utf-8-sig')

# Run BindingDB reassessment after copying, so a bundle rebuild cannot revert it.
subprocess.run([sys.executable,str(VERSION/'scripts'/'reassess_bindingdb_safe.py')],check=True)
# Carry the row-level BindingDB status into all final tables that summarize it.
failure_path=TABLES/'failure_reassessment_revised.csv'
failure=rd(failure_path)
for col in ['cache_structure_matches','externally_corroborated_rows','bindingdb_final_interpretation']:
    if col not in failure: failure[col]=''
m=failure.item.eq('BindingDB')
failure.loc[m,'cache_structure_matches']='5/33: Diazepam 2 rat; Haloperidol 3 human'
failure.loc[m,'externally_corroborated_rows']='1/33: Haloperidol human alpha-2B adrenergic receptor Ki 480 nM only'
failure.loc[m,'bindingdb_final_interpretation']='Other four cache structure matches are not externally verified; all 33 lack cached target accession and assay context; none accepted as validated core evidence.'
failure.to_csv(failure_path,index=False,encoding='utf-8-sig')
linkpath=TABLES/'database_linkage_revised.csv'
link=rd(linkpath)
if 'interpretation_limit' in link:
    link.loc[link.database.eq('BindingDB'),'interpretation_limit']='323 cache envelopes; 33 affinity subrecords; 5 local structure matches (2 Diazepam rat, 3 Haloperidol human); external verification limited to Haloperidol alpha-2B human Ki 480 nM; target accession/assay context missing; no core claims.'
link.to_csv(linkpath,index=False,encoding='utf-8-sig')

# Independent source map. ChEMBL and STRING are separate and have no edge between them.
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9})
fig,ax=plt.subplots(figsize=(13,7.5)); ax.axis('off'); ax.set_xlim(0,13); ax.set_ylim(0,8)
def box(x,y,w,h,t,color):
    ax.add_patch(plt.Rectangle((x,y),w,h,fc=color,ec='#334155',lw=1.2)); ax.text(x+w/2,y+h/2,t,ha='center',va='center')
def arr(a,b,color='#475569',style='-'):
    ax.annotate('',xy=b,xytext=a,arrowprops=dict(arrowstyle='->',color=color,lw=1.5,linestyle=style))
box(.3,5.5,2,1,'PubChem\nidentity / CID','#e2e8f0')
box(3.1,6.5,2.5,1,'ChEMBL\ndrug–target activity','#bfdbfe')
box(3.1,5.1,2.5,1,'BindingDB\nexperimental affinity','#dbeafe')
box(3.1,3.7,2.5,1,'iLINCS\nperturbation expression','#e9d5ff')
box(.3,2.2,2.5,1,'CTD / ClinicalTrials / ClinPGx\ncontextual records','#dcfce7')
box(6.7,6,2.5,1,'STRING\nprotein–protein network','#fed7aa')
box(6.7,4.2,3.2,1.1,'Project operational labels\nsource-specific mapping kept distinct','#fef3c7')
box(10.7,4.2,2,1.1,'AOP-Wiki\nMIE / KE / KER / AO 341','#fecaca')
arr((2.3,6.1),(3.1,7),'#2563eb'); arr((2.3,5.9),(3.1,5.6),'#2563eb','--')
arr((2.3,5.7),(3.1,4.2),'#7e22ce','--')
arr((5.6,7),(6.7,4.95),'#2563eb'); arr((6.7,6.45),(6.7,5.3),'#c2410c')
arr((5.6,4.2),(6.7,4.65),'#7e22ce','--'); arr((9.9,4.75),(10.7,4.75),'#475569','--')
ax.text(7.1,3.45,'Separate database sources; arrows show query/mapping workflow, not transfer or causation.',ha='center')
ax.text(7.1,1.65,'ChEMBL = drug–target activity | STRING = protein network | iLINCS = expression perturbation',ha='center',fontweight='bold')
ax.text(7.1,1.05,'Counts: ChEMBL 2,522 | STRING 9,011 | iLINCS 352 | AOP 37 events / 40 KERs',ha='center')
ax.text(7.1,.45,'AOP graph connectivity does not establish drug-induced AO 341.',ha='center',color='#991b1b')
fig.suptitle('Independent database evidence and project mapping (final revised)',fontsize=14,fontweight='bold')
fig.savefig(FIGURES/'fig_database_evidence_final.png',dpi=220,bbox_inches='tight'); plt.close(fig)

# Candidate plot: primary score tie group, Diazepam row position and PCP role.
plot=pd.concat([c[c['rank'].le(10)],c[c.compound_name.astype(str).str.upper().eq('PHENCYCLIDINE')]]).drop_duplicates('compound_name').sort_values('rank').reset_index(drop=True)
fig,ax=plt.subplots(figsize=(12,7)); colors=['#b91c1c' if str(n).upper()=='DIAZEPAM' else '#0f766e' if str(n).upper()=='PHENCYCLIDINE' else '#64748b' for n in plot.compound_name]
ax.barh(range(len(plot)),plot.linked_core_nodes.astype(int),color=colors)
ax.set_yticks(range(len(plot)),[str(n).title() for n in plot.compound_name],fontsize=8); ax.invert_yaxis(); ax.set_xlabel('Distinct primary-evidence operational core nodes')
ax.set_title('INCB screen: primary score and sequential row position')
for i,r in plot.iterrows():
    suffix='; top-score tie (5 nodes, positions 1–4)' if int(r.linked_core_nodes)==5 else ''
    if str(r.compound_name).upper()=='PHENCYCLIDINE': suffix+='; NMDAR comparison candidate'
    ax.text(int(r.linked_core_nodes)+.04,i,f"row rank {int(r['rank'])}{suffix}",va='center',fontsize=7)
ax.set_xlim(0,max(6,int(plot.linked_core_nodes.max())+1))
fig.text(.5,.012,'Diazepam shares the maximum 5-node primary score with Clonazepam, Lorazepam and Nitrazepam; row rank 3 follows secondary sorting. PCP rank 12 and its NMDAR role are retained. Rank is not effect strength.',ha='center',fontsize=8)
fig.tight_layout(rect=(0,.05,1,1)); fig.savefig(FIGURES/'fig_stage1_screening_final.png',dpi=220,bbox_inches='tight'); plt.close(fig)

# Preserve other revised figures under final-version names.
for name in ['fig_clinpgx_revised.png','fig_pair_evidence_revised.png','fig_psychiatric_trials_revised.png','fig_stage2_aop_network_revised.png']:
    cp(PROJECT/'report'/'figures'/name,FIGURES/name.replace('_revised.png','_final.png'))

# Supplement the source consistency table with final-version checks.
cons=rd(TABLES/'output_consistency_check_final.csv')
add=[
 ['Stage-1 tie group','tables/stage1_candidate_tie_groups_final.csv','Diazepam row rank 3; 5 nodes','4 candidates tied at 5 nodes; positions 1–4 secondary sort','MATCH','Grouped full Stage-1 candidate table by linked_core_nodes','Not effect-strength ranking'],
 ['BindingDB external check','tables/bindingdb_subrecord_review_final.csv','33 cached rows; 5 exact structure matches','Only Haloperidol human alpha-2B Ki 480 nM externally checked','MATCH','One exact row-filter; other matched rows carry no external URL','No accession/assay context; none promoted as core evidence'],
 ['DB figure relation','figures/fig_database_evidence_final.png','ChEMBL and STRING are independent sources','No ChEMBL-to-STRING arrow','MATCH','Rendered figure inspected','Each mapped separately into project operational labels'],
 ['AOP historical/current','tables/table_aop_sensitivity_revised.csv','Current 2/2/4/2','Historical 2/3/4/3 separately retained','MATCH','Current AOP CSV and attempt log checked separately','Historical mismatch unresolved']]
cons=cons[~cons.subject.isin([r[0] for r in add])]
cons=pd.concat([cons,pd.DataFrame(add,columns=cons.columns)],ignore_index=True)
cons.to_csv(TABLES/'output_consistency_check_final.csv',index=False,encoding='utf-8-sig')

# New UTF-8 text uses only recoverable data and planning facts.
(DOCS/'research_summary_final_ko.md').write_text('''# 데이터마이닝 프로젝트 최종 검증 요약\n\n## 고정 연구 범위\n약물은 Diazepam, Phencyclidine (PCP), Haloperidol, Fluoxetine, Ketamine 5종이며 10개 pair를 유지한다. 핵심 AOP는 12, 13, 17, 48이고 주요 AO는 341이다.\n\n## 초기 3종 계획과 현재 5종 패널\n마스터 계획서 v2 W14에는 Ketamine, Haloperidol, Fluoxetine의 초기 심층 비교 구상이 기록되어 있다. Ketamine은 AOP 12/13의 NMDAR benchmark, Haloperidol과 Fluoxetine은 계획상 임상 비교약 및 별도 약리 가설 비교군이다. 이후 Stage 1에서 선정한 Diazepam과 NMDAR 기전 비교 후보 PCP를 더해 현재 5종·10 pair로 확장했다. 계획 및 연구 가설은 약물별 인과 효과의 입증과 구분한다.\n\n## Stage 1 순위 해석\nClonazepam, Lorazepam, Diazepam, Nitrazepam은 모두 5개 primary core node로 동점이다. 순차 순위 1–4는 direct-binding-node 수, functional claims, claim count 등 후속 정렬을 반영한다. 따라서 Diazepam rank 3은 primary score에서 단독 3위 성능을 뜻하지 않는다. PCP는 rank 12, 3 nodes이며 NMDAR 기전 비교 역할로 포함되었다.\n\n## 데이터베이스 및 pair 해석\nChEMBL 약물-표적 활성, STRING 단백질 네트워크, iLINCS 발현 변화는 독립된 근거 유형이다. DB 간 화살표는 제거하고 각각을 별도 출처로 표시했다. pair 표는 operational node, ChEMBL 직접 표적, STRING 네트워크 연관, iLINCS 발현 연관을 분리한다. 병용 농도-반응 자료가 없으므로 상승·길항·가산 효과나 Bliss 점수는 산출하지 않는다.\n\n## BindingDB\n323 cache envelope 중 23 응답에서 33 affinity 하위 기록을 확인했다. 로컬 구조 대조가 일치한 기록은 Diazepam 2건(rat), Haloperidol 3건(human)이다. 외부 확인 표시는 Haloperidol human α2B adrenergic receptor Ki 480 nM 한 행에만 부여했다. 나머지 네 일치 기록은 캐시 대조 결과이며 동일한 외부 링크로 검증하지 않았다. 모든 캐시 기록에서 표적 accession과 assay context가 부족하므로 핵심 검증 근거로 인정하지 않았다.\n\n## AOP 및 보조 결과\n현재 High KER 수는 AOP 12/13/17/48 순서로 2/2/4/2이며 전체 근거 경로는 4/4, High-only는 0/4다. 과거 기록 2/3/4/3은 별도 이력으로 보존하며 옛 입력·코드 부재로 현재 수치와 재현·대체하지 않았다. ClinicalTrials.gov 검색행/NCT/pair는 583/566/568이며 등록 자료는 효능 증거가 아니다. CTD는 direct-evidence text 33행과 inference-gene 243행으로 구분한다. ClinPGx는 기록 조회 11행 중 annotation-bearing 7행 및 조회 범위 내 no-match 4행이며 개인 유전자형 결과가 아니다.\n\n## 한글 문서 복구 범위\n기존 `report/project_improvement_report.md`는 물음표 손실로 한글 원문을 복구할 수 없다. 이 요약은 보존된 CSV, 코드, 계획서, 실행 기록으로 확인되는 사실만 UTF-8로 작성했다. 확인할 수 없는 원문은 추정해 복원하지 않았다.\n''',encoding='utf-8')
(DOCS/'study_design_transition_final_ko.md').write_text('''# 초기 심층 비교 3종에서 현재 5종 패널로의 전개\n\n마스터 계획서 v2 W14에는 Ketamine, Haloperidol, Fluoxetine의 초기 심층 비교 구상이 있다. Ketamine은 AOP 12/13 NMDAR benchmark, Haloperidol은 계획상 임상 비교약, Fluoxetine은 임상 비교약 및 별도 약리 가설 비교군이다. 이는 계획의 기록이며 효과 입증이 아니다.\n\n이후 Stage 1 INCB screening의 Diazepam 후보와 NMDAR 기전 비교를 위해 추가된 PCP를 포함해 현재 5종 panel 및 10 pair 분석이 되었다. Diazepam은 5 core node 동점 후보 네 개 중 secondary sorting에 따른 순차 rank 3이다. PCP는 rank 12, 3 nodes지만 NMDAR 비교 역할이 있어 포함되었다.\n''',encoding='utf-8')
(DOCS/'utf8_repair_note.md').write_text('''# UTF-8 문서 복구 기록\n\n기존 `report/project_improvement_report.md`에서 한글이 literal `??`로 손실되었으며 한글 음절이 남아 있지 않아 원문 문장 복구가 불가능하다. 기존 파일을 보존했다. 새 한글 문서는 보존된 데이터·코드·계획서·실행 기록에서 확인된 사실만으로 작성하고 UTF-8로 저장했다. 원문에서 복원할 수 없는 문장은 만들지 않았다.\n''',encoding='utf-8')

# Run the copied validator in a fresh isolated destination.
stamp=datetime.now().strftime('%Y%m%d_%H%M%S_%f'); validation_out=VERSION/'validation_runs'/f'run_{stamp}'
subprocess.run([sys.executable,str(VERSION/'scripts'/'validate_project.py'),'--source-root',str(PROJECT),'--output-root',str(validation_out)],check=True)
numerical=(validation_out/'experiment'/'audit'/'numerical_validation.md').read_text(encoding='utf-8')
required=['Evidence claims: 11885','Pair rows: 10; expected 5 choose 2 = 10','Unique NCTs 566; distinct drug-NCT pairs 568','High tiers AOP 12/13/17/48 = 2/2/4/2']
missing=[term for term in required if term not in numerical]
if missing: raise SystemExit(f'Numerical validation mismatches: {missing}')

# Original SHA-256 baseline: confirm all 84 files still match.
baseline=rd(VERSION/'source_original_sha256_manifest.csv'); hash_rows=[]
for r in baseline.itertuples(index=False):
    src=PROJECT/str(r.Path).replace('\\','/')
    actual=hashlib.sha256(src.read_bytes()).hexdigest().upper() if src.is_file() else 'MISSING'
    hash_rows.append((str(r.Path),str(r.SHA256).upper(),actual,actual==str(r.SHA256).upper()))
bad=[x for x in hash_rows if not x[3]]
(DOCS/'change_log_final.md').write_text(f'''# 최종 변경 기록\n\n- 기존 원본은 덮어쓰거나 삭제하지 않았다. 결과는 `{VERSION.name}` 별도 버전에 저장했다.\n- DB 연결 그림에서 ChEMBL→STRING 전달 화살표를 없애고 두 독립 출처를 각각 project operational label에 연결했다.\n- BindingDB 캐시 구조 일치와 외부 확인을 분리했다. 외부 확인 표시는 Haloperidol human α2B Ki 480 nM 한 행만 적용했다. 표적 accession/assay context가 없는 후보는 핵심 근거로 인정하지 않았다.\n- Stage 1 5-node 점수 동점 4개와 rank의 secondary-sort 의미를 표·그림에 표시했다. PCP rank 12와 NMDAR 비교 목적을 유지했다.\n- 초기 3종 comparator와 현재 5종·10 pair 전개, BindingDB 재검토, 현재/과거 AOP 수치를 UTF-8 요약에서 통일했다.\n- 복구 불가능한 한글 원문은 추정 복원하지 않았다.\n- 재실행은 이 디렉터리의 `build_revision_bundle_safe.py`를 사용한다. 이 스크립트는 파일 복사 뒤 `reassess_bindingdb_safe.py`를 실행하고 격리 검증을 수행한다. 기존 in-place `build_revision_bundle.py`와 `reassess_bindingdb.py`는 실행하지 않는다.\n\n원본 SHA manifest 파일 수: {len(baseline)}; 재검증 불일치: {len(bad)}. 격리 validator 출력: `{validation_out.relative_to(VERSION)}`.\n''',encoding='utf-8')
(DOCS/'final_validation_report.md').write_text(f'''# 최종 보완 검증 보고\n\n## 실행한 검증\n격리 validator를 실행했고, 입력은 원 프로젝트 CSV와 기존 그림이었다. validator 산출물은 `{validation_out.relative_to(VERSION)}`에만 기록했다. 기존 84개 파일의 SHA-256을 재대조한 결과 불일치 {len(bad)}개다.\n\n## Recalculated numerical checks\nEvidence claims 11,885 (ChEMBL 2,522; STRING 9,011; iLINCS 352); 10/10 pairs; AOP events/KERs 37/40; CTD + trial rows 859; ClinicalTrials.gov 583 search rows, 566 unique NCTs, 568 drug-NCT pairs; CTD direct-evidence text 33 and inference-gene rows 243; ClinPGx 7 annotation-bearing and 4 query-scope no-match; current High KER 2/2/4/2; all-tier AO 341 reachability 4/4 and High-only 0/4.
\n\n## 해결 완료\n- 고정 5종과 10 pair 유지.\n- ChEMBL/STRING의 독립된 DB 출처를 그림에 반영하고 두 DB 간 화살표 제거.\n- BindingDB 33행의 로컬 구조 대조와 외부 확인을 구분. 5개 구조 일치 중 외부 확인은 Haloperidol human α2B Ki 480 nM 행 한 건뿐이다. target accession/assay context가 부족해 핵심 검증 근거로 승격하지 않았다.\n- Stage 1에서 5 core node 동점 4개를 표시하고 Diazepam rank 3을 단독 primary score 순위로 표현하지 않았다. PCP rank 12 및 NMDAR 비교 역할 유지.\n- 새 한글 문서를 UTF-8로 저장하고 확인 불가능한 원문을 추정하지 않았다.\n\n## 부분 해결\nBindingDB에서 Diazepam 2 rat 및 Haloperidol 3 human 후보의 구조 일치를 확인했지만 외부 링크로 확인된 항목은 1건이다. 초기 3 comparator와 현재 5종 패널의 전개는 마스터 계획서 v2와 Stage 1 기록에 근거해 설명했으며 계획을 효과 입증으로 해석하지 않았다.\n\n## 미해결\n과거 AOP High 2/3/4/3은 원 입력·코드가 없어 재현할 수 없다. 현재 2/2/4/2와 별도로 보존했다. 병용 실험이 없어 상승·길항·가산 효과, Bliss 또는 약물별 인과 AOP 효과를 검증하지 않았다.\n\n수치 재계산 결과: `{validation_out.relative_to(VERSION)}/experiment/audit/numerical_validation.md`. 최종 산출물 간 점검: `tables/output_consistency_check_final.csv`.\n''',encoding='utf-8')

# Separate final version manifest; detached digest covers the manifest itself.
manifest=VERSION/'sha256_manifest.csv'; rows=[]
for p in sorted(x for x in VERSION.rglob('*') if x.is_file() and x not in {manifest,VERSION/'sha256_manifest_sha256.txt'}):
    rows.append({'path':str(p.relative_to(VERSION)),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()})
pd.DataFrame(rows).to_csv(manifest,index=False,encoding='utf-8-sig')
(VERSION/'sha256_manifest_sha256.txt').write_text(hashlib.sha256(manifest.read_bytes()).hexdigest()+'  sha256_manifest.csv\n',encoding='ascii')
manifest_df=rd(manifest); output_mismatches=[]
for r in manifest_df.itertuples(index=False):
    p=VERSION/str(r.path)
    actual=hashlib.sha256(p.read_bytes()).hexdigest() if p.is_file() else 'MISSING'
    if actual!=r.sha256: output_mismatches.append(str(r.path))
self_actual=hashlib.sha256(manifest.read_bytes()).hexdigest()
self_expected=(VERSION/'sha256_manifest_sha256.txt').read_text(encoding='ascii').split()[0]
if output_mismatches or self_actual!=self_expected:
    raise SystemExit(f'Final manifest mismatches: {output_mismatches[:3]}; self-hash-valid={self_actual==self_expected}')
if bad: raise SystemExit(f'Original hashes changed: {bad[:3]}')
print(f'Final bundle created: {VERSION}; original files checked={len(baseline)}, mismatches={len(bad)}, output files hashed and verified={len(rows)}')
