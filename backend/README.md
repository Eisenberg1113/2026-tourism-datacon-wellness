# 웹 MVP 백엔드

Node.js 24 + 기본 HTTP 서버 + csv-parse. 프론트엔드는 `../frontend/`에서 제공한다.

저장소 루트에서 `npm ci` → `npm start`. 개발은 `npm run dev`, 검증은 `npm test`.

| GET API | 동작 |
|---|---|
| `/api/options` | 지원 지역·월·테마, 최신 조회 설정 여부 |
| `/api/recommendations?region=평창군&date=2026-03-15&theme=all` | 기존 M5 코스 조회, 방문일 정기휴무 경고, 실시간 예보, 도로 경로 이동시간 포함 |
| `/api/courses/:id?date=2026-03-15` | 코스 ID로 방문 순서·추천 근거 조회, 날짜가 있으면 정기휴무·예보·경로 정보 포함 |
| `/api/attractions/628661?month=2026-03` | 검수반영 관광지·추천 이유 |
| `/api/attractions/628661/live` | 서버 인증키로 TourAPI detailCommon2 실시간 조회 |

테마: all, forest, relax, walk. 검수 Y 방문지의 이름·설명·공식 테마에서 키워드를 찾아 기존 코스를 필터링한다. 기존 코스 구성과 점수는 바꾸지 않는다. 2026년 3·4월 외 날짜는 400. 없는 관광지는 404, 키 미설정은 503, 외부 조회 실패는 502다.

시작 시 최신 CSV를 읽고 최종 검수와 점수의 일치, 코스 참조를 검사한다. CSV 갱신 후 서버를 재시작한다. API 응답에는 내부 검수 메모와 비밀키를 포함하지 않는다.

환경변수: TOURAPI_SERVICE_KEY(Decoding 키), ENABLE_LIVE_M7(기본 1), LIVE_M7_TIMEOUT_MS(기본 3500), PORT(3000), HOST(127.0.0.1). `.env`가 없어도 분석용 조회가 실행된다. TourAPI 최신 조회는 발급된 키가 필요하다. M7 실시간 예보와 도로 경로는 Open-Meteo와 OSRM을 서버에서 호출하며, 실패하거나 예보 범위 밖이면 과거 분석·직선거리 기준으로 fallback한다.

현재 추천 순위와 코스 구성은 기존 M5 산출물을 유지한다. M7 레이어는 방문일 정기휴무 경고, 예보 요약, 도로 경로 기반 거리·시간을 추가 표시한다. 여행 출발지 경로와 임시·계절 휴무까지 포함한 실제 운영 여부는 포함하지 않는다. live API는 최신 기본정보만 조회하며 운영시간 확정 기능은 아니다.
