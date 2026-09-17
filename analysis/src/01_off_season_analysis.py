"""
M4-1. 비수기 근거 분석
- Monthly_Visitors, Navigation_Monthly 시트로 지역별 월별 방문자/검색량 추이를 그리고,
  각 지역에서 방문자 수가 가장 낮은 3개월(비수기 후보)을 산출한다.

산출물:
- output/charts/monthly_visitors_trend.png
- output/charts/monthly_search_trend.png
- output/off_season_summary.md
"""
import pandas as pd
import matplotlib.pyplot as plt

from config import (
    MONTHLY_VISITORS_CSV, NAVIGATION_MONTHLY_CSV, CHART_DIR,
    REGION_ORDER, REGION_COLORS, MONTH_ORDER, COMMON_REGION_MIN, ROOT_DIR,
)


def load_data():
    mv = pd.read_csv(MONTHLY_VISITORS_CSV)
    nav = pd.read_csv(NAVIGATION_MONTHLY_CSV)
    nav_total = nav[nav["destination_type"] == "전체"].copy()
    return mv, nav_total


def plot_trend(df, value_col, title, ylabel, out_filename):
    fig, ax = plt.subplots(figsize=(11, 6))
    for region in REGION_ORDER:
        g = df[df["region"] == region].set_index("base_month").reindex(MONTH_ORDER)
        ax.plot(MONTH_ORDER, g[value_col], marker="o", label=region, color=REGION_COLORS.get(region))

    ax.set_title(title, fontsize=14, pad=12)
    ax.set_ylabel(ylabel)
    ax.set_xticks(range(len(MONTH_ORDER)))
    ax.set_xticklabels(MONTH_ORDER, rotation=45, ha="right")
    ax.legend()
    ax.grid(axis="y", alpha=0.3)
    fig.tight_layout()
    out_path = CHART_DIR / out_filename
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    print(f"저장 완료: {out_path}")


def summarize_low_months(df, value_col, label):
    lines = [f"### {label} 기준 지역별 최저 3개월 (비수기 후보)\n"]
    lines.append("| 지역 | 1순위(최저) | 2순위 | 3순위 |")
    lines.append("|---|---|---|---|")
    all_low_months = []
    for region in REGION_ORDER:
        g = df[df["region"] == region].nsmallest(3, value_col)
        months = list(g["base_month"]) + ["", "", ""]
        all_low_months.extend(list(g["base_month"]))
        lines.append(f"| {region} | {months[0]} | {months[1]} | {months[2]} |")

    # 몇 개 지역에서 공통으로 저조했는지 카운트
    from collections import Counter
    counter = Counter(all_low_months)
    common = [m for m, c in counter.most_common() if c >= COMMON_REGION_MIN]
    lines.append("")
    lines.append(f"**{COMMON_REGION_MIN}개 지역 이상에서 공통으로 저조한 달**: {', '.join(common) if common else '없음'}")
    return "\n".join(lines)


def main():
    mv, nav_total = load_data()

    plot_trend(mv, "visitors", "8개 지역 월별 방문자 수 추이", "방문자 수(연인원)", "monthly_visitors_trend.png")
    plot_trend(nav_total, "search_count", "8개 지역 월별 내비게이션 검색량 추이(전체)", "검색량(건)", "monthly_search_trend.png")

    report_lines = ["# 비수기 근거 분석 (M4)\n"]
    report_lines.append(summarize_low_months(mv, "visitors", "방문자 수"))
    report_lines.append("")
    report_lines.append(summarize_low_months(nav_total, "search_count", "내비게이션 검색량"))

    report_path = ROOT_DIR / "output" / "off_season_summary.md"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(report_lines))
    print(f"\n리포트 저장 완료: {report_path}")


if __name__ == "__main__":
    main()
