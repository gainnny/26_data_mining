# Isolated validation summary

## Panel and existing data
The five requested drugs remain unchanged. Diazepam and PCP are INCB entries; Haloperidol, Fluoxetine and Ketamine are separately sourced comparators. Existing Stage 1 contains 11,885 claims (ChEMBL 2,522; STRING 9,011; iLINCS 352), 10 pair rows, 40 local AOP KER rows, 276 CTD association rows and 583 trial query-condition rows.

## Analysis improvements
The new integrated table preserves source IDs/URLs and explicitly separates direct assay, network, expression and literature evidence. Pairwise outputs separate ChEMBL target overlap from STRING association and mark unsupported directional/combination metrics NA. AOP event membership and all-vs-High graph reachability are recalculated per AOP. A claims matrix records source-linked key mechanisms and pending checks.

## Interpretation
The six shared labels in the old pair table are operational mapped nodes, not an interaction-strength ranking. Existing data support descriptive database overlap, not synergy, antagonism, directional agreement or a clinical interaction. Trial registrations indicate study activity only. ClinPGx annotations are not personal genotypes.

## Reproduction
This is a validation summary generated from read-only project inputs. All audit outputs are written under the explicitly supplied isolated output root.
