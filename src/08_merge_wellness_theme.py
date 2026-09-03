"""
raw/tourapi/wellness_attractions.json 의 wellnessThemaCd를 content_id 기준으로
기존 output/*.csv 에 컬럼으로 추가한다. (새 테이블을 만들지 않고 기존 테이블을 보강)

추가 컬럼:
- wellness_theme_code : 예) EX050400
- wellness_theme_name : 예) 힐링 명상
- 웰니스 API에 목록으로 없는 관광지는 두 컬럼 모두 빈 값 유지 (임의 채움 없음)

⚠ 확인 필요: WellnessTursmService의 contentId가 KorService2의 contentid와
   동일한 콘텐츠 식별자 체계인지 실제 데이터로 한 번 교차검증 해봐야 함.
   (다르면 이 스크립트의 매칭이 비어있게 나올 수 있음 -> 팀장/데이터분석 담당자와 확인)
"""
import json

import pandas as pd

from config import RAW_DIR, OUTPUT_DIR, WELLNESS_THEME_CODES


def load_wellness_map():
    path = RAW_DIR / "wellness_attractions.json"
    if not path.exists():
        raise RuntimeError("wellness_attractions.json이 없습니다. 먼저 07_fetch_wellness_theme.py를 실행해주세요.")
    with open(path, encoding="utf-8") as f:
        wrapper = json.load(f)

    items = wrapper["data"]
    theme_map = {}
    for it in items:
        content_id = it.get("contentId")
        theme_code = it.get("wellnessThemaCd", "")
        if content_id and theme_code:
            # 한 콘텐츠에 테마가 여러 개면 첫 번째 값을 우선 사용 (필요시 리스트로 바꿔도 됨)
            theme_map.setdefault(content_id, theme_code)
    return theme_map


def apply_wellness_columns(csv_path, id_column="content_id"):
    if not csv_path.exists():
        print(f"[안내] {csv_path.name} 이(가) 없어 건너뜁니다. 먼저 05_merge_to_csv.py를 실행해주세요.")
        return

    df = pd.read_csv(csv_path, dtype={id_column: str})
    theme_map = load_wellness_map()

    df["wellness_theme_code"] = df[id_column].map(theme_map).fillna("")
    df["wellness_theme_name"] = df["wellness_theme_code"].map(WELLNESS_THEME_CODES).fillna("")

    df.to_csv(csv_path, index=False, encoding="utf-8-sig")

    tagged = int((df["wellness_theme_code"] != "").sum())
    print(f"{csv_path.name}: 전체 {len(df)}행 중 {tagged}행에 웰니스 테마 태그 부여")


def main():
    apply_wellness_columns(OUTPUT_DIR / "tourapi_target_region_attractions.csv", id_column="content_id")
    apply_wellness_columns(OUTPUT_DIR / "tourapi_target_region_festivals.csv", id_column="content_id")


if __name__ == "__main__":
    main()
