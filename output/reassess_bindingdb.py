from pathlib import Path
import pandas as pd
from rdkit import Chem
from rdkit.Chem import rdMolHash

ROOT=Path(__file__).resolve().parents[1]
src=pd.read_csv(ROOT/'experiment/audit/bindingdb_affinity_rows_unverified.csv',dtype=str).fillna('')
univ=pd.read_csv(ROOT/'data/chemical_universe.csv',dtype=str,low_memory=False).fillna('')
panel={'3016':'Diazepam','6468':'Phencyclidine (PCP)','3559':'Haloperidol','3386':'Fluoxetine','3821':'Ketamine'}
smiles_cols=[c for c in univ.columns if c.lower().startswith('smiles') or c.lower()=='connectivitysmiles']
cid_cols=[c for c in univ.columns if c.lower().startswith('cid')]
name_cols=[c for c in univ.columns if c.lower() in ('drug_name','compound_name','title','drug_name.1','drug_name.2')]
def norm(s):
    s=str(s).split(' |')[0].strip()
    m=Chem.MolFromSmiles(s)
    return rdMolHash.MolHash(m,rdMolHash.HashFunction.CanonicalSmiles) if m else ''
drug_hash={}
for _,r in univ.iterrows():
    names=' '.join(str(r[c]) for c in name_cols if c in r)
    for n in panel.values():
        if n.lower() in names.lower():
            for c in smiles_cols:
                h=norm(r.get(c,''))
                if h: drug_hash.setdefault(n,set()).add(h)
out=[]
for _,r in src.iterrows():
    key=r.cache_key
    cid=key.rsplit(':',1)[-1]
    drug=panel.get(cid,'')
    h=norm(r.ligand_SMILES)
    exact=bool(drug and h and h in drug_hash.get(drug,set()))
    out.append({**r.to_dict(),'query_cid_from_cache_key':cid,'query_drug_label':drug,
      'ligand_structure_parsed':bool(h),'query_drug_exact_structure_match':exact,
      'species_target_and_affinity_present':bool(r.target_name and r.species and r.affinity_type and r.affinity_value),
      'target_accession_present':bool(r.target_accession),'assay_context_present':bool(r.assay_context),
      'source_record_url':('https://bdb8.ucsd.edu/rwd/bind/chemsearch/marvin/MolStructure.jsp?enzyme=Alpha-2B+adrenergic+receptor&fil=tg&monomerid=21398&pcid=p9125&submit=summary&tag=rep' if cid=='3559' else ''),
      'external_record_check_note':('BindingDB search-index result identifies BDBM21398 as Haloperidol and reports human alpha-2B adrenergic receptor Ki 480 nM; this corroborates that candidate row, but does not supply a complete assay record for all three cached rows.' if cid=='3559' else ''),
      'review_interpretation':('Exact ligand structure crosswalk; exploratory affinity lead; target accession/assay provenance absent' if exact else ('Query-associated record; ligand structure not matched to study drug' if drug else 'Outside fixed five-drug panel; not used as study-drug evidence'))})
pd.DataFrame(out).to_csv(ROOT/'experiment/revised/bindingdb_subrecord_review_revised.csv',index=False,encoding='utf-8-sig')
fp=ROOT/'experiment/revised/failure_reassessment_revised.csv'
fail=pd.read_csv(fp,dtype=str).fillna('')
mask=fail.item.eq('BindingDB')
fail.loc[mask,'alternative_review']='Reparsed all 323 cache envelopes and all 33 affinity subrecords; compared ligand structures against local PubChem/chemical-universe structures for the five fixed drugs; retained monomer ID, target, species, affinity type/value; checked accession and assay-context coverage.'
fail.loc[mask,'result']='Among 33 records, exact structure matches recovered 2 Diazepam subrecords (both Rat) and 3 Haloperidol subrecords (all Human; Ki 5000/480/4670 nM); PCP query key had no affinity subrecord. 28 remaining records are outside panel. All 33 preserve monomer ID, target/species and affinity fields, but none has target accession or assay context in cached row. Haloperidol matches are exploratory leads, not promoted core evidence.'
fail.loc[mask,'research_meaning']='Cache is not empty: it contains candidate experimental affinity data. Structure crosswalk and species allow limited interpretation (including no human Diazepam hit among these cached records), but absence of accession/assay provenance prevents reliable target/assay-level validation. This is a cache-scope observation, not evidence that BindingDB lacks other records.'
fail.loc[mask,'additional_data_needed']='BindingDB monomer-level original record/source citation, stable target accession and assay details for the three human Haloperidol candidates; complete API/query response or current release to assess coverage.'
fail.loc[mask,'resolution_status']='Partly resolved: structure/species/affinity candidates reviewed; target/assay validation unresolved'
fail.to_csv(fp,index=False,encoding='utf-8-sig')
fail.to_csv(ROOT/'review_output'/'failure_reassessment_revised.csv',index=False,encoding='utf-8-sig')
lp=ROOT/'experiment/revised/database_linkage_revised.csv'
link=pd.read_csv(lp,dtype=str).fillna('')
link.loc[link.database.eq('BindingDB'),'interpretation_limit']='323 cache envelopes; 33 affinity subrecords. Exact structure matches: Diazepam 2 rat records; Haloperidol 3 human candidate records. No target accession or assay context in cached subrecords; candidates not promoted as core claims.'
link.to_csv(lp,index=False,encoding='utf-8-sig')
# Refresh checksums for review outputs (manifest excludes itself).
files=sorted([* (ROOT/'experiment/revised').glob('*.csv'), * (ROOT/'experiment/figures').glob('*_revised.png')])
rows=[]
import hashlib
for path in files:
    if path.name=='revised_bundle_sha256.csv':
        continue
    rows.append({'path':str(path.relative_to(ROOT)),'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
pd.DataFrame(rows).to_csv(ROOT/'experiment/revised/revised_bundle_sha256.csv',index=False,encoding='utf-8-sig')
