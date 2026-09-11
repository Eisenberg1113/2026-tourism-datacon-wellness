"""
기상청 API허브(sts_*.php류) 공통 호출/파싱 유틸.

응답이 고정 포맷 텍스트라, "#"으로 시작하는 설명 줄들 사이에서
실제 컬럼명이 담긴 헤더 줄("#   TM STN_ID ... =")을 찾아 자동으로 파싱한다.
-> 기온/강수/바람/구름 API가 컬럼 구성이 달라도 같은 파서로 처리 가능.
"""
import time

import requests

from config import BASE_URL, AUTH_KEY, REQUEST_DELAY_SEC


def fetch_raw(endpoint_file: str, tm: str, lat: float, lon: float) -> str:
    """월자료(임의의 위경도와 가까운 지점) 조회. tm 형식: 'YYYYMM'."""
    time.sleep(REQUEST_DELAY_SEC)
    url = f"{BASE_URL}/{endpoint_file}"
    params = {
        "tm1": tm.replace("-", ""),
        "tm2": tm.replace("-", ""),
        "lat": lat,
        "lon": lon,
        "help": "1",
        "disp": "1",
        "authKey": AUTH_KEY,
    }
    resp = requests.get(url, params=params, timeout=15)
    resp.raise_for_status()
    return resp.text


def parse_response(raw_text: str) -> list[dict]:
    """헤더 줄을 찾아 컬럼명을 얻고, 데이터 줄들을 dict 리스트로 반환."""
    lines = raw_text.strip().split("\n")

    header_cols = None
    rows = []

    for line in lines:
        line = line.rstrip("=").rstrip()
        if line.startswith("#"):
            content = line.lstrip("#").strip()
            # 실제 컬럼 헤더 줄은 첫 토큰이 'TM'인 것으로 식별
            tokens = content.split()
            if tokens and tokens[0] == "TM":
                header_cols = tokens
            continue

        if not line.strip():
            continue

        if header_cols is None:
            # 헤더를 못 찾았는데 데이터 줄이 나오면 이상 상황 -> 건너뜀
            continue

        values = line.split()
        if len(values) != len(header_cols):
            # 컬럼 수가 안 맞는 줄은 건너뜀 (예: 지점 없음 안내 메시지 등)
            continue

        rows.append(dict(zip(header_cols, values)))

    return rows


def fetch_nearest_station(endpoint_file: str, tm: str, lat: float, lon: float) -> dict | None:
    """근처 3개 지점 중 DST(거리)가 가장 가까운 지점의 데이터를 반환."""
    raw = fetch_raw(endpoint_file, tm, lat, lon)
    rows = parse_response(raw)
    if not rows:
        return None
    if "DST" in rows[0]:
        rows.sort(key=lambda r: float(r["DST"]))
    return rows[0]
