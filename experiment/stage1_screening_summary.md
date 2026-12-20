# Stage 1 INCB-wide screening summary

- Run completed: 2026-12-01T14:59:48+09:00
- Source inventory: INCB_Controlled 373 rows (33 without CID) and Clinical_Comparator 3 rows.
- Evidence claims: 11885 total; source counts: {'STRING': 9011, 'ChEMBL': 2522, 'iLINCS LIB_5': 352}.
- Line semantics: solid = ChEMBL/BindingDB binding and UniProt/STRING support; dashed = CTD/iLINCS functional evidence.
- CTD claims: 0. CTD data were parsed from official bulk reports and matched by CID plus CAS/name; no in-panel human gene interactions were found among unambiguous matches.
- API errors recorded: False; see `experiment/stage1_api_errors.csv` (empty means none).
- BindingDB raw response cache: `experiment/parsed/bindingdb_cache.jsonl`.

## Top INCB candidates

Ranks use distinct core nodes supported by ChEMBL, BindingDB, CTD or iLINCS. STRING network propagation and UniProt annotations are reported as supporting evidence but do not increase candidate rank.

|Rank|INCB chemical|CID|Core nodes|Direct binding nodes|Functional claims|Mapped nodes|
|---:|---|---:|---:|---:|---:|---|
|1|CLONAZEPAM|2802|5|2|22|Glutamate excitotoxicity and calcium loading | KE 381: reduced levels of BDNF | KE 385: decreased synaptogenesis | KE 386: decreased neuronal network function | Oxidative stress response|
|2|LORAZEPAM|3958|5|2|14|Glutamate excitotoxicity and calcium loading | KE 381: reduced levels of BDNF | KE 385: decreased synaptogenesis | KE 386: decreased neuronal network function | Oxidative stress response|
|3|DIAZEPAM|3016|5|2|12|Glutamate excitotoxicity and calcium loading | KE 381: reduced levels of BDNF | KE 385: decreased synaptogenesis | KE 386: decreased neuronal network function | Oxidative stress response|
|4|NITRAZEPAM|4506|5|2|7|Glutamate excitotoxicity and calcium loading | KE 381: reduced levels of BDNF | KE 385: decreased synaptogenesis | KE 386: decreased neuronal network function | Oxidative stress response|
|5|ALPRAZOLAM|2118|4|2|13|Glutamate excitotoxicity and calcium loading | KE 381: reduced levels of BDNF | KE 386: decreased neuronal network function | Oxidative stress response|
|6|PEMOLINE|4723|4|2|5|Glutamate excitotoxicity and calcium loading | KE 385: decreased synaptogenesis | KE 386: decreased neuronal network function | Oxidative stress response|
|7|PENTOBARBITAL|4737|4|1|127|KE 381: reduced levels of BDNF | KE 385: decreased synaptogenesis | KE 386: decreased neuronal network function | Oxidative stress response|
|8|ZOLPIDEM|5732|4|1|24|KE 381: reduced levels of BDNF | KE 385: decreased synaptogenesis | KE 386: decreased neuronal network function | Oxidative stress response|
|9|PHENTERMINE|4771|4|1|13|KE 381: reduced levels of BDNF | KE 385: decreased synaptogenesis | KE 386: decreased neuronal network function | Oxidative stress response|
|10|ETIZOLAM|3307|4|1|10|KE 381: reduced levels of BDNF | KE 385: decreased synaptogenesis | KE 386: decreased neuronal network function | Oxidative stress response|

## Node coverage

|Node|INCB compounds|Comparator compounds|Primary compounds|Primary claims|Supporting-only compounds|
|---|---:|---:|---:|---:|---:|
|NMDAR|27|3|7|165|30|
|EXCITOTOXICITY|80|3|19|166|83|
|OXIDATIVE_STRESS|53|3|19|287|54|
|KE381_BDNF|89|3|14|29|91|
|KE385_SYNAPTOGENESIS|93|3|15|36|95|
|KE386_NEURONAL_NETWORK|110|3|86|2191|113|

## Scope and interpretation

Gene panels in `experiment/aop_node_gene_map.csv` are operational screening panels aligned to the project's AOP 12/13/48/17 node concepts. A mapped gene/evidence record does not establish causal AOP membership or clinical interaction. Missing CID records remain in the source inventory but cannot be queried by CID.
