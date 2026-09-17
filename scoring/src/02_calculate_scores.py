"""
M5-1. 관광지별 추천 점수 계산

5개 지표를 각각 0~100점으로 정규화하고, 가중치를 적용해 최종 점수를 산출한다.
지역·월 단위로 달라지는 지표(비수기, 날씨)가 있어서 결과는 "관광지 x 기준월" 단위로 나온다.

산출물: output/attraction_scores.csv
"""
import math

import pandas as pd

from scoring_config import (
    ATTRACTIONS_CSV, MONTHLY_VISITORS_CSV, WEATHER_SUMMARY, DISTANCES_CSV, OUTPUT_DIR, WEIGHTS,
    WELLNESS_SCORES, IDEAL_TEMP_C, TEMP_PENALTY_PER_DEGREE, WEATHER_SUB_WEIGHTS,
    INDOOR_WEATHER_SENSITIVITY, MIXED_WEATHER_SENSITIVITY, OUTDOOR_WEATHER_SENSITIVITY,
    LOCAL_LINK_RADIUS_KM, LOCAL_LINK_FULL_SCORE_COUNT, TARGET_MONTHS,
)


def minmax_score(series, reverse=False):
    """0~100 정규화. reverse=True면 값이 작을수록 높은 점수."""
    min_v, max_v = series.min(), series.max()
    if pd.isna(min_v) or max_v == min_v:
        return pd.Series([50.0] * len(series), index=series.index)
    norm = (series - min_v) / (max_v - min_v)
    return (100 * (1 - norm) if reverse else 100 * norm)


def score_wellness(row):
    """1) 웰니스 적합도."""
    if pd.notna(row.get("wellness_theme_code")) and str(row.get("wellness_theme_code")).strip():
        return WELLNESS_SCORES["official_tag"]
    if row.get("final_wellness_flag") == "Y":
        return WELLNESS_SCORES["reviewed_yes"]
    matched = row.get("wellness_keyword_matched")
    if pd.notna(matched) and str(matched).strip():
        return WELLNESS_SCORES["keyword_only"]
    return WELLNESS_SCORES["none"]


def build_off_season_scores():
    """2) 저혼잡·비수기 - 지역 내 월별 방문자 수를 역방향 정규화."""
    visitors = pd.read_csv(MONTHLY_VISITORS_CSV)
    parts = []
    for region, g in visitors.groupby("region"):
        g = g.copy()
        g["off_season_score"] = minmax_score(g["visitors"], reverse=True)
        parts.append(g[["region", "base_month", "off_season_score"]])
    df = pd.concat(parts, ignore_index=True)
    return df.rename(columns={"base_month": "month"})


def build_weather_scores():
    """3) 날씨 적합도 - 지역·월별 기상 데이터로 산출 (실내/실외 보정은 이후 단계)."""
    w = pd.read_csv(WEATHER_SUMMARY)

    w["temp_score"] = (100 - (w["avg_temp_c"] - IDEAL_TEMP_C).abs() * TEMP_PENALTY_PER_DEGREE).clip(0, 100)
    w["precip_score"] = minmax_score(w["monthly_precip_mm"], reverse=True)
    w["wind_score"] = minmax_score(w["avg_wind_ms"], reverse=True)
    w["cloud_score"] = minmax_score(w["avg_cloud_tenths"], reverse=True)

    w["weather_base_score"] = (
        w["temp_score"] * WEATHER_SUB_WEIGHTS["temp"]
        + w["precip_score"] * WEATHER_SUB_WEIGHTS["precip"]
        + w["wind_score"] * WEATHER_SUB_WEIGHTS["wind"]
        + w["cloud_score"] * WEATHER_SUB_WEIGHTS["cloud"]
    )
    return w[["region", "month", "weather_base_score", "avg_temp_c", "monthly_precip_mm"]]


def apply_indoor_outdoor_adjust(weather_base, indoor_outdoor):
    """실내 시설은 날씨 영향을 덜 받도록 보정."""
    if indoor_outdoor == "실내":
        sens = INDOOR_WEATHER_SENSITIVITY
    elif indoor_outdoor == "혼합":
        sens = MIXED_WEATHER_SENSITIVITY
    else:
        sens = OUTDOOR_WEATHER_SENSITIVITY
    # 날씨 영향을 덜 받는 만큼 기본점(70점)으로 보정
    return weather_base * sens + 70 * (1 - sens)


def build_mobility_scores(attr):
    """4) 이동 효율 - 같은 지역 내 다른 관광지와의 평균 거리를 역방향 정규화."""
    dist = pd.read_csv(DISTANCES_CSV, dtype={"from_content_id": str, "to_content_id": str})

    # 양방향으로 펼쳐서 관광지별 평균 거리 계산
    a = dist[["from_content_id", "region", "distance_km"]].rename(columns={"from_content_id": "content_id"})
    b = dist[["to_content_id", "region", "distance_km"]].rename(columns={"to_content_id": "content_id"})
    both = pd.concat([a, b], ignore_index=True)
    avg_dist = both.groupby(["region", "content_id"])["distance_km"].mean().reset_index()
    avg_dist = avg_dist.rename(columns={"distance_km": "avg_distance_km"})

    parts = []
    for region, g in avg_dist.groupby("region"):
        g = g.copy()
        g["mobility_score"] = minmax_score(g["avg_distance_km"], reverse=True)
        parts.append(g)
    return pd.concat(parts, ignore_index=True)


def build_local_link_scores(attr):
    """5) 지역 연계 - 반경 내 음식점 수 기반 (축제 데이터 부족으로 대체한 지표)."""
    dist = pd.read_csv(DISTANCES_CSV, dtype={"from_content_id": str, "to_content_id": str})

    restaurant_ids = set(attr[attr["category_name"] == "음식점"]["content_id"].astype(str))

    # 양방향 펼치기
    a = dist[["from_content_id", "to_content_id", "distance_km"]].rename(
        columns={"from_content_id": "content_id", "to_content_id": "other_id"})
    b = dist[["to_content_id", "from_content_id", "distance_km"]].rename(
        columns={"to_content_id": "content_id", "from_content_id": "other_id"})
    both = pd.concat([a, b], ignore_index=True)

    near = both[both["distance_km"] <= LOCAL_LINK_RADIUS_KM]
    near_restaurants = near[near["other_id"].isin(restaurant_ids)]
    counts = near_restaurants.groupby("content_id").size().reset_index(name="nearby_restaurant_count")

    counts["local_link_score"] = (
        counts["nearby_restaurant_count"] / LOCAL_LINK_FULL_SCORE_COUNT * 100
    ).clip(0, 100)
    return counts


def main():
    attr = pd.read_csv(ATTRACTIONS_CSV, dtype={"content_id": str})
    attr["content_id"] = attr["content_id"].astype(str)

    # 좌표 오류/결측 제외 (M5 거리 기반 지표를 쓰려면 좌표가 필요)
    before = len(attr)
    attr = attr.dropna(subset=["latitude", "longitude"])
    attr = attr[
        attr["latitude"].between(36.5, 39.0) & attr["longitude"].between(127.0, 130.0)
    ]
    print(f"좌표 유효 관광지: {len(attr)}건 (전체 {before}건 중, 좌표 없음/오류 제외)")

    # 1) 웰니스
    attr["wellness_score"] = attr.apply(score_wellness, axis=1)

    # 4) 이동 효율
    mobility = build_mobility_scores(attr)
    attr = attr.merge(mobility[["content_id", "avg_distance_km", "mobility_score"]],
                       on="content_id", how="left")
    attr["mobility_score"] = attr["mobility_score"].fillna(50.0)

    # 5) 지역 연계
    local_link = build_local_link_scores(attr)
    attr = attr.merge(local_link[["content_id", "nearby_restaurant_count", "local_link_score"]],
                       on="content_id", how="left")
    attr["nearby_restaurant_count"] = attr["nearby_restaurant_count"].fillna(0).astype(int)
    attr["local_link_score"] = attr["local_link_score"].fillna(0.0)

    # 2) 비수기 + 3) 날씨 - 지역·월 단위라서 관광지 x 월로 확장
    off_season = build_off_season_scores()
    weather = build_weather_scores()

    rows = []
    for month in TARGET_MONTHS:
        m = attr.copy()
        m["month"] = month

        os_m = off_season[off_season["month"] == month][["region", "off_season_score"]]
        m = m.merge(os_m, on="region", how="left")

        w_m = weather[weather["month"] == month][["region", "weather_base_score", "avg_temp_c", "monthly_precip_mm"]]
        m = m.merge(w_m, on="region", how="left")

        m["weather_score"] = m.apply(
            lambda r: apply_indoor_outdoor_adjust(r["weather_base_score"], r["final_indoor_outdoor"]), axis=1
        )
        rows.append(m)

    scored = pd.concat(rows, ignore_index=True)

    # 결측 방어
    for col in ["off_season_score", "weather_score"]:
        scored[col] = scored[col].fillna(50.0)

    # 최종 가중 합산
    scored["total_score"] = (
        scored["wellness_score"] * WEIGHTS["wellness"]
        + scored["off_season_score"] * WEIGHTS["off_season"]
        + scored["weather_score"] * WEIGHTS["weather"]
        + scored["mobility_score"] * WEIGHTS["mobility"]
        + scored["local_link_score"] * WEIGHTS["local_link"]
    ).round(2)

    out_cols = [
        "content_id", "name", "region", "month", "category_name",
        "final_indoor_outdoor", "final_wellness_flag", "wellness_theme_name",
        "latitude", "longitude", "address",
        "wellness_score", "off_season_score", "weather_score", "mobility_score", "local_link_score",
        "total_score",
        "avg_distance_km", "nearby_restaurant_count", "avg_temp_c", "monthly_precip_mm",
    ]
    out = scored[out_cols].sort_values(["month", "region", "total_score"], ascending=[True, True, False])
    out_path = OUTPUT_DIR / "attraction_scores.csv"
    out.to_csv(out_path, index=False, encoding="utf-8-sig")
    print(f"\n저장 완료: {out_path} ({len(out)}행 = 관광지 x {len(TARGET_MONTHS)}개월)")

    print("\n=== 지역별 상위 3곳 (2026-04 기준) ===")
    apr = out[out["month"] == "2026-04"]
    for region, g in apr.groupby("region"):
        print(f"\n[{region}]")
        print(g.head(3)[["name", "category_name", "final_wellness_flag", "total_score"]].to_string(index=False))


if __name__ == "__main__":
    main()
