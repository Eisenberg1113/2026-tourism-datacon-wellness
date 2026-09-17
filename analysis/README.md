# M4. 탐색 분석 (EDA)

강원 비수기 웰니스 관광 코스 추천 서비스 — 비수기 근거 및 현지인/외지인 차이 분석

**먼저 결과 요약부터 보려면 → `output/M4_EDA_SUMMARY.md`**

## 사전 준비

이 분석은 `data/processed/`의 8개 지역 방문자·내비게이션·현지인/외지인 CSV를 입력으로 사용합니다.

```bash
pip install pandas matplotlib openpyxl --break-system-packages
```

## 실행

```bash
cd src
python3 01_off_season_analysis.py     # 비수기 근거 분석 (방문자/검색량 추이)
python3 02_local_nonlocal_analysis.py # 현지인·외지인 차이 분석
```

## 산출물

```text
output/
├─ M4_EDA_SUMMARY.md          # 종합 요약 (핵심 인사이트) - 이것부터 읽기
├─ off_season_summary.md      # 비수기 후보월 상세표
├─ local_nonlocal_summary.md  # 업종별 현지인/외지인 차이 상세표
└─ charts/
   ├─ monthly_visitors_trend.png
   ├─ monthly_search_trend.png
   └─ local_nonlocal_diff.png
```

## 핵심 결론 (한 줄 요약)

- **3월은 방문자·검색량 모두에서 공통 비수기이며, 4월은 방문자 기준 비수기 근거가 있음**
- **웰니스/자연관광 콘텐츠는 외지 관광객이 실제로 더 검색하는 카테고리** — 서비스 타겟팅 근거로 활용 가능

자세한 내용과 지역별 예외 사항은 `output/M4_EDA_SUMMARY.md` 참고.
