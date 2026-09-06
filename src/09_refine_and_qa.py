"""
M3. 정제·통합
- 주소·좌표·유형 통일 / 중복 제거는 05_merge_to_csv.py, 08_merge_wellness_theme.py에서
  이미 처리됨. 이 스크립트는 마일스톤 M3에서 남은 두 가지를 처리한다.
  1) 실내/실외 태그 부여 (콘텐츠타입 기본값 + 설명 키워드 보정)
  2) 웰니스 태그 검수 (공식 태그 없는 곳 중 설명에 웰니스 키워드가 있는 후보 표시)

⚠ 전부 자동으로 확정하지 않는다. 애매한 건 "확인필요"로 남기고,
  최종 판단은 사람(팀 검수)이 하도록 output/m3_review_candidates.csv 로 별도 정리한다.

결과:
- output/tourapi_target_region_attractions.csv 에 컬럼 추가:
  category_name, indoor_outdoor, indoor_outdoor_basis,
  wellness_keyword_candidate, wellness_keyword_matched
- output/m3_review_candidates.csv : 사람이 확인해야 할 행만 모은 리스트
"""
import pandas as pd

from config import OUTPUT_DIR, CONTENT_TYPE_IDS

# 콘텐츠타입별 실내/실외 기본값. None이면 설명 키워드로만 판단.
CONTENT_TYPE_DEFAULT = {
    "14": "실내",   # 문화시설 (박물관, 미술관 등 - 대체로 실내)
    "39": "실내",   # 음식점
    "32": "실내",   # 숙박
    "25": "실외",   # 여행코스 (도보/드라이브 코스 - 대체로 실외 이동 포함)
    "28": None,     # 레포츠 - 실내외 혼재(클라이밍짐 vs 캠핑장) -> 키워드로 판단
    "12": None,     # 관광지 - 워낙 다양해서 키워드로 판단
}

INDOOR_KEYWORDS = [
    "실내", "센터", "찜질방", "사우나", "스파", "미술관", "박물관", "전시관",
    "카페", "펜션", "리조트", "호텔", "체험관", "문학관", "기념관",
]
OUTDOOR_KEYWORDS = [
    "계곡", "산", "등산", "트레킹", "해변", "해수욕장", "캠핑", "야영장", "공원",
    "숲", "강", "호수", "둘레길", "폭포", "고개", "정상", "전망대", "낚시",
]

# 마일스톤 문서 원안 그대로: 웰니스 후보 판단용 키워드
WELLNESS_KEYWORDS = [
    "온천", "스파", "사우나", "찜질방", "힐링", "명상", "휴식", "웰빙", "한방",
    "테라피", "산림욕", "숲치유", "치유의숲", "요가",
]


def classify_indoor_outdoor(content_type_id: str, description: str, name: str):
    text = f"{name} {description}"
    has_indoor_kw = any(kw in text for kw in INDOOR_KEYWORDS)
    has_outdoor_kw = any(kw in text for kw in OUTDOOR_KEYWORDS)

    # 1) 키워드가 한쪽에서만 뚜렷하게 잡히면 그걸 우선 적용
    if has_indoor_kw and not has_outdoor_kw:
        return "실내", "키워드"
    if has_outdoor_kw and not has_indoor_kw:
        return "실외", "키워드"

    # 2) 키워드가 둘 다 있거나 둘 다 없으면 콘텐츠타입 기본값 사용
    default = CONTENT_TYPE_DEFAULT.get(content_type_id)
    if default:
        basis = "콘텐츠타입 기본값" if not (has_indoor_kw and has_outdoor_kw) else "콘텐츠타입 기본값(키워드 상충)"
        return default, basis

    # 3) 그래도 판단 안 되면 사람이 확인
    return "확인필요", "미분류"


def find_wellness_keywords(text: str):
    return [kw for kw in WELLNESS_KEYWORDS if kw in text]


def main():
    csv_path = OUTPUT_DIR / "tourapi_target_region_attractions.csv"
    if not csv_path.exists():
        raise RuntimeError("tourapi_target_region_attractions.csv가 없습니다. 먼저 05, 08번 스크립트를 실행해주세요.")

    df = pd.read_csv(csv_path, dtype={"content_id": str, "content_type_id": str})
    df["description"] = df["description"].fillna("")
    df["name"] = df["name"].fillna("")

    # 1) 유형 통일 - 콘텐츠타입 코드를 사람이 읽을 수 있는 이름으로
    df["category_name"] = df["content_type_id"].map(CONTENT_TYPE_IDS).fillna("기타")

    # 2) 실내/실외 태그
    results = df.apply(
        lambda row: classify_indoor_outdoor(row["content_type_id"], row["description"], row["name"]),
        axis=1,
    )
    df["indoor_outdoor"] = results.map(lambda x: x[0])
    df["indoor_outdoor_basis"] = results.map(lambda x: x[1])

    # 3) 웰니스 태그 검수 - 공식 태그 없는 곳 중 키워드 후보 찾기
    df["wellness_theme_code"] = df["wellness_theme_code"].fillna("")
    matched_keywords = df.apply(lambda row: find_wellness_keywords(f"{row['name']} {row['description']}"), axis=1)
    df["wellness_keyword_matched"] = matched_keywords.map(lambda kws: ", ".join(kws))
    df["wellness_keyword_candidate"] = (df["wellness_theme_code"] == "") & (df["wellness_keyword_matched"] != "")

    df.to_csv(csv_path, index=False, encoding="utf-8-sig")

    # 4) 사람이 검수해야 할 목록만 따로 정리
    review_mask = (df["indoor_outdoor"] == "확인필요") | (df["wellness_keyword_candidate"])
    review_cols = [
        "content_id", "name", "category_name", "region", "description",
        "indoor_outdoor", "indoor_outdoor_basis",
        "wellness_theme_code", "wellness_keyword_matched", "wellness_keyword_candidate",
    ]
    review_df = df.loc[review_mask, review_cols]
    review_path = OUTPUT_DIR / "m3_review_candidates.csv"
    review_df.to_csv(review_path, index=False, encoding="utf-8-sig")

    print(f"전체 {len(df)}행 처리 완료 -> {csv_path.name}")
    print(f"실내/실외 분포: {df['indoor_outdoor'].value_counts().to_dict()}")
    print(f"웰니스 키워드 후보(공식 태그 없는데 키워드 있음): {int(df['wellness_keyword_candidate'].sum())}건")
    print(f"사람 검수 필요 목록 {len(review_df)}건 -> {review_path.name}")


if __name__ == "__main__":
    main()
