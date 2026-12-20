# 원자료 구조 점검 보고

- 파일: `data/raw/INCB_PubChem_대조표.xlsx`
- 시트: 3개
- 전체 행 수(시트별 데이터 행 합계): 420
- PubChem CID 결측: CID 컬럼이 있는 두 목록에서 33개 (Yellow List 33, Green List 0; 출처/방법 시트에는 CID 컬럼 없음)

## 시트별 구조

### Yellow List (마약)

- 행 수: 197
- 컬럼: IDS 코드, 스케줄, 약물명(일반명/INN), 기타명(다른 일반명), CAS Number (INCB 기재), 화학명 (INCB 원문), 원본 PDF 페이지, IUPAC명 (PubChem), 분자식, 분자량, SMILES (Isomeric), InChIKey, InChI, CID, PubChem 링크, 조회 방법 (참고 등급), 조회 키, 검토 사항
- CID 결측: 33

### Green List (향정신)

- 행 수: 176
- 컬럼: IDS 코드, 스케줄, 약물명(일반명/INN), 기타명(다른 일반명), CAS Number (INCB 기재), 화학명 (INCB 원문), 원본 PDF 페이지, IUPAC명 (PubChem), 분자식, 분자량, SMILES (Isomeric), InChIKey, InChI, CID, PubChem 링크, 조회 방법 (참고 등급), 조회 키, 검토 사항
- CID 결측: 0

### 출처및방법

- 행 수: 47
- 컬럼: INCB 관제물질 ↔ PubChem 식별 대조표, Unnamed: 1
- CID 컬럼 없음

## 핵심 비교 약물 포함 여부 (정확명 재점검)

- Ketamine: 정확명 미포함. Green List에는 별개 물질인 2-fluorodeschloroketamine (CID 13771618)이 1건 있음.
- Haloperidol: 미포함
- Fluoxetine: 미포함

이전의 부분 문자열 검색에서 `2-fluorodeschloroketamine`을 Ketamine으로 잘못 셌던 결과를 정정했습니다. 핵심 비교 약물은 PubChem 확인 후 `data/external_comparators.csv`에서 `Clinical_Comparator`로 구분합니다. 행별 정밀 점검은 `report/phase1_data_audit.md`를 참조하세요.
