"""
M5 추천점수 산식 설정값.

⚠️⚠️ 이 파일의 값은 전부 "초안"입니다. 팀 논의로 확정해야 합니다. ⚠️⚠️
근거가 있는 값과 임의로 정한 값을 주석으로 구분해뒀으니, 팀 회의 때 이 파일만 보면서
숫자를 조정하면 전체 점수가 다시 계산됩니다.
"""
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = ROOT_DIR.parent
DATA_XLSX = REPO_ROOT / "강원_웰니스관광_분석용_정제데이터_검수반영.xlsx"
ATTRACTIONS_CSV = REPO_ROOT / "data" / "processed" / "attractions.csv"
MONTHLY_VISITORS_CSV = REPO_ROOT / "data" / "processed" / "monthly_visitors.csv"
WEATHER_SUMMARY = REPO_ROOT / "weather" / "output" / "weather_monthly_summary.csv"
DISTANCES_CSV = ROOT_DIR / "output" / "attraction_distances.csv"
OUTPUT_DIR = ROOT_DIR / "output"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# ── 최종 가중치 ────────────────────────────────────────
# [근거 있음] 마일스톤 문서에 명시된 기본 가중치를 그대로 사용
WEIGHTS = {
    "wellness": 0.30,      # 웰니스 적합도
    "off_season": 0.25,    # 저혼잡·비수기
    "weather": 0.20,       # 날씨 적합도
    "mobility": 0.15,      # 이동 효율
    "local_link": 0.10,    # 지역 연계
}

# ── 1) 웰니스 적합도 점수 ──────────────────────────────
# [임의 가정] 공식 태그 > 검수 통과 > 키워드만 존재 > 없음 순으로 점수 차등
#   공식 API 태그가 가장 신뢰도 높다고 보고 만점, 팀 검수로 인정된 것도 높게 부여.
WELLNESS_SCORES = {
    "official_tag": 100,      # 웰니스 API 공식 태그 보유 (가장 확실)
    "reviewed_yes": 85,       # 팀 검수에서 웰니스로 인정 (final_wellness_flag == 'Y')
    "keyword_only": 40,       # 설명에 키워드는 있으나 검수에서 제외됨
    "none": 0,                # 웰니스 요소 없음
}

# ── 2) 저혼잡·비수기 점수 ──────────────────────────────
# [근거 있음] 8개 지역 M4 EDA 결과: 3월은 방문자·검색량 모두 공통 저조,
#   4월은 방문자 기준 5개 이상 지역에서 하위 3개월에 포함.
#   지역별 예외가 있어 지역 내부 월별 정규화를 사용한다.
#   -> 월별 방문자 수를 지역 내에서 min-max 정규화해 역방향 점수화 (데이터 기반, 임의값 없음)

# ── 3) 날씨 적합도 점수 ────────────────────────────────
# [임의 가정] 야외활동 쾌적 기준 기온. 팀 논의 필요.
IDEAL_TEMP_C = 15.0
TEMP_PENALTY_PER_DEGREE = 4.0  # 이상 기온에서 1도 벗어날 때마다 깎는 점수

# [임의 가정] 날씨 하위 요소 간 가중치 (합 1.0)
WEATHER_SUB_WEIGHTS = {
    "temp": 0.40,
    "precip": 0.30,
    "wind": 0.15,
    "cloud": 0.15,
}

# [임의 가정] 실내 시설은 날씨 영향을 덜 받음 -> 날씨 점수를 이 비율만큼만 반영하고
#   나머지는 기본점으로 보정. 실외는 날씨 점수를 100% 반영.
INDOOR_WEATHER_SENSITIVITY = 0.3   # 실내: 날씨 영향 30%만
MIXED_WEATHER_SENSITIVITY = 0.65   # 혼합: 중간
OUTDOOR_WEATHER_SENSITIVITY = 1.0  # 실외: 날씨 영향 100%

# ── 4) 이동 효율 점수 ──────────────────────────────────
# [임의 가정] 당일치기 기준, 다른 관광지들과의 평균 거리가 가까울수록 코스 짜기 좋음.
#   지역 내 평균거리를 min-max 정규화해 역방향 점수화.
#   MVP 범위가 "자가용 당일치기"이므로 지역 내 접근성만 고려.

# ── 5) 지역 연계 점수 ──────────────────────────────────
# ⚠️ [설계 변경 필요] 원안은 "지역 축제·소상공인·음식점 결합 여부"였으나,
#   실제 수집 결과 4개 지역 축제 데이터가 1건뿐이어서 축제 기반 점수화가 불가능.
#   -> 대체안: "주변에 음식점이 얼마나 가까이 있는가"로 지역 연계성을 측정.
#      (관광지 방문 시 지역 음식점 이용으로 이어지는 구조를 반영)
#   8개 지역 M4 EDA에서 음식 업종의 외지인 검색 비중이 현지인보다 +0.75%p 높아
#   관광 코스와 지역 음식점 연계를 보조하는 근거로 사용한다.
LOCAL_LINK_RADIUS_KM = 5.0  # [임의 가정] 이 반경 내 음식점 수를 셈
LOCAL_LINK_FULL_SCORE_COUNT = 10  # [임의 가정] 반경 내 음식점 10곳 이상이면 만점

# ── 대표 코스 생성 ────────────────────────────────────
# [근거 있음] 마일스톤 MVP 범위: "자가용 당일치기 / 날씨별 추천 코스 3개 / 대표 검증 코스 10~15개"
COURSE_STOPS = 3               # [임의 가정] 당일치기 기준 한 코스당 방문지 수

# [임의 가정] 코스 전체 이동거리 상한.
#   ⚠ 이 값은 "직선거리" 기준입니다. 강원 산간 도로는 직선거리의 1.5~2배가 되는 경우가 많아,
#     40km로 잡아도 실제 주행거리는 60~80km 수준일 수 있습니다.
#     (초기값 60 -> 당일치기에 부담스러운 코스가 생겨 40으로 하향)
COURSE_MAX_TOTAL_DISTANCE_KM = 40

COURSES_PER_REGION = 3         # 지역·월별 생성할 코스 수

# [임의 가정] 코스 방문지에서 제외할 카테고리.
#   숙박은 "머무는 곳"이지 당일치기 코스에서 "들르는 곳"이 아니라고 판단해 제외.
#   숙박을 코스에 포함하고 싶으면 이 리스트를 비우면 됩니다.
COURSE_EXCLUDED_CATEGORIES = ["숙박", "여행코스"]

# TourAPI category alone does not reliably identify accommodation-like places.
# Keep name-based exclusions explicit so day-trip courses cannot reintroduce them.
COURSE_EXCLUDED_NAME_KEYWORDS = ["캠핑", "캠프", "글램핑", "리조트", "쏠비치", "펜션", "콘도"]

# 코스 추천 기준월 [임의 가정] M4에서 확인된 핵심 비수기
TARGET_MONTHS = ["2026-03", "2026-04"]
