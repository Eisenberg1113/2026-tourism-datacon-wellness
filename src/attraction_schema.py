"""
05_merge_to_csv.py 와 08_merge_wellness_theme.py 가 공유하는
컬럼 스키마, detailIntro2 필드 매핑, 공통 헬퍼 함수 모음.
"""
from datetime import date

from config import DATA_SOURCE_NAME

TODAY = date.today().isoformat()

ATTRACTION_COLUMNS = [
    "content_id", "content_type_id", "name", "region", "address",
    "latitude", "longitude", "description", "opening_hours", "closed_days",
    "parking", "homepage", "image_url", "modified_time",
    "location_missing", "data_source", "collected_date",
]

FESTIVAL_COLUMNS = [
    "content_id", "festival_name", "region", "address",
    "latitude", "longitude", "start_date", "end_date", "description",
    "image_url", "data_source", "collected_date",
]

# detailIntro2는 contentTypeId별로 필드명이 다르다. (운영시간/휴무일/주차 필드명 매핑)
# ※ TourAPI 문서 기준 필드명이며, 실제 응답에서 다른 이름으로 올 경우
#    raw/tourapi/detail_intro.json 원본을 보고 이 매핑을 조정해야 할 수 있음.
INTRO_FIELD_MAP = {
    "12": {"opening_hours": "usetime", "closed_days": "restdate", "parking": "parking"},          # 관광지
    "14": {"opening_hours": "usetimeculture", "closed_days": "restdateculture", "parking": "parkingculture"},  # 문화시설
    "25": {"opening_hours": None, "closed_days": None, "parking": None},                            # 여행코스(운영시간 개념 없음)
    "28": {"opening_hours": "usetimeleports", "closed_days": "restdateleports", "parking": "parkingleports"},  # 레포츠
    "32": {"opening_hours": "checkintime", "closed_days": None, "parking": "parkinglodging"},        # 숙박(체크인시간으로 대체)
    "39": {"opening_hours": "opentimefood", "closed_days": "restdatefood", "parking": "parkingfood"},  # 음식점
}


def to_float_or_none(value):
    try:
        if value in (None, "", "0", 0):
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def clean_homepage(raw_html):
    """homepage 필드가 <a href="...">...</a> 형태 HTML로 오는 경우가 많아 href만 추출."""
    if not raw_html:
        return ""
    if "href=" in raw_html:
        try:
            return raw_html.split('href="')[1].split('"')[0]
        except IndexError:
            return raw_html
    return raw_html


def build_attraction_row(content_id, content_type_id, name, region, address, lat, lon,
                          description="", opening_hours="", closed_days="", parking="",
                          homepage="", image_url="", modified_time=""):
    """ATTRACTION_COLUMNS 순서에 맞는 행(dict) 생성. data_source/collected_date 자동 부여."""
    location_missing = (not address) and (lat is None or lon is None)
    return {
        "content_id": content_id,
        "content_type_id": content_type_id,
        "name": (name or "").strip(),
        "region": region,
        "address": (address or "").strip(),
        "latitude": lat,
        "longitude": lon,
        "description": (description or "").strip(),
        "opening_hours": (opening_hours or "").strip(),
        "closed_days": (closed_days or "").strip(),
        "parking": (parking or "").strip(),
        "homepage": clean_homepage(homepage),
        "image_url": image_url or "",
        "modified_time": modified_time or "",
        "location_missing": location_missing,
        "data_source": DATA_SOURCE_NAME,
        "collected_date": TODAY,
    }
