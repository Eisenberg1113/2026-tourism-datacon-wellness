"""
⑧ areaBasedList (WellnessTursmService)
- 인제/고성/영월/평창 x (관광지/문화시설/여행코스/레포츠/숙박/음식점/축제행사) 조합으로
  목록을 조회하면 응답 항목에 wellnessThemaCd(웰니스 테마 코드)가 함께 내려온다.
- 별도로 테마코드를 파라미터로 걸 필요 없이, 이 서비스에 목록으로 잡히는 콘텐츠는
  이미 공사가 웰니스 콘텐츠로 분류해둔 것이므로 그대로 저장한다.

결과: raw/tourapi/wellness_attractions.json
사전 조건: 06_fetch_wellness_ldong_codes.py를 먼저 실행해야 함.
"""
import json

from common import fetch_all_pages, save_raw_json
from config import WELLNESS_CONTENT_TYPE_IDS, WELLNESS_BASE_URL, WELLNESS_LANG_DIV_CD, RAW_DIR


def load_resolved_ldong_codes():
    path = RAW_DIR / "wellness_ldong_codes_resolved.json"
    if not path.exists():
        raise RuntimeError("wellness_ldong_codes_resolved.json이 없습니다. 먼저 06_fetch_wellness_ldong_codes.py를 실행해주세요.")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def main():
    resolved = load_resolved_ldong_codes()
    gangwon_ldong_regn_cd = resolved["gangwon_ldong_regn_cd"]
    signgu_codes = resolved["target_ldong_signgu_codes"]

    if not signgu_codes:
        raise RuntimeError("대상 시군구(법정동) 코드가 비어 있습니다. wellness_ldong_codes_resolved.json을 확인해주세요.")

    all_items = []
    for region_name, signgu_code in signgu_codes.items():
        for content_type_id, content_type_name in WELLNESS_CONTENT_TYPE_IDS.items():
            print(f"\n[웰니스 / {region_name} / {content_type_name}] 목록 수집 중...")
            items = fetch_all_pages(
                "areaBasedList",
                {
                    "langDivCd": WELLNESS_LANG_DIV_CD,
                    "lDongRegnCd": gangwon_ldong_regn_cd,
                    "lDongSignguCd": signgu_code,
                    "contentTypeId": content_type_id,
                    "arrange": "A",
                },
                base_url=WELLNESS_BASE_URL,
            )
            for it in items:
                it["_target_region_name"] = region_name
                it["_target_content_type_name"] = content_type_name
            all_items.extend(items)

    print(f"\n총 웰니스 태그 콘텐츠 수집 건수: {len(all_items)}")
    save_raw_json("wellness_attractions.json", all_items)


if __name__ == "__main__":
    main()
