"""Apply the final, row-specific BindingDB external-check annotation.

Reads the already structure-crosswalked 33 cached subrecords from the project
and writes only inside this version's tables directory. Only the Haloperidol
alpha-2B Ki 480 nM row is marked externally corroborated.
"""
from pathlib import Path
import pandas as pd

VERSION = Path(__file__).resolve().parents[1]
PROJECT = Path(__file__).resolve().parents[3]
TABLES = VERSION / 'tables'
source = PROJECT / 'experiment' / 'revised' / 'bindingdb_subrecord_review_revised.csv'
target = TABLES / 'bindingdb_subrecord_review_final.csv'

df = pd.read_csv(source, dtype=str).fillna('')
if len(df) != 33:
    raise ValueError(f'Expected 33 cached affinity subrecords, found {len(df)}')
df['external_record_check_status'] = 'Not externally checked; cache-level structure match only'
df['source_record_url'] = ''
df['external_record_check_note'] = ''
mask = (
    df['query_drug_label'].eq('Haloperidol')
    & df['BindingDB_monomer_ID'].eq('21398')
    & df['target_name'].eq('Alpha-2B adrenergic receptor')
    & df['species'].eq('Human')
    & df['affinity_type'].eq('Ki')
    & df['affinity_value'].str.strip().eq('480')
)
if int(mask.sum()) != 1:
    raise ValueError(f'Expected one Haloperidol human alpha-2B Ki 480 nM row, found {int(mask.sum())}')
df.loc[mask, 'external_record_check_status'] = 'Externally corroborated: ligand/target/species/Ki value; cached assay metadata still absent'
df.loc[mask, 'source_record_url'] = 'https://bdb8.ucsd.edu/rwd/bind/chemsearch/marvin/MolStructure.jsp?enzyme=Alpha-2B+adrenergic+receptor&fil=tg&monomerid=21398&pcid=p9125&submit=summary&tag=rep'
df.loc[mask, 'external_record_check_note'] = 'BindingDB indexed record identifies BDBM21398 as Haloperidol and reports human alpha-2B adrenergic receptor Ki 480 nM. This external check does not fill the cached assay-context field.'
df['core_evidence_decision'] = 'Not accepted as validated core evidence: target accession and assay context are absent from cached row'
df.to_csv(target, index=False, encoding='utf-8-sig')
print(f'Wrote {target}; externally corroborated rows={int(mask.sum())}; total={len(df)}')
