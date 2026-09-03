"""
raw/tourapi/*.json 을 합쳐서 최종 CSV 2개를 만든다.
- output/tourapi_target_region_attractions.csv
- output/tourapi_target_region_festivals.csv

정제 규칙 (팀장 지시 기준):
- contentid 중복 제거
- 대상 4개 지역(인제/고성/영월/평창) 외 제거 (수집 단계에서 sigunguCode로 이미 필터링되지만 한 번 더 확인)
- 관광지명 앞뒤 공백 제거
- 위도/경도 숫자형 변환
- 주소+좌표가 모두 없는 항목은 별도 컬럼(location_missing)으로 표시 (삭제하지 않음)
- 운영시간/휴무일 정보를 찾지 못하면 빈 값으로 유지 (임의로 채우지 않음)
- data_source, collected_date 컬럼 추가
"""
import json

import pandas as pd

from config import RAW_DIR, OUTPUT_DIR, TARGET_SIGUNGU_NAMES, DATA_SOURCE_NAME
from attraction_schema import (
    ATTRACTION_COLUMNS, FESTIVAL_COLUMNS, INTRO_FIELD_MAP, TODAY,
    to_float_or_none, clean_homepage, build_attraction_row,
)


def load_json(filename):
    path = RAW_DIR / filename
    if not path.exists():
        print(f"[안내] {filename} 이(가) 없어 건너뜁니다.")
        return []
    with open(path, encoding="utf-8") as f:
        return json.load(f)["data"]


def merge_attractions():
    attractions = load_json("attractions.json")
    common_list = load_json("detail_common.json")
    intro_list = load_json("detail_intro.json")
    image_list = load_json("detail_images.json")

    common_by_id = {c["contentid"]: c for c in common_list if c.get("contentid")}
    intro_by_id = {c["contentid"]: c for c in intro_list if c.get("contentid")}

    images_by_id = {}
    for img in image_list:
        cid = img.get("contentid")
        if not cid:
            continue
        images_by_id.setdefault(cid, []).append(img.get("originimgurl") or img.get("smallimageurl") or "")

    rows = []
    seen_ids = set()

    for item in attractions:
        content_id = item.get("contentid")
        if not content_id or content_id in seen_ids:
            continue
        seen_ids.add(content_id)

        region = item.get("_target_region_name", "")
        if region not in TARGET_SIGUNGU_NAMES:
            continue  # 이중 안전장치: 대상 지역 외 제거

        content_type_id = item.get("contenttypeid", "")
        common = common_by_id.get(content_id, {})
        intro = intro_by_id.get(content_id, {})

        name = (item.get("title") or common.get("title") or "").strip()
        address = (item.get("addr1") or common.get("addr1") or "").strip()
        lat = to_float_or_none(item.get("mapy") or common.get("mapy"))
        lon = to_float_or_none(item.get("mapx") or common.get("mapx"))

        field_map = INTRO_FIELD_MAP.get(content_type_id, {})
        opening_hours = intro.get(field_map.get("opening_hours") or "", "") if field_map.get("opening_hours") else ""
        closed_days = intro.get(field_map.get("closed_days") or "", "") if field_map.get("closed_days") else ""
        parking = intro.get(field_map.get("parking") or "", "") if field_map.get("parking") else ""

        image_url = ""
        if content_id in images_by_id and images_by_id[content_id]:
            image_url = images_by_id[content_id][0]
        elif item.get("firstimage"):
            image_url = item.get("firstimage")

        location_missing = (not address) and (lat is None or lon is None)

        rows.append({
            "content_id": content_id,
            "content_type_id": content_type_id,
            "name": name,
            "region": region,
            "address": address,
            "latitude": lat,
            "longitude": lon,
            "description": (common.get("overview") or "").strip(),
            "opening_hours": (opening_hours or "").strip(),
            "closed_days": (closed_days or "").strip(),
            "parking": (parking or "").strip(),
            "homepage": clean_homepage(common.get("homepage", "")),
            "image_url": image_url,
            "modified_time": item.get("modifiedtime") or common.get("modifiedtime") or "",
            "location_missing": location_missing,
            "data_source": DATA_SOURCE_NAME,
            "collected_date": TODAY,
        })

    df = pd.DataFrame(rows, columns=ATTRACTION_COLUMNS)
    out_path = OUTPUT_DIR / "tourapi_target_region_attractions.csv"
    df.to_csv(out_path, index=False, encoding="utf-8-sig")
    print(f"저장 완료: {out_path} ({len(df)}행)")
    if df["location_missing"].any():
        n = int(df["location_missing"].sum())
        print(f"  [안내] 주소·좌표가 모두 없는 항목 {n}건 -> location_missing=True 로 표시됨")
    return df


def merge_festivals():
    festivals = load_json("festivals.json")

    rows = []
    seen_ids = set()
    for item in festivals:
        content_id = item.get("contentid")
        if not content_id or content_id in seen_ids:
            continue
        seen_ids.add(content_id)

        region = item.get("_target_region_name", "")
        if region not in TARGET_SIGUNGU_NAMES:
            continue

        rows.append({
            "content_id": content_id,
            "festival_name": (item.get("title") or "").strip(),
            "region": region,
            "address": (item.get("addr1") or "").strip(),
            "latitude": to_float_or_none(item.get("mapy")),
            "longitude": to_float_or_none(item.get("mapx")),
            "start_date": item.get("eventstartdate", ""),
            "end_date": item.get("eventenddate", ""),
            "description": (item.get("overview") or "").strip(),
            "image_url": item.get("firstimage", ""),
            "data_source": DATA_SOURCE_NAME,
            "collected_date": TODAY,
        })

    df = pd.DataFrame(rows, columns=FESTIVAL_COLUMNS)
    out_path = OUTPUT_DIR / "tourapi_target_region_festivals.csv"
    df.to_csv(out_path, index=False, encoding="utf-8-sig")
    print(f"저장 완료: {out_path} ({len(df)}행)")
    return df


def main():
    print("관광지 통합 테이블 생성 중...")
    merge_attractions()
    print("\n행사·축제 테이블 생성 중...")
    merge_festivals()


if __name__ == "__main__":
    main()
