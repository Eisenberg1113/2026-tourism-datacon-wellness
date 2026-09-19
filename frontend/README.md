# 웹 화면

HTML/CSS/JavaScript 화면은 이 폴더에서 개발한다. 홈, 코스 추천, 코스 상세, 관광지 상세, 추천 기준을 별도 페이지로 제공한다. 홈에는 속초시청 관광과 제공 영랑호 사진 1장과 Wikimedia Commons 사진 5장을 배경으로 사용하며 첫 사진 로딩 후 3초마다 자동 전환한다. 좌우 버튼으로도 전환할 수 있으며, 수동 전환 후 3초부터 다시 계산한다. 다른 탭을 보는 동안에는 자동 전환을 멈춘다.

저장소 루트에서 `npm ci`, `npm start` 후 http://localhost:3000 에 접속한다. HTML 파일을 직접 열지 않는다. Node 서버가 정적 파일과 API를 같은 주소로 제공한다.

- `index.html` + `home.js` (`/`): 사진 배경, 소개와 지역 선택
- `assets/yeongnangho-web.jpg` 및 `assets/landscape-2.jpg` ~ `landscape-6.jpg`: 현재 홈 배경 사진 원본
- `recommend.html` + `recommend.js` (`/recommend`): 조건 입력과 추천 결과
- `course.html` + `course.js` (`/course?id=...`): 코스 및 방문 순서
- `attraction.html` + `attraction.js` (`/attraction?id=...&month=...`): 관광지 상세와 최신 조회
- `criteria.html` (`/criteria`): 추천 기준
- `style.css`: 반응형 스타일
- `app.js`: 공통 API 호출, 텍스트·링크 생성 유틸리티

검색 조건(region/date/theme)은 URL에 저장한다. 상세 페이지에서도 조건을 전달하므로 직접 접속·새로고침·뒤로 가기를 지원한다. 홈의 지역 링크는 해당 지역이 선택된 추천 페이지로 이동한다. 코스 상세는 `/api/courses/:id`에서 조회하며 존재하지 않는 ID는 안내 메시지를 보여준다.

백엔드 코드는 `../backend/`에 있다. API 키와 내부 검수 메모는 화면에 포함하지 않는다.

코스 상세 지도는 Leaflet과 OpenStreetMap을 사용한다. npm ci로 지도 라이브러리를 설치하며 별도 지도 API 키는 필요 없다. 서버가 OSRM 도로 경로를 불러오면 실제 도로 선을 표시하고, 실패하면 기존 방문 순서의 직선 연결로 fallback한다. 배경 타일 로딩에는 인터넷 연결이 필요하다.
