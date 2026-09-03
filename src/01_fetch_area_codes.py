"""
① areaCode2
- 파라미터 없이 호출 -> 시/도 목록 (강원특별자치도의 areaCode 확인)
- areaCode=강원코드로 호출 -> 강원 내 시군구 목록 (인제/고성/영월/평창 sigunguCode 확인)

결과:
- raw/tourapi/area_codes.json : 시도 목록 + 강원 시군구 전체 목록 원본 그대로 보관
- raw/tourapi/area_codes_resolved.json : 이후 스크립트들이 바로 쓸 수 있게
  {강원 areaCode, {시군구명: sigunguCode}} 형태로 정리한 결과
"""
import json

from common import fetch_all_pages, save_raw_json
from config import GANGWON_AREA_NAME, TARGET_SIGUNGU_NAMES, RAW_DIR


def main():
    print("1) 시/도 목록 조회...")
    sido_list = fetch_all_pages("areaCode2", {})

    gangwon = next((x for x in sido_list if x.get("name") == GANGWON_AREA_NAME), None)
    if gangwon is None:
        # 명칭이 다를 수 있어 '강원'이 포함된 항목으로 한 번 더 탐색
        gangwon = next((x for x in sido_list if "강원" in x.get("name", "")), None)
    if gangwon is None:
        raise RuntimeError(
            f"시/도 목록에서 '{GANGWON_AREA_NAME}'을 찾지 못했습니다. "
            f"raw/tourapi/area_codes.json을 열어 정확한 명칭을 확인해주세요."
        )

    gangwon_area_code = gangwon["code"]
    print(f"   -> 강원 areaCode = {gangwon_area_code} (name='{gangwon['name']}')")

    print("2) 강원 내 시군구 목록 조회...")
    sigungu_list = fetch_all_pages("areaCode2", {"areaCode": gangwon_area_code})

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
        print("   raw/tourapi/area_codes.json에서 명칭을 확인 후 config.py의 TARGET_SIGUNGU_NAMES를 조정해주세요.")

    # 원본 그대로 보관
    save_raw_json("area_codes.json", {"sido_list": sido_list, "gangwon_sigungu_list": sigungu_list})

    # 이후 스크립트가 바로 쓸 수 있는 정리본
    resolved_payload = {
        "gangwon_area_code": gangwon_area_code,
        "target_sigungu_codes": resolved,  # {"인제군": "5", ...} 형태
    }
    resolved_path = RAW_DIR / "area_codes_resolved.json"
    with open(resolved_path, "w", encoding="utf-8") as f:
        json.dump(resolved_payload, f, ensure_ascii=False, indent=2)
    print(f"정리본 저장 완료: {resolved_path}")
    print(json.dumps(resolved_payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
