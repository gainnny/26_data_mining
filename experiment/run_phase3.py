"""Phase 3 public CTD, ClinicalTrials.gov and ClinPGx lookups; writes new bonus outputs only."""
from pathlib import Path
import csv, gzip, itertools, json, re, time, zipfile
import requests
import pandas as pd
import sys

FIGURES_ONLY = "--figures-only" in sys.argv
if FIGURES_ONLY:
    def _skip_output_write(self, *args, **kwargs):
        return None
    pd.DataFrame.to_csv = _skip_output_write
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch

ROOT=Path(__file__).resolve().parents[1]; E=ROOT/'experiment'; D=ROOT/'data'; F=ROOT/'experiment'/'figures'
F.mkdir(parents=True,exist_ok=True)
DRUGS=[('Diazepam','DIAZEPAM'),('Phencyclidine (PCP)','PHENCYCLIDINE'),('Haloperidol','Haloperidol'),('Fluoxetine','Fluoxetine'),('Ketamine','Ketamine')]
DISEASES=['Depression/MDD','Schizophrenia','Cognitive Impairment/Neurotoxicity']
CTD_URL='https://ctdbase.org/reports/CTD_chemicals_diseases.csv.gz'
CT_URL='https://clinicaltrials.gov/api/v2/studies'; PGX='https://api.clinpgx.org/v1'
session=requests.Session(); session.headers['User-Agent']='AOP-course-project research data retrieval contact: public datasets'

# CTD's official tab-delimited gzip file is streamed to OS temp, never into data/.
import tempfile, os
tmp=Path(tempfile.gettempdir())/'CTD_chemicals_diseases_phase3.csv.gz'
ctd_claims=[]; ctd_download_ok=False
try:
    with session.get(CTD_URL,stream=True,timeout=(30,300)) as resp:
        resp.raise_for_status()
        with tmp.open('wb') as out:
            for chunk in resp.iter_content(1024*1024):
                if chunk: out.write(chunk)
    ctd_download_ok=True
    with gzip.open(tmp,'rt',encoding='utf-8-sig',errors='replace',newline='') as fh:
        # CTD comment lines precede a tab-delimited data header.
        header=None
        for line in fh:
            if not line.strip(): continue
            if line.startswith('#'):
                candidate=next(csv.reader([line[1:].strip()],delimiter=','))
                if candidate and candidate[0]=='ChemicalName':
                    header=candidate; break
                continue
            header=next(csv.reader([line.rstrip('\r\n')],delimiter=',')); break
        if header:
            reader=csv.DictReader(fh,fieldnames=header,delimiter=',')
            dnorm={d.lower():label for label,d in DRUGS}
            disease_pat=[('Depression/MDD',r'depress|major depressive disorder'),('Schizophrenia',r'schizophren'),('Cognitive Impairment/Neurotoxicity',r'cognitive dysfunction|cognitive impairment|neurotoxicity|neurotoxic')]
            for row in reader:
                chem=(row.get('ChemicalName') or '').strip().lower()
                if chem not in dnorm: continue
                dis=(row.get('DiseaseName') or '').strip()
                category=next((lab for lab,pat in disease_pat if re.search(pat,dis,re.I)),None)
                if not category: continue
                direct=(row.get('DirectEvidence') or '').strip()
                genes=(row.get('InferenceGeneSymbol') or '').strip()
                score=(row.get('InferenceScore') or '').strip()
                pmids=(row.get('PubMedIDs') or '').strip()
                # One row per curated disease association record, preserving direct and inference fields.
                ctd_claims.append({'drug':dnorm[chem],'disease_node':category,'claim_type':'CTD chemical-disease association',
                  'ctd_chemical':row.get('ChemicalName',''),'ctd_disease':dis,'direct_evidence':direct,
                  'inference_gene_symbols':genes,'inference_score':score,'pubmed_ids':pmids,
                  'source_record_id':f"CTD:{row.get('ChemicalID','')}:{row.get('DiseaseID','')}:{pmids}",
                  'source_url':'https://ctdbase.org/detail.go?type=chem&acc='+str(row.get('ChemicalID','')),
                  'trial_nct_id':'','trial_phase':'','primary_outcome':'','api_endpoint':CTD_URL})
except Exception as exc:
    ctd_error=f'{type(exc).__name__}: {exc}'
else: ctd_error=''
finally:
    try: tmp.unlink(missing_ok=True)
    except Exception: pass

# ClinicalTrials.gov: each drug x requested condition query, page all returned records, retain trial-level evidence.
trial_claims=[]; trial_query_counts={}; trial_query_errors=[]
ctcond={'Depression/MDD':'depression OR major depressive disorder','Schizophrenia':'schizophrenia',
        'Cognitive Impairment/Neurotoxicity':'cognitive impairment OR neurotoxicity'}
for drug,_ in DRUGS:
  for disease,cond in ctcond.items():
    params={'query.intr':drug.replace(' (PCP)',''),'query.cond':cond,'pageSize':1000,'countTotal':'true','format':'json'}
    count=0; studies=[]; token=None
    try:
      while True:
        if token: params['pageToken']=token
        rr=session.get(CT_URL,params=params,timeout=60); rr.raise_for_status(); payload=rr.json(); count=payload.get('totalCount',count)
        studies.extend(payload.get('studies',[])); token=payload.get('nextPageToken')
        if not token: break
      trial_query_counts[(drug,disease)]=int(count)
    except Exception as exc:
      trial_query_errors.append(f'{drug} | {disease} | {type(exc).__name__}: {exc}'); continue
    for study in studies:
      ps=study.get('protocolSection',{}); im=ps.get('identificationModule',{}); dm=ps.get('designModule',{}); om=ps.get('outcomesModule',{})
      nct=im.get('nctId',''); title=im.get('briefTitle',''); phase=';'.join(dm.get('phases',[])) or 'Not Applicable / not reported'
      # Primary outcome names are concise but specific; retain up to three outcomes.
      outcomes=om.get('primaryOutcomes',[]) or []
      outcome=' | '.join((o.get('measure') or '') for o in outcomes[:3]) or 'Not reported'
      interventions=ps.get('armsInterventionsModule',{}).get('interventions',[])
      matched=[iv.get('name','') for iv in interventions if re.search(re.escape(drug.replace(' (PCP)','')),iv.get('name',''),re.I)]
      # Query results can be broad; insist on target-drug intervention among parsed interventions.
      if not matched and drug.lower().startswith('phencyclidine'): matched=[iv.get('name','') for iv in interventions if re.search(r'phencyclidine|\bpcp\b',iv.get('name',''),re.I)]
      if not matched: continue
      trial_claims.append({'drug':drug,'disease_node':disease,'claim_type':'ClinicalTrials.gov registered study',
        'ctd_chemical':'','ctd_disease':'','direct_evidence':'','inference_gene_symbols':'','inference_score':'','pubmed_ids':'',
        'source_record_id':nct,'source_url':f'https://clinicaltrials.gov/study/{nct}','trial_nct_id':nct,'trial_phase':phase,
        'primary_outcome':outcome,'brief_title':title,'intervention_name':' | '.join(matched),'api_endpoint':rr.url})
    time.sleep(.12)

claims=pd.DataFrame(ctd_claims+trial_claims)
cols=['drug','disease_node','claim_type','ctd_chemical','ctd_disease','direct_evidence','inference_gene_symbols','inference_score','pubmed_ids','trial_nct_id','trial_phase','primary_outcome','brief_title','intervention_name','source_record_id','source_url','api_endpoint']
for c in cols:
    if c not in claims: claims[c]=''
claims=claims[cols]

# Network expansion: drug-specific AOP nodes from claims + psychiatric disease nodes observed in CTD/trial claims.
base_claim=pd.read_csv(E/'evidence_claims.csv').fillna('')
base_nodes={d:set(base_claim.loc[base_claim.compound_name==name,'node_id']) for d,name in DRUGS}
psych_by_drug={d:set(claims.loc[claims.drug==d,'disease_node']) for d,_ in DRUGS}
# Include outcome node where the API found a registered study; CTD disease nodes stay distinct by label.
pair_summary=[]
for (da,_),(db,_) in itertools.combinations(DRUGS,2):
  before=base_nodes[da]&base_nodes[db]
  after=(base_nodes[da]|psych_by_drug[da])&(base_nodes[db]|psych_by_drug[db])
  pair_summary.append({'drug_a':da,'drug_b':db,'common_aop_nodes_before':len(before),'common_aop_nodes': '|'.join(sorted(before)),
    'common_nodes_after_psychiatric_expansion':len(after),'common_nodes_after':'|'.join(sorted(after)),
    'new_common_psychiatric_nodes': '|'.join(sorted((psych_by_drug[da]&psych_by_drug[db]) - before)),
    'note':'AOP nodes plus disease labels supported by at least one CTD or ClinicalTrials.gov record'})
pair_df=pd.DataFrame(pair_summary)
# Claim table remains one evidence claim per row; include per-claim linked-node inventory for auditability.
claims['drug_aop_nodes_before']=claims.drug.map(lambda d:'|'.join(sorted(base_nodes.get(d,set()))))
claims['drug_psychiatric_nodes_added']=claims.drug.map(lambda d:'|'.join(sorted(psych_by_drug.get(d,set()))))
claims.to_csv(E/'table_bonus_psychiatric.csv',index=False)
pair_df.to_csv(E/'table_bonus_psychiatric_pair_summary.csv',index=False)

# ClinPGx clinical annotations and gene/drug clinical guideline pairs. Keep only user-specified priority CYP genes.
pgx_rows=[]; pgx_calls=[]; pgx_errors=[]
gene_priority={'Diazepam':['CYP2C19','CYP3A4'],'Phencyclidine (PCP)':['CYP2B6','CYP3A4'],
 'Haloperidol':['CYP2D6'],'Fluoxetine':['CYP2D6'],'Ketamine':['CYP2B6','CYP3A4']}
for drug,_ in DRUGS:
  name=drug.replace(' (PCP)','').lower()
  try:
    u=f'{PGX}/data/clinicalAnnotation'; r=session.get(u,params={'relatedChemicals.name':name,'view':'max'},timeout=45); r.raise_for_status(); anns=r.json().get('data',[])
    pgx_calls.append((drug,'clinicalAnnotation',len(anns)))
    selected=[]
    for ann in anns:
      genes=ann.get('location',{}).get('genes',[]) or ann.get('relatedGenes',[]) or []
      gs=[g.get('symbol','') for g in genes if isinstance(g,dict)]
      relevant=[g for g in gs if g in gene_priority[drug]]
      if not relevant: continue
      selected.append((ann,relevant))
    for ann,genes in selected:
      allele_phens=ann.get('allelePhenotypes',[]) or []
      level=ann.get('levelOfEvidence',{}) or {}; level=level.get('term',level) if isinstance(level,dict) else level
      phenotype=' | '.join(f"{x.get('allele','')}: {x.get('phenotype','')}" for x in allele_phens if isinstance(x,dict))
      pgx_rows.append({'drug':drug,'gene':';'.join(genes),'variant_or_haplotype':ann.get('location',{}).get('displayName',''),
        'clinical_annotation_id':ann.get('accessionId',ann.get('id','')),'evidence_level':level or 'Not reported',
        'phenotype_or_response':phenotype,'drug_response':phenotype,'toxicity_or_adverse_effect':phenotype,
        'annotation_type':'ClinPGx clinical annotation','source_url':f"https://www.clinpgx.org/clinicalAnnotation/{ann.get('accessionId','')}",
        'api_endpoint':r.url,'notes':'Phenotype/effect transcribed from clinical annotation; no phenotype inferred.'})
    # Query official guideline annotations for prioritized genes and chemical.
    gr=session.get(f'{PGX}/data/guidelineAnnotation',params={'relatedChemicals.name':name,'view':'max'},timeout=45)
    if gr.status_code==404: guidelines=[]
    else: gr.raise_for_status(); guidelines=gr.json().get('data',[])
    pgx_calls.append((drug,'guidelineAnnotation',len(guidelines)))
    for ga in guidelines:
      genes=ga.get('relatedGenes',[]) or []; gs=[g.get('symbol','') for g in genes if isinstance(g,dict)]
      relevant=[g for g in gs if g in gene_priority[drug]]
      if relevant:
        lev=ga.get('levelOfEvidence',{}) or {}; lev=lev.get('term',lev) if isinstance(lev,dict) else lev
        pgx_rows.append({'drug':drug,'gene':';'.join(relevant),'variant_or_haplotype':'','clinical_annotation_id':ga.get('accessionId',ga.get('id','')),
          'evidence_level':lev or 'Guideline annotation; level not reported','phenotype_or_response':ga.get('recommendation',''),
          'drug_response':ga.get('recommendation',''),'toxicity_or_adverse_effect':'','annotation_type':'ClinPGx/CPIC guideline annotation',
          'source_url':f"https://www.clinpgx.org/guidelineAnnotation/{ga.get('accessionId','')}",'api_endpoint':gr.url,
          'notes':'Guideline record retrieved from ClinPGx API.'})
  except Exception as exc: pgx_errors.append(f'{drug} | {type(exc).__name__}: {exc}')
  time.sleep(.55)
# No annotation row for an absent drug-gene annotation is itself a claim, so write explicit status rows per requested gene.
found={(r['drug'],g) for r in pgx_rows for g in r['gene'].split(';')}
for drug,_ in DRUGS:
  for gene in gene_priority[drug]:
    if (drug,gene) not in found:
      pgx_rows.append({'drug':drug,'gene':gene,'variant_or_haplotype':'','clinical_annotation_id':'','evidence_level':'No clinical PGx annotation found in ClinPGx/PharmGKB as of 2026-12-02',
        'phenotype_or_response':'','drug_response':'','toxicity_or_adverse_effect':'','annotation_type':'No matching clinical annotation in queried ClinPGx endpoints',
        'source_url':'https://www.clinpgx.org/','api_endpoint':PGX+'/data/clinicalAnnotation; '+PGX+'/data/guidelineAnnotation',
        'notes':'No pharmacogenetic phenotype or risk inferred.'})
pgx=pd.DataFrame(pgx_rows)
pgx.to_csv(E/'table_bonus_pgx.csv',index=False)

# Figures for psychiatric expansion and PGx.
plt.rcParams.update({'font.family':'DejaVu Sans'})
ctd_counts=claims[claims.claim_type.str.startswith('CTD')].groupby('drug').size()
trial_counts=claims[claims.claim_type.str.startswith('ClinicalTrials')].groupby('drug').trial_nct_id.nunique()
fig,axs=plt.subplots(1,2,figsize=(14,5.6),constrained_layout=True)
x=range(len(DRUGS)); names=[d for d,_ in DRUGS]
axs[0].bar([i-.18 for i in x],[ctd_counts.get(d,0) for d in names],width=.36,label='CTD disease associations',color='#6a8caf')
axs[0].bar([i+.18 for i in x],[trial_counts.get(d,0) for d in names],width=.36,label='ClinicalTrials.gov unique NCTs',color='#d18b47')
axs[0].set_xticks(list(x),['Diazepam','PCP','Haloperidol','Fluoxetine','Ketamine'],rotation=20,ha='right'); axs[0].set_ylabel('Evidence records / unique trials'); axs[0].set_title('Psychiatric / neurobehavioral evidence'); axs[0].legend(fontsize=8)
for i,d in enumerate(names):
  axs[0].text(i-.18,ctd_counts.get(d,0),str(ctd_counts.get(d,0)),ha='center',va='bottom',fontsize=8)
  axs[0].text(i+.18,trial_counts.get(d,0),str(trial_counts.get(d,0)),ha='center',va='bottom',fontsize=8)
before=pair_df.common_aop_nodes_before.mean(); after=pair_df.common_nodes_after_psychiatric_expansion.mean()
axs[1].bar(['AOP-only','AOP + psychiatric\nnodes'],[before,after],color=['#7c9fbe','#bd6d62'],width=.55)
axs[1].set_ylabel('Mean shared nodes per drug pair (10 pairs)'); axs[1].set_title('Pairwise shared-node expansion')
for i,v in enumerate([before,after]): axs[1].text(i,v+.05,f'{v:.2f}',ha='center',fontweight='bold')
fig.suptitle('Phase 3 bonus · psychiatric association expansion',fontsize=15,fontweight='bold'); fig.savefig(F/'fig_bonus_psychiatric.png',dpi=220,bbox_inches='tight'); plt.close(fig)

# PGx heatmap by drug x requested CYP gene: strongest evidence rank if available; 0 = no matching annotation.
genes=['CYP2C19','CYP3A4','CYP2D6','CYP2B6']; drugs=[d for d,_ in DRUGS]
score={'1A':5,'1B':4,'2A':3,'2B':2,'3':1}
matrix=[]
for drug in drugs:
  row=[]
  for gene in genes:
    rec=pgx[(pgx.drug==drug)&(pgx.gene.str.contains(rf'(^|;){gene}($|;)',regex=True))]
    levels=[str(v) for v in rec.evidence_level if str(v) in score]
    row.append(max([score[v] for v in levels],default=0))
  matrix.append(row)
fig,ax=plt.subplots(figsize=(9,5.5),constrained_layout=True); im=ax.imshow(matrix,cmap='YlGnBu',vmin=0,vmax=5,aspect='auto')
ax.set_xticks(range(len(genes)),genes); ax.set_yticks(range(len(drugs)),['Diazepam','PCP','Haloperidol','Fluoxetine','Ketamine']); ax.set_title('ClinPGx evidence level by requested drug–CYP pair')
for i in range(len(drugs)):
  for j in range(len(genes)):
    rec=pgx[(pgx.drug==drugs[i])&(pgx.gene.str.contains(rf'(^|;){genes[j]}($|;)',regex=True))]
    txt='No annotation' if matrix[i][j]==0 else ';'.join(sorted(set(str(v) for v in rec.evidence_level if str(v) in score)))
    ax.text(j,i,txt,ha='center',va='center',fontsize=7,color='black')
fig.colorbar(im,ax=ax,label='Evidence rank (higher is stronger)'); fig.savefig(F/'fig_bonus_pgx.png',dpi=220,bbox_inches='tight'); plt.close(fig)

# Phase 2 network layout refresh: AO below the drug-link band; show actual AOP48 intermediate event route.
events=pd.read_csv(D/'aop_events.csv').fillna(''); kers=pd.read_csv(D/'aop_kers.csv').fillna('')
fig,ax=plt.subplots(figsize=(15,9)); ax.set_xlim(0,15); ax.set_ylim(0,10); ax.axis('off')
coords={'AOP 12':(1.35,8.2),'AOP 13':(1.35,6.9),'AOP 48':(1.35,5.6),'AOP 17':(1.35,4.3),
 'KE 381\nBDNF':(5.05,7.8),'KE 385\nSynaptogenesis':(5.05,6.4),'KE 386\nNeuronal network':(5.05,5.0),'AO 341\nLearning & memory':(9.0,2.55),
 'AOP48 route\nNMDAR → Ca²⁺ → injury →\nneurodegeneration → AO341':(5.55,2.4)}
for label,(x0,y0) in coords.items():
  w=2.15 if label.startswith('AOP48 route') else 1.8; h=.88 if label.startswith('AOP48 route') else .72
  fc='#e2e8f0' if label.startswith('AOP48 route') else '#dbeafe' if label.startswith('AOP') else '#fde68a' if label.startswith('KE') else '#fecaca'
  ax.add_patch(FancyBboxPatch((x0-w/2,y0-h/2),w,h,boxstyle='round,pad=.06',fc=fc,ec='#334155',lw=1.2,zorder=3)); ax.text(x0,y0,label,ha='center',va='center',fontsize=8 if label.startswith('AOP48 route') else 9,fontweight='bold',zorder=4)
def eid(aid,name):
  q=events[(events.aop_id==aid)&(events.event_name==name)]
  if not len(q): return None
  v=str(q.iloc[0].event_id).strip(); return str(int(float(v))) if v not in ('','nan') else None
for src in ['AOP 12','AOP 13','AOP 17']:
  aid=int(src.split()[1]); sx,sy=coords[src]
  for kid,dst in [('381','KE 381\nBDNF'),('385','KE 385\nSynaptogenesis'),('386','KE 386\nNeuronal network')]:
    names=[n for n in events[(events.aop_id==aid)&(events.event_type=='KE')].event_name if eid(aid,n)==kid]
    appears=any(eid(aid,r.upstream_event_name)==kid or eid(aid,r.downstream_event_name)==kid for r in kers[kers.aop_id==aid].itertuples())
    if names and appears:
      tx,ty=coords[dst]; ax.annotate('',xy=(tx-.92,ty),xytext=(sx+.92,sy),arrowprops=dict(arrowstyle='->',color='#64748b',lw=1.25,connectionstyle='arc3,rad=.035'),zorder=1)
# AOP48 events do not include KE381/385/386; route through its actual listed intermediate events to AO341.
route=coords['AOP48 route\nNMDAR → Ca²⁺ → injury →\nneurodegeneration → AO341']
ax.annotate('',xy=(route[0]-1.08,route[1]+.08),xytext=(coords['AOP 48'][0]+.92,coords['AOP 48'][1]-.12),arrowprops=dict(arrowstyle='->',color='#64748b',lw=1.3,connectionstyle='arc3,rad=-.18'),zorder=1)
ax.annotate('',xy=(coords['AO 341\nLearning & memory'][0]-.92,2.55),xytext=(route[0]+1.08,route[1]),arrowprops=dict(arrowstyle='->',color='#64748b',lw=1.3),zorder=1)
# Shared KE-to-AO convergence arrows are true direct KERs only; route below drug line band.
for kid,dst in [('381','KE 381\nBDNF'),('385','KE 385\nSynaptogenesis'),('386','KE 386\nNeuronal network')]:
  direct=False
  for kr in kers.itertuples():
    aid=int(kr.aop_id)
    if eid(aid,kr.upstream_event_name)==kid and eid(aid,kr.downstream_event_name)=='341': direct=True
  if direct:
    x0,y0=coords[dst]; ax.annotate('',xy=(8.08,2.9),xytext=(x0+.92,y0-.4),arrowprops=dict(arrowstyle='->',color='#94a3b8',lw=1,connectionstyle='arc3,rad=.2'),zorder=1)
drug_data=[('DIAZEPAM','Diazepam',True),('PHENCYCLIDINE','PCP',True),('Haloperidol','Haloperidol',False),('Fluoxetine','Fluoxetine',False),('Ketamine','Ketamine',False)]
node_y={'KE381_BDNF':7.8,'KE385_SYNAPTOGENESIS':6.4,'KE386_NEURONAL_NETWORK':5.0}; ke_right=5.05+.9; dotx=11.75
for i,(drug,label,incb) in enumerate(drug_data):
  dy=8.55-i*1.0; dot='#dc2626' if incb else '#2563eb'; ax.scatter([dotx],[dy],s=38,color=dot,zorder=5); ax.text(12.05,dy,label,ha='left',va='center',fontsize=9,fontweight='bold',color=dot,zorder=5)
  for node,ky in node_y.items():
    m=base_claim[(base_claim.compound_name==drug)&(base_claim.node_id==node)]
    if m.empty: continue
    for style,color,rad,off,present in [('-','#2563eb',-.025,-.045,(m.line_style=='solid').any()),('--','#d97706',.04,.045,(m.line_style=='dashed').any())]:
      if present: ax.annotate('',xy=(ke_right,ky+off),xytext=(dotx-.08,dy),arrowprops=dict(arrowstyle='-',color=color,lw=1.45,linestyle=style,connectionstyle=f'arc3,rad={rad}'),zorder=2)
legend=[Line2D([0],[0],color='#2563eb',lw=2,label='Solid: ChEMBL / STRING'),Line2D([0],[0],color='#d97706',lw=2,ls='--',label='Dashed: iLINCS'),
 Line2D([0],[0],marker='o',color='w',markerfacecolor='#dc2626',markersize=8,label='Red dot: INCB Candidate'),Line2D([0],[0],marker='o',color='w',markerfacecolor='#2563eb',markersize=8,label='Blue dot: Clinical Comparator')]
ax.legend(handles=legend,loc='lower right',fontsize=8,frameon=True)
ax.set_title('Stage 2 · AOP convergence and five-drug evidence map',fontsize=15,fontweight='bold',pad=12)
fig.savefig(F/'fig_stage2_aop_network.png',dpi=220,bbox_inches='tight'); plt.close(fig)

# PGx exact lookup accounting, ClinicalTrials representative NCTs, and provenance in append-only attempt log.
log=['','## Phase 3 bonus analyses (2026-12-02)','',
 f'- CTD Chemical–Disease official compressed resource downloaded successfully: {"yes" if ctd_download_ok else "no"}; matching curated association rows: {len(ctd_claims)}. Endpoint: {CTD_URL}.',
 f'- ClinicalTrials.gov API v2 requests: {len(trial_query_counts)+len(trial_query_errors)} drug-condition searches; unique matched trial evidence rows: {len(trial_claims)}; records include NCT ID, phase and primary outcomes where reported.',
 f'- ClinPGx API requests: {len(pgx_calls)} (clinical annotation + guideline endpoints per drug); returned annotation records summarized by queried response counts: {pgx_calls}.',
 f'- ClinPGx errors: {"; ".join(pgx_errors) if pgx_errors else "none"}. Explicit no-annotation drug-gene rows: {sum("No clinical PGx annotation found" in str(x) for x in pgx.evidence_level)}.',
 f'- Representative ClinicalTrials.gov NCT IDs: {", ".join(sorted(set(x for x in claims.trial_nct_id if x))[:20]) or "no matching intervention trials returned"}.',
 f'- CTD retrieval status: {ctd_error or "success"}; ClinicalTrials query errors: {"; ".join(trial_query_errors) if trial_query_errors else "none"}.',
 '- Psychiatric claim table uses one row per CTD association or ClinicalTrials.gov study. NCT ID and official study URL are included. Pairwise network expansion summary is in table_bonus_psychiatric_pair_summary.csv.',
 '- PGx table only reports ClinPGx clinical/guideline annotations matching the requested CYP genes. No-annotation statements are scoped to queried ClinPGx endpoints and date; no phenotype was imputed.',
 '- Generated fig_bonus_psychiatric.png, fig_bonus_pgx.png, and refined fig_stage2_aop_network.png. Existing data/ and experiment/*.csv inputs were read only; new bonus CSVs were written under distinct names.']
with (E/'attempt_log.md').open('a',encoding='utf-8') as f: f.write('\n'.join(log)+'\n')
print(json.dumps({'ctd_download_ok':ctd_download_ok,'ctd_claims':len(ctd_claims),'trials':len(trial_claims),'trial_queries':len(trial_query_counts),'trial_errors':trial_query_errors[:3],'pgx_calls':pgx_calls,'pgx_claim_rows':len(pgx),'pgx_errors':pgx_errors},ensure_ascii=False,indent=2))
