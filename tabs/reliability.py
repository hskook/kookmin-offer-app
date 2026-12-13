"""tabs/reliability.py — 🚦 분석 신뢰도
숨은 요인 구조도 · 신뢰도 신호등 · 효과 포착률 · 착시 크기 · 전체 검증표
"""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit_shadcn_ui as ui

from core.config import C_3, C_NEG, C_NON, C_TEXT, CRIT, GOOD, MIN_RET, PRESS_LEVELS, SCEN, SIM_DEFAULTS, T, WARN
from core.components import alarm_colors, bar, dag_svg, sec, show, style
from core.data import SIM_BUSY, clear_all, run_simulation

TAB_LABEL, TAB_ICON = "분석 신뢰도", "stoplights"


def render(ctx):
    """ctx: dashboard.py 가 만든 Context (필터가 적용된 데이터·분석 결과)"""
    val_all, scen, strength, dcheck = ctx.val_all, ctx.scen, ctx.strength, ctx.dcheck
    sec("🕵️", "보이지 않는 변수: 경쟁사 오퍼", "ATS에 기록되지 않아 보정 불가 → 협상자가 더 떠나는 '착시' 유발")
    dag_svg({"ext": (390, 42, "🏁 경쟁사 오퍼", "시스템 미기록 ✕", "hidden"),
             "int": (110, 160, "📝 면접 역량", "ATS 기록 ○", "obs"),
             "neg": (390, 200, "💬 처우 협상", "ATS 기록 ○", "key"),
             "stay": (670, 160, "🧲 3년 잔존", "HRIS 기록 ○", "out")},
            [("ext", "neg", "협상↑", "hidden"), ("ext", "stay", "퇴사↑", "hidden"), ("int", "neg", "협상↑", ""),
             ("neg", "stay", "진짜 효과?", "q")], w=780, h=245)

    if val_all is None:
        st.info("📄 data/validation_summary.csv 가 없습니다. 아래 버튼으로 반복 검증표를 만들 수 있습니다 (2분 내외).")
        if st.button("▶ 반복 검증표 생성 (simulation.py --reps 200)", type="primary"):
            ok, log = run_simulation(SIM_DEFAULTS["n"], SIM_DEFAULTS["seed"], SIM_DEFAULTS["reps"], SIM_DEFAULTS["sizes"])
            if ok:
                clear_all()
                st.rerun()
            if log == SIM_BUSY:
                st.warning("⏳ 다른 사용자 화면에서 이미 생성 중입니다. 잠시 후 새로고침해 주세요.")
            else:
                st.code(log[-2000:] or "(출력 없음)", language="text")
    else:
        _validation_block(val_all, scen, strength)

    # ── 생성 가정 vs 실제 값 (계획서 7장: 원자료에서 재계산해 대조)
    sec("🧪", "데이터 점검 — 생성 가정 vs 실제 값",
        f"현재 조건 ({SCEN[scen]['short']} · 압력 {strength}) · 기댓값 = 데이터 생성 규칙대로라면 나와야 하는 값 · "
        "🟢 |z|<2 일치 · 🟡 2~3 표본 편차 주의 · 🔴 ≥3 생성 로직 점검")
    if dcheck is None:
        st.info("📄 data/data_check.csv 가 없습니다. 사이드바의 '🔄 데이터 다시 만들기'로 데이터를 다시 생성하면 점검표가 만들어집니다.")
        return
    dc = dcheck[(dcheck.scenario == scen) & (dcheck.pressure == strength)].copy()
    fmt = lambda v, u: f"{v:.2f}점" if u == "점" else f"{v:.1f}%"          # noqa: E731
    dc["상태"] = dc.z.abs().map(lambda a: "🟢 일치" if a < 2 else "🟡 편차 주의" if a < 3 else "🔴 점검 필요")
    show_dc = pd.DataFrame({
        "항목": dc.metric, "가정(기댓값)": [fmt(v, u) for v, u in zip(dc.expected, dc.unit)],
        "실제 값": [fmt(v, u) for v, u in zip(dc.observed, dc.unit)],
        "차이": [f"{d:+.2f}점" if u == "점" else f"{d:+.1f}%p" for d, u in zip(dc["diff"], dc.unit)],
        "z": dc.z.map("{:+.1f}".format).values, "대상 수": dc.n.map("{:,}".format).values, "상태": dc["상태"].values})
    st.dataframe(show_dc.style.apply(lambda r: ["", "", "", "", "", "",
                                                "background-color:#e6f6ea" if r["상태"].startswith("🟢") else
                                                "background-color:#fff4d6" if r["상태"].startswith("🟡") else "background-color:#fde2e2"], axis=1),
                 hide_index=True, width="stretch")
    n_warn = int((dc.z.abs() >= 2).sum())
    st.caption(("⚠️ " if n_warn else "✅ ") +
               (f"{n_warn}개 항목이 기댓값에서 표준오차 2배 이상 벗어났습니다. 생성 공식은 대규모 표본에서 가정과 일치하므로, "
                "이 표본 하나의 우연한 편차입니다 — 화면 수치를 해석할 때 감안하고, 필요하면 난수 시드를 바꿔 재생성하세요."
                if n_warn else "모든 항목이 가정 범위 안에 있습니다.") +
               " 경쟁사 오퍼 보유율은 분석에 쓰지 않는 미관측 변수로, 점검용으로만 표시합니다.")


@st.fragment          # '연간 오퍼 규모' 변경 시 이 영역만 다시 그림 (CPU 절감, 화면 동일)
def _validation_block(val_all, scen, strength):
    sizes = sorted(val_all.sample_size.unique())
    m1, m2 = st.columns([1, 2])
    n_mc = m1.selectbox("🏢 연간 오퍼 규모 (우리 회사)", sizes, index=sizes.index(1000) if 1000 in sizes else 0,
                        format_func=lambda v: f"{v:,}명", help="사내 연간 경력직 오퍼 규모에 가까운 값을 골라 사전 검정력 점검")
    m2.markdown(f"<div style='padding-top:34px;color:#666;font-size:0.85rem'>🔁 반복 {int(val_all.reps.iloc[0])}회 검증 결과 "
                f"(simulation.py 사전 계산)</div>", unsafe_allow_html=True)
    smc = val_all[val_all.sample_size == n_mc].rename(columns={
        "scenario": "scen", "pressure": "strength", "method": "model", "perf_alarm_pct": "perf_alarm",
        "ret_alarm_pct": "ret_alarm", "ret_true_pp": "ret_true", "ret_est_pp": "ret_est", "ret_bias_pp": "ret_bias"})
    order = PRESS_LEVELS
    A = smc[smc.scen == "A"]

    sec("🚦", "신뢰도 신호등", "🅐 시나리오(실제 효과 0)에서 '차이 있다'고 잘못 경보한 비율 · 목표 5% · 🟢 ≤10% 🟡 ≤20% 🔴 >20%")
    rows = [("⭐ 성과 · ⚖️ " + T["adj"], T["adj"], "perf_alarm"), ("⭐ 성과 · 📊 " + T["naive"], T["naive"], "perf_alarm"),
            ("🧲 잔존 · ⚖️ " + T["adj"], T["adj"], "ret_alarm"), ("🧲 잔존 · 📊 " + T["naive"], T["naive"], "ret_alarm")]
    z, txt = [], []
    for _, mdl, met in rows:
        vals = A[A.model == mdl].set_index("strength").reindex(order)[met].values
        z.append([0 if v <= 10 else 1 if v <= 20 else 2 for v in vals])
        txt.append([f"{'🟢' if v <= 10 else '🟡' if v <= 20 else '🔴'} {v:.0f}%" for v in vals])
    fig = go.Figure(go.Heatmap(z=z, x=[f"🏁 압력 {o}" for o in order], y=[r[0] for r in rows],
                               colorscale=[[0, "#e6f6ea"], [0.5, "#fff4d6"], [1, "#fde2e2"]], zmin=0, zmax=2, showscale=False,
                               xgap=4, ygap=4, text=txt, texttemplate="%{text}", textfont=dict(size=15, color=C_TEXT),
                               hovertemplate="%{y}<br>%{x}<br>잘못된 경보율 %{text}<extra></extra>"))
    show(style(fig, h=260, legend=False).update_yaxes(autorange="reversed", showgrid=False).update_xaxes(side="top"))
    a_adj = A[A.model == T["adj"]].set_index("strength")
    v1, v2, v3 = st.columns(3)
    with v1:
        ui.metric_card("⭐ 성과 분석", "🟢 믿고 써도 됨", description=f"면접점수 보정 시 잘못된 경보 평균 {a_adj.perf_alarm.mean():.0f}%",
                       key="rel_perf")
    with v2:
        ui.metric_card("🧲 잔존 분석", "🔴 압력 높으면 착시", delta=f"착시 {a_adj.loc['높음', 'ret_bias']:+.1f}%p",
                       description=f"잘못된 경보 {a_adj.loc['낮음', 'ret_alarm']:.0f}% → {a_adj.loc['높음', 'ret_alarm']:.0f}%",
                       key="rel_ret")
    with v3:
        ui.metric_card("📊 People Analytics", "🛠️ ATS 필드 보강",
                       description="희망 연봉 · 최종 처우안 · 거절 사유 · 경쟁사 진행 메모 필수 입력", key="rel_pa")

    sec("🎯", f"{T['power']} — 실제 효과가 있을 때 잡아내나?", f"🅑🅒 시나리오 · ⚖️ {T['adj']} · 연간 오퍼 {n_mc:,}명 기준")
    Bd = smc[(smc.scen != "A") & (smc.model == T["adj"])]
    cb = st.columns(2)
    for colx, met, ttl in [(cb[0], "perf_alarm", "⭐ 성과 효과(+0.2점) 포착률"), (cb[1], "ret_alarm", "🧲 잔존 효과 포착률 (방향 일치)")]:
        fig = go.Figure()
        for sk, colr in [("B", C_NEG), ("C", C_NON)]:
            d = Bd[Bd.scen == sk].set_index("strength").reindex(order)
            tr = bar([f"압력 {o}" for o in order], d[met].values, colr, SCEN[sk]["short"])
            tr.update(textposition="outside", textangle=0, textfont=dict(color="#191919", size=11))
            fig.add_trace(tr)
        fig.add_hline(y=80, line=dict(color=GOOD, width=1.5, dash="dash"))
        fig.add_trace(go.Scatter(x=[None], y=[None], mode="lines", name="🎯 목표 80%",
                                 line=dict(color=GOOD, width=1.5, dash="dash")))       # 범례로 목표선 표기
        with colx:
            show(style(fig, h=290, y_suffix="%", title=ttl).update_layout(barmode="group").update_yaxes(range=[0, 118]))

    sec("📨", "수락 분석 신뢰도 — 처우 조건 효과를 잡아내나?",
        f"⚖️ {T['adj']} · 연간 오퍼 {n_mc:,}명 · 인상률(+15%, 협상자만)·패키지(±3%p 가정) 포착률 / 협상 요청 효과(🅐 실제 0)의 잘못된 경보율")
    Ad = smc[(smc.scen == "A") & (smc.model == T["adj"])].set_index("strength").reindex(order)
    ca = st.columns([1.4, 1])
    with ca[0]:
        fig = go.Figure()
        for met, nm, colr in [("acc_raise_power_pct", "📶 인상 +15%", C_NEG), ("acc_sign_power_pct", "🎁 사이닝형 +3%p", C_3),
                              ("acc_perfpkg_power_pct", "📈 성과급형 −3%p", C_NON)]:
            tr = bar([f"압력 {o}" for o in order], Ad[met].values, colr, nm)
            tr.update(textposition="outside", textangle=0, textfont=dict(color="#191919", size=11))
            fig.add_trace(tr)
        fig.add_hline(y=80, line=dict(color=GOOD, width=1.5, dash="dash"))
        fig.add_trace(go.Scatter(x=[None], y=[None], mode="lines", name="🎯 목표 80%", line=dict(color=GOOD, width=1.5, dash="dash")))
        show(style(fig, h=290, y_suffix="%", title="🎯 처우 조건 효과 포착률").update_layout(barmode="group").update_yaxes(range=[0, 118]))
    with ca[1]:
        fig = go.Figure()
        vals = Ad.acc_neg_alarm_pct.values
        fig.add_trace(bar([f"압력 {o}" for o in order], vals,
                          [GOOD if v <= 10 else WARN if v <= 20 else CRIT for v in vals], "잘못된 경보율"))
        fig.add_hline(y=5, line=dict(color=CRIT, width=1.5, dash="dash"))
        fig.add_trace(go.Scatter(x=[None], y=[None], mode="lines", name="허용 5%", line=dict(color=CRIT, width=1.5, dash="dash")))
        show(style(fig, h=290, y_suffix="%", title="💬 협상 요청 효과 — 잘못된 경보율 (🅐)").update_yaxes(rangemode="tozero"))
    st.caption(f"연간 오퍼 {n_mc:,}명 기준 — 인상률(+15%) 효과 포착률 {Ad.acc_raise_power_pct.min():.0f}~{Ad.acc_raise_power_pct.max():.0f}%, "
               f"패키지(±3%p) 효과 포착률 {min(Ad.acc_sign_power_pct.min(), Ad.acc_perfpkg_power_pct.min()):.0f}~"
               f"{max(Ad.acc_sign_power_pct.max(), Ad.acc_perfpkg_power_pct.max()):.0f}% (목표 80%). "
               "협상 요청 자체의 수락 효과는 경쟁사 오퍼가 섞여 압력이 높을수록 거짓 신호가 늘어납니다.")

    tb_ = smc[(smc.model == T["adj"]) & (smc.strength == "보통")].set_index("scen").ret_true
    sec("🔍", f"{T['bias']} — 추정치가 정답에서 얼마나 벗어나나",
        "🧲 3년 잔존율 · 0에 가까울수록 정확 · 정답과 추정 모두 '협상자 기준' 효과 · 정답 = 연간 퇴사 효과(🅑 +4%p · 🅒 −3%p)를 "
        f"3년 잔존율로 환산한 값 (압력 보통: 🅑 {tb_.get('B', float('nan')):+.1f}%p · 🅒 {tb_.get('C', float('nan')):+.1f}%p)")
    fig = go.Figure()
    for sk, colr, dash in [("A", "#666666", "solid"), ("B", C_NEG, "solid"), ("C", C_NON, "solid")]:
        d = smc[(smc.scen == sk) & (smc.model == T["adj"])].set_index("strength").reindex(order)
        fig.add_trace(go.Scatter(x=[f"압력 {o}" for o in order], y=d.ret_bias, name=SCEN[sk]["short"], mode="lines+markers",
                                 line=dict(color=colr, width=2.5, dash=dash), marker=dict(size=10, line=dict(color="white", width=2)),
                                 hovertemplate="%{x}<br>착시 %{y:+.1f}%p<extra>" + SCEN[sk]["short"] + "</extra>"))
    fig.add_hrect(y0=-MIN_RET, y1=MIN_RET, fillcolor="#e6f6ea", line_width=0, layer="below")
    fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers", name="허용 범위 ±3%p",
                             marker=dict(symbol="square", size=12, color="#e6f6ea", line=dict(color="#b9e3c4", width=1))))
    show(style(fig, h=290, y_suffix="%p", y_title="착시 크기"))
    st.warning("⚠️ 압력 '높음'에서 🅑의 높은 포착률은 착시가 같은 방향으로 겹친 결과이며, 🅒는 효과가 가려져 거의 잡히지 않습니다.")

    with st.expander("📋 전체 검증표 (부록)"):
        tb = smc.assign(시나리오=smc.scen.map(lambda k: SCEN[k]["short"]), 압력=smc.strength).rename(columns={
            "model": "분석 방법", "perf_alarm": "성과 경보율(%)", "perf_bias": "성과 착시(점)", "ret_alarm": "잔존 경보율(%)",
            "ret_true": "잔존 정답(%p)", "ret_est": "잔존 추정(%p)", "ret_bias": "잔존 착시(%p)",
            "acc_neg_alarm_pct": "협상 수락효과 경보율(%)", "acc_raise_power_pct": "인상률 포착률(%)",
            "acc_raise_bias_pp": "인상률 착시(%p)", "acc_sign_power_pct": "사이닝형 포착률(%)", "acc_perfpkg_power_pct": "성과급형 포착률(%)"})
        st.dataframe(tb[["시나리오", "압력", "분석 방법", "성과 경보율(%)", "성과 착시(점)", "잔존 경보율(%)", "잔존 정답(%p)",
                         "잔존 추정(%p)", "잔존 착시(%p)", "협상 수락효과 경보율(%)", "인상률 포착률(%)", "인상률 착시(%p)",
                         "사이닝형 포착률(%)", "성과급형 포착률(%)"]].style.format(precision=1).apply(alarm_colors, axis=1),
                     hide_index=True, width="stretch", height=360)
        st.caption(f"경보율 — 🅐: 잘못된 경보율(1종 오류) / 🅑🅒: 효과 포착률(검정력) · 반복 {int(smc.reps.iloc[0])}회 · "
                   "수락 지표는 모든 시나리오에서 같은 가정(🅑🅒 협상 +3%p)이므로 행마다 비슷하게 나옵니다")
