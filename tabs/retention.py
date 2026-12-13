"""tabs/retention.py — 🧲 리텐션
잔존 곡선 · 연차별 이직률 · 3년 잔존율 차이 · 직무별 히트맵 · HRBP 집중관리 명단
"""
import numpy as np
import plotly.graph_objects as go
import streamlit as st
from streamlit_extras.dataframe_explorer import dataframe_explorer
from streamlit_extras.metric_cards import style_metric_cards

from core.config import BLUES, C_NEG, C_NON, JOBS, JOB_ICON, MIN_RET, T
from core.analysis import judge
from core.components import bar, forest, sbadge, sec, show, style

TAB_LABEL, TAB_ICON = "리텐션", "magnet"


def render(ctx):
    """ctx: dashboard.py 가 만든 Context (필터가 적용된 데이터·분석 결과)"""
    hires, panel, jobs_sel, re_ = ctx.hires, ctx.panel, ctx.jobs_sel, ctx.re_
    r1, r2 = st.columns(2)
    with r1:
        fig = go.Figure()
        for v, nm, colr in [(1, T["neg"], C_NEG), (0, T["non"], C_NON)]:
            d = hires[hires.negotiated == v]
            surv = [100] + [((d.left_year == 0) | (d.left_year > y)).mean() * 100 for y in (1, 2, 3)]
            fig.add_trace(go.Scatter(x=["입사", "1년차", "2년차", "3년차"], y=surv, name=nm, mode="lines+markers",
                                     line=dict(color=colr, width=2.5, shape="hv"), marker=dict(size=10, color=colr, line=dict(color="white", width=2)),
                                     hovertemplate="%{x} 잔존 %{y:.1f}%<extra>" + nm + "</extra>"))
        show(style(fig, h=310, y_suffix="%", title="🧲 잔존 곡선 (입사자 = 100%)").update_yaxes(range=[50, 102]))
    with r2:
        q = panel.groupby(["negotiated", "year"]).left_company.agg(["mean", "size"]).reset_index()
        fig = go.Figure()
        for v, nm, colr in [(1, T["neg"], C_NEG), (0, T["non"], C_NON)]:
            d = q[q.negotiated == v]
            fig.add_trace(bar([f"{y}년차" for y in d.year], (d["mean"] * 100).values, colr, nm, d["size"].values, fmt="{:.1f}%"))
        show(style(fig, h=310, y_suffix="%", title="🚪 연차별 이직률 (해당 연차 재직자 기준)").update_layout(barmode="group"))

    e1, e2 = st.columns([1, 1])
    with e1:
        sec("⚖️", "3년 잔존율 차이", "협상자 기준 — 협상자들이 협상하지 않았다면 대비 몇 %p 더(덜) 남았나")
        stt, ic, tx = judge(re_["adj"], MIN_RET)
        sbadge(stt, ic, tx, "b_ret")
        show(forest(re_, "%p", "3년 잔존율 차이 (%p)"))
    with e2:
        sec("🗺️", "직무 × 협상 여부 3년 잔존율", "옅을수록 이탈 위험 높음")
        hm = hires.pivot_table(index="job_family", columns="negotiated", values="stay_3y", aggfunc="mean") * 100
        hm = hm.reindex([j for j in JOBS if j in jobs_sel])[[c for c in (1, 0) if c in hm.columns]]
        fig = go.Figure(go.Heatmap(
            z=hm.values, x=[f"💬 {T['neg']}" if c == 1 else f"🙂 {T['non']}" for c in hm.columns],
            y=[f"{JOB_ICON[j]} {j}" for j in hm.index], colorscale=[[0, BLUES[0]], [0.5, BLUES[3]], [1, BLUES[6]]],
            zmin=40, zmax=85, xgap=3, ygap=3, text=[[f"{v:.0f}%" for v in r] for r in hm.values], texttemplate="%{text}",
            textfont=dict(size=15), colorbar=dict(ticksuffix="%", thickness=10), hovertemplate="%{y} · %{x}<br>3년 잔존 %{z:.1f}%<extra></extra>"))
        show(style(fig, h=250, legend=False).update_yaxes(showgrid=False, autorange="reversed"))

    # 재직 중인 사람만 (퇴사자는 관리 대상이 아니므로 제외) — 데이터 기준 3년차 말 재직자
    all_hi = hires[(hires.negotiated == 1) & (hires.raise_pct >= 10)]
    tgt_df = all_hi[all_hi.left_year == 0].copy()
    sec("🎯", "HRBP 집중관리 명단",
        f"협상 타결 +10% 이상 · 현재 재직자 {len(tgt_df):,}명 (이미 퇴사한 {len(all_hi) - len(tgt_df):,}명 제외) · 30·60·90일 1:1 체크인 우선 배정 "
        "· 경쟁사 진행 정황 메모는 ATS에 없어 미반영")
    tgt_df["관리등급"] = np.where(tgt_df.interview_score >= 4.0, "🔴 핵심인재 · 고액 인상", "🟠 고액 인상")
    k1, k2, _ = st.columns([1, 1, 2])
    k1.metric("🔴 핵심인재", f"{(tgt_df.interview_score >= 4.0).sum()}명", help="면접 4.0점 이상 + 처우 인상 10% 이상")
    k2.metric("🟠 고액 인상", f"{(tgt_df.interview_score < 4.0).sum()}명", help="처우 인상 10% 이상")
    style_metric_cards(background_color="#ffffff", border_color="#e6e6e6", border_left_color=C_NEG,
                       border_radius_px=12, box_shadow=False)
    _hrbp_list(tgt_df)


@st.fragment          # 명단 필터 조작 시 이 표만 다시 그림 (CPU 절감, 화면 동일)
def _hrbp_list(tgt_df):
    show_df = tgt_df.sort_values(["관리등급", "interview_score"], ascending=[True, False])[
        ["관리등급", "candidate_id", "job_family", "interview_score", "raise_pct", "package_type"]].rename(columns={
            "candidate_id": "후보자 ID", "job_family": "직무", "interview_score": "면접점수", "raise_pct": "인상률", "package_type": "패키지"})
    with st.expander("🔎 명단 필터 (직무·면접점수·인상률·패키지)", expanded=False):
        show_df = dataframe_explorer(show_df, case=False)          # streamlit-extras 동적 필터
    styled = show_df.style.apply(
        lambda r: ["background-color:#fdecec" if r["관리등급"].startswith("🔴") else "background-color:#fff6e9"] * len(r), axis=1)
    st.dataframe(styled, hide_index=True, width="stretch", height=230,
                 column_config={"면접점수": st.column_config.ProgressColumn(min_value=1, max_value=5, format="%.1f"),
                                "인상률": st.column_config.NumberColumn(format="+%d%%")})
