"""
raw/tourapi/wellness_attractions.json 의 wellnessThemaCd를 content_id 기준으로
기존 output/*.csv 에 컬럼으로 추가한다.

⚠ 실제 데이터 확인 결과: 일부 웰니스 콘텐츠는 KorService2 areaBasedList2 응답의
   areacode/sigungucode 필드가 비어있어 02_fetch_attractions.py의 지역 필터에 걸리지
   않는 경우가 있었다 (주소(addr1)는 정상 존재). 이런 콘텐츠는 기존 테이블에서 누락되므로,
   웰니스 API 목록에는 있는데 기존 CSV에는 없는 항목을 찾아 새 행으로 추가한다.
   (상세 설명·운영시간은 detailCommon2/detailIntro2를 그 자리에서 추가 호출해 채운다)

추가 컬럼:
- wellness_theme_code : 예) EX050400
- wellness_theme_name : 예) 힐링 명상
- 웰니스 API에 목록으로 없는 관광지는 두 컬럼 모두 빈 값 유지 (임의 채움 없음)
"""
import json

import pandas as pd

from common import call_api
from config import RAW_DIR, OUTPUT_DIR, WELLNESS_THEME_CODES
from attraction_schema import INTRO_FIELD_MAP, build_attraction_row


def load_wellness_items():
    path = RAW_DIR / "wellness_attractions.json"
    if not path.exists():
        raise RuntimeError("wellness_attractions.json이 없습니다. 먼저 07_fetch_wellness_theme.py를 실행해주세요.")
    with open(path, encoding="utf-8") as f:
        wrapper = json.load(f)
    return wrapper["data"]


def fetch_detail_for_missing(content_id, content_type_id):
    """기존 테이블에 없는 웰니스 콘텐츠를 위해 KorService2에서 상세정보를 보충 조회.
    detailCommon2/detailImage2는 contentId 외 파라미터를 주면 에러가 나서 contentId만 전달."""
    description, homepage, image_url, modified_time = "", "", "", ""
    opening_hours, closed_days, parking = "", "", ""

    try:
        common_data = call_api("detailCommon2", {"contentId": content_id})
        items = common_data.get("response", {}).get("body", {}).get("items", "")
        common_item = items.get("item") if isinstance(items, dict) else None
        if isinstance(common_item, list):
            common_item = common_item[0] if common_item else None
        if common_item:
            description = common_item.get("overview", "")
            homepage = common_item.get("homepage", "")
            image_url = common_item.get("firstimage", "")
            modified_time = common_item.get("modifiedtime", "")
    except Exception as e:  # noqa: BLE001
        print(f"    [안내] detailCommon2 보충 조회 실패(contentId={content_id}): {e}")

    try:
        intro_data = call_api("detailIntro2", {"contentId": content_id, "contentTypeId": content_type_id})
        items = intro_data.get("response", {}).get("body", {}).get("items", "")
        intro_item = items.get("item") if isinstance(items, dict) else None
        if isinstance(intro_item, list):
            intro_item = intro_item[0] if intro_item else None
        if intro_item:
            field_map = INTRO_FIELD_MAP.get(content_type_id, {})
            if field_map.get("opening_hours"):
                opening_hours = intro_item.get(field_map["opening_hours"], "")
            if field_map.get("closed_days"):
                closed_days = intro_item.get(field_map["closed_days"], "")
            if field_map.get("parking"):
                parking = intro_item.get(field_map["parking"], "")
    except Exception as e:  # noqa: BLE001
        print(f"    [안내] detailIntro2 보충 조회 실패(contentId={content_id}): {e}")

    return description, opening_hours, closed_days, parking, homepage, image_url, modified_time


def apply_wellness_to_attractions(csv_path):
    if not csv_path.exists():
        print(f"[안내] {csv_path.name} 이(가) 없어 건너뜁니다. 먼저 05_merge_to_csv.py를 실행해주세요.")
        return

    df = pd.read_csv(csv_path, dtype={"content_id": str})
    wellness_items = load_wellness_items()

    existing_ids = set(df["content_id"].astype(str))
    theme_map = {}
    missing_items = []

    for w in wellness_items:
        content_id = str(w.get("contentId", ""))
        theme_code = w.get("wellnessThemaCd", "")
        if not content_id or not theme_code:
            continue
        theme_map.setdefault(content_id, theme_code)
        if content_id not in existing_ids:
            missing_items.append(w)

    # 1) 기존 행에 테마 컬럼 적용
    df["wellness_theme_code"] = df["content_id"].astype(str).map(theme_map).fillna("")
    df["wellness_theme_name"] = df["wellness_theme_code"].map(WELLNESS_THEME_CODES).fillna("")

    # 2) 기존 테이블에 없던 웰니스 콘텐츠는 새 행으로 추가
    new_rows = []
    if missing_items:
        print(f"기존 테이블에 없는 웰니스 콘텐츠 {len(missing_items)}건 발견 -> 상세정보 보충 조회 후 새 행으로 추가")
    for w in missing_items:
        content_id = str(w.get("contentId"))
        content_type_id = str(w.get("contentTypeId", ""))
        name = w.get("title", "")
        region = w.get("_target_region_name", "")
        address = w.get("baseAddr", "")
        lat = w.get("mapY")
        lon = w.get("mapX")
        lat = float(lat) if lat not in (None, "") else None
        lon = float(lon) if lon not in (None, "") else None

        print(f"  보충 조회 중: {name} (contentId={content_id})")
        description, opening_hours, closed_days, parking, homepage, image_url, modified_time = \
            fetch_detail_for_missing(content_id, content_type_id)

        row = build_attraction_row(
            content_id=content_id, content_type_id=content_type_id, name=name,
            region=region, address=address, lat=lat, lon=lon,
            description=description, opening_hours=opening_hours, closed_days=closed_days,
            parking=parking, homepage=homepage, image_url=image_url, modified_time=modified_time,
        )
        theme_code = w.get("wellnessThemaCd", "")
        row["wellness_theme_code"] = theme_code
        row["wellness_theme_name"] = WELLNESS_THEME_CODES.get(theme_code, "")
        new_rows.append(row)
        existing_ids.add(content_id)  # 같은 웰니스 콘텐츠가 다른 콘텐츠타입으로 중복 안 되도록

    if new_rows:
        df = pd.concat([df, pd.DataFrame(new_rows)], ignore_index=True)

    df.to_csv(csv_path, index=False, encoding="utf-8-sig")

    tagged = int((df["wellness_theme_code"] != "").sum())
    print(f"{csv_path.name}: 전체 {len(df)}행 (신규 {len(new_rows)}행 포함) 중 {tagged}행에 웰니스 테마 태그 부여")


def apply_wellness_to_festivals(csv_path):
    """축제 CSV는 새 행 추가 없이 태그만 적용 (웰니스 API의 축제 콘텐츠는 기존 로직 그대로)."""
    if not csv_path.exists():
        print(f"[안내] {csv_path.name} 이(가) 없어 건너뜁니다.")
        return

    df = pd.read_csv(csv_path, dtype={"content_id": str})
    wellness_items = load_wellness_items()

    theme_map = {}
    for w in wellness_items:
        content_id = str(w.get("contentId", ""))
        theme_code = w.get("wellnessThemaCd", "")
        if content_id and theme_code:
            theme_map.setdefault(content_id, theme_code)

    df["wellness_theme_code"] = df["content_id"].astype(str).map(theme_map).fillna("")
    df["wellness_theme_name"] = df["wellness_theme_code"].map(WELLNESS_THEME_CODES).fillna("")
    df.to_csv(csv_path, index=False, encoding="utf-8-sig")

    tagged = int((df["wellness_theme_code"] != "").sum())
    print(f"{csv_path.name}: 전체 {len(df)}행 중 {tagged}행에 웰니스 테마 태그 부여")


def main():
    apply_wellness_to_attractions(OUTPUT_DIR / "tourapi_target_region_attractions.csv")
    apply_wellness_to_festivals(OUTPUT_DIR / "tourapi_target_region_festivals.csv")


if __name__ == "__main__":
    main()
