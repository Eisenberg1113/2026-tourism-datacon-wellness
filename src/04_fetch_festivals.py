"""
⑥ searchFestival2
- eventStartDate는 필수 파라미터라서, 넉넉하게 과거 시점(기본 2024-01-01)부터
  현재 등록된 모든 행사(진행예정 + 최근 종료 포함)를 넓게 잡아 조회한다.
- 결과: raw/tourapi/festivals.json
"""
import json

from common import fetch_all_pages, save_raw_json
from config import RAW_DIR

# 필요시 조정: 너무 좁으면 최근에 이미 시작한 축제가 누락될 수 있음
EVENT_START_DATE_FROM = "20240101"


def load_resolved_area_codes():
    path = RAW_DIR / "area_codes_resolved.json"
    if not path.exists():
        raise RuntimeError("area_codes_resolved.json이 없습니다. 먼저 01_fetch_area_codes.py를 실행해주세요.")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def main():
    resolved = load_resolved_area_codes()
    gangwon_area_code = resolved["gangwon_area_code"]
    sigungu_codes = resolved["target_sigungu_codes"]

    all_items = []
    for region_name, sigungu_code in sigungu_codes.items():
        print(f"\n[{region_name}] 축제·행사 수집 중...")
        items = fetch_all_pages(
            "searchFestival2",
            {
                "areaCode": gangwon_area_code,
                "sigunguCode": sigungu_code,
                "eventStartDate": EVENT_START_DATE_FROM,
                "arrange": "A",
            },
        )
        for it in items:
            it["_target_region_name"] = region_name
        all_items.extend(items)

    print(f"\n총 축제·행사 수집 건수: {len(all_items)}")
    save_raw_json("festivals.json", all_items)


if __name__ == "__main__":
    main()
