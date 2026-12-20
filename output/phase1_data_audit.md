# INCB 원자료 및 비교군 점검

- 원본 파일: `data/raw/INCB_PubChem_대조표.xlsx`
- 점검 일시: 2026-12-01T14:13:49.863124+09:00
- 원본 전체 행: 420 (Yellow 197, Green 176, 출처/방법 47); 통제물질 레코드 373행.
- CID 결측: 33행. PubChem 이름 검색 결과는 정제 CSV의 조회 증거 컬럼에 보존; 33건 모두 식물 원료, 추출물, 농축물 또는 총 알칼로이드/중량 집계 정의라 단일 화합물 CID로 복구하지 않음.
- 약물군: 대조표 레코드는 `INCB_Controlled`, 임상 비교약물은 `Clinical_Comparator`, 설명 시트는 `Reference_Metadata`로 구분.
- 비교약물은 PubChem CID로 확인해 별도 저장: Ketamine 3821, Haloperidol 3559, Fluoxetine 3386. 이 대조표의 정확명 검색에서 Ketamine은 미포함이며, 별도 물질인 2-fluorodeschloroketamine (CID 13771618) 한 건을 확인.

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
- CID 결측: CID 컬럼 없음

## CID 결측 33건

- 각 행과 PubChem 조회 결과/사유는 `data/incb_cleaned.csv`에서 `cid_status`, `cid_missing_reason`, `pubchem_lookup_*` 컬럼으로 확인.
- 원본 CID는 `CID_original`, 보완 CID는 `CID_resolved`로 분리해 원문값을 덮어쓰지 않음.

## 주요 신경계 작용 물질의 정확한 목록 포함 여부

- Ketamine: 0개 정확명 레코드 (미포함)
- Methamphetamine: 1개 정확명 레코드 (METAMFETAMINE)
- MDMA: 1개 정확명 레코드 (MDMA)
- Cocaine: 1개 정확명 레코드 (COCAINE)
- Morphine: 1개 정확명 레코드 (MORPHINE)
- Diazepam: 1개 정확명 레코드 (DIAZEPAM)

## AOP 스트레서 직접 일치: 0건

AOP 등록 스트레서 명칭 전체: Acrylamide, Lead, Mercuric chloride, Methylmercuric(II) chloride
정확한 약물명 또는 기타명 일치: 없음
