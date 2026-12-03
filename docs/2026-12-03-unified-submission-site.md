# 제출 사이트 통합

사용자는 따라 하기 화면과 DocC 원문이 따로 보여 제출할 주소를 고르기 어렵다고 했다. 제출 주소는 기존 GitHub Pages 루트 하나로 고정한다.

https://eunseo-com.github.io/2026TechMap_tutorial/

## 공개 경로

- `/`: 준비물, 네 장의 순서, 실행 기기, 심화 해설을 안내하는 전체 목차
- `/chapters/1/`–`/chapters/4/`: 기본 실습 32단계
- `/learn/room-code/`: 기존 선택 학습 19단계와 전체 코드
- `/learn/scenekit/`, `/learn/realitykit/`, `/learn/migration/`, `/learn/device-check/`: 기존 원문에서 생성한 심화 해설
- 이전 `/guide/`, `/guide/tutorials/…`, `/tutorials/…`, `/documentation/…` 17개 진입점은 대응하는 통합 페이지로 이동한다. 장·문서의 fragment와 query는 유지하고, 예전 루트의 1장 전용 북마크도 1장으로 연결한다.

모든 읽기 페이지에 동일한 머리말, 전체 목차, 장 탐색을 쓴다. 별도 DocC 화면으로 나가는 링크를 없앴다. 실습 카탈로그와 본편 앱 해설 카탈로그는 원본을 유지하며 `render.py`에서 각각의 JSON을 읽어 하나의 화면 체계로 생성한다. 심화 해설에는 본편 앱과 독립 실습의 범위를 설명한다. 앱 코드·원문 Swift·ZIP은 변경하지 않는다.

## 재생성 및 검증

기존 `scripts/build-docc-site.sh` 뒤 `scripts/build-readable-guide.sh`를 실행한다. `verify.py`는 이제 선택 학습의 코드 복사까지 검사하고 `verify_unified.py`로 원문 문장·제목·코드 보존, 전체 목차 접근, 별도 DocC 진입 링크 부재를 검사한다. 최종 브라우저 계약은 27개 경로 × 4개 화면 조합이다.

실행 결과는 `WORK_LOG.md`의 최신 인수인계에 기록한다. 웹 통합 검증은 실제 초보 독자의 완주나 실물 AR 체험 검증을 대신하지 않는다.

## 공개 반영

2026-12-03, PR #11을 main `eac9d73`에 반영했다. Pages 실행 `47071012999`의 build·deploy가 성공했다. 공개 27개 URL, 10개 본문 제목, 17개 이전 진입점, CSS/JS 및 ZIP 5개의 로컬 검증본 일치를 확인했다. 기존 DocC 개요 주소에서 통합 루트로 이동하는 모바일 브라우저 확인도 마쳤다.
