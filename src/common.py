"""
TourAPI 요청 공통 유틸리티.
- 페이지 전체 순회
- 일시적 오류 재시도
- 원본 JSON 그대로 raw/tourapi/ 에 저장
"""
import json
import time
from datetime import datetime, timezone

import requests

from config import BASE_URL, MOBILE_OS, MOBILE_APP, NUM_OF_ROWS, REQUEST_DELAY_SEC, SERVICE_KEY, RAW_DIR, DATA_SOURCE_INTERNAL_NOTE

COLLECTED_AT = datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def call_api(endpoint: str, extra_params: dict, page_no: int = 1, num_of_rows: int = NUM_OF_ROWS,
             max_retries: int = 3, base_url: str = BASE_URL) -> dict:
    """TourAPI 계열 엔드포인트 1페이지 호출. 실패 시 최대 max_retries회 재시도.
    base_url을 넘기면 다른 서비스(예: WellnessTursmService)도 동일 로직으로 호출 가능."""
    url = f"{base_url}/{endpoint}"
    params = {
        "serviceKey": SERVICE_KEY,
        "MobileOS": MOBILE_OS,
        "MobileApp": MOBILE_APP,
        "_type": "json",
        "pageNo": page_no,
        "numOfRows": num_of_rows,
        **extra_params,
    }

    last_error = None
    for attempt in range(1, max_retries + 1):
        try:
            resp = requests.get(url, params=params, timeout=15)
            resp.raise_for_status()
            data = resp.json()

            header = data.get("response", {}).get("header", {})
            result_code = header.get("resultCode")
            if result_code not in (None, "0000", "00"):
                raise RuntimeError(f"{endpoint} API 오류 응답: {header}")

            return data
        except Exception as e:  # noqa: BLE001 - 재시도 목적의 광범위 예외 처리
            last_error = e
            wait = attempt * 1.5
            print(f"  [재시도 {attempt}/{max_retries}] {endpoint} 호출 실패: {e} -> {wait:.1f}초 후 재시도")
            time.sleep(wait)

    raise RuntimeError(f"{endpoint} 호출 {max_retries}회 모두 실패: {last_error}")


def fetch_all_pages(endpoint: str, extra_params: dict, num_of_rows: int = NUM_OF_ROWS,
                     base_url: str = BASE_URL) -> list:
    """모든 페이지를 순회하며 item 리스트를 합쳐서 반환."""
    all_items = []
    page_no = 1
    total_count = None

    while True:
        data = call_api(endpoint, extra_params, page_no=page_no, num_of_rows=num_of_rows, base_url=base_url)
        body = data.get("response", {}).get("body", {})
        total_count = body.get("totalCount", 0)
        items = body.get("items", "")

        # items가 빈 문자열("")로 오는 경우(결과 없음) 처리
        item_list = []
        if isinstance(items, dict):
            item_list = items.get("item", [])
            if isinstance(item_list, dict):  # 결과가 1건이면 dict로 옴 -> 리스트로 통일
                item_list = [item_list]

        all_items.extend(item_list)
        print(f"  {endpoint} page {page_no}: {len(item_list)}건 (누적 {len(all_items)}/{total_count})")

        time.sleep(REQUEST_DELAY_SEC)

        if len(all_items) >= total_count or not item_list:
            break
        page_no += 1

    return all_items


def save_raw_json(filename: str, payload) -> None:
    """수집 메타데이터(출처, 수집일시)를 포함해 원본 JSON을 raw/tourapi/에 저장."""
    out_path = RAW_DIR / filename
    wrapper = {
        "source": DATA_SOURCE_INTERNAL_NOTE,  # 내부 캐시 메타데이터용. 서비스 화면 표기는 "출처: ⓒ한국관광공사"만 사용
        "collected_at": COLLECTED_AT,
        "count": len(payload) if isinstance(payload, list) else None,
        "data": payload,
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(wrapper, f, ensure_ascii=False, indent=2)
    print(f"저장 완료: {out_path}")
