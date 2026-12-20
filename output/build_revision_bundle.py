"""Build revised submission-candidate tables/figures without changing source artifacts."""
from pathlib import Path
from itertools import combinations
import pandas as pd
import matplotlib.pyplot as plt
import hashlib
import sys

FIGURES_ONLY = "--figures-only" in sys.argv
if FIGURES_ONLY:
    # Suppress table and document writes while rendering figures from existing inputs.
    def _skip_output_write(self, *args, **kwargs):
        return None
    pd.DataFrame.to_csv = _skip_output_write
    Path.write_text = lambda self, *args, **kwargs: None

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'experiment'/'revised'
FIG=ROOT/'experiment'/'figures'
OUT.mkdir(parents=True,exist_ok=True)
def rd(rel): return pd.read_csv(ROOT/rel,encoding='utf-8-sig',low_memory=False).fillna('')
def save(df,name): df.to_csv(OUT/name,index=False,encoding='utf-8-sig')
C=rd('experiment/evidence_claims.csv')
OLD=rd('experiment/table_core_interaction.csv')
DET=rd('experiment/audit/table_pairwise_interaction_detailed.csv')
SENS=rd('experiment/audit/table_aop_sensitivity_detailed.csv')
KER=rd('data/aop_kers.csv')
PSY=rd('experiment/table_bonus_psychiatric.csv')
PGX=rd('experiment/table_bonus_pgx.csv')

# Initial plan specifies the first deep-dive trio and its intended mechanistic hypotheses.
plan={
'Diazepam':('Absent from the initial 3-drug plan; added after Stage 1 INCB-wide screening','Ranked by distinct primary-evidence core nodes across the INCB screen; named candidate rank 3, 5 nodes.','Representative INCB candidate. Linking GABA-A pharmacology to this panel is a target/literature hypothesis.','ChEMBL 208 claim rows; STRING 310; iLINCS 12.','Rank and claim counts do not measure potency, toxicity magnitude, or independent study counts.'),
'Phencyclidine (PCP)':('Absent from the initial 3-drug plan; added from Stage 1 INCB candidates','INCB named-check rank 12, 3 nodes; attempt log records it as the top-ranked requested INCB NMDAR antagonist for mechanistic comparison.','INCB-derived comparator for NMDAR antagonism. Compared against the AOP 12/13 antagonist benchmark, though drug-specific AOP effects remain unmeasured.','ChEMBL 103 claim rows and GRIN target records; STRING 247.','Rank does not reflect pharmacological potency; AOP causality is not established for PCP.'),
'Haloperidol':('Specified in the initial 3-drug deep-dive panel of master plan W14','Master plan proposes same-direction overlap across dopamine/NMDAR/BDNF-decrease nodes as an additive/synergistic toxicity hypothesis.','Initial clinical comparator; tests the planned additive/synergistic toxicity hypothesis.','ChEMBL 444; STRING 357; iLINCS 22; CTD and trial auxiliary records.','The hypothesis is stated in the plan, but effect direction and synergy are not experimentally demonstrated.'),
'Fluoxetine':('Specified in the initial 3-drug deep-dive panel of master plan W14','Master plan specifies an opposite-direction/antagonism comparator hypothesis on KE381 BDNF and KE385 synaptogenesis.','Initial clinical comparator and distinct mechanistic-direction hypothesis control.','ChEMBL 151; STRING 212; iLINCS 37; ClinPGx annotations.','The directional hypothesis is not verified by signed matched expression or combination dose-response data.'),
'Ketamine':('Specified in the initial 3-drug deep-dive panel of master plan W14','Master plan designates Ketamine, an NMDAR antagonist registered directly on AOP 12/13, as the baseline mechanistic benchmark.','Initial mechanistic benchmark/comparator.','ChEMBL 238; STRING 423; 0 Stage 1 iLINCS/core-node claims; 1 ClinPGx annotation row.','AOP stressor registration and project linkage do not constitute experimental results or clinical toxicity causality for Ketamine.')}
sel=[]
for drug,(initial,basis,role,evidence,limit) in plan.items():
    sel.append(dict(drug=drug,initial_plan_selection_fact=initial,stage1_or_stage2_selection_basis=basis,current_analysis_role=role,actual_project_data=evidence,scientifically_supported_interpretation=role+' Mechanistic rationales from the plan are treated as research hypotheses.',remaining_scientific_gap=limit,master_plan_source=r'C:\Users\user\Downloads\final_project_master_plan_2026_2-v2.html' if drug in ('Ketamine','Haloperidol','Fluoxetine') else 'Absent from initial master plan; documented in experiment/attempt_log.md and Stage 1 outputs',plan_vs_evidence='Distinguish selection intent from experimentally established pharmacological effects'))
save(pd.DataFrame(sel),'drug_selection_rationale_revised.csv')
pd.DataFrame(sel).to_csv(ROOT/'review_output'/'drug_selection_rationale_revised.csv',index=False,encoding='utf-8-sig')

(ROOT/'review_output'/'study_design_transition_revised.md').write_text("""# Study Design Transition: Initial 3-Drug Plan to Fixed 5-Drug / 10-Pair Panel

Master plan `C:\\Users\\user\\Downloads\\final_project_master_plan_2026_2-v2.html` (W14) outlines screening all INCB candidates first and then conducting a deep-dive on three drugs: Ketamine (AOP 12/13 NMDAR antagonist benchmark), Haloperidol (same-direction additive/synergistic toxicity hypothesis across dopamine/NMDAR/BDNF-decrease nodes), and Fluoxetine (opposite-direction/antagonism comparator on KE381/KE385). These roles document the study hypotheses and comparator intent, but do not establish effect direction or combination interactions.

Following Stage 1 INCB-wide screening, the project retained the three planned comparators and added two INCB-controlled candidates—Diazepam (representative top-tier INCB candidate) and Phencyclidine/PCP (NMDAR-antagonist mechanistic comparator)—to evaluate all 10 pairwise combinations across the fixed 5-drug panel.

Note: The exact filename `final_project_master_plan_2026_2-v2(2).html` was not found in Downloads; the matching base file `final_project_master_plan_2026_2-v2.html` was used instead. Pairwise overlaps without signed expression direction or combination dose-response data are not interpreted as confirmed interaction effects.
""",encoding='utf-8')

# Pair-specific evidence dimensions recomputed from source-specific claims.
drug_names=['Diazepam','Phencyclidine (PCP)','Haloperidol','Fluoxetine','Ketamine']
claim_name={'Diazepam':'DIAZEPAM','Phencyclidine (PCP)':'PHENCYCLIDINE','Haloperidol':'HALOPERIDOL','Fluoxetine':'FLUOXETINE','Ketamine':'KETAMINE'}
by={d:C[C.compound_name.astype(str).str.upper()==claim_name[d]] for d in drug_names}
def genes(d,source):
    x=by[d]
    return set(x.loc[(x.source_database==source)&(x.target_gene_symbol.astype(str)!=''),'target_gene_symbol'].astype(str))
def nodes(d): return set(by[d].node_id.astype(str))-{''}
map_nodes=rd('experiment/aop_node_gene_map.csv')
ke_names={'KE381_BDNF','KE385_SYNAPTOGENESIS','KE386_NEURONAL_NETWORK'}
pair_rows=[]; dims=[]
for a,b in combinations(drug_names,2):
    dch=genes(a,'ChEMBL')&genes(b,'ChEMBL')
    st=genes(a,'STRING')&genes(b,'STRING')
    # iLINCS has perturbation expression records; target_gene_symbol intersection is an overlap only.
    il=genes(a,'iLINCS LIB_5')&genes(b,'iLINCS LIB_5')
    operational=nodes(a)&nodes(b)
    kes=operational&ke_names
    oldrow=OLD[((OLD.drug_a==a)&(OLD.drug_b==b))|((OLD.drug_a==b)&(OLD.drug_b==a))]
    detail=DET[((DET.drug_a==a)&(DET.drug_b==b))|((DET.drug_a==b)&(DET.drug_b==a))]
    mismatch=[]
    if len(detail):
        z=detail.iloc[0]
        if len(dch)!=int(z.direct_target_overlap_count): mismatch.append('ChEMBL overlap differs from prior detail table')
        if len(st)!=int(z.network_mediated_overlap_count): mismatch.append('STRING overlap differs from prior detail table')
        if len(operational)!=int(z.shared_operational_node_count): mismatch.append('operational nodes differ from prior detail table')
    pair_rows.append(dict(drug_a=a,drug_b=b,
       shared_AOP_operational_nodes='|'.join(sorted(operational)),shared_AOP_operational_node_count=len(operational),
       shared_KE_like_operational_nodes='|'.join(sorted(kes)),shared_KE_like_operational_count=len(kes),
       shared_ChEMBL_target_genes='|'.join(sorted(dch)),shared_ChEMBL_target_count=len(dch),
       shared_STRING_network_genes='|'.join(sorted(st)),shared_STRING_network_count=len(st),
       shared_iLINCS_expression_genes='|'.join(sorted(il)),shared_iLINCS_expression_gene_count=len(il),
       signed_expression_direction='Not established; symbol overlap does not require matched signature, dose, cell or direction',
       combination_effect='Not measured; no combination concentration-response',Bliss='Not estimable',
       AOP_context='Operational gene/node mapping; verify AOP-specific event membership. AOP48 agonism route is not equivalent to AOP12/13 antagonism.',
       prior_detail_reconciliation='MATCH' if not mismatch else '; '.join(mismatch)))
    for label,items,source,meaning in [
      ('ChEMBL direct drug-target activity',dch,'ChEMBL','shared target gene symbols; not a combination effect'),
      ('STRING protein network association',st,'STRING','shared network-associated protein symbols; not direct drug binding'),
      ('iLINCS perturbation expression',il,'iLINCS LIB_5','shared symbols with per-drug perturbation records; signatures/conditions may differ and this is not signed interaction'),
      ('Project operational node',operational,'Project mapping','shared screening node labels; not official causal KE overlap')]:
       dims.append(dict(drug_a=a,drug_b=b,evidence_dimension=label,source=source,shared_count=len(items),shared_items='|'.join(sorted(items)),interpretation=meaning))
pairdf=pd.DataFrame(pair_rows)
save(pairdf,'table_pairwise_evidence_revised.csv')
save(pd.DataFrame(dims),'table_pairwise_evidence_long_revised.csv')

# AOP path sensitivity: make the path and KER count definitions explicit and retain historical counts separately.
aop=[]
for aid in [12,13,17,48]:
    rows=SENS[SENS.aop_id.astype(str)==str(aid)]
    allr=rows[rows.evidence_tier=='All evidence'].iloc[0]
    high=rows[rows.evidence_tier=='High only'].iloc[0]
    group=KER[KER.aop_id.astype(str)==str(aid)]
    high_count=int((group.weight_of_evidence.astype(str).str.strip()=='High').sum())
    aop.append(dict(aop_id=aid,current_total_KER_rows=len(group),current_high_KER_rows=high_count,
       historical_attempt_log_high_KER_rows={12:2,13:3,17:4,48:3}[aid],historical_difference_status='Unresolved; historical input/filter/code unavailable' if aid in [13,48] else 'No difference reported',
       all_evidence_MIE_to_AO341_reachable=bool(allr.MIE_to_AO341_path_exists),all_evidence_path_count=int(allr.MIE_to_AO_path_count),
       all_evidence_intermediate_events=allr.intermediate_event_ids,
       high_only_MIE_to_AO341_reachable=bool(high.MIE_to_AO341_path_exists),high_only_path_count=int(high.MIE_to_AO_path_count),
       removed_nonHigh_KER_IDs=high.removed_nonHigh_KER_ids,
       interpretation='Structural reachability only; High-only disconnection indicates evidence-tier sensitivity, not absence of biological pathway or compound causality.'))
aopdf=pd.DataFrame(aop)
save(aopdf,'table_aop_sensitivity_revised.csv')
ker_review=rd('review_output/aop_key_ker_evidence.csv')
ker_review['direct_application_to_five_study_drugs']='No compound-specific experiment is contained in the KER page; general mechanistic context only.'
save(ker_review,'table_aop_key_ker_evidence_revised.csv')

# CTD and trial counts with distinct meanings, plus trial rows per queried drug.
ctd=PSY[PSY.claim_type.eq('CTD chemical-disease association')]
tr=PSY[PSY.claim_type.astype(str).str.startswith('ClinicalTrials')]
ctd_direct=int(ctd.direct_evidence.astype(str).str.strip().ne('').sum())
ctd_inf=int(ctd.inference_gene_symbols.astype(str).str.strip().ne('').sum())
ctd_class=ctd.direct_evidence.astype(str).str.strip().str.lower()
ctd_ther=int((ctd_class=='therapeutic').sum())
ctd_marker=int(ctd_class.isin(['marker/mechanism','marker','mechanism']).sum())
trial_ids=tr.trial_nct_id.astype(str).str.strip(); valid=trial_ids.str.fullmatch(r'NCT\d{8}'); vt=tr[valid]
trial_sum=[dict(scope='OVERALL',measure='ClinicalTrials query-result rows',value=len(tr),unit='rows',definition='stored rows across search terms; not unique studies'),dict(scope='OVERALL',measure='Valid unique NCT IDs',value=vt.trial_nct_id.nunique(),unit='NCT IDs',definition='unique IDs matching NCT followed by eight digits'),dict(scope='OVERALL',measure='Distinct drug-NCT pairs',value=vt[['drug','trial_nct_id']].drop_duplicates().shape[0],unit='pairs',definition='one ID may pair with multiple queried drugs'),dict(scope='OVERALL',measure='Repeated rows within drug-NCT pairs',value=int(vt.duplicated(['drug','trial_nct_id']).sum()),unit='extra rows',definition='search-result duplicates retained in source table'),dict(scope='OVERALL',measure='CTD association rows',value=len(ctd),unit='rows',definition='disease association rows; not toxicological causality'),dict(scope='OVERALL',measure='CTD direct evidence text',value=ctd_direct,unit='rows',definition='nonempty curated/direct evidence field'),dict(scope='OVERALL',measure='CTD inference-gene rows',value=ctd_inf,unit='rows',definition='nonempty inference_gene_symbols field'),dict(scope='OVERALL',measure='CTD therapeutic direct-text rows',value=ctd_ther,unit='rows',definition='direct_evidence text contains therapeutic'),dict(scope='OVERALL',measure='CTD marker/mechanism direct-text rows',value=ctd_marker,unit='rows',definition='direct_evidence text contains marker or mechanism'),]
crossdrug=vt.groupby('trial_nct_id').drug.nunique()
multi=crossdrug[crossdrug>1]
trial_sum.append(dict(scope='OVERALL',measure='NCT linked to multiple drug labels',value=int(len(multi)),unit='NCT IDs',definition='NCT02374567 is linked to three drug labels; this yields two extra drug-NCT pairs beyond unique NCT count'))
for drug,g in vt.groupby('drug'):
    trial_sum += [dict(scope=drug,measure='Stored query rows',value=len(g),unit='rows',definition='drug-labelled matching result rows'),dict(scope=drug,measure='Unique NCT',value=g.trial_nct_id.nunique(),unit='NCT IDs',definition='deduplicated within drug')]
save(pd.DataFrame(trial_sum),'table_psychiatric_trials_summary_revised.csv')

failures=[
 dict(item='ClinPGx',original_question='Can CYP-related clinical/guideline annotations for the selected drugs provide pharmacokinetic context?',initial_problem='Initial queries logged HTTP 404 for some endpoint/name lookups, and the early attempt log recorded 0 responses.',cause='Early API path/query failures were not separated chronologically from later successful queries, conflating errors with no-match results.',alternative_review='Re-aggregated final table_bonus_pgx.csv, separating annotation-bearing rows from query-scope no-match rows per drug/gene.',result='7 annotation-bearing rows and 4 query-scope no-match rows across 11 total rows. PCP returned 404/no-match under the queried scope (not proof of database-wide absence).',research_meaning='Annotations provide clinical pharmacogenomic context on drug metabolism, but do not predict individual patient genotypes or phenotypes.',additional_data_needed='Individual variant data, pinned ClinPGx/CPIC release, and alias/additional endpoint queries for PCP.',resolution_status='Partly resolved'),
 dict(item='BindingDB',original_question='Can 323 CID/group queries validate experimental affinity values for core drug-target claims?',initial_problem='323 cache envelopes appeared successful, yet final validated core claims remained 0.',cause='Across 33 affinity subrecords in 23 responses, ligand CID, target accession, and assay context linkage were insufficient for automated validation.',alternative_review='Re-inspected all 323 envelopes and 33 subrecords in bindingdb_cache_field_audit.csv and bindingdb_affinity_rows_unverified.csv for field coverage.',result='Affinity subrecords and ligand/target names are recoverable, but no record contains a validated ligand-CID + target-accession + assay triplet.',research_meaning='Identifier and assay provenance limit current claims; subrecords cannot be promoted to validated core evidence (nor does this imply absence from BindingDB overall).',additional_data_needed='BindingDB monomer/ligand crosswalk, target accessions, and complete assay metadata from raw responses.',resolution_status='Partly resolved'),
 dict(item='CTD',original_question='What is the evidence structure of psychiatric chemical-disease associations and core chemical-gene records?',initial_problem='Early bulk parsing had a delimiter error yielding a 0-row draft, and later direct/inferred rows were mixed in one table.',cause='CTD bulk file delimiter mismatch; curated direct_evidence and inference_gene_symbols were treated as equivalent.',alternative_review='Re-aggregated final parsed table and separated categorical direct-evidence fields from inferred gene rows.',result=f'{len(ctd)} associations; direct text {ctd_direct}=therapeutic {ctd_ther}, marker/mechanism {ctd_marker}; inference genes {ctd_inf}. Stage1 core CTD claims 0.',research_meaning='Supports auxiliary therapeutic/literature context via curated vs. inferred associations, but does not establish AOP toxicity causality or efficacy.',additional_data_needed='Independent literature review of disease mappings and pinned CTD release snapshot.',resolution_status='Resolved for current table interpretation'),
 dict(item='ClinicalTrials.gov',original_question='How have the selected drugs been investigated across psychiatric/neurological trial registrations?',initial_problem='Condition-specific search rows can repeat across queries, inflating study counts, and trial status was omitted from the saved CSV.',cause='Query rows, unique NCT IDs, and drug-NCT pairs differ in granularity; statusModule.overallStatus was not extracted into the final CSV.',alternative_review='Validated NCT regex format and computed query rows, unique NCTs, distinct drug-NCT pairs, and within-pair duplicate rows.',result=f'{len(tr)} rows; {vt.trial_nct_id.nunique()} unique NCT; {vt[["drug","trial_nct_id"]].drop_duplicates().shape[0]} drug-NCT pairs; {int(vt.duplicated(["drug","trial_nct_id"]).sum())} repeated extra rows.',research_meaning='Provides clinical research context and design background, not efficacy or toxicity causality. Row repetition stems from overlapping condition queries and multi-drug labels.',additional_data_needed='Re-querying statusModule.overallStatus / history snapshot and full endpoint review; ongoing trial counts are not estimated here.',resolution_status='Counts resolved; status interpretation partly resolved'),
 dict(item='AOP evidence-tier sensitivity',original_question='Do AOP 12/13/17/48 KER graphs reach AO 341 and remain connected under High-only filtering?',initial_problem='Historical attempt log counts (2/3/4/3) differ from recalculated counts in the current CSV.',cause='Historical input, code, and filter snapshots were not preserved.',alternative_review='Recalculated High KER counts and path reachability from current data/aop_kers.csv and detailed sensitivity tables.',result='Current High 2/2/4/2; all-tier AO341 reach 4/4; High-only reach 0/4. Historical 2/3/4/3 preserved separately.',research_meaning='Path connectivity depends on Moderate/Low KER edges. High-only disconnection reflects evidence-tier sensitivity, not absence of biological pathways.',additional_data_needed='Historical data/code snapshot; compound-specific causal validation requires separate experiments.',resolution_status='Current results resolved; historical discrepancy unresolved'),
 dict(item='ChEMBL vs STRING',original_question='Can direct drug-target activity be separated from protein-network overlap?',initial_problem='Legacy `solid_shared_node_count` and legend combined ChEMBL and STRING evidence.',cause='Stage 2 solid node sets were not filtered by source_database, conflating two distinct evidence modalities.',alternative_review='Filtered drug claims by source_database and recomputed per-pair ChEMBL, STRING, iLINCS gene intersections, and operational nodes against prior detailed tables.',result='10/10 pairs match source-specific detailed tables for ChEMBL, STRING, and operational node counts; iLINCS symbol overlap reported separately.',research_meaning='Overlap dimensions are cleanly separated; no overlap count establishes a combination toxicity effect.',additional_data_needed='Assay/paper deduplication, harmonized signed expression, and co-treatment dose-response data.',resolution_status='Modality separation resolved; experimental combination effect partly resolved'),
 dict(item='Drug selection & 3-to-5 expansion',original_question='How do the initial 3-drug plan and the current fixed 5-drug panel relate?',initial_problem='Prior rationale tables stated comparator selection criteria were missing, overlooking hypotheses documented in the master plan.',cause='W14 master-plan goals were not distinguished from subsequent Stage 1 INCB candidate additions.',alternative_review='Cross-referenced master plan W14, Stage 1 candidate tables, Stage 2 code, and attempt_log.md.',result='Initial trio: Ketamine, Haloperidol, Fluoxetine; subsequently expanded with INCB representative Diazepam and NMDAR comparator PCP to form the 5-drug / 10-pair panel.',research_meaning='Master plan documents comparator hypotheses, which represent selection rationale rather than proof of mechanistic causality.',additional_data_needed='Exact `(2)` filename absent (verified via v2 file); signed expression and pairwise combination experiments remain unavailable.',resolution_status='Selection rationale partly resolved')]
faildf=pd.DataFrame(failures)
save(faildf,'failure_reassessment_revised.csv')
faildf.to_csv(ROOT/'review_output'/'failure_reassessment_revised.csv',index=False,encoding='utf-8-sig')

# PGx summary preserves annotation and no-match rows separately; no patient genotype.
pgx_rows=[]
for drug,g in PGX.groupby('drug'):
    ann=g[g.clinical_annotation_id.astype(str).str.strip().ne('')]
    nomatch=g[g.clinical_annotation_id.astype(str).str.strip().eq('')]
    details=[]
    for r in ann.itertuples():
        details.append(':'.join(str(v).strip() for v in [r.gene,r.clinical_annotation_id,r.evidence_level,r.phenotype_or_response] if str(v).strip()))
    pgx_rows.append(dict(drug=drug,annotation_bearing_rows=len(ann),annotated_genes='|'.join(sorted(set(ann.gene.astype(str)))) if len(ann) else '',annotation_details=' | '.join(details),
       no_match_query_rows=len(nomatch),no_match_scope='Only database/query scope and retrieval recorded in source table',
       interpretation='Clinical annotation context; no individual genotype or patient response inferred',source_rows=len(g)))
save(pd.DataFrame(pgx_rows),'table_clinpgx_summary_revised.csv')

# Reconciled evidence flow labels for figures and downstream export.
dbrows=[]
for db,kind,count,edge,limit in [
 ('PubChem','chemical identity/CID resolution',323,'chemical identity lookup → compound key','CID query universe; not every source row is a unique structure'),
 ('ChEMBL','experimental drug-target activity',2522,'drug/CID → assay activity → target','activity rows require assay context; not a STRING PPI'),
 ('STRING','protein-protein functional association',9011,'target/protein → PPI/network → operational mapping','not direct drug binding'),
 ('iLINCS','drug perturbation gene expression',352,'drug perturbation → expression-associated gene','not combination response or signed interaction by itself'),
 ('BindingDB','experimental affinity records/cache',33,'query cache → candidate affinity record','33 subrecords not identity/assay validated; 0 promoted core claim'),
 ('CTD','curated and inferred chemical-disease/gene association',276,'chemical ↔ disease/gene association','direct/inference split; not AOP causality'),
 ('ClinicalTrials.gov','trial registration/search result',583,'drug/condition query → registration','rows != unique NCT; registration != efficacy'),
 ('ClinPGx','clinical pharmacogenomic annotation',11,'drug/gene annotation query → annotation/no-match','annotation not patient genotype'),
 ('AOP-Wiki','MIE/KE/KER/AO structure',40,'event relationship → structural path','path reachability not compound-specific causality')]:
    dbrows.append(dict(database=db,evidence_type=kind,source_row_or_query_count=count,diagram_link=edge,interpretation_limit=limit))
save(pd.DataFrame(dbrows),'database_linkage_revised.csv')

# Ensure the designated five-drug panel and all three calculated overlap dimensions reconcile.
validation=[]
for _,r in pairdf.iterrows():
    z=DET[((DET.drug_a==r.drug_a)&(DET.drug_b==r.drug_b))|((DET.drug_a==r.drug_b)&(DET.drug_b==r.drug_a))].iloc[0]
    validation.append(dict(drug_a=r.drug_a,drug_b=r.drug_b,ChEMBL_overlap_revised=int(r.shared_ChEMBL_target_count),ChEMBL_overlap_prior_detail=int(z.direct_target_overlap_count),STRING_overlap_revised=int(r.shared_STRING_network_count),STRING_overlap_prior_detail=int(z.network_mediated_overlap_count),operational_nodes_revised=int(r.shared_AOP_operational_node_count),operational_nodes_prior_detail=int(z.shared_operational_node_count),all_three_dimensions_match=bool(int(r.shared_ChEMBL_target_count)==int(z.direct_target_overlap_count) and int(r.shared_STRING_network_count)==int(z.network_mediated_overlap_count) and int(r.shared_AOP_operational_node_count)==int(z.shared_operational_node_count))))
save(pd.DataFrame(validation),'pairwise_revised_reconciliation.csv')

# Figures: source modalities and query routes are separated; no arrows imply causal drug-to-AO evidence.
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9})
fig,ax=plt.subplots(figsize=(15,8)); ax.axis('off'); ax.set_xlim(0,15);ax.set_ylim(0,9)
boxes=[(0.35,6.0,2.2,1.0,'PubChem\nchemical identity / CID','#e2e8f0'),(3.3,7.2,2.6,1.0,'ChEMBL\ndrug-target\nactivity records','#bfdbfe'),(3.3,5.8,2.6,1.0,'BindingDB\nexperimental affinity\nlookup','#dbeafe'),(3.3,4.4,2.6,1.0,'iLINCS\nperturbation\nexpression','#e9d5ff'),(3.3,3.0,2.6,1.0,'CTD / trials / ClinPGx\nassociation / context','#dcfce7'),(7.0,6.5,2.5,1.0,'STRING\nprotein-protein network','#fed7aa'),(7.0,4.7,2.5,1.0,'Operational node\nproject gene mapping','#fef3c7'),(11.0,5.4,2.8,1.2,'AOP-Wiki\nMIE / KE / KER / AO 341','#fecaca')]
for x,y,w,h,label,color in boxes:
 ax.add_patch(plt.Rectangle((x,y),w,h,facecolor=color,edgecolor='#334155',lw=1.2));ax.text(x+w/2,y+h/2,label,ha='center',va='center',fontsize=8.5)
def arrow(x1,y1,x2,y2,color,style='-'):
 ax.annotate('',xy=(x2,y2),xytext=(x1,y1),arrowprops=dict(arrowstyle='->',color=color,lw=1.6,linestyle=style))
arrow(2.55,6.7,3.3,7.65,'#2563eb');arrow(2.55,6.5,3.3,6.3,'#2563eb','--');arrow(2.55,6.25,3.3,4.9,'#7e22ce','--');arrow(2.55,6.1,3.3,3.5,'#16a34a','--')
arrow(5.9,7.7,7.0,7.0,'#c2410c');arrow(5.9,7.4,7.0,5.4,'#2563eb');arrow(5.9,4.9,7.0,5.1,'#7e22ce','--')
arrow(9.5,5.2,11.0,5.9,'#475569','--');arrow(9.5,5.0,11.0,5.7,'#475569','--')


fig.suptitle('Database evidence types and connection boundaries (revised)',fontsize=15,fontweight='bold');fig.savefig(FIG/'fig_database_evidence_revised.png',dpi=220,bbox_inches='tight');plt.close(fig)

# Pair figure has explicit separate scales for target, PPI, expression and mapped-node overlaps.
fig,axs=plt.subplots(2,2,figsize=(15,9))
short={'Diazepam':'Diaz','Phencyclidine (PCP)':'PCP','Haloperidol':'Halo','Fluoxetine':'Fluo','Ketamine':'Keta'}
labels=[f"{short[r.drug_a]}–{short[r.drug_b]}" for r in pairdf.itertuples()]; x=range(len(pairdf))
for ax,col,title,color in [(axs[0,0],'shared_ChEMBL_target_count','Shared ChEMBL target genes','#2563eb'),(axs[0,1],'shared_STRING_network_count','Shared STRING-associated genes','#c2410c'),(axs[1,0],'shared_iLINCS_expression_gene_count','Shared iLINCS expression-associated genes','#7e22ce'),(axs[1,1],'shared_AOP_operational_node_count','Shared operational node labels','#64748b')]:
 ax.bar(list(x),pairdf[col].astype(int),color=color);ax.set_title(title);ax.set_xticks(list(x),labels,rotation=35,ha='right',fontsize=8);ax.set_ylabel('Overlapping symbols/labels')
 for i,v in enumerate(pairdf[col].astype(int)): ax.text(i,v+.1,str(v),ha='center',fontsize=7)
fig.suptitle('Ten drug pairs: distinct overlap dimensions (not combination effect)',fontsize=15,fontweight='bold')
fig.subplots_adjust(bottom=.35,hspace=.58,wspace=.16)

fig.savefig(FIG/'fig_pair_evidence_revised.png',dpi=220,bbox_inches='tight');plt.close(fig)

# Revised Stage-2 schematic separates AOP12/13 antagonism and AOP48 agonism.
fig,ax=plt.subplots(figsize=(14,7));ax.axis('off');ax.set_xlim(0,14);ax.set_ylim(0,8)
def node(x,y,text,fc):
 ax.add_patch(plt.Rectangle((x,y),2.4,.85,facecolor=fc,edgecolor='#334155',lw=1.2));ax.text(x+1.2,y+.425,text,ha='center',va='center',fontsize=9)
def edge(x1,y1,x2,y2,color='#475569'):
 ax.annotate('',xy=(x2,y2),xytext=(x1,y1),arrowprops=dict(arrowstyle='->',lw=1.8,color=color))
ax.text(.6,7.2,'AOP 12/13: antagonist branch',fontsize=12,fontweight='bold',color='#1d4ed8')
node(.5,5.8,'Antagonist binding\n(MIE)','#dbeafe');node(3.8,5.8,'NMDAR inhibition\n(KE)','#dbeafe');node(7.1,5.8,'Decreased Ca²⁺ influx\n(KE)','#dbeafe');edge(2.9,6.2,3.8,6.2);edge(6.2,6.2,7.1,6.2)
ax.text(.6,5.15,'AOP 48: agonist branch',fontsize=12,fontweight='bold',color='#b45309')
node(.5,3.8,'Agonist binding\n(MIE)','#ffedd5');node(3.8,3.8,'NMDAR overactivation\n(KE)','#ffedd5');node(7.1,3.8,'Ca²⁺ overload\n(KE)','#ffedd5');node(10.4,3.8,'Cell injury / death\n(KE)','#fee2e2');edge(2.9,4.2,3.8,4.2,'#b45309');edge(6.2,4.2,7.1,4.2,'#b45309');edge(9.5,4.2,10.4,4.2,'#b45309')
ax.text(.6,3.05,'AOP 17: oxidative-stress branch (separate mechanism; not an NMDAR direction)',fontsize=11,fontweight='bold',color='#15803d')
node(.5,1.7,'Reduced antioxidant\nprotection','#dcfce7');node(3.8,1.7,'Oxidative stress\n(KE)','#dcfce7');edge(2.9,2.1,3.8,2.1,'#15803d')



fig.suptitle('AOP direction and evidence-tier sensitivity (revised schematic)',fontsize=15,fontweight='bold')
fig.savefig(FIG/'fig_stage2_aop_network_revised.png',dpi=220,bbox_inches='tight');plt.close(fig)

# Revised Stage-1 candidate plot keeps INCB rank separate from comparator roles.
top=rd('experiment/stage1_top_incb_candidates.csv').head(10)
pcp_rank=rd('experiment/stage1_top_incb_candidates.csv').query("compound_name.str.upper() == 'PHENCYCLIDINE'",engine='python')
stage1_plot=pd.concat([top,pcp_rank],ignore_index=True).drop_duplicates('compound_name')
counts=C.source_database.value_counts().reindex(['ChEMBL','STRING','iLINCS LIB_5'],fill_value=0)
fig,axs=plt.subplots(1,2,figsize=(14,6))
colors=['#2563eb','#c2410c','#7e22ce']
axs[0].bar(counts.index,counts.values,color=colors)
axs[0].set_title('Stage 1 claims by evidence type');axs[0].set_ylabel('Claim rows (not independent experiments)')
for i,v in enumerate(counts.values):axs[0].text(i,v+100,f'{v:,}',ha='center')
axs[0].tick_params(axis='x',rotation=15)
barcolors=['#b91c1c' if str(x).upper()=='DIAZEPAM' else '#0f766e' if str(x).upper()=='PHENCYCLIDINE' else '#64748b' for x in stage1_plot.compound_name]
axs[1].barh(range(len(stage1_plot)),stage1_plot.linked_core_nodes.astype(int),color=barcolors)
axs[1].set_yticks(range(len(stage1_plot)),[str(x).title() for x in stage1_plot.compound_name],fontsize=8);axs[1].invert_yaxis();axs[1].set_xlabel('Distinct primary-evidence operational nodes');axs[1].set_title('INCB screen and selected mechanistic candidate')
for i,r in stage1_plot.reset_index(drop=True).iterrows():axs[1].text(int(r.linked_core_nodes)+.05,i,f"rank {int(r['rank'])}",va='center',fontsize=7)
fig.suptitle('Stage 1 screening: evidence modalities and INCB candidates (revised)',fontsize=15,fontweight='bold')

fig.savefig(FIG/'fig_stage1_screening_revised.png',dpi=220,bbox_inches='tight');plt.close(fig)

# Psychiatric auxiliary figure: CTD evidence classes and registration counts kept distinct.
drug_order=['Diazepam','Phencyclidine (PCP)','Haloperidol','Fluoxetine','Ketamine']
fig,axs=plt.subplots(1,2,figsize=(14,6))
ctd_by=[]; trial_by=[]
for drug in drug_order:
    q=ctd[ctd.drug==drug]
    ctd_by.append((int(q.direct_evidence.astype(str).str.strip().ne('').sum()),int(q.inference_gene_symbols.astype(str).str.strip().ne('').sum())))
    tq=vt[vt.drug==drug]
    trial_by.append((len(tq),tq.trial_nct_id.nunique()))
xx=range(len(drug_order));width=.37
axs[0].bar([x-width/2 for x in xx],[z[0] for z in ctd_by],width,label='Curated direct-text field',color='#2563eb')
axs[0].bar([x+width/2 for x in xx],[z[1] for z in ctd_by],width,label='Inference-gene field',color='#f59e0b')
axs[0].set_xticks(list(xx),drug_order,rotation=35,ha='right',fontsize=8);axs[0].set_title('CTD disease associations by field');axs[0].set_ylabel('Rows');axs[0].legend(fontsize=8)
axs[1].bar([x-width/2 for x in xx],[z[0] for z in trial_by],width,label='Query rows',color='#64748b')
axs[1].bar([x+width/2 for x in xx],[z[1] for z in trial_by],width,label='Unique NCT within drug',color='#10b981')
axs[1].set_xticks(list(xx),drug_order,rotation=35,ha='right',fontsize=8);axs[1].set_title('ClinicalTrials.gov registrations');axs[1].set_ylabel('Rows / unique NCT');axs[1].legend(fontsize=8)
fig.suptitle('Psychiatric and clinical-trial context (revised; not efficacy/causality)',fontsize=14,fontweight='bold')
fig.subplots_adjust(bottom=.27,wspace=.18)

fig.savefig(FIG/'fig_psychiatric_trials_revised.png',dpi=220,bbox_inches='tight');plt.close(fig)

# Pharmacogenomic annotation coverage, not patient-specific genotype.
pgx_order=drug_order
anncounts=[];nomcounts=[]
for drug in pgx_order:
    q=PGX[PGX.drug==drug]
    anncounts.append(int(q.clinical_annotation_id.astype(str).str.strip().ne('').sum()))
    nomcounts.append(int(q.clinical_annotation_id.astype(str).str.strip().eq('').sum()))
fig,ax=plt.subplots(figsize=(10,5.5),constrained_layout=True)
ax.bar(range(5),anncounts,label='Annotation-bearing rows',color='#2563eb')
ax.bar(range(5),nomcounts,bottom=anncounts,label='Query-scope no-match rows',color='#cbd5e1')
ax.set_xticks(range(5),pgx_order,rotation=25,ha='right');ax.set_ylabel('Rows');ax.set_title('ClinPGx lookup coverage (revised)');ax.legend()

fig.savefig(FIG/'fig_clinpgx_revised.png',dpi=220,bbox_inches='tight');plt.close(fig)

# SHA-256 inventory of this revised submission bundle (does not include itself).
manifest=[]
for f in sorted(list(OUT.glob('*.csv'))+[FIG/n for n in ['fig_database_evidence_revised.png','fig_pair_evidence_revised.png','fig_stage2_aop_network_revised.png','fig_stage1_screening_revised.png','fig_psychiatric_trials_revised.png','fig_clinpgx_revised.png']]):
    manifest.append(dict(path=str(f.relative_to(ROOT)),bytes=f.stat().st_size,sha256=hashlib.sha256(f.read_bytes()).hexdigest()))
pd.DataFrame(manifest).to_csv(OUT/'revised_bundle_sha256.csv',index=False,encoding='utf-8-sig')

print(f"revised pairs={len(pairdf)}; all_pair_reconciliations={sum(validation_row['all_three_dimensions_match'] for validation_row in validation)}; trial rows/NCT/pairs={len(tr)}/{vt.trial_nct_id.nunique()}/{vt[['drug','trial_nct_id']].drop_duplicates().shape[0]}; aop={aopdf[['aop_id','current_high_KER_rows','all_evidence_path_count','high_only_path_count']].to_dict('records')}")
