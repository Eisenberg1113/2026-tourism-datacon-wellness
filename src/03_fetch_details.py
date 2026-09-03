"""
③ detailCommon2  -> raw/tourapi/detail_common.json  (설명, 주소, 홈페이지 등 공통정보)
④ detailIntro2   -> raw/tourapi/detail_intro.json    (운영시간, 휴무일, 주차 등 이용정보)
⑤ detailImage2   -> raw/tourapi/detail_images.json   (대표/추가 이미지)

02_fetch_attractions.py에서 얻은 contentid 목록을 기준으로 각 상세 API를 순차 호출한다.
요청 수가 많아질 수 있으므로(관광지당 3회) REQUEST_DELAY_SEC로 서버 부담을 조절한다.

⚠ 이어하기(resume) 지원: raw/tourapi/detail_fetch_progress.json 에 엔드포인트별로
   "이미 시도 완료한 contentid" 목록을 기록해둔다. 중간에 멈추고(특히 일일 트래픽
   한도 초과로 429가 날 때) 다시 실행하면, 이미 완료한 항목은 재호출하지 않고
   남은 항목만 이어서 수집한다. (개발계정 기준 일일 트래픽 1,000건 제한)
"""
import json

from common import call_api, save_raw_json
from config import RAW_DIR

PROGRESS_PATH = RAW_DIR / "detail_fetch_progress.json"
# 연속으로 이만큼 실패하면 "쿼터 소진"으로 보고 조기 중단 (남은 항목 재시도로 시간 낭비 방지)
MAX_CONSECUTIVE_FAILURES = 8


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


def load_existing(filename):
    path = RAW_DIR / filename
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as f:
        return json.load(f).get("data", [])


def load_progress():
    if not PROGRESS_PATH.exists():
        return {"common_done": [], "intro_done": [], "images_done": []}
    with open(PROGRESS_PATH, encoding="utf-8") as f:
        return json.load(f)


def save_progress(progress):
    with open(PROGRESS_PATH, "w", encoding="utf-8") as f:
        json.dump(progress, f, ensure_ascii=False, indent=2)


def fetch_detail_common(content_id: str, content_type_id: str) -> dict | None:
    # ⚠ 2026-09 기준 실제 API 테스트 결과: contentId 외의 파라미터(contentTypeId, YN 플래그 등)를
    #   추가하면 INVALID_REQUEST_PARAMETER_ERROR가 발생함. contentId만 넘겨야 정상 응답.
    # max_retries=1: 쿼터 소진 상황에서 자동 재시도로 시간 낭비하지 않기 위함 (스크립트 재실행으로 이어감)
    data = call_api("detailCommon2", {"contentId": content_id}, max_retries=1)
    items = data.get("response", {}).get("body", {}).get("items", "")
    item = items.get("item") if isinstance(items, dict) else None
    if isinstance(item, list):
        item = item[0] if item else None
    return item


def fetch_detail_intro(content_id: str, content_type_id: str) -> dict | None:
    data = call_api("detailIntro2", {"contentId": content_id, "contentTypeId": content_type_id}, max_retries=1)
    items = data.get("response", {}).get("body", {}).get("items", "")
    item = items.get("item") if isinstance(items, dict) else None
    if isinstance(item, list):
        item = item[0] if item else None
    return item


def fetch_detail_images(content_id: str) -> list:
    # ⚠ contentId만 넘겨야 정상 응답 (imageYN/subImageYN 추가 시 에러)
    data = call_api("detailImage2", {"contentId": content_id}, max_retries=1)
    items = data.get("response", {}).get("body", {}).get("items", "")
    item = items.get("item") if isinstance(items, dict) else []
    if isinstance(item, dict):
        item = [item]
    return item or []


def main():
    unique_contents = load_unique_contents()
    total = len(unique_contents)

    common_results = load_existing("detail_common.json")
    intro_results = load_existing("detail_intro.json")
    image_results = load_existing("detail_images.json")
    progress = load_progress()
    common_done = set(progress["common_done"])
    intro_done = set(progress["intro_done"])
    images_done = set(progress["images_done"])

    already = len(common_done & intro_done & images_done)
    remaining = total - already
    print(f"상세정보 수집 대상: {total}건 (이미 완료: {already}건, 남은 항목: {remaining}건)")
    if already:
        print("  -> 이전 실행 이어하기 모드: 이미 완료한 항목은 재호출하지 않습니다.")

    failed = []
    consecutive_failures = 0
    quota_stopped = False

    for idx, c in enumerate(unique_contents, start=1):
        content_id, content_type_id = c["contentid"], c["contenttypeid"]

        if content_id in common_done and content_id in intro_done and content_id in images_done:
            continue  # 이미 세 엔드포인트 모두 완료

        print(f"[{idx}/{total}] contentid={content_id} 처리 중...")
        item_had_error = False

        if content_id not in common_done:
            try:
                common_item = fetch_detail_common(content_id, content_type_id)
                if common_item:
                    common_results.append(common_item)
                common_done.add(content_id)
            except Exception as e:  # noqa: BLE001
                print(f"  [실패] detailCommon2 contentid={content_id}: {e}")
                item_had_error = True

        if content_id not in intro_done:
            try:
                intro_item = fetch_detail_intro(content_id, content_type_id)
                if intro_item:
                    intro_results.append(intro_item)
                intro_done.add(content_id)
            except Exception as e:  # noqa: BLE001
                print(f"  [실패] detailIntro2 contentid={content_id}: {e}")
                item_had_error = True

        if content_id not in images_done:
            try:
                images = fetch_detail_images(content_id)
                image_results.extend(images)
                images_done.add(content_id)
            except Exception as e:  # noqa: BLE001
                print(f"  [실패] detailImage2 contentid={content_id}: {e}")
                item_had_error = True

        if item_had_error:
            consecutive_failures += 1
            failed.append({"contentid": content_id, "contenttypeid": content_type_id})
        else:
            consecutive_failures = 0

        # 중간 저장 - 20건마다 스냅샷 (진행 상황 포함)
        if idx % 20 == 0:
            save_raw_json("detail_common.json", common_results)
            save_raw_json("detail_intro.json", intro_results)
            save_raw_json("detail_images.json", image_results)
            save_progress({
                "common_done": list(common_done), "intro_done": list(intro_done), "images_done": list(images_done),
            })

        if consecutive_failures >= MAX_CONSECUTIVE_FAILURES:
            print(f"\n[중단] {MAX_CONSECUTIVE_FAILURES}건 연속 실패 -> 일일 트래픽 한도 초과일 가능성이 높습니다.")
            print("       공공데이터포털 트래픽은 보통 자정에 리셋됩니다. 잠시 후(또는 내일) 이 스크립트를 다시 실행하면")
            print("       이미 완료된 항목은 건너뛰고 남은 항목부터 이어서 수집합니다.")
            quota_stopped = True
            break

    save_raw_json("detail_common.json", common_results)
    save_raw_json("detail_intro.json", intro_results)
    save_raw_json("detail_images.json", image_results)
    save_progress({
        "common_done": list(common_done), "intro_done": list(intro_done), "images_done": list(images_done),
    })

    if failed:
        save_raw_json("detail_fetch_failures.json", failed)
        print(f"\n[주의] {len(failed)}건에서 오류 발생. detail_fetch_failures.json 확인 후 스크립트를 다시 실행해 재시도해주세요.")

    if quota_stopped:
        print("\n상세정보 수집이 중간에 멈췄습니다 (쿼터 소진 추정). 다시 실행해서 이어가세요.")
    else:
        print("\n상세정보 수집 완료.")


if __name__ == "__main__":
    main()

