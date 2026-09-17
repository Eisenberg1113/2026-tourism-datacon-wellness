"""기상청 API허브 수집 공통 설정."""
import os
from pathlib import Path
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = ROOT_DIR / "output"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# .env는 레포 루트에 있음 (TourAPI 수집기와 동일 위치)
load_dotenv(ROOT_DIR.parent / ".env")
AUTH_KEY = os.getenv("KMA_AUTH_KEY")
if not AUTH_KEY:
    raise RuntimeError(".env에 KMA_AUTH_KEY가 없습니다. src/.env에 추가해주세요.")

BASE_URL = "https://apihub.kma.go.kr/api/typ01/url"
REQUEST_DELAY_SEC = 0.4

# 8개 지역 대표 좌표
# ⚠ 임의로 추정한 좌표가 아니라, 이미 수집해둔 Attractions 테이블의 관광지 좌표 평균값을 사용
#   (좌표 오류 1건은 이미 제외하고 계산됨 - scoring/output/coordinate_anomalies.csv 참고)
REGION_COORDS = {
    "인제군": (38.0779, 128.2898),
    "고성군": (38.3475, 128.4925),
    "영월군": (37.2207, 128.4417),
    "평창군": (37.5791, 128.4783),
    "강릉시": (37.7791, 128.9119),
    "속초시": (38.1982, 128.5653),
    "양양군": (38.0592, 128.6610),
    "동해시": (37.5305, 129.1056),
}

# 수집 대상 월 (Monthly_Visitors와 동일 기간)
TARGET_MONTHS = [
    "2025-07", "2025-08", "2025-09", "2025-10", "2025-11", "2025-12",
    "2026-01", "2026-02", "2026-03", "2026-04", "2026-05", "2026-06",
]

# 엔드포인트 정의: (파일명, 이름)
ENDPOINTS = {
    "temperature": "sts_ta.php",
    "precipitation": "sts_rn.php",
    "wind": "sts_wind.php",
    "cloud": "sts_cloud.php",
}
