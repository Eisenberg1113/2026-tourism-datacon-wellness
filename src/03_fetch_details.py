"""
③ detailCommon2  -> raw/tourapi/detail_common.json  (설명, 주소, 홈페이지 등 공통정보)
④ detailIntro2   -> raw/tourapi/detail_intro.json    (운영시간, 휴무일, 주차 등 이용정보)
⑤ detailImage2   -> raw/tourapi/detail_images.json   (대표/추가 이미지)

02_fetch_attractions.py에서 얻은 contentid 목록을 기준으로 각 상세 API를 순차 호출한다.
요청 수가 많아질 수 있으므로(관광지당 3회) REQUEST_DELAY_SEC로 서버 부담을 조절한다.
"""
import json

from common import call_api, save_raw_json
from config import RAW_DIR


def load_unique_contents():
    path = RAW_DIR / "attractions.json"
    if not path.exists():
        raise RuntimeError("attractions.json이 없습니다. 먼저 02_fetch_attractions.py를 실행해주세요.")
    with open(path, encoding="utf-8") as f:
        wrapper = json.load(f)

    items = wrapper["data"]
    seen = set()
    unique = []
    for it in items:
        content_id = it.get("contentid")
        content_type_id = it.get("contenttypeid")
        key = (content_id, content_type_id)
        if content_id and key not in seen:
            seen.add(key)
            unique.append({"contentid": content_id, "contenttypeid": content_type_id})
    return unique


def fetch_detail_common(content_id: str, content_type_id: str) -> dict | None:
    data = call_api(
        "detailCommon2",
        {
            "contentId": content_id,
            "contentTypeId": content_type_id,
            "defaultYN": "Y",
            "firstImageYN": "Y",
            "areacodeYN": "Y",
            "catcodeYN": "Y",
            "addrinfoYN": "Y",
            "mapinfoYN": "Y",
            "overviewYN": "Y",
        },
    )
    items = data.get("response", {}).get("body", {}).get("items", "")
    item = items.get("item") if isinstance(items, dict) else None
    if isinstance(item, list):
        item = item[0] if item else None
    return item


def fetch_detail_intro(content_id: str, content_type_id: str) -> dict | None:
    data = call_api("detailIntro2", {"contentId": content_id, "contentTypeId": content_type_id})
    items = data.get("response", {}).get("body", {}).get("items", "")
    item = items.get("item") if isinstance(items, dict) else None
    if isinstance(item, list):
        item = item[0] if item else None
    return item


def fetch_detail_images(content_id: str) -> list:
    data = call_api("detailImage2", {"contentId": content_id, "imageYN": "Y", "subImageYN": "Y"})
    items = data.get("response", {}).get("body", {}).get("items", "")
    item = items.get("item") if isinstance(items, dict) else []
    if isinstance(item, dict):
        item = [item]
    return item or []


def main():
    unique_contents = load_unique_contents()
    total = len(unique_contents)
    print(f"상세정보 수집 대상: {total}건 (관광지당 최대 3회 호출)")

    common_results, intro_results, image_results = [], [], []
    failed = []

    for idx, c in enumerate(unique_contents, start=1):
        content_id, content_type_id = c["contentid"], c["contenttypeid"]
        print(f"[{idx}/{total}] contentid={content_id} 처리 중...")
        try:
            common_item = fetch_detail_common(content_id, content_type_id)
            if common_item:
                common_results.append(common_item)

            intro_item = fetch_detail_intro(content_id, content_type_id)
            if intro_item:
                intro_results.append(intro_item)

            images = fetch_detail_images(content_id)
            image_results.extend(images)
        except Exception as e:  # noqa: BLE001
            print(f"  [실패] contentid={content_id}: {e}")
            failed.append({"contentid": content_id, "contenttypeid": content_type_id, "error": str(e)})

        # 중간 저장(중단되어도 지금까지 결과는 남도록) - 50건마다 스냅샷
        if idx % 50 == 0:
            save_raw_json("detail_common.json", common_results)
            save_raw_json("detail_intro.json", intro_results)
            save_raw_json("detail_images.json", image_results)

    save_raw_json("detail_common.json", common_results)
    save_raw_json("detail_intro.json", intro_results)
    save_raw_json("detail_images.json", image_results)

    if failed:
        save_raw_json("detail_fetch_failures.json", failed)
        print(f"\n[주의] {len(failed)}건 수집 실패. detail_fetch_failures.json 확인 후 재시도해주세요.")

    print("\n상세정보 수집 완료.")


if __name__ == "__main__":
    main()
