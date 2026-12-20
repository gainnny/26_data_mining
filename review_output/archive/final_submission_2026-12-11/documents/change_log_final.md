# 최종 변경 기록

- 기존 원본은 덮어쓰거나 삭제하지 않았다. 결과는 `final_submission_2026-12-11` 별도 버전에 저장했다.
- DB 연결 그림에서 ChEMBL→STRING 전달 화살표를 없애고 두 독립 출처를 각각 project operational label에 연결했다.
- BindingDB 캐시 구조 일치와 외부 확인을 분리했다. 외부 확인 표시는 Haloperidol human α2B Ki 480 nM 한 행만 적용했다. 표적 accession/assay context가 없는 후보는 핵심 근거로 인정하지 않았다.
- Stage 1 5-node 점수 동점 4개와 rank의 secondary-sort 의미를 표·그림에 표시했다. PCP rank 12와 NMDAR 비교 목적을 유지했다.
- 초기 3종 comparator와 현재 5종·10 pair 전개, BindingDB 재검토, 현재/과거 AOP 수치를 UTF-8 요약에서 통일했다.
- 복구 불가능한 한글 원문은 추정 복원하지 않았다.
- 재실행은 이 디렉터리의 `build_revision_bundle_safe.py`를 사용한다. 이 스크립트는 파일 복사 뒤 `reassess_bindingdb_safe.py`를 실행하고 격리 검증을 수행한다. 기존 in-place `build_revision_bundle.py`와 `reassess_bindingdb.py`는 실행하지 않는다.

원본 SHA manifest 파일 수: 84; 재검증 불일치: 0. 격리 validator 출력: `validation_runs\run_20261211_172254_634287`.
