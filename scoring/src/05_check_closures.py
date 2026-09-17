"""
M7. 휴무일 검증

48개 대표 코스에 포함된 관광지들의 closed_days를 분석해서:
1) 계절성 휴무(봄철 입산통제 등)가 3~4월과 겹치는 "심각한" 경우 - 코스에서 빼야 함
2) 매주 정기휴무 - 어떤 요일에 방문하면 문 닫는지 표시 (코스 자체는 유효, 방문일 주의만 필요)
3) 전화 문의/기타 - 자동 판단 불가, 사람이 직접 읽어야 함
4) 연중무휴 - 문제없음

특별히, M6 데모 기본값인 2026-03-15(일요일)에 실제로 닫는 곳이 있는지도 확인한다.

산출물: output/closure_check.csv, 콘솔에 요약 출력
"""
import re
from datetime import date

import pandas as pd

from scoring_config import ATTRACTIONS_CSV, OUTPUT_DIR

DEMO_DATE = date(2026, 3, 15)  # M6 데모 기본 날짜
WEEKDAY_KR = ["월요일", "화요일", "수요일", "목요일", "금요일", "토요일", "일요일"]

SEASONAL_KEYWORDS = ["입산통제", "동계", "하계", "폐쇄", "휴장", "출입금지", "운행중단"]


def parse_closure(text):
    """closed_days 텍스트를 분류.
    반환: (분류, 상세정보dict)
    분류: 'always_open' | 'weekly' | 'seasonal_risk' | 'unclear' | 'none'
    """
    if pd.isna(text) or not str(text).strip():
        return "none", {}

    t = str(text).strip()

    # 계절성 위험 키워드 우선 체크 (연중무휴라고 써있어도 뒤에 예외가 붙는 경우가 있음)
    if any(kw in t for kw in SEASONAL_KEYWORDS):
        # 3~4월과 겹치는 날짜 범위가 있는지 간단히 텍스트로 확인
        overlaps_target = bool(re.search(r"[2-5]월\s*\d+일\s*[~-]\s*[2-5]월|2월.*5월|3월|4월", t))
        return "seasonal_risk", {"raw": t, "overlaps_target_season_guess": overlaps_target}

    if t.replace(" ", "") in ("연중무휴", "없음"):
        return "always_open", {}

    # "매주 X요일" 패턴 (범위 "~"도 처리)
    weekly_match = re.findall(r"매주\s*([월화수목금토일])요일", t)
    if weekly_match:
        return "weekly", {"days": weekly_match, "raw": t}

    return "unclear", {"raw": t}


def main():
    attr = pd.read_csv(ATTRACTIONS_CSV, dtype={"content_id": str})
    attr["content_id"] = attr["content_id"].astype(str)

    courses_path = OUTPUT_DIR / "recommended_courses.csv"
    if not courses_path.exists():
        raise RuntimeError("recommended_courses.csv가 없습니다. 먼저 03_build_courses.py를 실행해주세요.")
    courses = pd.read_csv(courses_path, dtype={"content_id": str})

    courses = courses.merge(
        attr[["content_id", "closed_days"]], on="content_id", how="left"
    )

    demo_weekday = WEEKDAY_KR[DEMO_DATE.weekday()]
    print(f"데모 기본 날짜: {DEMO_DATE} ({demo_weekday})\n")

    rows = []
    seasonal_risk_courses = set()
    demo_closed_courses = set()

    for r in courses.itertuples(index=False):
        category, detail = parse_closure(r.closed_days)

        demo_closed = (category == "weekly" and demo_weekday in [d + "요일" for d in detail.get("days", [])])
        if demo_closed:
            demo_closed_courses.add(r.course_id)
        if category == "seasonal_risk":
            seasonal_risk_courses.add(r.course_id)

        rows.append({
            "course_id": r.course_id, "region": r.region, "month": r.month,
            "content_id": r.content_id, "name": r.name,
            "closed_days_raw": r.closed_days if pd.notna(r.closed_days) else "",
            "category": category,
            "closed_on_demo_date": demo_closed,
        })

    result = pd.DataFrame(rows)
    out_path = OUTPUT_DIR / "closure_check.csv"
    result.to_csv(out_path, index=False, encoding="utf-8-sig")
    print(f"저장 완료: {out_path}\n")

    print("=== 분류별 건수 ===")
    print(result["category"].value_counts())

    print(f"\n=== ⚠️ 계절성 휴무 위험 (코스에서 제외 검토 필요): {len(seasonal_risk_courses)}개 코스 ===")
    for cid in seasonal_risk_courses:
        sub = result[(result["course_id"] == cid) & (result["category"] == "seasonal_risk")]
        for row in sub.itertuples(index=False):
            print(f"  [{cid}] {row.name}: {row.closed_days_raw}")

    print(f"\n=== 📅 데모 날짜(2026-03-15, {demo_weekday}) 기준 방문 불가 코스: {len(demo_closed_courses)}개 ===")
    for cid in demo_closed_courses:
        sub = result[(result["course_id"] == cid) & (result["closed_on_demo_date"])]
        for row in sub.itertuples(index=False):
            print(f"  [{cid}] {row.name}: {row.closed_days_raw}")

    print(f"\n=== ❓ 자동 분류 불가(사람이 직접 확인 필요) 건수 ===")
    unclear = result[result["category"] == "unclear"]
    for row in unclear.drop_duplicates("content_id").itertuples(index=False):
        print(f"  [{row.course_id}] {row.name}: {row.closed_days_raw}")


if __name__ == "__main__":
    main()
