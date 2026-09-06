"""전체 수집 파이프라인을 순서대로 실행 (①~⑥ + CSV 병합)."""
import importlib
import time

STEPS = [
    ("01_fetch_area_codes", "① 지역코드 확인"),
    ("02_fetch_attractions", "② 관광지 목록 수집"),
    ("03_fetch_details", "③④⑤ 상세정보·이용정보·이미지 수집"),
    ("04_fetch_festivals", "⑥ 축제·행사 수집"),
    ("05_merge_to_csv", "최종 CSV 병합"),
    ("06_fetch_wellness_ldong_codes", "⑦ 웰니스 API 법정동코드 확인"),
    ("07_fetch_wellness_theme", "⑧ 웰니스 태그 콘텐츠 수집"),
    ("08_merge_wellness_theme", "⑨ 웰니스 테마 컬럼 병합"),
    ("09_refine_and_qa", "⑩ M3: 실내/실외 태그 + 웰니스 키워드 검수"),
]


def main():
    for module_name, label in STEPS:
        print("\n" + "=" * 60)
        print(f"STEP: {label} ({module_name})")
        print("=" * 60)
        module = importlib.import_module(module_name)
        module.main()
        time.sleep(1)

    print("\n전체 수집 파이프라인 완료.")


if __name__ == "__main__":
    main()
