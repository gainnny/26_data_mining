"""Final read-only API refresh for trial status, BindingDB fields, and PCP ClinPGx.

Only writes new artifacts under experiment/revised/. Source data and prior tables
are opened read-only. Requests are kept gentle; ClinPGx calls are spaced >=0.6 s.
"""
from __future__ import annotations

import csv, json, pathlib, time, collections, datetime
import requests

ROOT = pathlib.Path(__file__).resolve().parents[2]
OUT = ROOT / 'experiment' / 'revised'
OUT.mkdir(parents=True, exist_ok=True)
SESSION = requests.Session()
SESSION.headers.update({'User-Agent': 'Data-mining course project read-only API refresh'})

def read_csv(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))

def write_csv(path, rows, fields):
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
        w.writeheader(); w.writerows(rows)

retrieved_at = datetime.datetime.now(datetime.timezone.utc).astimezone().isoformat(timespec='seconds')

# 1. ClinicalTrials.gov: one record per distinct NCT, fetched in query.id batches.
trial_rows = read_csv(ROOT / 'experiment' / 'table_bonus_psychiatric.csv')
ncts = sorted({r.get('trial_nct_id', '').strip() for r in trial_rows
               if r.get('claim_type', '').startswith('ClinicalTrials')
               and r.get('trial_nct_id', '').strip()})
if len(ncts) != 566:
    raise RuntimeError(f'Expected 566 unique source NCT IDs, found {len(ncts)}')
ct_records, ct_errors = {}, []
ct_base = 'https://clinicaltrials.gov/api/v2/studies'
for start in range(0, len(ncts), 100):
    batch = ncts[start:start+100]
    try:
        r = SESSION.get(ct_base, params=[('query.id', ','.join(batch)), ('pageSize', '1000'),
                                         ('fields', 'NCTId,OverallStatus')], timeout=60)
        r.raise_for_status()
        for study in r.json().get('studies', []):
            ps = study.get('protocolSection', {})
            nct = ps.get('identificationModule', {}).get('nctId', '')
            status = ps.get('statusModule', {}).get('overallStatus', '')
            if nct: ct_records[nct] = status
    except Exception as e:
        ct_errors.append(f'batch {start//100+1}: {type(e).__name__}: {e}')
    time.sleep(.25)
# Retry IDs absent from batch responses individually, preserving unresolved cases.
for nct in sorted(set(ncts) - set(ct_records)):
    try:
        r = SESSION.get(f'{ct_base}/{nct}', params={'format': 'json'}, timeout=40)
        if r.status_code == 200:
            ct_records[nct] = r.json().get('protocolSection', {}).get('statusModule', {}).get('overallStatus', '')
        else:
            ct_errors.append(f'{nct}: HTTP {r.status_code}')
    except Exception as e:
        ct_errors.append(f'{nct}: {type(e).__name__}: {e}')
    time.sleep(.2)
ct_detail = [{'nct_id': n, 'overall_status': ct_records.get(n, ''),
              'lookup_status': 'matched' if ct_records.get(n) else 'not returned / status missing',
              'api_url': f'{ct_base}/{n}', 'retrieved_at': retrieved_at} for n in ncts]
write_csv(OUT/'clinicaltrials_overall_status_revised.csv', ct_detail,
          ['nct_id','overall_status','lookup_status','api_url','retrieved_at'])
status_counts = collections.Counter(r['overall_status'] or 'STATUS_MISSING' for r in ct_detail)
ct_summary = [{'overall_status': s, 'study_count': c, 'source_unique_nct_count': len(ncts),
               'retrieved_at': retrieved_at, 'api_errors': len(ct_errors)} for s,c in sorted(status_counts.items())]
write_csv(OUT/'clinicaltrials_overall_status_summary_revised.csv', ct_summary,
          ['overall_status','study_count','source_unique_nct_count','retrieved_at','api_errors'])
if ct_errors:
    (OUT/'clinicaltrials_status_errors_revised.txt').write_text('\n'.join(ct_errors)+'\n', encoding='utf-8')

# 2. BindingDB: replay the 23 cache queries with affinities, using original query SMILES.
cache_path = ROOT/'experiment'/'parsed'/'bindingdb_cache.jsonl'
cache = {}
for line in cache_path.open(encoding='utf-8'):
    try:
        obj = json.loads(line); cache[obj['key']] = obj.get('payload', {})
    except Exception: pass
query_records = []
for key, payload in cache.items():
    response = payload.get('getLindsByUniprotResponse', {}) if isinstance(payload, dict) else {}
    affinities = response.get('bdb.affinities') or []
    if affinities:
        query_records.append((key, response, affinities))
if len(query_records) != 23 or sum(len(x[2]) for x in query_records) != 33:
    raise RuntimeError(f'Expected 23 affinity responses / 33 subrecords; found {len(query_records)} / {sum(len(x[2]) for x in query_records)}')

# Recover the exact input SMILES from original read-only source tables.
smiles_by_key = {}
for r in read_csv(ROOT/'data'/'incb_cleaned.csv'):
    cid = (r.get('CID_resolved') or r.get('CID') or '').strip()
    group = (r.get('drug_group') or 'INCB_Controlled').strip()
    smi = (r.get('SMILES (Isomeric)') or '').strip()
    if cid and smi: smiles_by_key[f'{group}:{cid}'] = smi
for r in read_csv(ROOT/'data'/'external_comparators.csv'):
    cid, group = r.get('CID','').strip(), r.get('drug_group','Clinical_Comparator').strip()
    smi = (r.get('SMILES (Isomeric)') or r.get('ConnectivitySMILES') or '').strip()
    if cid and smi: smiles_by_key[f'{group}:{cid}'] = smi

bdb_rows, bdb_raw, bdb_errors = [], [], []
for key, old_response, subrecords in query_records:
    smiles = smiles_by_key.get(key, '')
    live = {}; http_status = ''; error = ''
    if not smiles:
        error = 'Original query SMILES not found in source table'
    else:
        try:
            r = SESSION.get('https://bindingdb.org/rest/getTargetByCompound',
                            params={'smiles': smiles, 'cutoff': '1.0', 'response': 'application/json'}, timeout=90)
            http_status = str(r.status_code); r.raise_for_status(); live = r.json()
        except Exception as e:
            error = f'{type(e).__name__}: {e}'; bdb_errors.append(f'{key}: {error}')
    live_aff = (live.get('getLindsByUniprotResponse', {}) or {}).get('bdb.affinities', []) if isinstance(live,dict) else []
    # Preserve every prior subrecord and report whether a same-valued current row is returned.
    for a in subrecords:
        sig = tuple(str(a.get(k,'' )).strip() for k in ('bdb.monomerid','bdb.target','bdb.species','bdb.affinity_type','bdb.affinity'))
        candidates = [x for x in live_aff if tuple(str(x.get(k,'')).strip() for k in ('bdb.monomerid','bdb.target','bdb.species','bdb.affinity_type','bdb.affinity')) == sig]
        matched = candidates[0] if candidates else {}
        bdb_rows.append({'cache_key':key,'query_smiles_found':bool(smiles),'live_http_status':http_status,
          'cached_monomer_id':a.get('bdb.monomerid',''),'cached_target_name':a.get('bdb.target',''),
          'cached_species':a.get('bdb.species',''),'cached_affinity_type':a.get('bdb.affinity_type',''),
          'cached_affinity_value':a.get('bdb.affinity',''),'live_exact_record_match':bool(matched),
          'target_accession':matched.get('bdb.uniprot','') or matched.get('bdb.target_uniprot',''),
          'assay_context':matched.get('bdb.assay','') or matched.get('bdb.assay_description','') or matched.get('bdb.source',''),
          'live_response_fields': '|'.join(sorted({k for x in live_aff for k in x.keys()})),
          'field_availability_note':'BindingDB REST getTargetByCompound returns target name/species/affinity; target accession and assay-level context were absent unless explicitly present in response fields',
          'lookup_error':error,'retrieved_at':retrieved_at})
    bdb_raw.append({'cache_key':key,'query_smiles':smiles,'http_status':http_status,'error':error,'response':live})
write_csv(OUT/'bindingdb_rest_recheck_revised.csv', bdb_rows,
 ['cache_key','query_smiles_found','live_http_status','cached_monomer_id','cached_target_name','cached_species','cached_affinity_type','cached_affinity_value','live_exact_record_match','target_accession','assay_context','live_response_fields','field_availability_note','lookup_error','retrieved_at'])
(OUT/'bindingdb_rest_responses_revised.jsonl').write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in bdb_raw), encoding='utf-8')
accession_n = sum(bool(r['target_accession']) for r in bdb_rows)
assay_n = sum(bool(r['assay_context']) for r in bdb_rows)
bdb_summary = [
 {'measure':'Cache affinity subrecords','value':len(bdb_rows),'unit':'subrecords'},
 {'measure':'Original cache responses with affinity subrecords','value':len(query_records),'unit':'responses'},
 {'measure':'Live exact cached record matches','value':sum(bool(r['live_exact_record_match']) for r in bdb_rows),'unit':'subrecords'},
 {'measure':'target_accession populated','value':accession_n,'unit':'subrecords'},
 {'measure':'target_accession missing','value':len(bdb_rows)-accession_n,'unit':'subrecords'},
 {'measure':'assay_context populated','value':assay_n,'unit':'subrecords'},
 {'measure':'assay_context missing','value':len(bdb_rows)-assay_n,'unit':'subrecords'},
 {'measure':'API query errors','value':len(bdb_errors),'unit':'responses'}]
write_csv(OUT/'bindingdb_rest_recheck_summary_revised.csv', bdb_summary, ['measure','value','unit'])
if bdb_errors: (OUT/'bindingdb_rest_errors_revised.txt').write_text('\n'.join(bdb_errors)+'\n',encoding='utf-8')

# 3. ClinPGx: chemical records and annotation endpoints by aliases and mapped object ID.
pgx_base='https://api.clinpgx.org/v1/data'
chemical_queries=['PCP','phencyclidine','1-(1-phenylcyclohexyl)piperidine']
pgx_rows=[]; chemical_objects={}; pgx_errors=[]
def pgx_get(endpoint, params):
    url=f'{pgx_base}/{endpoint}'
    try:
        r=SESSION.get(url,params={**params,'view':'max'},timeout=40)
        try: body=r.json()
        except Exception: body={}
        result=body.get('data',[]) if isinstance(body,dict) else []
        if isinstance(result,dict): result=[] if result.get('errors') else [result]
        return r.status_code, r.url, result, body
    except Exception as e:
        return 0, url, [], {'error':f'{type(e).__name__}: {e}'}

for name in chemical_queries:
    status,url,data,body=pgx_get('chemical',{'name':name})
    pgx_rows.append({'query_type':'chemical_name','query_value':name,'endpoint':url,'http_status':status,
      'result_count':len(data),'matched_object_id':'|'.join(str(x.get('id','')) for x in data),
      'pubchem_cids':'|'.join(str(z.get('resourceId','')) for x in data for z in x.get('linkOuts',[]) if z.get('resource')=='PubChem Compound'),
      'alt_name_match':'|'.join(y for x in data for y in x.get('altNames',{}).get('generic',[]) if y.lower()==name.lower()),
      'canonical_record_aliases':'|'.join(sorted({y for x in data for y in x.get('altNames',{}).get('generic',[])})),
      'retrieved_at':retrieved_at})
    for x in data: chemical_objects[x.get('id','')]=x
    time.sleep(.6)
# Query each alias with the documented relatedChemicals.name filter. The canonical
# chemical record supplies the verified ClinPGx object and PubChem cross-reference.
ann_queries=[('relatedChemicals.name',x) for x in chemical_queries]
for endpoint in ['clinicalAnnotation','guidelineAnnotation']:
    for key,value in ann_queries:
        status,url,data,body=pgx_get(endpoint,{key:value})
        pgx_rows.append({'query_type':endpoint,'query_value':f'{key}={value}','endpoint':url,'http_status':status,
          'result_count':len(data),'matched_object_id':'|'.join(str(x.get('accessionId',x.get('id',''))) for x in data),
          'pubchem_cids':'','alt_name_match':'','canonical_record_aliases':'','retrieved_at':retrieved_at})
        time.sleep(.6)
write_csv(OUT/'clinpgx_pcp_alias_recheck_revised.csv',pgx_rows,
 ['query_type','query_value','endpoint','http_status','result_count','matched_object_id','pubchem_cids','alt_name_match','canonical_record_aliases','retrieved_at'])
ids=sorted(chemical_objects)
has_chem=bool(ids)
ann= [r for r in pgx_rows if r['query_type'] in ('clinicalAnnotation','guidelineAnnotation')]
pgx_summary=[
 {'measure':'ClinPGx chemical object found','value':int(has_chem),'unit':'objects','detail':'; '.join(f"{oid} PubChem CID {next((z.get('resourceId','') for z in chemical_objects[oid].get('linkOuts',[]) if z.get('resource')=='PubChem Compound'), '')}" for oid in ids)},
 {'measure':'Canonical ClinPGx chemical record matches','value':sum(int(r['result_count']) for r in pgx_rows if r['query_type']=='chemical_name'),'unit':'records','detail':'Canonical record contains the requested aliases and PubChem CID; alias-name search may be exact-match only'},
 {'measure':'Clinical annotation records returned across alias/object-ID queries','value':sum(int(r['result_count']) for r in ann if r['query_type']=='clinicalAnnotation'),'unit':'records','detail':'0 means no matching records in queried ClinPGx API scope'},
 {'measure':'Guideline annotation records returned across alias/object-ID queries','value':sum(int(r['result_count']) for r in ann if r['query_type']=='guidelineAnnotation'),'unit':'records','detail':'0 means no matching records in queried ClinPGx API scope'},
 {'measure':'Alias/object ID annotation queries with results','value':sum(int(r['result_count'])>0 for r in ann),'unit':'queries','detail':'ClinPGx object exists independently of PGx annotation presence'}]
write_csv(OUT/'clinpgx_pcp_alias_recheck_summary_revised.csv',pgx_summary,['measure','value','unit','detail'])

summary={'retrieved_at':retrieved_at,'clinicaltrials':{'source_nct_ids':len(ncts),'status_returned':sum(bool(x['overall_status']) for x in ct_detail),'missing_status':sum(not bool(x['overall_status']) for x in ct_detail),'status_counts':dict(status_counts),'errors':len(ct_errors)},
 'bindingdb':{'responses':len(query_records),'subrecords':len(bdb_rows),'exact_matches':sum(bool(r['live_exact_record_match']) for r in bdb_rows),'target_accession_present':accession_n,'target_accession_missing':len(bdb_rows)-accession_n,'assay_context_present':assay_n,'assay_context_missing':len(bdb_rows)-assay_n,'errors':len(bdb_errors)},
 'clinpgx':{'chemical_object_ids':ids,'chemical_object_found':has_chem,'pubchem_cids':sorted({z.get('resourceId','') for x in chemical_objects.values() for z in x.get('linkOuts',[]) if z.get('resource')=='PubChem Compound'}),'clinical_annotation_records':sum(int(r['result_count']) for r in ann if r['query_type']=='clinicalAnnotation'),'guideline_annotation_records':sum(int(r['result_count']) for r in ann if r['query_type']=='guidelineAnnotation'),'errors':len(pgx_errors)}}
(OUT/'three_source_requery_summary_revised.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(summary,ensure_ascii=False,indent=2))
