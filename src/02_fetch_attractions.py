"""
② areaBasedList2
- 인제/고성/영월/평창 x (관광지/문화시설/여행코스/레포츠/숙박/음식점) 조합으로
  전체 목록을 수집해 raw/tourapi/attractions.json 에 저장.
- 행사·축제(contentTypeId=15)는 searchFestival2로 별도 수집하므로 여기서는 제외.

사전 조건: 01_fetch_area_codes.py를 먼저 실행해 area_codes_resolved.json이 있어야 함.
"""
import json

from common import fetch_all_pages, save_raw_json
from config import CONTENT_TYPE_IDS, RAW_DIR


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

    if not sigungu_codes:
        raise RuntimeError("대상 시군구 코드가 비어 있습니다. area_codes_resolved.json을 확인해주세요.")

    all_items = []
    for region_name, sigungu_code in sigungu_codes.items():
        for content_type_id, content_type_name in CONTENT_TYPE_IDS.items():
            print(f"\n[{region_name} / {content_type_name}] 목록 수집 중...")
            items = fetch_all_pages(
                "areaBasedList2",
                {
                    "areaCode": gangwon_area_code,
                    "sigunguCode": sigungu_code,
                    "contentTypeId": content_type_id,
                    "arrange": "A",  # 제목순 정렬 (안정적인 페이지네이션을 위해)
                },
            )
            # 나중에 구분하기 쉽도록 지역명을 붙여둠 (원본 필드는 그대로 보존)
            for it in items:
                it["_target_region_name"] = region_name
                it["_target_content_type_name"] = content_type_name
            all_items.extend(items)

    print(f"\n총 수집 건수(중복 포함 가능): {len(all_items)}")
    save_raw_json("attractions.json", all_items)


if __name__ == "__main__":
    main()
