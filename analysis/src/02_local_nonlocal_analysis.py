"""
M4-2. 현지인·외지인 차이 분석
- Local_Nonlocal 시트로 업종별 현지인 vs 외지인 검색 비중 차이를 계산하고 시각화.
  차이가 클수록(외지인 - 현지인) "외지 관광객이 특히 관심 갖는 업종"으로 해석 가능
  -> 마일스톤 문서의 "외지 관광객 타깃 근거"로 활용

산출물:
- output/charts/local_nonlocal_diff.png
- output/local_nonlocal_summary.md
"""
import pandas as pd
import matplotlib.pyplot as plt

from config import DATA_XLSX, CHART_DIR, ROOT_DIR


def main():
    ln = pd.read_excel(DATA_XLSX, sheet_name="Local_Nonlocal")
    ln["diff"] = ln["nonlocal_search_share_pct"] - ln["local_search_share_pct"]

    # 4개 지역 평균으로 업종별 차이 산출
    diff_avg = ln.groupby("industry_category")["diff"].mean().sort_values(ascending=False)

    fig, ax = plt.subplots(figsize=(10, 6))
    colors = ["#2563eb" if v >= 0 else "#dc2626" for v in diff_avg.values]
    ax.barh(diff_avg.index[::-1], diff_avg.values[::-1], color=colors[::-1])
    ax.axvline(0, color="black", linewidth=0.8)
    ax.set_title("업종별 현지인 대비 외지인 검색 선호도 차이 (4개 지역 평균)", fontsize=13, pad=12)
    ax.set_xlabel("차이(%p) = 외지인 비중 - 현지인 비중  (양수=외지인이 더 선호)")
    fig.tight_layout()
    out_path = CHART_DIR / "local_nonlocal_diff.png"
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    print(f"저장 완료: {out_path}")

    lines = ["# 현지인·외지인 차이 분석 (M4)\n"]
    lines.append("업종별 (외지인 검색비중 - 현지인 검색비중) 4개 지역 평균, 내림차순:\n")
    lines.append("| 업종 | 차이(%p) | 해석 |")
    lines.append("|---|---|---|")
    for category, diff in diff_avg.items():
        interp = "외지인이 더 관심" if diff > 0.5 else ("현지인이 더 관심" if diff < -0.5 else "차이 미미")
        lines.append(f"| {category} | {diff:+.2f} | {interp} |")

    top_outsider = diff_avg.index[0]
    top_local = diff_avg.index[-1]
    lines.append("")
    lines.append(f"**외지 관광객 타깃 근거로 가장 유효한 업종**: {top_outsider} (차이 {diff_avg.iloc[0]:+.2f}%p)")
    lines.append(f"**반대로 현지인이 더 많이 찾는 업종**: {top_local} (차이 {diff_avg.iloc[-1]:+.2f}%p) — 추천 코스 설계 시 이런 업종은 외지 관광객 대상 우선순위를 낮추는 것을 고려")

    report_path = ROOT_DIR / "output" / "local_nonlocal_summary.md"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"리포트 저장 완료: {report_path}")


if __name__ == "__main__":
    main()
