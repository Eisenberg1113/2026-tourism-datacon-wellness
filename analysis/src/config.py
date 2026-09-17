"""M4 EDA 공통 설정."""
from pathlib import Path
import matplotlib
import matplotlib.font_manager as fm

ROOT_DIR = Path(__file__).resolve().parent.parent
PROCESSED_DIR = ROOT_DIR.parent / "data" / "processed"
MONTHLY_VISITORS_CSV = PROCESSED_DIR / "monthly_visitors.csv"
NAVIGATION_MONTHLY_CSV = PROCESSED_DIR / "navigation_monthly.csv"
LOCAL_NONLOCAL_CSV = PROCESSED_DIR / "local_nonlocal_interest.csv"
CHART_DIR = ROOT_DIR / "output" / "charts"
CHART_DIR.mkdir(parents=True, exist_ok=True)

# 한글 폰트 설정 (Noto Sans CJK 사용, 없으면 경고만 출력하고 기본 폰트로 진행)
NANUM_CANDIDATES = ["Noto Sans CJK JP", "Noto Sans CJK KR", "NanumGothic", "AppleGothic", "Malgun Gothic"]
_available = {f.name for f in fm.fontManager.ttflist}
for name in NANUM_CANDIDATES:
    if name in _available:
        matplotlib.rcParams["font.family"] = name
        break
else:
    print("[안내] 한글 폰트를 찾지 못했습니다. 차트의 한글이 깨질 수 있습니다.")
matplotlib.rcParams["axes.unicode_minus"] = False

REGION_ORDER = ["평창군", "고성군", "인제군", "영월군", "강릉시", "속초시", "양양군", "동해시"]
REGION_COLORS = {
    "평창군": "#2563eb",
    "고성군": "#16a34a",
    "인제군": "#d97706",
    "영월군": "#dc2626",
    "강릉시": "#0891b2",
    "속초시": "#7c3aed",
    "양양군": "#db2777",
    "동해시": "#4b5563",
}
COMMON_REGION_MIN = 5
MONTH_ORDER = [
    "2025-07", "2025-08", "2025-09", "2025-10", "2025-11", "2025-12",
    "2026-01", "2026-02", "2026-03", "2026-04", "2026-05", "2026-06",
]
