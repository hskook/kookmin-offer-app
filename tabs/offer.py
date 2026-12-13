"""tabs/offer.py — 📨 오퍼·처우 협상
의사결정 요약(summary) · 수락률 비교 · 조건 맞춘 수락률 차이 · 인상률×패키지 히트맵 · 처우안 추천 시뮬레이터(3년 기대 비용·보상 믹스) · 구간별 전결 한도표
"""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core.config import BLUES, C_3, C_NEG, C_NON, GOOD, JOB_ICON, MIN_ACC, PKGS, PKG_ICON, PKG_SHORT, SCEN, T
from core.analysis import conf_level, val_row
from core.cache import predict_accept
from core.components import bar, decision_panel, effect_rows_chart, sec, show, style

TAB_LABEL, TAB_ICON = "오퍼·처우", "envelope-paper"
_COLS = ("negotiated", "raise_pct", "job_family", "career_years", "interview_score", "package_type", "initial_offer")


def confirmed_levels(acc_eff):
    """전결 한도 후보 인상률 = 0% + 수락률 효과가 확인된 인상률 (조건 맞춘 비교 기준 p<0.05 이면서 +MIN_ACC%p 이상)
    의사결정 요약과 구간별 전결 한도표가 같은 기준을 쓰도록 한 곳에서 정의"""
    return (0,) + tuple(sorted(int(r["key"][5:]) for r in acc_eff
                               if r["key"].startswith("raise") and r["p"] < 0.05 and r["est"] >= MIN_ACC))


# 의사결정 요약의 '직무별 기본 한도' 기준 후보자 (시뮬레이터 기본값과 같음)
STD = dict(career=7, interview=3.5, target=70)


def summary(ctx):
    """🧭 의사결정 요약 — 인상 수준 · 보상 구성 · 직무별 기본 한도 (신뢰도 = 반복 검증 포착률)"""
    cand, hires, ats_all, vr = ctx.cand, ctx.hires, ctx.ats_all, val_row(ctx)
    raise_pow = None if vr is None else vr.acc_raise_power_pct
    c_raise = conf_level(raise_pow, 80, 60, True)

    # ① 인상 수준: 수락률을 실제로 올리는 가장 낮은 인상률
    raises = sorted((r for r in ctx.acc_eff if r["key"].startswith("raise")), key=lambda r: int(r["key"][5:]))
    hit = next((r for r in raises if r["p"] < 0.05 and r["est"] >= MIN_ACC), None)
    eff_txt = " · ".join(f"+{r['key'][5:]}% → {r['est']:+.1f}%p" + (" ✔" if r["p"] < 0.05 and r["est"] >= MIN_ACC else "") for r in raises)
    if hit is not None:
        lv = int(hit["key"][5:])
        head = f"+{lv}% 이상 올려야 수락률이 오릅니다 — 소폭 인상은 비용만 늘어남" if lv > int(raises[0]["key"][5:]) \
            else f"+{lv}% 인상부터 수락률이 오릅니다"
        rec1 = f"소폭 인상은 하지 않기 · 올린다면 +{lv}%로 제시"
    else:
        lv = int(raises[-1]["key"][5:]) if raises else 15
        head = "올려 줘도 수락률이 오른다는 근거가 없습니다 — 1차 처우안으로 협상"
        rec1 = "인상 대신 1차 처우안 유지 · 산정 근거를 설명"
    why1 = f"인상 없이 제시할 때보다 수락률이 얼마나 오르나: {eff_txt or '비교 불가'} (✔ = 확실히 오름, 나머지는 우연일 수 있음)"

    # ② 보상 구성: 패키지 수락 효과 + 3년 비용 (인상분을 고정급 vs 일회성 사이닝으로 줄 때)
    pk = {r["key"][4:]: r for r in ctx.acc_eff if r["key"].startswith("pkg_")}
    sig = [f"{PKG_SHORT[k]} {r['est']:+.1f}%p" for k, r in pk.items() if r["p"] < 0.05 and abs(r["est"]) >= MIN_ACC]
    neg = cand[cand.negotiated == 1]
    hn = hires[hires.negotiated == 1]
    s1 = ((hn.left_year == 0) | (hn.left_year > 1)).mean() if len(hn) else 1.0
    s2 = ((hn.left_year == 0) | (hn.left_year > 2)).mean() if len(hn) else 1.0
    pm = ats_all[ats_all.package_type == "기본급 중심형"]
    b, s_, sg = [(pm[c] / pm.final_offer).mean() for c in ("base_salary", "target_bonus", "signing_bonus")]
    extra = (neg.initial_offer.mean() if len(neg) else cand.initial_offer.mean()) * lv / 100
    save = extra * ((b + s_) * (1 + s1 + s2) + sg) - extra
    pk_pow = None if vr is None else max(vr.acc_sign_power_pct, vr.acc_perfpkg_power_pct)
    rec2 = "인상분은 연봉 대신 사이닝 보너스로 (일정 기간 근무 조건)"
    why2 = (f"{'' if hit is not None else '올려 준다면 '}+{lv}% 인상분(평균 {extra:,.0f}만원)을 연봉에 넣지 않고 한 번만 주면 "
            f"3년간 1인당 약 <b>{save:,.0f}만원</b> 절약 · 패키지 종류에 따른 수락률 차이는 "
            + (f"{', '.join(sig)}로 보이지만 " if sig else "")
            + (f"실제 차이가 있어도 10번 중 {max(1, round(pk_pow / 10))}번 정도만 잡히는 수준이라 믿기 어려움" if pk_pow is not None
               else "판단하기 어려움"))
    c_pkg = "mid"      # 비용 절감은 산식으로 확실하나, '패키지를 바꿔도 수락률은 같다'는 가정은 검증 불가 → 참고 수준

    # ③ 직무별 기본 한도: 표준 후보자(경력 7년·면접 3.5점)가 목표 수락률 70%에 닿는 최소 인상률
    ref = ats_all[(ats_all.scenario == ctx.scen) & (ats_all.pressure == ctx.strength)]
    pkg = "기본급 중심형" if "기본급 중심형" in ctx.pkgs_sel else ctx.pkgs_sel[0]
    # ①과 같은 기준: 효과가 확인된 인상률만 한도 후보 (0% 또는 효과 확인 구간)
    allowed = confirmed_levels(ctx.acc_eff)
    parts = []
    for j in ctx.jobs_sel:
        m_ = ref[(ref.job_family == j) & (ref.career_years == STD["career"])].initial_offer
        base_j = float(m_.mean() if len(m_) else ref[ref.job_family == j].initial_offer.mean())
        rows = tuple((1, r, j, STD["career"], STD["interview"], pkg, base_j) for r in allowed)
        pr = predict_accept(ctx.key, rows)
        ok = [r for r, pv in zip(allowed, pr) if pv >= STD["target"]]
        parts.append(f"{JOB_ICON[j]} {j} <b>{'+' + str(ok[0]) + '%' if ok else '미달'}</b>")
    rec3 = " · ".join(parts)
    why3 = (f"경력 {STD['career']}년 · 면접 {STD['interview']}점 · {PKG_SHORT[pkg]} 후보자 기준, 수락률 {STD['target']}%를 넘기는 가장 낮은 인상 폭 "
            + (f"(수락률을 올리는 것으로 확인된 {', '.join('+' + str(a) + '%' for a in allowed[1:])}와 인상 없음 중에서)" if len(allowed) > 1
               else "(수락률을 올리는 인상 폭이 확인되지 않아 인상 없이 판단)")
            + " · '미달' = 차순위 후보도 함께 진행 · "
            "면접점수별 상세는 아래 전결 한도표")

    decision_panel(
        head,
        f"{SCEN[ctx.scen]['short']} · 경쟁사 오퍼 압력 {ctx.strength} 상황 · 협상한 후보자 {len(neg):,}명의 오퍼 결과를 "
        "⚖️ 조건 맞춘 비교(경력·직무·면접점수가 비슷한 사람끼리)로 분석했습니다. "
        + (f"신뢰도 배지: 같은 상황을 200번 모의 분석했을 때 인상 효과를 제대로 잡아낸 비율 {raise_pow:.0f}% (80% 이상이면 🟢)."
           if raise_pow is not None else ""),
        [dict(ic="📶", topic="인상 수준", rec=rec1, why=why1, conf=c_raise, who="🎯 TA · 💰 C&B"),
         dict(ic="🎁", topic="보상 구성", rec=rec2, why=why2, conf=c_pkg, who="💰 C&B"),
         dict(ic="📑", topic="직무별 기본 전결 한도", rec=rec3, why=why3, conf=c_raise, who="💰 C&B · 📑 전결")])


def render(ctx):
    """ctx: dashboard.py 가 만든 Context (필터가 적용된 데이터·분석 결과)"""
    cand, strength, pkgs_sel, acc_by = ctx.cand, ctx.strength, ctx.pkgs_sel, ctx.acc_by
    c1, c2, c3 = st.columns([0.8, 1, 1.3])
    with c1:
        fig = go.Figure(bar([f"💬 {T['neg']}", f"🙂 {T['non']}"], [acc_by.get(1, 0), acc_by.get(0, 0)], [C_NEG, C_NON],
                            n=[int(cand.negotiated.sum()), int((1 - cand.negotiated).sum())]))
        show(style(fig, legend=False, y_suffix="%", title="📨 협상 여부별 수락률").update_yaxes(range=[0, 100]))
    with c2:
        g = cand[cand.negotiated == 1].groupby("raise_pct").accepted.agg(["mean", "size"])
        fig = go.Figure(bar([f"+{r}%" for r in g.index], g["mean"] * 100, [BLUES[i] for i in (2, 3, 4, 6)][:len(g)], n=g["size"]))
        show(style(fig, legend=False, y_suffix="%", x_title=T["raise_"], title="📶 처우 인상률별 수락률 (협상자)").update_yaxes(range=[0, 100]))
    with c3:
        g = cand.groupby(["package_type", "negotiated"]).accepted.agg(["mean", "size"]).reset_index()
        fig = go.Figure()
        for v, nm, colr in [(1, T["neg"], C_NEG), (0, T["non"], C_NON)]:
            d = g[g.negotiated == v].set_index("package_type").reindex([p for p in PKGS if p in pkgs_sel])
            fig.add_trace(bar([f"{PKG_ICON[p]} {PKG_SHORT[p]}" for p in d.index], d["mean"].values * 100, colr, nm, d["size"].values))
        show(style(fig, y_suffix="%", title="🎁 처우 패키지별 수락률").update_layout(barmode="group").update_yaxes(range=[0, 100]))

    sec("⚖️", "조건 맞춘 비교 — 수락률 차이", "경력·직무·면접점수·1차 처우안이 비슷한 후보자끼리 비교 · 인상 폭 효과는 협상자끼리만 비교")
    a1, a2 = st.columns([1.5, 1])
    with a1:
        show(effect_rows_chart(ctx.acc_eff, "%p", "수락률 차이 (%p)", MIN_ACC))
    with a2:
        vrow = None
        if ctx.val_all is not None:
            v = ctx.val_all[(ctx.val_all.sample_size == ctx.val_all.sample_size.iloc[(ctx.val_all.sample_size - len(cand)).abs().argmin()])
                            & (ctx.val_all.scenario == "A") & (ctx.val_all.pressure == strength) & (ctx.val_all.method == T["adj"])]
            vrow = v.iloc[0] if len(v) else None
        tips = [("📶", "인상률", "파란 ◆ = 그 인상률이 수락률을 실제로 올림 → 전결 한도 근거로 사용")]
        if vrow is not None:
            tips += [("🎁", "패키지", f"반복 검증 포착률 {vrow.acc_sign_power_pct:.0f}% (오퍼 {int(vrow.sample_size):,}명 기준) — 차이가 보여도 우연일 가능성이 큼"),
                     ("💬", "협상 요청", f"경쟁사 압력 '{strength}'에서 실제 효과가 없어도 '차이 있음'이 나올 확률 {vrow.acc_neg_alarm_pct:.0f}% — 미기록 경쟁사 오퍼가 섞임")]
        else:
            tips += [("🎁", "패키지", "효과가 ±3%p 수준이라 1,000명 표본으로는 잘 잡히지 않음 — 차이가 보여도 우연일 수 있음")]
        for ic, nm, tx in tips:
            st.markdown(f"<div class='act' style='margin-bottom:8px'><div class='who'>{ic} {nm}</div><div class='how'>{tx}</div></div>",
                        unsafe_allow_html=True)

    _simulator_block(ctx)


@st.fragment          # 시뮬레이터 입력을 바꾸면 이 영역만 다시 그림 (앱 전체 재실행 없음 → CPU 절감, 화면 동일)
def _simulator_block(ctx):
    ats_all, cand, hires, scen, strength, jobs_sel, pkgs_sel = ctx.ats_all, ctx.cand, ctx.hires, ctx.scen, ctx.strength, ctx.jobs_sel, ctx.pkgs_sel
    h1, h2 = st.columns([1, 1.25])
    with h1:
        sec("🗺️", "인상률 × 패키지 수락률", "협상자 기준 · 진할수록 수락률 높음")
        hm = cand[cand.negotiated == 1].pivot_table(index="package_type", columns="raise_pct", values="accepted", aggfunc="mean") * 100
        hm = hm.reindex([p for p in PKGS if p in pkgs_sel])
        fig = go.Figure(go.Heatmap(
            z=hm.values, x=[f"+{c}%" for c in hm.columns], y=[f"{PKG_ICON[p]} {PKG_SHORT[p]}" for p in hm.index],
            colorscale=[[0, BLUES[0]], [0.5, BLUES[3]], [1, BLUES[6]]], zmin=40, zmax=90, xgap=3, ygap=3,
            text=[[f"{v:.0f}%" for v in r] for r in hm.values], texttemplate="%{text}", textfont=dict(size=14),
            colorbar=dict(ticksuffix="%", thickness=10, len=0.8), hovertemplate="%{y} · %{x}<br>수락률 %{z:.1f}%<extra></extra>"))
        show(style(fig, h=270, legend=False, x_title=T["raise_"]).update_yaxes(showgrid=False, autorange="reversed"))

    with h2:
        sec("🧮", "처우안 추천 시뮬레이터", "협상 요청 후보자에게 몇 %를 제시할까?")
        i1, i2, i3, i4 = st.columns([1.15, 0.8, 0.8, 1.35])
        job_i = i1.selectbox("직무", jobs_sel, format_func=lambda j: f"{JOB_ICON[j]} {j}")
        car_i = i2.number_input("경력(년)", 2, 15, 7)
        int_i = i3.number_input("면접점수", 1.0, 5.0, 3.5, 0.1)
        pkg_i = i4.selectbox("패키지", pkgs_sel, format_func=lambda p: f"{PKG_ICON[p]} {PKG_SHORT[p]}")
        tgt = st.slider("🎯 목표 수락률", 50, 95, 70, 5, format="%d%%")
        ref = ats_all[(ats_all.scenario == scen) & (ats_all.pressure == strength)]
        m_ = ref[(ref.job_family == job_i) & (ref.career_years == car_i)].initial_offer
        base_i = float(m_.mean() if len(m_) else ref[ref.job_family == job_i].initial_offer.mean())  # 데이터 기반 1차 처우안 평균
        opts = pd.DataFrame([dict(negotiated=1, raise_pct=r) for r in (0, 5, 10, 15)]).assign(
            job_family=job_i, career_years=car_i, interview_score=int_i, package_type=pkg_i, initial_offer=base_i)
        opts["p"] = predict_accept(ctx.key, tuple(opts[list(_COLS)].itertuples(index=False, name=None)))   # 캐시된 모형·예측
        # 비용: 기본연봉·목표 성과급 인상분은 매년 반복, 사이닝은 1회 (계획서 표 4) — 협상 입사자의 연차별 잔존 확률을 곱해 3년 기대 비용 산출
        pm = ats_all[ats_all.package_type == pkg_i]
        b, s_, sg = [(pm[c] / pm.final_offer).mean() for c in ("base_salary", "target_bonus", "signing_bonus")]  # 데이터 기반 보상 구성비
        hn = hires[hires.negotiated == 1]
        s1 = ((hn.left_year == 0) | (hn.left_year > 1)).mean() if len(hn) else 1.0     # 2년차 시작 시점 잔존
        s2 = ((hn.left_year == 0) | (hn.left_year > 2)).mean() if len(hn) else 1.0     # 3년차 시작 시점 잔존
        paid_years = 1 + s1 + s2
        opts["extra"] = base_i * opts.raise_pct / 100
        opts["cost3"] = opts.extra * ((b + s_) * paid_years + sg)
        # 추천은 의사결정 요약·전결 한도표와 같은 기준: 수락률 효과가 확인된 인상 폭(0% 포함) 중에서만
        allowed = confirmed_levels(ctx.acc_eff)
        cand_opts = opts[opts.raise_pct.isin(allowed)]
        ok = cand_opts[cand_opts.p >= tgt]
        rec = ok.iloc[0] if len(ok) else cand_opts.loc[cand_opts.p.idxmax()]

        g1, g2 = st.columns([1, 1.4])
        with g1:
            st.markdown(f"<div style='text-align:center;line-height:1.35'><div style='font-size:0.8rem;color:#666'>추천 처우안</div>"
                        f"<div style='font-size:1.35rem;font-weight:800'>+{int(rec.raise_pct)}%</div>"
                        f"<div style='font-size:0.78rem;color:#666'>첫해 +{rec.extra:,.0f}만<br>3년 기대 +{rec.cost3:,.0f}만</div></div>",
                        unsafe_allow_html=True)
            fig = go.Figure(go.Indicator(
                mode="gauge+number", value=rec.p, number=dict(suffix="%", font=dict(size=26)),
                gauge=dict(axis=dict(range=[0, 100], showticklabels=False, ticks=""), bar=dict(color=C_NEG, thickness=0.35),
                           steps=[dict(range=[0, tgt], color="#f3f4f6"), dict(range=[tgt, 100], color="#e6f6ea")],
                           threshold=dict(line=dict(color=GOOD, width=3), thickness=0.85, value=tgt))))
            fig.update_layout(height=170, margin=dict(l=30, r=30, t=10, b=0))
            show(fig)
            if not len(ok):
                st.caption("⚠️ 효과가 확인된 인상 폭으로도 목표 미달 → 차순위 후보도 함께 진행")
        with g2:
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=opts.cost3, y=opts.p, mode="lines+markers+text", line=dict(color=C_NEG, width=2),
                                     marker=dict(size=[18 if r == rec.raise_pct else 10 for r in opts.raise_pct],
                                                 color=[C_NEG if r in allowed else "white" for r in opts.raise_pct],
                                                 line=dict(color=[("white" if r in allowed else C_NEG) for r in opts.raise_pct], width=2)),
                                     text=[f"+{r}%" for r in opts.raise_pct], textposition="top center",
                                     customdata=["" if r in allowed else "<br>(수락률 상승 근거 없음 · 추천 제외)" for r in opts.raise_pct],
                                     hovertemplate="3년 기대 추가 비용 %{x:,.0f}만원<br>예상 수락 %{y:.0f}%%{customdata}<extra></extra>"))
            fig.add_hline(y=tgt, line=dict(color=GOOD, dash="dash", width=1.5))
            fig.add_trace(go.Scatter(x=[None], y=[None], mode="lines", name=f"🎯 목표 {tgt}%", line=dict(color=GOOD, dash="dash", width=1.5)))
            fig.data[0].name = "예상 수락 확률"
            style(fig, h=260, legend=True, y_suffix="%", x_title="3년 추가 비용 (만원) · 빈 점 = 추천 제외", title="💸 비용 대비 수락 확률")
            xr = opts.cost3.max() or 1
            show(fig.update_yaxes(range=[min(opts.p.min(), tgt) - 8, 100]).update_xaxes(range=[-xr * 0.12, xr * 1.12]))
        fin = base_i * (1 + rec.raise_pct / 100)
        segs = [("💵 기본연봉", fin * b, b, C_NEG), ("📈 목표 성과급", fin * s_, s_, C_NON), ("🎁 사이닝(1회)", fin * sg, sg, C_3)]
        segs = [x for x in segs if x[1] > 0]
        bar_html = "".join(f"<div style='width:{w * 100}%;background:{c};height:16px;border-right:2px solid white'></div>" for _, _, w, c in segs)
        lab_html = "".join(f"<span style='white-space:nowrap;margin-right:14px'><span style='display:inline-block;width:10px;height:10px;"
                           f"border-radius:2px;background:{c};margin-right:5px'></span>{nm} <b>{v:,.0f}만</b> ({w * 100:.0f}%)</span>"
                           for nm, v, w, c in segs)
        st.markdown(f"<div style='font-size:13px;font-weight:700;margin:4px 0'>🧾 추천안 첫해 목표보상 {fin:,.0f}만원 구성</div>"
                    f"<div style='display:flex;border-radius:6px;overflow:hidden'>{bar_html}</div><div style='display:flex;flex-wrap:wrap;row-gap:4px;font-size:12px;margin-top:6px'>{lab_html}</div>",
                    unsafe_allow_html=True)
        # 보상 믹스 비교 (계획서 6.3-①): 같은 첫해 인상분을 고정급으로 줄 때 vs 일회성 사이닝으로 줄 때의 3년 기대 비용
        if rec.raise_pct > 0:
            fixed3, sign1 = rec.cost3, rec.extra
            mx = max(fixed3, sign1) or 1
            rows_html = "".join(
                f"<div style='display:flex;align-items:center;gap:8px;margin:3px 0;font-size:12px'><div style='width:118px'>{nm}</div>"
                f"<div style='flex:1;background:#f3f4f6;border-radius:4px;height:14px'><div style='width:{v / mx * 100:.0f}%;height:14px;"
                f"border-radius:4px;background:{c}'></div></div><div style='width:78px;text-align:right'><b>{v:,.0f}만</b></div></div>"
                for nm, v, c in [("💵 고정급으로 인상", fixed3, C_NEG), ("🎁 사이닝으로 전환", sign1, C_3)])
            st.markdown(f"<div style='font-size:13px;font-weight:700;margin:12px 0 2px 0'>🔁 보상 믹스 비교 — 인상분 {rec.extra:,.0f}만원을 어떻게 줄까? "
                        f"(3년 기대 비용)</div>{rows_html}"
                        f"<div style='font-size:12px;color:#555;margin-top:4px'>💡 일회성 사이닝으로 전환하면 3년 기대 비용 약 <b>{fixed3 - sign1:,.0f}만원</b> 절감 "
                        f"· 협상자의 2·3년차 시작 시점 잔존율 {s1 * 100:.0f}% · {s2 * 100:.0f}% 반영 · 전환 시 수락 확률은 같다고 가정</div>",
                        unsafe_allow_html=True)
        else:
            st.caption("💡 추천안이 +0%라 추가 비용이 없습니다")

    # ── 구간별 전결 한도표 (계획서 6.3-①: 직무·면접점수 구간별 사전 승인 인상 한도)
    allowed = confirmed_levels(ctx.acc_eff)                  # 의사결정 요약과 같은 기준
    sec("📑", "구간별 전결 한도표",
        f"목표 수락률 {tgt}%를 넘기는 가장 낮은 인상 폭 · 위 시뮬레이터의 경력 {car_i}년 · {PKG_SHORT[pkg_i]} 기준 · "
        f"수락률을 올리는 것으로 확인된 인상 폭({', '.join('+' + str(a) + '%' for a in allowed)})만 한도로 제시 · '미달' = 차순위 후보도 함께 진행")
    bands = [2.5, 3.0, 3.5, 4.0, 4.5]
    levels = [0, 5, 10, 15]                                  # 예상 수락 확률은 전부 계산(툴팁) · 한도는 allowed 안에서만
    z, txt, hov = [], [], []
    for j in jobs_sel:
        m_j = ref[(ref.job_family == j) & (ref.career_years == car_i)].initial_offer
        base_j = float(m_j.mean() if len(m_j) else ref[ref.job_family == j].initial_offer.mean())
        grid = pd.DataFrame([dict(negotiated=1, raise_pct=r, job_family=j, career_years=car_i, interview_score=bv,
                                  package_type=pkg_i, initial_offer=base_j) for bv in bands for r in levels])
        grid["p"] = predict_accept(ctx.key, tuple(grid[list(_COLS)].itertuples(index=False, name=None)))
        zr, tr, hr = [], [], []
        for bv in bands:
            gb = grid[grid.interview_score == bv]
            hit = gb[(gb.p >= tgt) & gb.raise_pct.isin(allowed)]
            if len(hit):
                r0 = int(hit.raise_pct.iloc[0]); zr.append(levels.index(r0)); tr.append(f"+{r0}%<br>({hit.p.iloc[0]:.0f}%)")
            else:
                ga = gb[gb.raise_pct.isin(allowed)]
                zr.append(4); tr.append(f"미달<br>({ga.p.max():.0f}%)")
            hr.append("<br>".join(f"+{int(r)}% → {pv:.0f}%" + ("" if int(r) in allowed else " (수락률 상승 근거 없음)")
                                  for r, pv in zip(gb.raise_pct, gb.p)))
        z.append(zr); txt.append(tr); hov.append(hr)
    cs = [[0.0, "#e6f6ea"], [0.2, "#e6f6ea"], [0.2, "#eaf3fe"], [0.4, "#eaf3fe"], [0.4, BLUES[0]], [0.6, BLUES[0]],
          [0.6, BLUES[1]], [0.8, BLUES[1]], [0.8, "#fde2e2"], [1.0, "#fde2e2"]]          # 0%·5%·10%·15%·미달 — 진할수록 높은 인상
    fig = go.Figure(go.Heatmap(
        z=z, x=[f"📝 면접 {bv:.1f}점" + (" ⚡" if bv >= 4.0 else "") for bv in bands], y=[f"{JOB_ICON[j]} {j}" for j in jobs_sel],
        zmin=-0.5, zmax=4.5, colorscale=cs, showscale=False, xgap=4, ygap=4, text=txt, texttemplate="%{text}",
        textfont=dict(size=13, color="#191919"), customdata=hov, hovertemplate="%{y} · %{x}<br>예상 수락 확률<br>%{customdata}<extra></extra>"))
    style(fig, h=90 + 62 * len(jobs_sel), legend=False).update_yaxes(showgrid=False, autorange="reversed").update_xaxes(side="top")
    show(fig)
    st.caption("괄호 = 그 인상 폭으로 제시했을 때 예상 수락 확률 (미달 칸은 가능한 인상 폭 중 가장 높은 값) · 칸에 마우스를 올리면 인상 폭별 예상 수락 확률 · "
               "⚡ 면접 4.0점 이상 = 효과 확인 구간 인상 즉시 승인 대상 · "
               "예상 수락 확률은 과거 오퍼 결과로 계산한 추정치이며, 기록되지 않는 경쟁사 오퍼의 영향은 들어 있지 않습니다")
