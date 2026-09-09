# M4. 탐색 분석 (EDA)

강원 비수기 웰니스 관광 코스 추천 서비스 — 비수기 근거 및 현지인/외지인 차이 분석

**먼저 결과 요약부터 보려면 → `output/M4_EDA_SUMMARY.md`**

## 사전 준비

이 분석은 팀장님이 만든 통합 워크북(`강원_웰니스관광_분석용_정제데이터_검수반영.xlsx`)을 입력으로 사용합니다.
이 `analysis/` 폴더와 같은 위치(레포 루트)에 해당 xlsx 파일이 있어야 합니다.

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

- **비수기는 3~4월이 가장 뚜렷한 근거를 가짐** (4개 지역 중 3개 이상에서 공통 저조)
- **웰니스/자연관광 콘텐츠는 외지 관광객이 실제로 더 검색하는 카테고리** — 서비스 타겟팅 근거로 활용 가능

자세한 내용과 지역별 예외 사항은 `output/M4_EDA_SUMMARY.md` 참고.
