"""
M7. 휴무일 데이터 구조화

closed_days 원문(자유 텍스트)을 백엔드가 바로 쓸 수 있는 구조로 변환한다.

⚠ 안전 원칙: "단, ~인 경우 예외", "<br>※" 같은 예외조항이 붙은 문구는
   자동 파싱하지 않는다. 잘못 해석해서 문 닫은 곳을 열려있다고 안내하는 것이
   반대의 경우보다 훨씬 위험하기 때문. 이런 경우는 원문을 그대로 노출해서
   사용자가 직접 판단하게 한다.

분류:
- always_open: 연중무휴 -> closedWeekdays 없음, 필터링 불필요
- weekly_simple: "매주 X요일" 단독 패턴만 -> closedWeekdays 배열로 자동 필터링 가능
- seasonal_or_caveat: 계절 한정, 예외조항, 격주 등 -> 자동 필터링 안 함, 원문(rawNote)만 노출
- unclear: 전화문의 등 -> 원문만 노출
- none: 정보 없음

산출물: output/closure_structured.json (content_id -> 휴무 정보)
        data/processed/closure_structured.csv (동일 내용, CSV로도)
"""
import json
import re

import pandas as pd

from scoring_config import ATTRACTIONS_CSV, OUTPUT_DIR

WEEKDAY_MAP = {"월": "월", "화": "화", "수": "수", "목": "목", "금": "금", "토": "토", "일": "일"}
# 진짜 "조건부 예외"만 걸러냄 (예: 공휴일엔 정상영업, 특정 시즌엔 무휴 등 - 요일휴무가 항상 적용되지 않는 경우)
# 단순히 날짜(1월1일 등)가 추가로 붙은 것은 예외가 아니라 "추가 휴무"라 안전하게 자동 필터링 가능
REAL_EXCEPTION_MARKERS = ["단,", "단 ", "제외", "정상영업", "정상 영업", "정상운영", "정상 운영", "겹칠 때"]
SEASONAL_MENTION_MARKERS = ["동절기", "하절기", "시즌", "성수기", "~월", "월~"]


def classify(text):
    if pd.isna(text) or not str(text).strip():
        return "none", {}

    t = str(text).strip()

    if t.replace(" ", "") in ("연중무휴", "없음", "연중무휴<br>"):
        return "always_open", {}

    weekday_matches = re.findall(r"([월화수목금토일])요일", t)
    has_real_exception = any(marker in t for marker in REAL_EXCEPTION_MARKERS)

    # 요일 언급이 있고, 그 요일휴무를 무력화하는 진짜 예외조항이 없으면 자동 필터링 가능
    # ("1월 1일" 같은 추가 날짜는 예외가 아니라 덧붙는 휴무라 안전함)
    if weekday_matches and not has_real_exception:
        days = sorted(set(weekday_matches), key=lambda d: "월화수목금토일".index(d))
        return "weekly_simple", {"closedWeekdays": days}

    if "전화" in t or "문의" in t or "확인 요망" in t:
        return "unclear", {"rawNote": t}

    seasonal_mention = any(marker in t for marker in SEASONAL_MENTION_MARKERS)
    return "seasonal_or_caveat", {"rawNote": t, "seasonalMention": seasonal_mention}


def main():
    attr = pd.read_csv(ATTRACTIONS_CSV, dtype={"content_id": str})
    attr["content_id"] = attr["content_id"].astype(str)

    result = {}
    counts = {}
    seasonal_overlap_flags = 0
    for r in attr.itertuples(index=False):
        category, detail = classify(r.closed_days)
        counts[category] = counts.get(category, 0) + 1
        seasonal_mention = detail.get("seasonalMention", False)
        if seasonal_mention:
            seasonal_overlap_flags += 1
        result[r.content_id] = {
            "name": r.name,
            "category": category,
            "closedWeekdays": detail.get("closedWeekdays", []),
            "rawNote": detail.get("rawNote", r.closed_days if pd.notna(r.closed_days) else ""),
            "seasonalMention": seasonal_mention,
        }

    json_path = OUTPUT_DIR / "closure_structured.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(f"저장 완료: {json_path}")

    csv_rows = [{"content_id": cid, **v, "closedWeekdays": ",".join(v["closedWeekdays"])}
                for cid, v in result.items()]
    csv_path = OUTPUT_DIR / "closure_structured.csv"
    pd.DataFrame(csv_rows).to_csv(csv_path, index=False, encoding="utf-8-sig")
    print(f"저장 완료: {csv_path}")

    print("\n=== 분류별 건수 ===")
    for k, v in sorted(counts.items(), key=lambda x: -x[1]):
        print(f"  {k}: {v}건")

    print(f"\n자동 필터링 가능(weekly_simple): {counts.get('weekly_simple', 0)}건")
    print(f"원문만 노출(seasonal_or_caveat + unclear): {counts.get('seasonal_or_caveat', 0) + counts.get('unclear', 0)}건")
    print(f"그중 계절 한정 문구 포함(3~4월 겹침 가능성 - 수동 확인 필요): {seasonal_overlap_flags}건")

    if seasonal_overlap_flags:
        print("\n=== ⚠️ 계절 한정 문구 목록 (직접 3~4월 겹침 여부 확인 필요) ===")
        for cid, v in result.items():
            if v["seasonalMention"]:
                print(f"  {v['name']} (content_id={cid}): {v['rawNote']}")


if __name__ == "__main__":
    main()
