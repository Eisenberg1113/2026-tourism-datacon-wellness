"""파트너 검수 완료 확장 장소를 운영 관광지 CSV에 통합한다.

기존 4개 지역 행은 그대로 유지하고, 추가 4개 지역은
``expansion_reviewed_places.csv``를 기준으로 매번 교체한다.
"""
from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parent.parent
PROCESSED = ROOT / "data" / "processed"
ATTRACTIONS = PROCESSED / "attractions.csv"
EXPANSION = PROCESSED / "expansion_reviewed_places.csv"
EXPANSION_REGIONS = {"강릉시", "속초시", "양양군", "동해시"}

CATEGORY_BY_TYPE = {
    "12": "관광지",
    "14": "문화시설",
    "25": "여행코스",
    "28": "레포츠",
    "32": "숙박",
    "38": "쇼핑",
    "39": "음식점",
}


def clean_text(value):
    return "\n".join(line.rstrip() for line in str(value).strip().splitlines())


def reviewed_indoor_outdoor(row):
    reviewed = str(row.get("reviewed_indoor_outdoor", "")).strip()
    if reviewed == "실내외":
        return "혼합"
    if reviewed in {"실내", "실외", "혼합"}:
        return reviewed

    content_type = str(row["content_type_id"])
    if content_type in {"14", "39"}:
        return "실내"
    if content_type == "38":
        return "혼합"
    return "실외"


def build_expansion_rows(reviewed, columns):
    rows = []
    for row in reviewed.fillna("").to_dict("records"):
        role = row["course_role"]
        indoor_outdoor = reviewed_indoor_outdoor(row)
        wellness_core = role in {"official_wellness", "project_wellness_core"}
        keyword_candidate = role in {"project_wellness_core", "project_nature_relaxation"}
        category = CATEGORY_BY_TYPE.get(str(row["content_type_id"]), "관광지")
        basis = str(row.get("wellness_review_basis", "")).strip()

        mapped = {column: "" for column in columns}
        mapped.update({
            "content_id": str(row["content_id"]),
            "content_type_id": str(row["content_type_id"]),
            "name": clean_text(row["tourapi_name"]),
            "region": row["region"],
            "address": clean_text(row["address"]),
            "latitude": row["latitude"],
            "longitude": row["longitude"],
            "description": clean_text(row["description"]),
            "location_missing": False,
            "data_source": "ⓒ한국관광공사 · 한국관광 데이터랩",
            "collected_date": "2026-09-16",
            "category_name": category,
            "indoor_outdoor": indoor_outdoor,
            "indoor_outdoor_basis": (
                "파트너 설명 검수" if row.get("reviewed_indoor_outdoor")
                else f"파트너 검수 역할 및 TourAPI 관광타입({row['content_type_id']})"
            ),
            "wellness_keyword_matched": basis if keyword_candidate else "",
            "wellness_keyword_candidate": "Y" if keyword_candidate else "N",
            "final_indoor_outdoor": indoor_outdoor,
            "final_wellness_flag": "Y" if wellness_core else "N",
            "final_review_note": "; ".join(filter(None, [
                "파트너 검수 완료 확장 장소",
                str(row.get("facility_review_note", "")).strip(),
                str(row.get("wellness_review_status", "")).strip(),
            ])),
        })
        rows.append(mapped)
    return pd.DataFrame(rows, columns=columns)


def main():
    current = pd.read_csv(ATTRACTIONS, dtype={"content_id": str, "content_type_id": str})
    reviewed = pd.read_csv(EXPANSION, dtype={"content_id": str, "content_type_id": str})

    if set(reviewed["region"]) != EXPANSION_REGIONS:
        raise RuntimeError("확장 검수 파일의 지역 구성이 예상과 다릅니다.")
    if reviewed["content_id"].duplicated().any():
        raise RuntimeError("확장 검수 파일에 중복 content_id가 있습니다.")

    base = current[~current["region"].isin(EXPANSION_REGIONS)].copy()
    expansion = build_expansion_rows(reviewed, list(current.columns))
    combined = pd.concat([base, expansion], ignore_index=True)

    if combined["content_id"].duplicated().any():
        duplicates = combined.loc[combined["content_id"].duplicated(False), "content_id"].tolist()
        raise RuntimeError(f"통합 후 중복 content_id가 있습니다: {duplicates[:5]}")
    if not combined["final_indoor_outdoor"].isin(["실내", "실외", "혼합"]).all():
        raise RuntimeError("실내외 최종 검수값이 누락되었습니다.")

    combined.to_csv(ATTRACTIONS, index=False, encoding="utf-8-sig")
    counts = combined.groupby("region").size().to_dict()
    print(f"저장 완료: {ATTRACTIONS} ({len(combined)}곳)")
    print("지역별 장소 수:", counts)


if __name__ == "__main__":
    main()
