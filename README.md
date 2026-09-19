# TourAPI 관광지 데이터 수집 (강원 비수기 웰니스 관광 코스 추천 서비스)

최종 통합 검수 및 배포 전 확인: [docs/FINAL_QA.md](docs/FINAL_QA.md) (2026-09-18).

## 웹 MVP 실행

Node.js 24 / npm 11 설치 후 저장소 루트에서 `npm ci`, `npm start`를 실행하고 [http://localhost:3000](http://localhost:3000)에 접속합니다. 개발은 `npm run dev`, API 검증은 `npm test`입니다.

화면 코드는 `frontend/`, 서버 코드는 `backend/`에 분리했습니다. 현재는 2026·2027년 3·4월 여행일에 2026년 동월 분석 코스를 조회하며, 테마 필터, 코스 선택, 관광지 상세, 방문일 정기휴무 경고, Open-Meteo 실시간 예보, OSRM 도로 경로 기반 이동시간을 제공합니다. `.env`에 실제 TourAPI 키를 넣으면 상세에서 최신 기본정보를 조회할 수 있습니다. 실시간 예보는 예보 제공 범위 밖 날짜에서는 과거 분석 기준으로 fallback됩니다.

팀 설치 안내: [docs/NODE_SETUP.md](docs/NODE_SETUP.md). API 안내: [backend/README.md](backend/README.md).

데이터 대상 지역: 인제군 · 고성군 · 영월군 · 평창군 · 강릉시 · 속초시 · 양양군 · 동해시

현재 추천 코스는 8개 지역에 지역·월별 3개씩 총 48개다. 파트너 검수를 마친 강릉·속초·양양·동해 314곳을 운영 장소 데이터에 통합하고, 8개 지역의 기상·거리·점수·코스를 재생성했다.
API: TourAPI 4.0 KorService2 (한국관광공사 국문 관광정보서비스)

---

## 0. 사전 준비

### 0-1. API 인증키 발급
1. [공공데이터포털](https://www.data.go.kr) 접속 → 로그인
2. "한국관광공사 국문 관광정보 서비스" 검색
3. 활용신청 → 활용목적에 아래 내용 입력
   > 2026 관광데이터 활용 공모전 참가를 위해 강원특별자치도 관광지, 축제, 숙박, 음식점 데이터를 수집하고 비수기 웰니스 관광 코스 추천 서비스를 개발하고자 함.
4. 승인 후 "마이페이지 > 활용신청 현황"에서 **일반 인증키(Decoding)** 값 복사
   (※ 개발계정은 신청 즉시 자동승인되며 일 트래픽 1,000건 제공)

### 0-2. 로컬 환경 설정
```bash
cd tourapi_collector
python3 -m venv .venv && source .venv/bin/activate   # (선택) 가상환경
pip install -r requirements.txt

cp .env.example .env
# .env 파일을 열어 TOURAPI_SERVICE_KEY=발급받은키 로 채워넣기
# M7 실시간 예보/도로 경로를 끄려면 ENABLE_LIVE_M7=0
```
`.env`는 `.gitignore`에 이미 포함되어 있어 GitHub에 올라가지 않습니다.

---

## 1. 실행 방법

### 한 번에 전체 실행
```bash
cd src
python3 run_all.py
```

### 단계별로 실행 (문제 생길 때 특정 단계만 재실행하기 좋음)
```bash
cd src
python3 01_fetch_area_codes.py    # ① 지역코드 확인
python3 02_fetch_attractions.py   # ② 관광지 목록 수집
python3 03_fetch_details.py       # ③④⑤ 상세정보·이용정보·이미지 수집 (시간 가장 오래 걸림)
python3 04_fetch_festivals.py     # ⑥ 축제·행사 수집
python3 05_merge_to_csv.py        # 최종 CSV 병합
```
순서를 반드시 지켜야 합니다 (뒤 단계가 앞 단계 결과 파일을 읽습니다).

---

## 2. 결과물 구조
```text
tourapi_collector/
├─ .env                # 인증키 (직접 생성, 커밋 금지)
├─ raw/tourapi/         # 원본 JSON (가공 전)
│  ├─ area_codes.json
│  ├─ area_codes_resolved.json   # 이후 스크립트용 정리본
│  ├─ attractions.json
│  ├─ detail_common.json
│  ├─ detail_intro.json
│  ├─ detail_images.json
│  ├─ festivals.json
│  └─ detail_fetch_failures.json # (실패 건 있을 때만 생성)
└─ output/
   ├─ tourapi_target_region_attractions.csv
   └─ tourapi_target_region_festivals.csv
```

---

## 3. 최종 CSV 컬럼

**tourapi_target_region_attractions.csv**
`content_id, content_type_id, name, region, address, latitude, longitude, description, opening_hours, closed_days, parking, homepage, image_url, modified_time, location_missing, data_source, collected_date`

**tourapi_target_region_festivals.csv**
`content_id, festival_name, region, address, latitude, longitude, start_date, end_date, description, image_url, data_source, collected_date`

---

## 4. 정제 규칙 적용 내역
- `contentid` 기준 중복 제거
- 인제·고성·영월·평창 외 지역 제거 (수집 단계 sigunguCode 필터 + 병합 단계 이중 확인)
- 관광지명 앞뒤 공백 제거
- 위도(latitude)·경도(longitude) 숫자형 변환, 값이 없으면 빈 값(None) 유지
- 주소·좌표가 **모두** 없는 항목 → 삭제하지 않고 `location_missing=True`로 표시
- 운영시간(opening_hours)·휴무일(closed_days)을 못 찾으면 빈 문자열로 유지 (임의로 채우지 않음)
- `data_source`(TourAPI 고정), `collected_date`(수집 실행일) 컬럼 추가

---

## 5. ⚠️ 팀장님께 확인이 필요한 부분

1. **운영시간/휴무일 필드명 (`content_type_id`별로 다름)**
   `detailIntro2`는 관광타입(관광지/문화시설/숙박/음식점 등)마다 응답 필드명이 다릅니다.
   `src/05_merge_to_csv.py`의 `INTRO_FIELD_MAP`에 문서 기준으로 매핑해뒀지만,
   실제 인증키로 첫 실행 후 `raw/tourapi/detail_intro.json` 원본을 열어
   실제 필드명과 일치하는지 한 번 확인이 필요합니다. (다르면 매핑만 수정하면 됨 — 로직 변경 불필요)
2. **행사 수집 시작일 기준 (`04_fetch_festivals.py`의 `EVENT_START_DATE_FROM`)**
   `searchFestival2`는 `eventStartDate`가 필수라서 현재 2024-01-01부터로 넓게 잡아
   진행중/예정 축제를 포함하도록 했습니다. 더 최근 것만 필요하면 날짜를 좁혀도 됩니다.
3. **숙박(32) 항목의 opening_hours**: 숙박시설은 "운영시간" 개념이 없어 체크인시간(`checkintime`)으로
   대체 매핑해뒀습니다. 이 부분이 서비스 로직상 맞는지 확인 부탁드립니다.

이 세 가지 외에는 별도 확인 없이 그대로 진행했습니다.

---

## 6. ⚠️ 공모전 운영사무국 공지사항 반영 (필독)

### 6-1. 로컬 DB/캐싱 방식 강력 비권장
운영사무국 공지: *"로컬 DB 저장 방식이 아닌 실시간 호출 방식으로 활용 권고. 서비스 개발 기간 내 API 호출 이력이 확인되지 않을 경우 심사에서 불이익."*

이 프로젝트가 만드는 `raw/tourapi/*.json`, `output/*.csv`는 **분석·검증용 캐시**입니다.
- ✅ 써도 됨: 비수기 EDA, 웰니스 점수 산정 로직 설계, 대표 코스 사전 검토
- ❌ 쓰면 안 됨: 실제 웹 서비스가 사용자 요청 시 이 파일을 조회해서 응답하는 구조

**웹 MVP(M6) 백엔드는 areaBasedList2/detailCommon2 등을 요청 시점마다 실시간 호출**하도록 구현해야 합니다.
이 부분은 백엔드 담당자·PM과 반드시 공유/조율해주세요. (`raw/tourapi/CACHE_USAGE_WARNING.md` 참고)

### 6-2. 출처 표기 규정
- `[O]` 올바른 표기: `출처: ⓒ한국관광공사` 또는 `출처: ⓒ한국관광콘텐츠랩`
- `[X]` 불가한 표기: `TourAPI` 단독 표기
- CSV의 `data_source` 컬럼은 이 규정에 맞춰 `ⓒ한국관광공사`로 설정해뒀습니다. 서비스 화면(관광지 상세 등)에도 동일하게 표기해주세요.
- 공사 CI/BI 로고 이미지는 무단 사용 불가, 텍스트 출처 표기만 허용됩니다.

### 6-3. 1차 심사 제출 준비 (2026.9.21 16:00 마감)
- 인증키의 **인코딩키·디코딩키 둘 다** 별도로 안전하게 기록해두세요 (제출 항목 4번). `.env`에는 디코딩키만 사용합니다.
- 활용한 OpenAPI 리스트(`areaCode2`, `areaBasedList2`, `detailCommon2`, `detailIntro2`, `detailImage2`, `searchFestival2`)는 기능설명서 "데이터 활용" 항목에 그대로 기재하면 됩니다.
- (선택) 대표 API 1개에 대해 운영계정 신청 여부를 결정해서 팀장님께 전달해주세요.

### 6-4. 위치기반서비스사업자 신고 여부 (백엔드/PM 확인 필요)
사용자의 실시간 위치를 **서버로 전송**하는 기능(예: "내 주변 코스 추천")을 넣을 경우 신고 대상이 될 수 있습니다.
단말기 내에서만 위치를 활용하고 서버로 보내지 않으면 비신고 대상입니다. 정확한 판단은 위치정보지원센터(www.lbsc.kr, 02-588-0185)에 문의 권장.

---

## 7. 제출 전 체크리스트 (문자 내용 반영)
- [ ] `.env`가 실제로 `.gitignore`에 의해 제외되는지 `git status`로 확인
- [ ] 코드/커밋 내역에 인증키가 평문으로 남아있지 않은지 확인 (`git log -p | grep serviceKey` 등)
- [ ] `output/*.csv` 두 파일 모두 8개 지역 데이터가 들어있는지 확인
- [ ] `location_missing=True` 건수가 너무 많지 않은지 확인 (많으면 지역 필터/좌표 파싱 재점검)
