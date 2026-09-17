"""
M5-3. 추천 근거 문장 생성

마일스톤 M5 요구사항: "추천 근거 문장 생성"
제출 체크리스트: "추천 결과마다 데이터 기반 추천 이유가 표시된다"

각 관광지/코스의 점수와 실제 데이터 수치를 결합해 사람이 읽을 수 있는 근거 문장을 만든다.
- 점수만 나열하지 않고 "무엇 때문에 그 점수인지"를 실제 수치로 설명
- 강점 지표(점수 높은 것)를 우선 언급하고, 약점도 솔직히 표시

산출물:
- output/attraction_scores_with_reasons.csv  (관광지별 근거 문장 추가)
- output/recommended_courses_with_reasons.csv (코스별 종합 근거 문장)
"""
import pandas as pd

from scoring_config import ATTRACTIONS_CSV, MONTHLY_VISITORS_CSV, OUTPUT_DIR, WEIGHTS


def load_visitor_context():
    """비수기 근거 문장에 쓸 실제 방문자 수치를 지역·월별로 준비."""
    visitors = pd.read_csv(MONTHLY_VISITORS_CSV)
    ctx = {}
    for region, g in visitors.groupby("region"):
        g = g.sort_values("visitors")
        ranks = {row.base_month: i + 1 for i, row in enumerate(g.itertuples(index=False))}
        total_months = len(g)
        values = {row.base_month: row.visitors for row in g.itertuples(index=False)}
        ctx[region] = {"rank": ranks, "value": values, "total": total_months}
    return ctx


def wellness_reason(row):
    """웰니스 적합도 근거."""
    theme = row.get("wellness_theme_name")
    if pd.notna(theme) and str(theme).strip():
        return f"한국관광공사 웰니스 관광지로 공식 분류된 곳입니다(테마: {theme})"
    if row.get("final_wellness_flag") == "Y":
        return "설명 검수를 통해 실제 웰니스 시설·활동이 확인된 곳입니다"
    matched = row.get("wellness_keyword_matched")
    if pd.notna(matched) and str(matched).strip():
        return f"설명에 웰니스 관련 표현({matched})이 있으나 전용 웰니스 시설로 보기는 어렵습니다"
    return None


def off_season_reason(row, visitor_ctx):
    """비수기 근거 - 실제 방문자 순위/수치 인용."""
    region, month = row["region"], row["month"]
    ctx = visitor_ctx.get(region)
    if not ctx or month not in ctx["rank"]:
        return None
    rank = ctx["rank"][month]
    total = ctx["total"]
    value = ctx["value"][month]
    if rank == 1:
        return f"{month[-2:].lstrip('0')}월은 {region} 방문자가 연중 가장 적은 달입니다(월 {value:,.0f}명)"
    if rank <= 3:
        return f"{month[-2:].lstrip('0')}월은 {region} 방문자가 {total}개월 중 {rank}번째로 적은 비수기입니다(월 {value:,.0f}명)"
    if rank <= total // 2:
        return f"{month[-2:].lstrip('0')}월 {region} 방문자는 {total}개월 중 {rank}번째로 적은 편입니다(월 {value:,.0f}명)"
    return f"{month[-2:].lstrip('0')}월 {region} 방문자는 {total}개월 중 {rank}번째로, 이 지역 기준 비수기라 보기는 어렵습니다(월 {value:,.0f}명)"


def weather_reason(row):
    """날씨 근거 - 기온·강수 수치와 실내외 특성 결합."""
    temp = row.get("avg_temp_c")
    precip = row.get("monthly_precip_mm")
    io = row.get("final_indoor_outdoor")
    score = row.get("weather_score", 0)

    if pd.isna(temp):
        return None

    parts = [f"이 시기 평균기온 {temp}℃"]
    if pd.notna(precip):
        parts.append(f"월강수량 {precip:.0f}mm")
    base = ", ".join(parts)

    if io == "실내":
        return f"{base}. 실내 시설이라 날씨 영향을 적게 받습니다"
    if io == "혼합":
        return f"{base}. 실내외 공간이 함께 있어 날씨에 따라 유연하게 즐길 수 있습니다"
    if score >= 70:
        return f"{base}로 야외 활동에 무리가 없는 조건입니다"
    return f"{base}. 야외 중심이라 당일 날씨 확인이 필요합니다"


def mobility_reason(row):
    """이동 효율 근거."""
    avg_d = row.get("avg_distance_km")
    if pd.isna(avg_d):
        return None
    if row.get("mobility_score", 0) >= 70:
        return f"주변 관광지와 평균 {avg_d:.0f}km 거리로 가까워 코스를 묶기 좋습니다"
    if row.get("mobility_score", 0) <= 35:
        return f"주변 관광지와 평균 {avg_d:.0f}km 떨어져 있어 이동 부담이 있습니다"
    return None


def local_link_reason(row):
    """지역 연계 근거 - 주변 음식점 수."""
    cnt = row.get("nearby_restaurant_count")
    if pd.isna(cnt) or cnt == 0:
        return "반경 5km 내 등록된 음식점이 없어 식사는 별도 이동이 필요합니다"
    cnt = int(cnt)
    if cnt >= 10:
        return f"반경 5km 안에 음식점이 {cnt}곳 있어 지역 식당과 연계하기 좋습니다"
    return f"반경 5km 안에 음식점이 {cnt}곳 있습니다"


def build_reason(row, visitor_ctx):
    """지표별 근거를 점수가 높은 순으로 배열해 하나의 문장으로 결합."""
    candidates = [
        ("wellness", row.get("wellness_score", 0), wellness_reason(row)),
        ("off_season", row.get("off_season_score", 0), off_season_reason(row, visitor_ctx)),
        ("weather", row.get("weather_score", 0), weather_reason(row)),
        ("mobility", row.get("mobility_score", 0), mobility_reason(row)),
        ("local_link", row.get("local_link_score", 0), local_link_reason(row)),
    ]
    # 가중치를 반영한 기여도 순으로 정렬 (그 지표가 최종 점수에 실제로 얼마나 기여했는지)
    scored = [
        (key, score * WEIGHTS[key], text)
        for key, score, text in candidates if text
    ]
    scored.sort(key=lambda x: x[1], reverse=True)

    sentences = [text for _, _, text in scored]
    return ". ".join(s.rstrip(".") for s in sentences) + "."


def build_course_reason(group, visitor_ctx):
    """코스 단위 종합 근거."""
    region = group.iloc[0]["region"]
    month = group.iloc[0]["month"]
    names = list(group["name"])

    wellness_stops = group[group["is_wellness"] == "Y"]
    indoor_count = (group["indoor_outdoor"] == "실내").sum()
    outdoor_count = (group["indoor_outdoor"] == "실외").sum()

    parts = []

    # 비수기 근거
    os_text = off_season_reason({"region": region, "month": month}, visitor_ctx)
    if os_text:
        parts.append(os_text)

    # 웰니스 구성
    if len(wellness_stops) == len(group):
        parts.append(f"{len(group)}곳 모두 웰니스 시설로 구성된 코스입니다")
    elif len(wellness_stops) > 0:
        # 관광지명에 마침표·느낌표가 들어간 경우가 있어 문장이 끊기지 않도록 제거
        wl = ", ".join(n.rstrip(" .!?") for n in wellness_stops["name"])
        parts.append(f"{wl} 중심의 웰니스 코스입니다")

    # 날씨 대응
    if indoor_count > 0 and outdoor_count > 0:
        parts.append(f"실내 {indoor_count}곳·실외 {outdoor_count}곳이 섞여 있어 날씨가 나빠도 일정 조정이 가능합니다")
    elif outdoor_count == len(group):
        parts.append("전 코스가 야외 중심이라 비 예보가 있으면 대체 코스를 권합니다")
    elif indoor_count == len(group):
        parts.append("전 코스가 실내라 날씨와 관계없이 방문할 수 있습니다")

    return ". ".join(p.rstrip(".") for p in parts) + "."


def main():
    visitor_ctx = load_visitor_context()

    # 1) 관광지별 근거 문장
    scores = pd.read_csv(OUTPUT_DIR / "attraction_scores.csv", dtype={"content_id": str})

    # 키워드 컬럼은 원본 워크북에서 가져와 병합 (근거 문장에 필요)
    attr = pd.read_csv(ATTRACTIONS_CSV, dtype={"content_id": str})
    attr["content_id"] = attr["content_id"].astype(str)
    scores = scores.merge(
        attr[["content_id", "wellness_keyword_matched"]], on="content_id", how="left"
    )

    scores["recommend_reason"] = scores.apply(lambda r: build_reason(r, visitor_ctx), axis=1)
    out1 = OUTPUT_DIR / "attraction_scores_with_reasons.csv"
    scores.to_csv(out1, index=False, encoding="utf-8-sig")
    print(f"저장 완료: {out1} ({len(scores)}행)")

    # 2) 코스별 근거 문장
    courses = pd.read_csv(OUTPUT_DIR / "recommended_courses.csv", dtype={"content_id": str})
    summary = pd.read_csv(OUTPUT_DIR / "recommended_courses_summary.csv")

    reasons = []
    for course_id, g in courses.groupby("course_id"):
        reasons.append({
            "course_id": course_id,
            "course_reason": build_course_reason(g, visitor_ctx),
        })
    reason_df = pd.DataFrame(reasons)
    summary = summary.merge(reason_df, on="course_id", how="left")

    out2 = OUTPUT_DIR / "recommended_courses_with_reasons.csv"
    summary.to_csv(out2, index=False, encoding="utf-8-sig")
    print(f"저장 완료: {out2} ({len(summary)}행)")

    # 미리보기
    print("\n=== 관광지 근거 문장 예시 (평창 상위 2곳) ===")
    sample = scores[(scores["region"] == "평창군") & (scores["month"] == "2026-04")].nlargest(2, "total_score")
    for r in sample.itertuples(index=False):
        print(f"\n[{r.name}] ({r.total_score}점)")
        print(f"  {r.recommend_reason}")

    print("\n\n=== 코스 근거 문장 예시 ===")
    for r in summary.head(3).itertuples(index=False):
        print(f"\n[{r.course_id}] {r.course_names}")
        print(f"  {r.course_reason}")


if __name__ == "__main__":
    main()
