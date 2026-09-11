"""
4개 기상 항목 CSV를 지역·월 기준으로 하나로 합치고,
"날씨 적합도" 지표의 초안 점수를 계산한다.

⚠ 이 점수 산식은 초안입니다. 실제 가중치·기준은 M5 담당자와 팀 논의로 확정해야 합니다.
   지금은 "기온이 온화하고, 비/바람/구름이 적을수록 적합도가 높다"는 단순 가정으로
   0~100점 정규화했습니다. (5개 지표 결합 방식은 별도 논의 필요)

산출물: output/weather_monthly_summary.csv
"""
import pandas as pd

from config import OUTPUT_DIR


def main():
    temp = pd.read_csv(OUTPUT_DIR / "weather_temperature.csv")[["region", "query_month", "TA_MAVG"]]
    precip = pd.read_csv(OUTPUT_DIR / "weather_precipitation.csv")[["region", "query_month", "RN_MSUM"]]
    wind = pd.read_csv(OUTPUT_DIR / "weather_wind.csv")[["region", "query_month", "WS_MAVG"]]
    cloud = pd.read_csv(OUTPUT_DIR / "weather_cloud.csv")[["region", "query_month", "TCA_MAVG"]]

    df = temp.merge(precip, on=["region", "query_month"]) \
              .merge(wind, on=["region", "query_month"]) \
              .merge(cloud, on=["region", "query_month"])

    df = df.rename(columns={
        "query_month": "month",
        "TA_MAVG": "avg_temp_c",
        "RN_MSUM": "monthly_precip_mm",
        "WS_MAVG": "avg_wind_ms",
        "TCA_MAVG": "avg_cloud_tenths",
    })

    # --- 날씨 적합도 초안 점수 (0~100, 단순 정규화 + 균등가중 - 팀 논의로 조정 필요) ---
    # 기온: 15도에 가까울수록 좋음 (야외활동 쾌적 기준 임의 설정)
    df["temp_score"] = 100 - (df["avg_temp_c"] - 15).abs() * 4
    df["temp_score"] = df["temp_score"].clip(0, 100)

    # 강수/바람/구름: 적을수록 좋음 -> min-max 정규화 후 역방향
    for col, score_col in [("monthly_precip_mm", "precip_score"),
                            ("avg_wind_ms", "wind_score"),
                            ("avg_cloud_tenths", "cloud_score")]:
        min_v, max_v = df[col].min(), df[col].max()
        if max_v > min_v:
            df[score_col] = 100 * (1 - (df[col] - min_v) / (max_v - min_v))
        else:
            df[score_col] = 100

    df["weather_suitability_score_draft"] = (
        df["temp_score"] * 0.4 + df["precip_score"] * 0.3 + df["wind_score"] * 0.15 + df["cloud_score"] * 0.15
    ).round(1)

    out_path = OUTPUT_DIR / "weather_monthly_summary.csv"
    df.to_csv(out_path, index=False, encoding="utf-8-sig")
    print(f"저장 완료: {out_path} ({len(df)}행)")

    print("\n지역별 3~4월 날씨 적합도 초안 점수:")
    print(df[df["month"].isin(["2026-03", "2026-04"])][["region", "month", "weather_suitability_score_draft"]]
          .sort_values(["region", "month"]).to_string(index=False))


if __name__ == "__main__":
    main()
