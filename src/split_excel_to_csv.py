import os
import pandas as pd

print("CSV 분리 스크립트 실행 시작")

excel_path = "data/processed/gangwon_wellness_tourism_cleaned.xlsx"
output_dir = "data/processed"

os.makedirs(output_dir, exist_ok=True)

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

    output_path = os.path.join(output_dir, csv_name)

    df.to_csv(
        output_path,
        index=False,
        encoding="utf-8-sig"
    )

    print(f"{sheet_name} → {output_path}")