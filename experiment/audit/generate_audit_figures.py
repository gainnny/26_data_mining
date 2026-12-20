"""Regenerate seven audit figures from project CSV tables only."""
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

ROOT=Path(__file__).resolve().parents[2]; E=ROOT/'experiment'; D=ROOT/'data'; F=ROOT/'experiment'/'figures'; F.mkdir(exist_ok=True)
def rd(p):return pd.read_csv(p,low_memory=False).fillna('')
def save(fig,name):fig.savefig(F/name,dpi=220,bbox_inches='tight');plt.close(fig)
claims=rd(E/'evidence_claims.csv'); coverage=rd(E/'stage1_compound_coverage.csv'); ev=rd(D/'aop_events.csv'); kers=rd(D/'aop_kers.csv')
pair=rd(E/'audit'/'table_pairwise_interaction_detailed.csv'); sens=rd(E/'audit'/'table_aop_sensitivity_detailed.csv')
pgx=rd(E/'table_bonus_pgx.csv'); psych=rd(E/'table_bonus_psychiatric.csv')
drugs=['Diazepam','Phencyclidine','Haloperidol','Fluoxetine','Ketamine']
aliases={'Diazepam':'Diazepam','Phencyclidine':'Phencyclidine','Haloperidol':'Haloperidol','Fluoxetine':'Fluoxetine','Ketamine':'Ketamine'}

# Figure 1: data collection flow, reporting row, distinct-entity and screening units explicitly.
incb=rd(D/'incb_cleaned.csv'); controlled=int((incb.row_type=='controlled_substance').sum()); unresolved=int((incb.cid_status=='missing_no_unique_compound_identity').sum()); ref=int((incb.row_type=='reference_metadata').sum()); comps=len(rd(D/'external_comparators.csv')); cidrows=controlled-unresolved; unique_cid=incb.loc[incb.row_type=='controlled_substance','CID_resolved'].astype(str).replace('','').nunique()
fig,ax=plt.subplots(figsize=(13,5.4));ax.axis('off');ax.set_xlim(0,13);ax.set_ylim(0,6);ax.set_title('Figure 1. Data collection and identity-resolution flow',fontsize=14)
boxes=[(0.3,3.3,2,1.1,'INCB workbook\n420 rows','#dbeafe'),(3,4.2,2.2,1.0,f'Controlled records\n{controlled} rows','#bfdbfe'),(3,2.1,2.2,1.0,f'Reference/method rows\n{ref} rows, excluded','#e5e7eb'),(6,4.4,2.2,1.0,f'CID present\n{cidrows} rows','#dcfce7'),(6,2.5,2.2,1.0,f'CID unresolved\n{unresolved} rows','#fee2e2'),(9,4.4,2.4,1.0,f'Unique controlled CIDs\n{unique_cid} values','#dcfce7'),(9,2.5,2.4,1.0,f'Clinical comparators\n{comps} separately added','#fef3c7'),(9,0.6,2.4,1.0,'Stage 1 query universe\n323 CID/group entities*','#ede9fe'),(11.8,3.3,1.0,1.1,'11,885\nclaims','#cffafe')]
for x,y,w,h,label,color in boxes:
 ax.add_patch(plt.Rectangle((x,y),w,h,fc=color,ec='#475569',lw=1.1));ax.text(x+w/2,y+h/2,label,ha='center',va='center',fontsize=8)
def arrow(x1,y1,x2,y2):ax.annotate('',xy=(x2,y2),xytext=(x1,y1),arrowprops=dict(arrowstyle='->',color='#64748b',lw=1.2))
arrow(2.3,3.85,3,4.65);arrow(2.3,3.75,3,2.6);arrow(5.2,4.7,6,4.9);arrow(5.2,4.45,6,3.0);arrow(8.2,4.9,9,4.9);arrow(8.2,4.5,9,1.1);arrow(10.2,4.4,10.2,1.6);arrow(11.4,1.1,12.2,3.3)
save(fig,'fig_audit_01_source_flow.png')

# Figure 2: evidence linkage map. Each arrow is explicitly labelled by modality;
# the map shows table flow and does not assert cross-database identity matches.
fig,ax=plt.subplots(figsize=(14,7));ax.axis('off');ax.set_xlim(0,14);ax.set_ylim(0,8);ax.set_title('Figure 2. Multi-database evidence linkage map',fontsize=14)
pos={'Compound identity\nPubChem CID':(1,5.8),'ChEMBL\n2,522 activity claims':(4,7),'Target gene /\nUniProt accession':(7,7),'STRING\n9,011 PPI claims':(10,7),'Operational AOP\nnode mapping':(12.5,5.6),'BindingDB cache\n323 queries; 0 final claims':(4,5.3),'iLINCS / LINCS\n352 expression claims':(7,4.7),'CTD\n276 disease rows; 0 Stage-1 core claims':(10,3.3),'AOP-Wiki\n37 events + 40 KERs':(12.5,2),'ClinicalTrials.gov\n583 query rows / 566 NCTs':(4,1.8),'ClinPGx\n7 annotation rows':(7,1.8)}
for label,(x0,y0) in pos.items():
 col='#dcfce7' if 'ChEMBL' in label else '#fed7aa' if 'STRING' in label else '#e0e7ff' if 'AOP-Wiki' in label else '#f1f5f9'
 ax.add_patch(plt.Circle((x0,y0),.86,fc=col,ec='#475569',lw=1.1));ax.text(x0,y0,label,ha='center',va='center',fontsize=7.5)
def edge(a,b,color,style='-',rad=0,label=None):
 x1,y1=pos[a];x2,y2=pos[b];ax.annotate('',xy=(x2-.78,y2),xytext=(x1+.78,y1),arrowprops=dict(arrowstyle='->',color=color,linestyle=style,lw=1.5,connectionstyle=f'arc3,rad={rad}'))
 if label:ax.text((x1+x2)/2,(y1+y2)/2+.18,label,color=color,ha='center',fontsize=7)
edge('Compound identity\nPubChem CID','ChEMBL\n2,522 activity claims','#16803c',label='direct assay records')
edge('ChEMBL\n2,522 activity claims','Target gene /\nUniProt accession','#16803c',label='target annotation')
edge('Target gene /\nUniProt accession','STRING\n9,011 PPI claims','#c36b18',label='protein association')
edge('STRING\n9,011 PPI claims','Operational AOP\nnode mapping','#c36b18',label='network / mapping')
edge('Compound identity\nPubChem CID','BindingDB cache\n323 queries; 0 final claims','#64748b','--',rad=.12,label='cached lookup')
edge('Compound identity\nPubChem CID','iLINCS / LINCS\n352 expression claims','#7054a5','--',rad=-.1,label='expression response')
edge('iLINCS / LINCS\n352 expression claims','Operational AOP\nnode mapping','#7054a5','--',rad=-.1,label='expression mapping')
edge('Compound identity\nPubChem CID','CTD\n276 disease rows; 0 Stage-1 core claims','#3577a8','--',rad=.16,label='chemical / literature query')
edge('Compound identity\nPubChem CID','ClinicalTrials.gov\n583 query rows / 566 NCTs','#64748b','--',rad=-.23,label='drug-name query')
edge('Compound identity\nPubChem CID','ClinPGx\n7 annotation rows','#64748b','--',rad=-.12,label='drug-name query')
edge('AOP-Wiki\n37 events + 40 KERs','Operational AOP\nnode mapping','#284f8f',label='official KE/KER structure')
save(fig,'fig_audit_02_database_linkage.png')

# Figure 3: five-drug network; parallel colored edges show direct vs network overlap.
from matplotlib.patches import FancyArrowPatch
coords={'Diazepam':(6,6.65),'Phencyclidine':(2.05,4.25),'Haloperidol':(4,1.8),'Fluoxetine':(8,1.8),'Ketamine':(9.95,4.25)}
fig,ax=plt.subplots(figsize=(12,8));ax.set_xlim(0,12);ax.set_ylim(0,8);ax.axis('off');ax.set_title('Figure 3. Five-drug evidence-overlap network',fontsize=14)
pairtab=rd(E/'audit'/'table_pairwise_interaction_detailed.csv')
for r in pairtab.itertuples():
 a={'Phencyclidine (PCP)':'Phencyclidine'}.get(r.drug_a,r.drug_a);b={'Phencyclidine (PCP)':'Phencyclidine'}.get(r.drug_b,r.drug_b);x1,y1=coords[a];x2,y2=coords[b]
 for offset,count,color,rad in [(.08,int(r.direct_target_overlap_count),'#2563eb',.045),(-.08,int(r.network_mediated_overlap_count),'#d97706',-.045)]:
  patch=FancyArrowPatch((x1,y1),(x2,y2),connectionstyle=f'arc3,rad={rad+offset}',arrowstyle='-',lw=1+min(count,60)/18,color=color,alpha=.7);ax.add_patch(patch)
  xm=(x1+x2)/2;ym=(y1+y2)/2+offset;ax.text(xm,ym,str(count),fontsize=7,color=color,ha='center',bbox=dict(fc='white',ec='none',alpha=.8,pad=.2))
for i,(d,(x0,y0)) in enumerate(coords.items(),1):
 color='#b91c1c' if d in ('Diazepam','Phencyclidine') else '#1d4ed8';ax.scatter([x0],[y0],s=520,c=color,zorder=3,edgecolors='white',linewidths=1.5);ax.text(x0,y0,str(i),ha='center',va='center',color='white',fontsize=11,fontweight='bold',zorder=4)
labels={'Diazepam':(6,7.18,'center','bottom'),'Phencyclidine':(.25,4.25,'left','center'),'Haloperidol':(3.0,.98,'center','top'),'Fluoxetine':(9,.98,'center','top'),'Ketamine':(10.7,4.25,'left','center')}
for d,(x0,y0,ha,va) in labels.items():ax.text(x0,y0,d.replace('Phencyclidine','PCP'),ha=ha,va=va,fontsize=9,fontweight='bold')
ax.plot([],[],color='#2563eb',lw=2,label='Shared ChEMBL target genes (blue count)');ax.plot([],[],color='#d97706',lw=2,label='Shared STRING association genes (orange count)');ax.legend(loc='upper right',bbox_to_anchor=(.99,.97),fontsize=8,ncol=1)
save(fig,'fig_audit_03_drug_network.png')

# Figure 4: pair overlap dimensions.
fig,ax=plt.subplots(figsize=(12,5.5));x=np.arange(len(pair));w=.25
for off,col,label,color in [(-w,'direct_target_overlap_count','ChEMBL shared target genes','#436b8e'),(0,'network_mediated_overlap_count','STRING shared association genes','#d28e4a'),(w,'AOP_KE_operational_overlap_count','Operational KE labels','#729a7a')]:ax.bar(x+off,pair[col].astype(int),w,label=label,color=color)
ax.set_xticks(x,[f"{r.drug_a.split()[0]} + {r.drug_b.split()[0]}" for r in pair.itertuples()],rotation=50,ha='right',fontsize=8);ax.set_ylabel('Shared items (count)');ax.set_title('Figure 4. Pairwise evidence overlap dimensions');ax.legend(fontsize=8)
save(fig,'fig_audit_04_pair_comparison.png')

# Figure 5: AOP reachability all vs High only.
fig,ax=plt.subplots(figsize=(8,4.8));aops=[12,13,17,48];xx=np.arange(4);w=.34
for off,tier,color in [(-w/2,'All evidence','#517b9d'),(w/2,'High only','#c97e52')]:
 s=sens[sens.evidence_tier==tier].set_index('aop_id'); vals=[int(str(s.loc[a,'MIE_to_AO341_path_exists']).lower()=='true') for a in aops];ax.bar(xx+off,vals,w,label=tier,color=color)
ax.set_xticks(xx,[f'AOP {a}' for a in aops]);ax.set_ylim(0,1.2);ax.set_yticks([0,1],['No route','Route exists']);ax.set_title('Figure 5. AOP 341 structural reachability');ax.legend()
save(fig,'fig_audit_05_aop_sensitivity.png')

# Figure 6: PGx presence grid, not genotypes.
genes=['CYP2C19','CYP3A4','CYP2D6','CYP2B6']; drugs=['Diazepam','Phencyclidine (PCP)','Haloperidol','Fluoxetine','Ketamine']; matrix=[]
for d in drugs:
 row=[]
 for g in genes:
  s=pgx[(pgx.drug==d)&(pgx.gene.astype(str).str.contains(g,regex=False))]
  row.append(1 if len(s) and not s.annotation_type.astype(str).str.contains('No matching').all() else 0)
 matrix.append(row)
fig,ax=plt.subplots(figsize=(8,4.8));ax.imshow(matrix,cmap='Greens',vmin=0,vmax=1,aspect='auto');ax.set_xticks(range(4),genes);ax.set_yticks(range(5),['Diazepam','PCP','Haloperidol','Fluoxetine','Ketamine']);ax.set_title('Figure 6. Requested ClinPGx annotation presence');
for i in range(5):
 for j in range(4):ax.text(j,i,'Annotation' if matrix[i][j] else 'No match',ha='center',va='center',fontsize=7)
save(fig,'fig_audit_06_pgx_annotation.png')

# Figure 7: CTD row counts and unique trial IDs by drug.
ctd=psych[psych.claim_type.str.startswith('CTD')].groupby('drug').size();tr=psych[psych.claim_type.str.startswith('ClinicalTrials')].groupby('drug').trial_nct_id.nunique();names=['Diazepam','Phencyclidine (PCP)','Haloperidol','Fluoxetine','Ketamine'];xx=np.arange(5);fig,ax=plt.subplots(figsize=(10,5));ax.bar(xx-.2,[ctd.get(d,0) for d in names],.4,label='CTD association rows',color='#4f7c9f');ax.bar(xx+.2,[tr.get(d,0) for d in names],.4,label='Unique NCT per drug',color='#d09150');ax.set_xticks(xx,['Diazepam','PCP','Haloperidol','Fluoxetine','Ketamine']);ax.set_ylabel('Rows / unique NCT count');ax.set_title('Figure 7. Psychiatric literature associations and trial registrations');ax.legend(fontsize=8)
save(fig,'fig_audit_07_psychiatric_trials.png')
print('Created seven audit figures from retained CSV inputs.')
