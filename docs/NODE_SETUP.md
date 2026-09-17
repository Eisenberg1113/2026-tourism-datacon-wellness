# Node.js 웹 MVP 팀 환경 설정

## 설치 기준

| 도구 | 팀 기준 | 용도 |
|---|---|---|
| Node.js | 24.x LTS | JavaScript 실행 환경, 향후 웹 개발 서버와 백엔드 실행 |
| npm | 11.x | Node 패키지 설치 및 실행 명령 관리 |
| Git | 설치 | 저장소 내려받기와 변경 공유 |
| Python | 기존 데이터 작업 시 사용 | CSV 최신화, M4 분석, M5 추천 산출물 생성 |

Node.js는 pip로 설치하지 않는다. `requirements.txt`는 Python 패키지 목록이며, Node 패키지 목록은 `package.json`에 둔다. 현재 Node 기본 HTTP 서버와 별도 `frontend/` 화면을 구현했다. CSV 처리를 위해 csv-parse를 사용한다.

## 1. Node.js 설치

[Node.js 공식 다운로드](https://nodejs.org/en/download)에서 **24.x LTS**를 선택한다. Windows는 PC 아키텍처에 맞는 설치 프로그램을 사용하고 npm과 PATH 등록 옵션을 유지한다. 설치 후 터미널을 새로 연다.

```powershell
node --version
npm --version
```

각각 `v24.*`, `11.*`인지 확인한다. 설치 프로그램을 사용할 때 별도의 전역 npm 업그레이드는 필요하지 않다. 다른 버전이 표시되면 설치된 Node 버전과 PATH를 먼저 확인한다.

macOS/Linux에서 이미 nvm을 사용한다면 저장소 루트의 `.nvmrc`를 적용할 수 있다.

```sh
nvm install
nvm use
```

위 명령은 nvm 설치 후 사용하는 명령이다. Windows 설치 프로그램 사용자는 `.nvmrc`를 자동으로 읽지 않으므로 버전 확인 명령으로 24.x 사용 여부를 확인한다.

## 2. 저장소에서 설치

팀 저장소를 내려받고 `package.json`이 있는 루트 디렉터리에서 실행한다.

```powershell
npm ci
```

`package-lock.json`에 기록된 의존성 구성을 설치한다. 설치 후 아래 명령으로 서버를 실행하고 http://localhost:3000 에 접속한다.

```powershell
npm start
# 개발 시 백엔드 변경 자동 재시작
npm run dev
# API 테스트
npm test
```

프론트엔드 파일은 `frontend/`, 서버·CSV 조회·TourAPI 코드는 `backend/`에 있다. CSS/HTML/JS 수정 후 브라우저를 새로고침한다. CSV 변경 후 서버를 재시작한다.

PowerShell에서 `npm.ps1` 실행 정책 오류가 나면 다음 명령을 사용한다.

```powershell
npm.cmd ci
```

## 3. 환경변수

프로젝트 루트에 `.env`가 없을 때만 예제를 복사한다. 이미 있는 인증키를 덮어쓰지 않는다.

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

`.env`의 `TOURAPI_SERVICE_KEY`에 실제 키를 입력한다. `.env`는 Git에서 제외하며, 팀에는 값 없는 `.env.example`만 공유한다. TourAPI 비밀키는 백엔드에서만 사용하고 브라우저에 전달하지 않는다.

`npm start`와 `npm run dev`는 Node.js의 `--env-file-if-exists=.env` 옵션으로 루트의 환경변수를 읽는다. `.env`가 없어도 분석 데이터 조회는 가능하지만 TourAPI 최신 조회에는 실제 키가 필요하다. M7 실시간 예보·도로 경로는 기본으로 켜져 있으며, 외부 호출을 막아야 하는 환경에서는 `ENABLE_LIVE_M7=0`으로 끈다. PORT 기본값은 3000, HOST 기본값은 127.0.0.1이다.

## 4. Python 데이터 작업도 할 경우

Node 전용 작업자는 Python 환경을 별도로 설치할 필요가 없다. 데이터 산출물을 직접 갱신하는 팀원은 기존 Python 설치 후 아래처럼 독립 환경을 만든다.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe src/split_excel_to_csv.py
```

Python 패키지는 `.venv`, Node 패키지는 `node_modules`에 설치된다. 두 디렉터리 모두 Git에 올리지 않는다. M4 차트 생성에 필요한 `matplotlib`도 Python requirements에 포함했다.

## 5. 팀의 의존성 관리

- `package.json`: 필요한 패키지와 Node/npm 버전 범위. `.npmrc`의 `engine-strict=true`로 버전 불일치를 설치 시 차단한다.
- `package-lock.json`: 설치할 의존성 버전 기록. package.json과 함께 커밋한다.
- 패키지를 추가하는 담당자: `npm install 패키지명`, 개발 도구는 `npm install -D 패키지명`.
- 팀원·배포 환경: 저장소를 갱신하고 `npm ci`. lock 파일과 package.json이 불일치하면 담당자가 원인을 확인해 다시 맞춘다.
- `.nvmrc`는 Node 24 계열을 지정한다. 패치 버전까지 고정한 설정은 아니므로 설치된 정확한 패치 버전은 팀에서 함께 기록한다.

현재는 별도 프론트엔드 빌드 없이 HTML/CSS/JavaScript와 Node 서버를 실행한다. 추천은 2026년 3·4월 과거 분석 결과를 기준으로 하며, 방문일 정기휴무 경고와 M7 실시간 예보·도로 경로 이동시간을 추가 표시한다. 예보 제공 범위 밖 날짜나 외부 API 실패 시에는 기존 과거 분석·직선거리 기준으로 fallback한다. 상세의 최신 조회는 TourAPI 기본정보를 제공한다.

공식 문서: [Node 다운로드](https://nodejs.org/en/download), [Node 환경변수 파일](https://nodejs.org/docs/latest-v24.x/api/cli.html#--env-filefile), [npm ci](https://docs.npmjs.com/cli/v11/commands/npm-ci/), [package.json engines](https://docs.npmjs.com/cli/v11/configuring-npm/package-json#engines).
