from pathlib import Path
import pandas as pd

print("CSV 분리 스크립트 실행 시작")

repo_root = Path(__file__).resolve().parent.parent
excel_path = repo_root / "강원_웰니스관광_분석용_정제데이터_검수반영.xlsx"
output_dir = repo_root / "data" / "processed"

output_dir.mkdir(parents=True, exist_ok=True)

sheet_file_mapping = {
    "Monthly_Visitors": "monthly_visitors.csv",
    "Navigation_Monthly": "navigation_monthly.csv",
    "Residence": "residence_distribution.csv",
    "Distance": "distance_distribution.csv",
    "Age_Gender": "age_gender_distribution.csv",
    "Navigation_Category": "navigation_category.csv",
    "Local_Nonlocal": "local_nonlocal_interest.csv",
    "Foreign_Visitors": "foreign_visitors.csv",
    "Attractions": "attractions.csv",
    "Festivals": "festivals.csv",
    "Review_Queue": "review_queue.csv",
    "Coordinate_Check": "coordinate_check.csv",
}

for sheet_name, csv_name in sheet_file_mapping.items():
    df = pd.read_excel(excel_path, sheet_name=sheet_name)

    output_path = output_dir / csv_name

    df.to_csv(
        output_path,
        index=False,
        encoding="utf-8-sig"
    )

    print(f"{sheet_name} → {output_path}")
