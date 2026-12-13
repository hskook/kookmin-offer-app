"""tabs/performance.py — ⭐ 입사 후 성과
구조도 · 평가점수 추이 · 단순 평균 vs 조건 맞춘 비교 · 면접점수 구간별 평가
"""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit_antd_components as sac

from core.config import C_NEG, C_NON, MIN_PERF, T
from core.analysis import judge
from core.components import bar, dag_svg, forest, sbadge, sec, show, style

TAB_LABEL, TAB_ICON = "입사 후 성과", "star"


def render(ctx):
    """ctx: dashboard.py 가 만든 Context (필터가 적용된 데이터·분석 결과)"""
    hires, panel, pe = ctx.hires, ctx.panel, ctx.pe
    sec("🧩", "왜 단순 평균 비교만으로는 부족할까?", "면접 역량이 협상과 성과 모두에 영향")
    dag_svg({"int": (100, 150, "📝 면접 역량", "ATS 기록 ○", "obs"),
             "neg": (390, 40, "💬 처우 협상", "ATS 기록 ○", "key"),
             "perf": (680, 150, "⭐ 1년차 평가", "HRIS 기록 ○", "out")},
            [("int", "neg", "역량 높을수록 협상↑", ""), ("int", "perf", "역량 높을수록 성과↑", ""), ("neg", "perf", "진짜 효과?", "q")],
            w=780, h=210)

    _trend_block(hires, panel, pe)

    sec("🎚️", "면접점수 구간별 1년차 평가", "같은 구간 안에서 막대 높이가 비슷하면 협상 자체 효과는 작음")
    hh = hires.assign(band=pd.cut(hires.interview_score, [0, 2.5, 3.0, 3.5, 4.0, 5.01], labels=["~2.5", "2.5~3.0", "3.0~3.5", "3.5~4.0", "4.0~"]))
    g = hh.groupby(["band", "negotiated"], observed=True).perf_y1.agg(["mean", "size"]).reset_index()
    fig = go.Figure()
    for v, nm, colr in [(1, T["neg"], C_NEG), (0, T["non"], C_NON)]:
        d = g[g.negotiated == v]
        fig.add_trace(bar(d.band.astype(str), d["mean"].values, colr, nm, d["size"].values, fmt="{:.2f}", hover_unit="점"))
    show(style(fig, h=280, y_title="평균 평가점수", x_title="📝 면접점수 구간").update_layout(barmode="group").update_yaxes(range=[1, 4.2]))


@st.fragment          # '집계 기준' 전환 시 이 영역만 다시 그림 (CPU 절감, 화면 동일)
def _trend_block(hires, panel, pe):
    p1, p2 = st.columns([1.35, 1])
    with p1:
        basis = sac.segmented([sac.SegmentedItem("각 연도 재직자", icon="people"), sac.SegmentedItem("3년 연속 재직자", icon="person-check")],
                              label="집계 기준", size="sm", color="blue", divider=False, key="seg_basis") or "각 연도 재직자"
        src = panel if basis != "3년 연속 재직자" else panel[panel.candidate_id.isin(hires[hires.stay_3y == 1].candidate_id)]
        tr = src.groupby(["negotiated", "year"]).perf_score.agg(["mean", "size"]).reset_index()
        fig = go.Figure()
        for v, nm, colr in [(1, T["neg"], C_NEG), (0, T["non"], C_NON)]:
            d = tr[tr.negotiated == v]
            fig.add_trace(go.Scatter(x=[f"{y}년차" for y in d.year], y=d["mean"], name=nm, mode="lines+markers",
                                     line=dict(color=colr, width=2.5), marker=dict(size=10, color=colr, line=dict(color="white", width=2)),
                                     customdata=d["size"], hovertemplate="%{x} %{y:.2f}점 · %{customdata}명<extra>" + nm + "</extra>"))
        show(style(fig, h=300, y_title="평균 평가점수", title="📈 연차별 평가점수 추이").update_yaxes(range=[2.6, 3.4]))
    with p2:
        stt, ic, tx = judge(pe["adj"], MIN_PERF)
        sbadge(stt, ic, tx, "b_perf")
        show(forest(pe, "점", "협상자 − 비협상자 (점)"))
        st.markdown(f"<div style='font-size:0.85rem'>📊 → ⚖️ &nbsp; <b>{pe['naive']['est']:+.2f}점 → {pe['adj']['est']:+.2f}점</b></div>",
                    unsafe_allow_html=True)
