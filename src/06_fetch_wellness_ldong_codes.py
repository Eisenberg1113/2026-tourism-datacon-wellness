"""
⑦ ldongCode (WellnessTursmService)
- KorService2의 areaCode2와 별개 체계인 "법정동코드"를 조회한다.
- lDongListYn=N + 파라미터 없음 -> 시/도 목록 (강원특별자치도의 lDongRegnCd 확인)
- lDongListYn=N + lDongRegnCd=강원코드 -> 강원 내 시군구 목록 (인제/고성/영월/평창 lDongSignguCd 확인)

결과:
- raw/tourapi/wellness_ldong_codes.json : 원본 그대로 보관
- raw/tourapi/wellness_ldong_codes_resolved.json : 이후 스크립트용 정리본
"""
import json

from common import fetch_all_pages, save_raw_json
from config import GANGWON_AREA_NAME, TARGET_SIGUNGU_NAMES, WELLNESS_BASE_URL, WELLNESS_LANG_DIV_CD, RAW_DIR


def main():
    print("1) 웰니스 API 기준 시/도 목록 조회...")
    sido_list = fetch_all_pages(
        "ldongCode",
        {"langDivCd": WELLNESS_LANG_DIV_CD, "lDongListYn": "N"},
        base_url=WELLNESS_BASE_URL,
    )

    gangwon = next((x for x in sido_list if x.get("name") == GANGWON_AREA_NAME), None)
    if gangwon is None:
        gangwon = next((x for x in sido_list if "강원" in x.get("name", "")), None)
    if gangwon is None:
        raise RuntimeError(
            f"웰니스 API 시/도 목록에서 '{GANGWON_AREA_NAME}'을 찾지 못했습니다. "
            f"raw/tourapi/wellness_ldong_codes.json을 열어 정확한 명칭을 확인해주세요."
        )

    gangwon_ldong_regn_cd = gangwon["code"]
    print(f"   -> 강원 lDongRegnCd = {gangwon_ldong_regn_cd} (name='{gangwon['name']}')")

    print("2) 강원 내 시군구(법정동) 목록 조회...")
    sigungu_list = fetch_all_pages(
        "ldongCode",
        {"langDivCd": WELLNESS_LANG_DIV_CD, "lDongListYn": "N", "lDongRegnCd": gangwon_ldong_regn_cd},
        base_url=WELLNESS_BASE_URL,
    )

    resolved = {}
    missing = []
    for target_name in TARGET_SIGUNGU_NAMES:
        match = next((x for x in sigungu_list if x.get("name") == target_name), None)
        if match:
            resolved[target_name] = match["code"]
        else:
            missing.append(target_name)

    if missing:
        print(f"   [주의] 다음 지역을 정확히 매칭하지 못했습니다: {missing}")
        print("   raw/tourapi/wellness_ldong_codes.json에서 명칭을 확인해주세요.")

    save_raw_json("wellness_ldong_codes.json", {"sido_list": sido_list, "gangwon_sigungu_list": sigungu_list})

    resolved_payload = {
        "gangwon_ldong_regn_cd": gangwon_ldong_regn_cd,
        "target_ldong_signgu_codes": resolved,  # {"인제군": "...", ...}
    }
    resolved_path = RAW_DIR / "wellness_ldong_codes_resolved.json"
    with open(resolved_path, "w", encoding="utf-8") as f:
        json.dump(resolved_payload, f, ensure_ascii=False, indent=2)
    print(f"정리본 저장 완료: {resolved_path}")
    print(json.dumps(resolved_payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
