"""
M5. 이동 효율 지표용 데이터 - 관광지 간 거리 계산

⚠ 실제 도로 이동시간이 아니라 좌표 기반 직선거리(haversine)를 사용한 근사치입니다.
   카카오맵/티맵 등 길찾기 API로 실제 도로 거리·소요시간을 받으면 더 정확해지는데,
   그건 M6(웹 서비스) 단계에서 사용자가 코스를 선택한 시점에 실시간으로 조회하는 게
   맞다고 판단해서(공모전 공지: 로컬DB 대신 실시간 API 호출 권장), 여기서는 점수 산정용
   근사 지표로 직선거리만 계산합니다.

같은 지역(region) 내 관광지끼리만 쌍을 만듭니다 (당일치기 코스는 지역 내 이동이 기본이므로).

산출물:
- output/attraction_distances.csv
  컬럼: region, from_content_id, from_name, to_content_id, to_name,
        distance_km, estimated_time_min, distance_basis
"""
import itertools
import math

import pandas as pd

from scoring_config import ATTRACTIONS_CSV, OUTPUT_DIR

OUTPUT_PATH = OUTPUT_DIR / "attraction_distances.csv"
ANOMALY_PATH = OUTPUT_DIR / "coordinate_anomalies.csv"

# 강원 지역 대략적 위경도 범위 (이 범위를 벗어나면 좌표 오류로 간주)
GANGWON_LAT_RANGE = (36.5, 39.0)
GANGWON_LON_RANGE = (127.0, 130.0)

# 강원 산간 지방도로 기준 평균 주행속도 가정 (실제 도로 사정에 따라 편차 큼 -> 근사치)
ASSUMED_AVG_SPEED_KMH = 35


def haversine_km(lat1, lon1, lat2, lon2):
    R = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def main():
    df = pd.read_csv(ATTRACTIONS_CSV, dtype={"content_id": str})
    df = df.dropna(subset=["latitude", "longitude"])
    df = df[df["location_missing"] != True]  # noqa: E712 - 좌표 없는 건 제외

    # ⚠ 좌표 오류(강원 범위를 벗어난 위경도) 필터링 - 거리 계산에서 제외하고 별도 리포트
    in_range = (
        df["latitude"].between(*GANGWON_LAT_RANGE) & df["longitude"].between(*GANGWON_LON_RANGE)
    )
    anomalies = df[~in_range]
    if len(anomalies):
        anomalies[["content_id", "name", "region", "address", "latitude", "longitude"]].to_csv(
            ANOMALY_PATH, index=False, encoding="utf-8-sig"
        )
        print(f"[주의] 강원 범위를 벗어난 좌표 {len(anomalies)}건 발견 -> {ANOMALY_PATH} (거리 계산에서 제외됨)")
        print(anomalies[["name", "region", "latitude", "longitude"]].to_string())
        print()
    df = df[in_range]

    rows = []
    for region, g in df.groupby("region"):
        items = g[["content_id", "name", "latitude", "longitude"]].to_dict("records")
        print(f"{region}: {len(items)}개 관광지 -> {len(items)*(len(items)-1)//2}개 쌍 계산 중...")

        for a, b in itertools.combinations(items, 2):
            dist = haversine_km(a["latitude"], a["longitude"], b["latitude"], b["longitude"])
            est_time = (dist / ASSUMED_AVG_SPEED_KMH) * 60  # 분 단위
            rows.append({
                "region": region,
                "from_content_id": a["content_id"], "from_name": a["name"],
                "to_content_id": b["content_id"], "to_name": b["name"],
                "distance_km": round(dist, 2),
                "estimated_time_min": round(est_time, 1),
                "distance_basis": "직선거리(haversine) 근사치, 실도로거리 아님",
            })

    out_df = pd.DataFrame(rows)
    out_df.to_csv(OUTPUT_PATH, index=False, encoding="utf-8-sig")
    print(f"\n총 {len(out_df)}개 쌍 저장 완료 -> {OUTPUT_PATH}")
    print(out_df.groupby("region").size())


if __name__ == "__main__":
    main()
