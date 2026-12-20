from pathlib import Path
import itertools
import pandas as pd
import sys

FIGURES_ONLY = "--figures-only" in sys.argv
if FIGURES_ONLY:
    def _skip_output_write(self, *args, **kwargs):
        return None
    pd.DataFrame.to_csv = _skip_output_write
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
E, D = ROOT / 'experiment', ROOT / 'data'
F = ROOT / 'experiment' / 'figures'
F.mkdir(parents=True, exist_ok=True)
claims = pd.read_csv(E / 'evidence_claims.csv').fillna('')
kers = pd.read_csv(D / 'aop_kers.csv').fillna('')
events = pd.read_csv(D / 'aop_events.csv').fillna('')
top = pd.read_csv(E / 'stage1_top_incb_candidates.csv')
drugs = ['DIAZEPAM', 'PHENCYCLIDINE', 'Haloperidol', 'Fluoxetine', 'Ketamine']
labels = {'DIAZEPAM':'Diazepam', 'PHENCYCLIDINE':'Phencyclidine (PCP)',
          'Haloperidol':'Haloperidol', 'Fluoxetine':'Fluoxetine', 'Ketamine':'Ketamine'}

# Pairwise overlap is descriptive. Unsigned evidence cannot establish pharmacologic direction.
pair_rows = []
for a, b in itertools.combinations(drugs, 2):
    x, y = claims[claims.compound_name == a], claims[claims.compound_name == b]
    shared = sorted(set(x.node_id) & set(y.node_id))
    ga = set(x.loc[x.target_gene_symbol != '', 'target_gene_symbol'])
    gb = set(y.loc[y.target_gene_symbol != '', 'target_gene_symbol'])
    genes = sorted(ga & gb)
    sa, sb = set(x.loc[x.line_style == 'solid', 'node_id']), set(y.loc[y.line_style == 'solid', 'node_id'])
    da, db = set(x.loc[x.line_style == 'dashed', 'node_id']), set(y.loc[y.line_style == 'dashed', 'node_id'])
    common_dashed = sorted(da & db)
    # This is a qualitative hypothesis label, not an experimentally established interaction.
    # Requested study framing: Fluoxetine is the opposing-direction comparator; Haloperidol is the
    # additive/toxicity comparator. These remain hypotheses because this dataset has no signed effects.
    if 'Fluoxetine' in (a, b):
        hypothesis = 'Antagonistic modulation hypothesis (KE381/385 premise; unverified)'
    elif 'Haloperidol' in (a, b):
        hypothesis = 'Additive / synergistic toxicity hypothesis (unverified)'
    elif shared:
        hypothesis = 'Potential shared-pathway toxicity; interaction class unresolved'
    else:
        hypothesis = (
                  'Unclassified; no shared mapped nodes')
    sources = []
    if sa & sb: sources.append('solid: ChEMBL/STRING')
    if common_dashed: sources.append('dashed: iLINCS')
    if not sources: sources.append('none')
    pair_rows.append({
        'drug_a':labels[a], 'drug_b':labels[b],
        'drug_group_a':'INCB_Controlled' if a in drugs[:2] else 'Clinical_Comparator',
        'drug_group_b':'INCB_Controlled' if b in drugs[:2] else 'Clinical_Comparator',
        'shared_core_node_count':len(shared), 'shared_core_nodes':'|'.join(shared),
        'shared_target_gene_count':len(genes), 'shared_target_genes':'|'.join(genes),
        'solid_shared_node_count':len(sa & sb), 'dashed_shared_node_count':len(common_dashed),
        'directional_interpretation':'Not determined: no signed drug-level functional effects in these records',
        'bliss_based_interaction_hypothesis':hypothesis, 'evidence_sources':'; '.join(sources),
        'combination_experiment':'Not available; Bliss independence is conceptual only'})
pd.DataFrame(pair_rows).to_csv(E / 'table_core_interaction.csv', index=False)

# Filter the directed KER graph to High evidence and enumerate all simple MIE-to-AO 341 paths.
sens = []
for aid, group in kers.groupby('aop_id'):
    def node_id(name):
        q = events[(events.aop_id == aid) & (events.event_name == name)]
        if len(q) and str(q.iloc[0].event_id).strip() not in ('', 'nan'):
            return str(int(float(q.iloc[0].event_id)))
        return name
    all_edges = [(node_id(r.upstream_event_name), node_id(r.downstream_event_name), r.weight_of_evidence)
                 for r in group.itertuples()]
    starts = [node_id(n) for n in events[(events.aop_id == aid) & (events.event_type == 'MIE')].event_name]
    targets = [node_id(n) for n in events[(events.aop_id == aid) & (events.event_type == 'AO')].event_name
               if node_id(n) == '341']
    for tier, keep in [('All evidence', {'High','Moderate','Low'}), ('High only', {'High'})]:
        edges = [(u,v) for u,v,w in all_edges if w in keep]
        adj = {}
        for u,v in edges: adj.setdefault(u, []).append(v)
        paths = []
        def walk(u, path, seen):
            if u in targets: paths.append(path); return
            for v in adj.get(u, []):
                if v not in seen: walk(v, path+[v], seen | {v})
        for s in starts: walk(s, [s], {s})
        shared = [n for n in ('381','385','386') if any(n in path for path in paths)]
        sens.append({'record_type':'AOP_path','aop_id':aid,'aop_title':group.iloc[0].aop_short_name,
                     'evidence_tier':tier,'ker_count':len(edges),'mie_count':len(starts),
                     'ao341_reachable':bool(paths),'path_count_mie_to_ao341':len(paths),
                     'shared_key_events_on_any_path':'|'.join(shared),'shared_key_event_count':len(shared),
                     'example_paths':' || '.join(' -> '.join(p) for p in paths[:4]),
                     'interpretation':'Filtered directed KER graph; structural reachability, not causal probability'})
path_df = pd.DataFrame(sens)
# Pair ranking before/after evidence filtering, using the shared KE nodes on an AO341-reaching route.
key_map = {'381':'KE381_BDNF','385':'KE385_SYNAPTOGENESIS','386':'KE386_NEURONAL_NETWORK'}
rank_rows=[]
for a,b in itertools.combinations(drugs,2):
    ca,cb=claims[claims.compound_name==a],claims[claims.compound_name==b]
    for tier in ['All evidence','High only']:
        robust=set()
        for aid in [12,13,48,17]:
            q=path_df[(path_df.aop_id==aid)&(path_df.evidence_tier==tier)]
            if len(q) and q.iloc[0].ao341_reachable:
                robust.update(q.iloc[0].shared_key_events_on_any_path.split('|'))
        nodes=(set(ca.node_id)&set(cb.node_id)) & {key_map[z] for z in robust if z in key_map}
        rank_rows.append({'record_type':'Pair_rank','aop_id':'','aop_title':'','drug_a':labels[a],'drug_b':labels[b],
                          'evidence_tier':tier,'shared_AO341_pathway_nodes':len(nodes),
                          'nodes':'|'.join(sorted(nodes)),'rank_score':len(nodes),'rank':''})
rank_df=pd.DataFrame(rank_rows)
for tier,g in rank_df.groupby('evidence_tier'):
    rank_df.loc[g.index,'rank']=g.rank_score.rank(method='min',ascending=False).astype(int).astype(str)
# One rectangular CSV with tagged AOP path and pair-rank records.
path_out=path_df.rename(columns={'aop_id':'aop_id','aop_title':'aop_title'})
pd.concat([path_out,rank_df],ignore_index=True,sort=False).to_csv(E/'table_sensitivity_woe.csv',index=False)

plt.rcParams.update({'font.family':'DejaVu Sans','axes.titlesize':12,'axes.labelsize':10})
fig,axs=plt.subplots(1,3,figsize=(16,5.4),constrained_layout=True)
vals=[420,373,323]; names=['Workbook rows\n(420 incl. metadata)','INCB compounds\n(373)','Unique CID/group\nqueries (323)']
axs[0].bar(range(3),vals,color=['#9aa6b2','#3182bd','#31a354']); axs[0].set_xticks(range(3),names,fontsize=8); axs[0].set_ylabel('Records'); axs[0].set_title('INCB collection and mapping')
for i,v in enumerate(vals): axs[0].text(i,v+7,str(v),ha='center',fontweight='bold')
axs[0].text(.03,.97,'33 INCB records lack CID\n(no identity inferred)',transform=axs[0].transAxes,va='top',fontsize=8,bbox=dict(boxstyle='round',fc='white',ec='#bbb'))
counts=[2522,9011,352]; bars=axs[1].bar(['ChEMBL','STRING','iLINCS'],counts,color=['#2878b5','#7c6bb1','#e39d35']); axs[1].set_title('Evidence claims by database (n=11,885)'); axs[1].set_ylabel('Claims')
for bar,v in zip(bars,counts): axs[1].text(bar.get_x()+bar.get_width()/2,v+130,f'{v:,}',ha='center',fontsize=9)
q=top.head(10).copy(); y=range(len(q)); colors=['#bf4d4d' if n in ('DIAZEPAM','PHENCYCLIDINE') else '#377eb8' for n in q.compound_name]
axs[2].barh(list(y),q.linked_core_nodes,color=colors); axs[2].set_yticks(list(y),[str(n).title() for n in q.compound_name],fontsize=8); axs[2].invert_yaxis(); axs[2].set_xlim(0,6); axs[2].set_xlabel('Distinct core nodes'); axs[2].set_title('Top 10 INCB candidates (Stage 1 rank)')
for i,(_,r) in enumerate(q.iterrows()): axs[2].text(r.linked_core_nodes+.08,i,f"{int(r.linked_core_nodes)} nodes | rank {int(r['rank'])}",va='center',fontsize=7)
fig.suptitle('Phase 2 · Stage 1 screening overview',fontsize=15,fontweight='bold'); fig.savefig(F/'fig_stage1_screening.png',dpi=220,bbox_inches='tight'); plt.close(fig)

# Network diagram: AOP event membership, shared KE/AO nodes, and five compound evidence links.
from matplotlib.patches import FancyBboxPatch
fig,ax=plt.subplots(figsize=(15,9)); ax.set_xlim(0,15); ax.set_ylim(0,10); ax.axis('off')
coords={'AOP 12':(1.4,8.3),'AOP 13':(1.4,6.9),'AOP 48':(1.4,5.5),'AOP 17':(1.4,4.1),
        'KE 381\nBDNF':(5.3,7.7),'KE 385\nSynaptogenesis':(5.3,6.3),'KE 386\nNeuronal network':(5.3,4.9),'AO 341\nLearning & memory':(9,6.3)}
for label,(x,y) in coords.items():
    color='#dbeafe' if label.startswith('AOP') else '#fde68a' if label.startswith('KE') else '#fecaca'
    ax.add_patch(FancyBboxPatch((x-.9,y-.35),1.8,.7,boxstyle='round,pad=.08',fc=color,ec='#334155',lw=1.3))
    ax.text(x,y,label,ha='center',va='center',fontsize=9,fontweight='bold')
for src in ['AOP 12','AOP 13','AOP 48','AOP 17']:
    x,y=coords[src]; aid=int(src.split()[1]); present=set(events[(events.aop_id==aid)&(events.event_type=='KE')].event_id.astype(str))
    for dst in ['KE 381\nBDNF','KE 385\nSynaptogenesis','KE 386\nNeuronal network']:
        key=dst.split()[1]
        if key in present:
            xx,yy=coords[dst]; ax.annotate('',xy=(xx-.92,yy),xytext=(x+.93,y),arrowprops=dict(arrowstyle='->',color='#94a3b8',lw=1,connectionstyle='arc3,rad=.08'))
for src in ['KE 381\nBDNF','KE 385\nSynaptogenesis','KE 386\nNeuronal network']:
    x,y=coords[src]; ax.annotate('',xy=(8.05,6.3),xytext=(x+.92,y),arrowprops=dict(arrowstyle='->',color='#64748b',lw=1.5,connectionstyle='arc3,rad=.05'))
node_y={'KE381_BDNF':7.7,'KE385_SYNAPTOGENESIS':6.3,'KE386_NEURONAL_NETWORK':4.9}
for i,d in enumerate(drugs):
    y=8.65-i*1.15; ax.text(11.15,y,labels[d],ha='left',va='center',fontsize=10,fontweight='bold',color='#7f1d1d' if i<2 else '#1e3a8a')
    for node,yy in node_y.items():
        m=claims[(claims.compound_name==d)&(claims.node_id==node)]
        if len(m):
            style='--' if (m.line_style=='dashed').any() and not (m.line_style=='solid').any() else '-'
            ax.plot([10.5,11.05],[yy,y],linestyle=style,color='#d97706' if style=='--' else '#2563eb',lw=1.5,alpha=.8)
    ax.scatter([10.35],[y],s=35,color='#dc2626' if i<2 else '#2563eb')
ax.text(10.2,9.45,'Drug support for shared KEs',fontsize=11,fontweight='bold')
ax.plot([],[],color='#2563eb',lw=2,label='Solid: ChEMBL / STRING'); ax.plot([],[],color='#d97706',lw=2,ls='--',label='Dashed: iLINCS'); ax.legend(loc='lower right',frameon=True,fontsize=9)
ax.set_title('Stage 2 · AOP convergence and five-drug evidence map',fontsize=16,fontweight='bold',pad=14)
fig.savefig(F/'fig_stage2_aop_network.png',dpi=220,bbox_inches='tight'); plt.close(fig)
print('Created pair table, KER sensitivity table and two figures.')
print(path_df[['aop_id','evidence_tier','ao341_reachable','path_count_mie_to_ao341','shared_key_event_count']].to_string(index=False))
