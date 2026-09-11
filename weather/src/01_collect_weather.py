"""
M5. 날씨 적합도 지표용 데이터 수집

4개 지역(인제·고성·영월·평창) x 12개월(2025-07~2026-06) x 4개 기상 항목(기온/강수/바람/구름)
각 지역 대표좌표에서 가장 가까운 관측지점의 월자료를 수집한다.

산출물: output/weather_temperature.csv, weather_precipitation.csv, weather_wind.csv, weather_cloud.csv
        output/weather_fetch_failures.csv (실패 건 있을 때만)
"""
import pandas as pd

from common import fetch_nearest_station
from config import ENDPOINTS, REGION_COORDS, TARGET_MONTHS, OUTPUT_DIR


def collect_one(endpoint_name: str, endpoint_file: str) -> pd.DataFrame:
    rows = []
    failures = []

    for region, (lat, lon) in REGION_COORDS.items():
        for month in TARGET_MONTHS:
            print(f"[{endpoint_name}] {region} {month} 조회 중...")
            try:
                data = fetch_nearest_station(endpoint_file, month, lat, lon)
                if data is None:
                    print(f"  [안내] 데이터 없음: {region} {month}")
                    failures.append({"endpoint": endpoint_name, "region": region, "month": month, "reason": "empty"})
                    continue
                data["region"] = region
                data["query_month"] = month
                rows.append(data)
            except Exception as e:  # noqa: BLE001
                print(f"  [실패] {region} {month}: {e}")
                failures.append({"endpoint": endpoint_name, "region": region, "month": month, "reason": str(e)})

    df = pd.DataFrame(rows)
    if failures:
        fail_path = OUTPUT_DIR / "weather_fetch_failures.csv"
        pd.DataFrame(failures).to_csv(fail_path, mode="a", index=False,
                                       header=not fail_path.exists(), encoding="utf-8-sig")
    return df


def main():
    for endpoint_name, endpoint_file in ENDPOINTS.items():
        df = collect_one(endpoint_name, endpoint_file)
        out_path = OUTPUT_DIR / f"weather_{endpoint_name}.csv"
        df.to_csv(out_path, index=False, encoding="utf-8-sig")
        print(f"\n저장 완료: {out_path} ({len(df)}행)\n")


if __name__ == "__main__":
    main()
