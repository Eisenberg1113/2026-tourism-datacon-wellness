"""
공통 설정값 모음.
- 강원 비수기 웰니스 관광 코스 추천 서비스 : 대상 4개 시군구
- TourAPI 4.0 (KorService2) 기준 엔드포인트/코드
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# ── 경로 ─────────────────────────────────────────────
ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT_DIR / "raw" / "tourapi"
OUTPUT_DIR = ROOT_DIR / "output"
RAW_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# ── 인증키 로드 (.env 파일에서만 읽음, 코드에 직접 쓰지 않음) ──────
load_dotenv(ROOT_DIR / ".env")
SERVICE_KEY = os.getenv("TOURAPI_SERVICE_KEY")
if not SERVICE_KEY or "여기에" in SERVICE_KEY:
    raise RuntimeError(
        "TOURAPI_SERVICE_KEY가 설정되지 않았습니다. "
        ".env.example을 복사해 .env로 저장하고 발급받은 인증키를 넣어주세요."
    )

# ── API 기본 정보 (TourAPI 4.0 / KorService2) ─────────
BASE_URL = "https://apis.data.go.kr/B551011/KorService2"
MOBILE_OS = "ETC"
MOBILE_APP = "GangwonWellnessTour"  # 자유롭게 지정 가능한 앱 식별 문자열
NUM_OF_ROWS = 100  # 한 페이지당 요청 개수 (과도한 요청 방지)
REQUEST_DELAY_SEC = 0.3  # 요청 사이 최소 대기시간 (서버 부담 방지)

# ── 대상 지역 ──────────────────────────────────────
GANGWON_AREA_NAME = "강원특별자치도"
TARGET_SIGUNGU_NAMES = ["인제군", "고성군", "영월군", "평창군"]

# ── 수집할 관광 콘텐츠 타입 (TourAPI contentTypeId) ────
# 12: 관광지 14: 문화시설 15: 축제공연행사 25: 여행코스
# 28: 레포츠 32: 숙박 38: 쇼핑 39: 음식점
CONTENT_TYPE_IDS = {
    "12": "관광지",
    "14": "문화시설",
    "25": "여행코스",
    "28": "레포츠",
    "32": "숙박",
    "39": "음식점",
}
FESTIVAL_CONTENT_TYPE_ID = "15"  # 축제공연행사는 searchFestival2로 별도 수집

# 공모전 공지 기준 공식 출처 표기 규정: "TourAPI" 단독 표기 금지, "ⓒ한국관광공사" 형식만 허용
DATA_SOURCE_NAME = "ⓒ한국관광공사"
# 내부 문서·README 등에서 어떤 API/엔드포인트를 썼는지 설명할 때만 사용 (사용자 노출 화면에는 쓰지 않음)
DATA_SOURCE_INTERNAL_NOTE = "TourAPI 4.0 (한국관광공사 국문 관광정보서비스, KorService2)"

# ── 웰니스 관광정보 서비스 (WellnessTursmService) ──────
# KorService2와는 별개의 서비스/지역코드 체계(법정동코드)를 사용함.
# 공공데이터포털에서 이 서비스도 별도 활용신청이 되어 있어야 호출 가능.
WELLNESS_BASE_URL = "https://apis.data.go.kr/B551011/WellnessTursmService"
WELLNESS_LANG_DIV_CD = "KOR"

WELLNESS_THEME_CODES = {
    "EX050100": "온천/사우나/스파",
    "EX050200": "찜질방",
    "EX050300": "한방 체험",
    "EX050400": "힐링 명상",
    "EX050500": "뷰티 스파",
    "EX050600": "기타 웰니스",
    "EX050700": "자연 치유",
}
# 웰니스 목록 조회 시 순회할 콘텐츠타입 (일반 TourAPI와 동일한 코드 체계 + 축제/행사 포함)
WELLNESS_CONTENT_TYPE_IDS = {**CONTENT_TYPE_IDS, FESTIVAL_CONTENT_TYPE_ID: "축제공연행사"}
