# 4개 시군 데이터 CSV 반영 (2026-09-16)

후속 업데이트: 같은 날 매칭·1차 검수를 진행했다. 후보 검수 상태와 후속 산출물은
`EXPANSION_MATCHING_REVIEW_20260916.md`와 `expansion_matching_manifest.json`을 참고한다.
아래의 검수 전 상태 설명은 최초 CSV 수입 단계 기록이다.

통합 업데이트: 파트너의 검수 완료 확인에 따라 314곳을 `attractions.csv`에 합쳤다.
8개 지역 기상·거리·점수·휴무 데이터를 재생성했고, 지역·월별 3개씩 총 48개 코스를 웹에 제공한다.

## 반영 범위

기존 평창·고성·인제·영월 자료를 유지하고 강릉·속초·양양·동해의
2025년 7월~2026년 6월 데이터랩 CSV를 반영했다.
원본 92개는 `data/raw/tour-data-lab/expansion_20260916/`에 보관했다.
원본 경로·SHA-256·행 수와 결과 파일 해시는 `data/processed/expansion_manifest.json`에 기록한다.

| 기존 CSV (총 8개 지역) | 반영 후 행 수 |
|---|---:|
| monthly_visitors.csv | 96 |
| navigation_monthly.csv | 960 |
| residence_distribution.csv | 2,032 |
| distance_distribution.csv | 46 |
| age_gender_distribution.csv | 64 |
| navigation_category.csv | 318 |
| local_nonlocal_interest.csv | 72 |
| foreign_visitors.csv | 200 |

`data/processed/`에 다음 신규 CSV도 만들었다. 이 4종은 **추가 지역만** 포함한다.

| 파일 | 행 수 | 의미 |
|---|---:|---|
| datalab_place_rankings.csv | 2,800 | 인기 관광지·중심 관광지·맛집의 원본 목록별 순위 |
| datalab_place_candidates.csv | 931 | 지역+데이터랩 ID로 통합한 검수 전 장소 후보 |
| datalab_place_interests.csv | 1,381 | 내국인 및 외국어권 관심 관광지 |
| datalab_paid_admissions.csv | 1,152 | 유료 관광지 월별 입장객 (전체·내국인·외국인 구분) |

후보는 강릉 240, 속초 231, 양양 228, 동해 232건이다. 이름·분류가 목록마다
다를 수 있어 후보 CSV의 `names`, `categories`, `source_lists`는 JSON 배열로 보존했다.
데이터랩 ID는 TourAPI contentid가 아니다. 후보는 전부
`pending_tourapi_and_wellness_review` 상태이며 기존 attractions.csv에 합치지 않았다.

순위는 목록별로만 해석하고 방문자 수로 간주하지 않는다. 관심 관광지 목록의
행 순서를 임의로 순위로 변환하지 않았다. 유료 입장객의 `source_period_total`은
원본 기간 총계가 매월 반복된 값이므로 월별 합계 계산에 더하지 않는다.
전체·내국인·외국인 입장객도 서로 겹치므로 세 구분을 합산하지 않는다.

## 재현

프로젝트 루트에서 Python 표준 라이브러리만으로 실행한다.

```powershell
python src/import_expansion_csv.py
```

보관된 원본을 읽어 추가 4개 지역 행을 교체한다. 반복 실행해도 행이 누적되지 않는다.
최초 다운로드 폴더에서 가져올 때만 `--source-root "다운로드 폴더 경로"`를 사용한다.

주의: `src/split_excel_to_csv.py`는 아직 기존 4개 지역 워크북을 읽는다.
이 스크립트를 실행했다면 **위 import 명령을 이어서 실행**해야 추가 지역이 복원된다.
`refresh_manifest.json`은 기존 워크북 반영 당시 기록이고, 이번 변경된 CSV의
최신 해시와 행 수는 `expansion_manifest.json`이 기준이다.

## 현재 상태와 다음 단계

`src/integrate_expansion_places.py`가 검수된 314곳을 운영 스키마로 반복 가능하게 통합한다.
M5 파이프라인은 워크북 대신 8개 지역의 processed CSV를 읽으며, 기상청 월별 관측자료도
8개 지역으로 확대했다. M4 Python 분석과 산출물은 8개 지역 CSV로 재생성했고 점수의 비수기
지표도 `monthly_visitors.csv`를 사용한다. 과거 탐색용 노트북은 재실행 대상에서 제외했다.

## 검증

원본 92개 파일의 열 구조·빈 셀·월 범위와 월별 키 중복을 확인했다.
각 추가 지역 방문자 12개월, 내비게이션 120개 월·유형 조합을 확인했다.
기존 4개 지역의 8종 CSV 행 값 보존, 원본 복사 해시 일치,
보관 원본으로 재실행했을 때 12개 출력 CSV와 매니페스트가 동일한 것도 확인했다.
