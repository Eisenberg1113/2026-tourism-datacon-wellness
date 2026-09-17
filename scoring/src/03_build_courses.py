"""
M5-2. 대표 추천 코스 생성

attraction_scores.csv를 기반으로, 지역별·월별 당일치기 코스를 조합한다.

조합 방식:
웰니스 시작점을 우선 분산하고, 3곳 조합을 탐색한다.
숙박·여행코스는 제외하며 코스 간 공유 방문지는 최대 1곳이다.
동일 방문지 조합은 순서가 달라도 중복으로 처리한다.
지역·월별 최대 3개, 연속 구간 직선거리 합계 40km 이하를 유지한다.
전역 최적화나 실제 도로 경로 계산은 아니다.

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


def is_course_candidate(candidate):
    return (
        candidate['category_name'] not in COURSE_EXCLUDED_CATEGORIES
        and not any(keyword in candidate.get('name', '') for keyword in COURSE_EXCLUDED_NAME_KEYWORDS)
    )


def select_courses(candidates, lookup):
    """3곳 조합 탐색 후 시작점 분산, 코스 간 공유 방문지 최대 1곳."""
    candidates = sorted(
        (c for c in candidates if is_course_candidate(c)),
        key=lambda c: (-c['total_score'], c['content_id']))
    anchors = [c for c in candidates if c.get('final_wellness_flag') == 'Y']
    anchors = anchors or candidates
    selected, signatures, used_anchors = [], set(), set()

    def best_for(anchor):
        # 이전 선택과의 중복을 먼저 제거해 고득점 중복 후보가 탐색을 막지 않도록 한다.
        best, best_key = None, None
        for second in candidates:
            if second['content_id'] == anchor['content_id']:
                continue
            d1 = get_distance(lookup, anchor['content_id'], second['content_id'])
            if d1 is None or d1 > COURSE_MAX_TOTAL_DISTANCE_KM:
                continue
            for third in candidates:
                ids = frozenset(c['content_id'] for c in (anchor, second, third))
                if len(ids) != 3 or ids in signatures:
                    continue
                if any(len(ids & old) > 1 for old in signatures):
                    continue
                d2 = get_distance(lookup, second['content_id'], third['content_id'])
                if d2 is None or d1 + d2 > COURSE_MAX_TOTAL_DISTANCE_KM:
                    continue
                course = [anchor, second, third]
                # 다른 웰니스 시작점을 한 코스에서 소진하지 않도록 보조 방문지는 일반 장소 우선.
                key = (-sum(c.get('final_wellness_flag') == 'Y' for c in course[1:]),
                       sum(c['total_score'] for c in course), -(d1+d2))
                if best_key is None or key > best_key:
                    best, best_key = (course, round(d1+d2, 2)), key
        return best

    while len(selected) < COURSES_PER_REGION:
        found = None
        # 아직 사용하지 않은 시작점 우선. 부족하면 같은 시작점의 다른 조합 허용.
        for pool in ([a for a in anchors if a['content_id'] not in used_anchors],
                     [a for a in anchors if a['content_id'] in used_anchors]):
            for anchor in pool:
                found = best_for(anchor)
                if found:
                    break
            if found:
                break
        if not found:
            break
        selected.append(found)
        signatures.add(frozenset(c['content_id'] for c in found[0]))
        used_anchors.add(found[0][0]['content_id'])
    return selected


def main():
    scores = pd.read_csv(OUTPUT_DIR / "attraction_scores.csv", dtype={"content_id": str})
    lookup = load_distance_lookup()

    course_rows = []
    summary_rows = []

    for month in TARGET_MONTHS:
        for region, g in scores[scores["month"] == month].groupby("region"):
            g = g.sort_values("total_score", ascending=False)
            candidates = g.to_dict("records")

            selected = select_courses(candidates, lookup)
            for made, (course, total_distance) in enumerate(selected, 1):
                anchor = course[0]
                course_id = f"{region}-{month}-{made}"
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

    print(f"생성된 코스: {len(summary_df)}개 (지역·월별 최대 3개)")
    print(f"저장 완료: {OUTPUT_DIR / 'recommended_courses.csv'}")
    print(f"저장 완료: {OUTPUT_DIR / 'recommended_courses_summary.csv'}")

    print("\n=== 코스 요약 ===")
    print(summary_df[["course_id", "course_names", "total_distance_km", "avg_score", "weather_flexible"]]
          .to_string(index=False))


if __name__ == "__main__":
    main()
