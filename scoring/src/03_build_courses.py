"""
M5-2. 대표 추천 코스 생성

attraction_scores.csv를 기반으로, 지역별·월별 당일치기 코스를 조합한다.

조합 방식 (그리디):
1) 해당 지역·월에서 웰니스 점수가 높은 관광지를 앵커(첫 방문지)로 선택
2) 앵커에서 이동거리 제약을 지키면서, 남은 후보 중 total_score가 가장 높은 곳을 순차 추가
3) 코스 전체 이동거리가 상한을 넘지 않도록 제한
4) 이미 다른 코스에 쓰인 앵커는 재사용하지 않아 코스 간 다양성 확보

⚠ 그리디 방식이라 "최적 코스"는 아닙니다. 코스 품질은 M7 검수 단계에서 팀이 확인해야 합니다.

산출물:
- output/recommended_courses.csv  (코스별 방문지 목록, 긴 형식)
- output/recommended_courses_summary.csv (코스 단위 요약)
"""
import pandas as pd

from scoring_config import (
    DISTANCES_CSV, OUTPUT_DIR, TARGET_MONTHS,
    COURSE_STOPS, COURSE_MAX_TOTAL_DISTANCE_KM, COURSES_PER_REGION,
    COURSE_EXCLUDED_CATEGORIES, COURSE_EXCLUDED_NAME_KEYWORDS,
)


def load_distance_lookup():
    dist = pd.read_csv(DISTANCES_CSV, dtype={"from_content_id": str, "to_content_id": str})
    lookup = {}
    for r in dist.itertuples(index=False):
        lookup[(r.from_content_id, r.to_content_id)] = r.distance_km
        lookup[(r.to_content_id, r.from_content_id)] = r.distance_km
    return lookup


def get_distance(lookup, a, b):
    return lookup.get((a, b))


def build_course(anchor, candidates, lookup, exclude_ids=None):
    """앵커에서 시작해 거리 제약 안에서 점수 높은 곳을 순차 추가.
    exclude_ids: 이미 다른 코스에서 사용해 이번 코스에서는 제외할 관광지들."""
    exclude_ids = exclude_ids or set()
    course = [anchor]
    total_distance = 0.0
    used_ids = {anchor["content_id"]}

    while len(course) < COURSE_STOPS:
        last_id = course[-1]["content_id"]
        best = None
        best_dist = None

        for cand in candidates:
            cid = cand["content_id"]
            if cid in used_ids or cid in exclude_ids:
                continue
            d = get_distance(lookup, last_id, cid)
            if d is None:
                continue
            if total_distance + d > COURSE_MAX_TOTAL_DISTANCE_KM:
                continue
            # candidates는 이미 total_score 내림차순 -> 조건 맞는 첫 항목이 최고점
            best, best_dist = cand, d
            break

        if best is None:
            break  # 더 이상 추가할 수 있는 곳이 없음

        course.append(best)
        total_distance += best_dist
        used_ids.add(best["content_id"])

    return course, round(total_distance, 2)


def main():
    scores = pd.read_csv(OUTPUT_DIR / "attraction_scores.csv", dtype={"content_id": str})
    lookup = load_distance_lookup()

    course_rows = []
    summary_rows = []
    course_seq = 0

    for month in TARGET_MONTHS:
        for region, g in scores[scores["month"] == month].groupby("region"):
            # 코스 방문지로 부적합한 카테고리 제외 (기본: 숙박)
            if COURSE_EXCLUDED_CATEGORIES:
                g = g[~g["category_name"].isin(COURSE_EXCLUDED_CATEGORIES)]
            # 카테고리가 숙박이 아니어도 이름에 숙박/체류 시설 키워드가 있으면 제외
            if COURSE_EXCLUDED_NAME_KEYWORDS:
                pattern = "|".join(COURSE_EXCLUDED_NAME_KEYWORDS)
                g = g[~g["name"].str.contains(pattern, regex=True, na=False)]
            g = g.sort_values("total_score", ascending=False)
            candidates = g.to_dict("records")

            # 앵커 후보: 웰니스로 인정된 곳 우선 (없으면 점수 상위)
            wellness_anchors = [c for c in candidates if c.get("final_wellness_flag") == "Y"]
            anchor_pool = wellness_anchors if wellness_anchors else candidates

            used_anchor_ids = set()
            # 코스 간 중복을 막기 위해, 이미 코스에 포함된 관광지는 다음 코스에서 제외
            already_in_courses = set()
            made = 0
            for anchor in anchor_pool:
                if made >= COURSES_PER_REGION:
                    break
                if anchor["content_id"] in used_anchor_ids or anchor["content_id"] in already_in_courses:
                    continue

                course, total_distance = build_course(
                    anchor, candidates, lookup, exclude_ids=already_in_courses
                )
                if len(course) < 2:
                    continue  # 코스로 성립 안 함

                course_seq += 1
                course_id = f"{region}-{month}-{made+1}"
                used_anchor_ids.add(anchor["content_id"])
                already_in_courses.update(c["content_id"] for c in course)
                made += 1

                avg_score = round(sum(c["total_score"] for c in course) / len(course), 2)
                has_indoor = any(c["final_indoor_outdoor"] == "실내" for c in course)
                has_outdoor = any(c["final_indoor_outdoor"] == "실외" for c in course)

                for order, stop in enumerate(course, start=1):
                    course_rows.append({
                        "course_id": course_id,
                        "region": region,
                        "month": month,
                        "visit_order": order,
                        "content_id": stop["content_id"],
                        "name": stop["name"],
                        "category_name": stop["category_name"],
                        "indoor_outdoor": stop["final_indoor_outdoor"],
                        "is_wellness": stop["final_wellness_flag"],
                        "wellness_theme": stop.get("wellness_theme_name", ""),
                        "address": stop["address"],
                        "latitude": stop["latitude"],
                        "longitude": stop["longitude"],
                        "total_score": stop["total_score"],
                    })

                summary_rows.append({
                    "course_id": course_id,
                    "region": region,
                    "month": month,
                    "stops": len(course),
                    "total_distance_km": total_distance,
                    "avg_score": avg_score,
                    "anchor_name": anchor["name"],
                    "course_names": " → ".join(c["name"] for c in course),
                    "has_indoor": has_indoor,
                    "has_outdoor": has_outdoor,
                    "weather_flexible": has_indoor and has_outdoor,  # 실내외 모두 포함 = 날씨 대응 가능
                })

    courses_df = pd.DataFrame(course_rows)
    summary_df = pd.DataFrame(summary_rows)

    courses_df.to_csv(OUTPUT_DIR / "recommended_courses.csv", index=False, encoding="utf-8-sig")
    summary_df.to_csv(OUTPUT_DIR / "recommended_courses_summary.csv", index=False, encoding="utf-8-sig")

    print(f"생성된 코스: {len(summary_df)}개 (목표: 10~15개)")
    print(f"저장 완료: {OUTPUT_DIR / 'recommended_courses.csv'}")
    print(f"저장 완료: {OUTPUT_DIR / 'recommended_courses_summary.csv'}")

    print("\n=== 코스 요약 ===")
    print(summary_df[["course_id", "course_names", "total_distance_km", "avg_score", "weather_flexible"]]
          .to_string(index=False))


if __name__ == "__main__":
    main()
