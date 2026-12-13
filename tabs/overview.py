"""tabs/overview.py — 🏠 한눈에 보기
의사결정 요약(summary) · 채용 퍼널 도식 · KPI 카드 · 3대 질문 카드 · 결과 유형 매트릭스 · 담당별 액션
"""
import plotly.graph_objects as go
import streamlit as st
import streamlit_shadcn_ui as ui

from core.config import CRIT, C_NAIVE, C_NEG, C_NON, C_SUB, C_TEXT, GOOD, MIN_ACC, MIN_PERF, MIN_RET, SCEN, T, TEMPLATE
from core.analysis import TYPES, conf_level, judge, val_row
from core.components import bar, decision_panel, dumbbell, sbadge, sec, show, style

TAB_LABEL, TAB_ICON = "한눈에 보기", "house-door"


def summary(ctx):
    """🧭 의사결정 요약 — 탭 메뉴 바로 아래. 현재 조건의 조건 맞춘 비교 결과 → 결정 3가지 + 신뢰도(반복 검증 기준)"""
    pe, re_, strength, TT, vr = ctx.pe["adj"], ctx.re_["adj"], ctx.strength, TYPES[ctx.cur_type], val_row(ctx)
    why_none = lambda e, band, u: ("우연일 가능성이 커서 차이로 보기 어려움" if e["p"] >= 0.05      # noqa: E731
                                   else f"차이가 작아 의미 없음 (기준 ±{band}{u})")
    lvl = conf_level

    # ① 협상 요청자 대우 — 성과(Q2)
    stt, _, _ = judge(pe, MIN_PERF)
    if stt == "down":
        rec1, why1 = "역량 검증 후 처우 확정", f"조건이 비슷한 입사자끼리 비교하면 협상자의 1년차 평가가 <b>{pe['est']:+.2f}점</b> 낮음"
    elif stt == "up":
        rec1, why1 = "협상 요청자 우선 검토 · 불이익 금지", f"조건이 비슷한 입사자끼리 비교하면 협상자의 1년차 평가가 <b>{pe['est']:+.2f}점</b> 높음"
    else:
        rec1, why1 = "협상 요청만으로 불이익 금지", f"조건이 비슷한 입사자끼리 비교한 1년차 평가 차이 <b>{pe['est']:+.2f}점</b> → {why_none(pe, MIN_PERF, '점')}"
    c1 = lvl(None if vr is None else vr.perf_alarm_pct, 10, 20, False)

    # ② 인상 전결 한도 — 수락(Q1): 수락률을 실제로 올리는 가장 낮은 인상률
    raises = sorted((r for r in ctx.acc_eff if r["key"].startswith("raise")), key=lambda r: int(r["key"][5:]))
    hit = next((r for r in raises if r["p"] < 0.05 and r["est"] >= MIN_ACC), None)
    if hit is not None:
        lv = int(hit["key"][5:])
        rec2 = f"+{lv}% 구간 사전 승인 · 소폭 인상은 지양" + (" (인상 즉시 승인 미적용)" if ctx.cur_type == 5 else "")
        why2 = (f"+{lv}%를 제시하면 수락률이 <b>{hit['est']:+.1f}%p</b> 오름"
                + (f" · 그보다 적은 인상({', '.join('+' + r['key'][5:] + '%' for r in raises if int(r['key'][5:]) < lv)})은 수락률을 올린다는 근거 없음"
                   if lv > int(raises[0]["key"][5:]) else ""))
    else:
        top = raises[-1] if raises else None
        rec2 = "인상해도 수락률이 오른다는 근거 없음 → 1차 처우안으로 협상"
        why2 = (f"+{top['key'][5:]}%를 제시해도 수락률 차이 <b>{top['est']:+.1f}%p</b> — 우연일 가능성이 커서 효과로 보기 어려움"
                if top else "인상률별 비교 불가 (필터를 확인하세요)")
    c2 = lvl(None if vr is None else vr.acc_raise_power_pct, 80, 60, True)

    # ③ 입사 후 관리 — 근속(Q3): 잘못된 경보율이 높으면 판정 보류
    alarm = None if vr is None else vr.ret_alarm_pct
    c3 = lvl(alarm, 10, 20, False)
    stt3, _, _ = judge(re_, MIN_RET)
    if c3 == "low":
        rec3 = "근속 차이는 판단 보류 → 고액 인상자 30·60·90일 면담"
        why3 = (f"3년 잔존율 차이 <b>{re_['est']:+.1f}%p</b>로 보이지만, 경쟁사 오퍼가 많은 상황에서는 실제 차이가 없어도 "
                f"이런 결과가 나올 확률이 {alarm:.0f}%")
    elif stt3 == "down":
        rec3, why3 = "인상분은 일정 기간 근무 조건 사이닝으로 · 입사 초기 집중 관리", f"조건이 비슷한 입사자끼리 비교하면 협상자의 3년 잔존율이 <b>{re_['est']:+.1f}%p</b> 낮음"
    elif stt3 == "up":
        rec3, why3 = "협상자가 더 오래 다님 → 인상 수용 유지", f"조건이 비슷한 입사자끼리 비교하면 협상자의 3년 잔존율이 <b>{re_['est']:+.1f}%p</b> 높음"
    else:
        rec3, why3 = "협상 여부와 관계없이 핵심 인재 중심 온보딩", f"조건이 비슷한 입사자끼리 비교한 3년 잔존율 차이 <b>{re_['est']:+.1f}%p</b> → {why_none(re_, f'{MIN_RET:.0f}', '%p')}"

    decision_panel(
        f"{TT['icon']} {TT['name']} — {TT['msg']}" + (" (근속은 판단 보류)" if c3 == "low" else ""),
        f"{SCEN[ctx.scen]['short']} · 경쟁사 오퍼 압력 {strength} 상황의 ⚖️ 조건 맞춘 비교(경력·직무·면접점수가 비슷한 사람끼리) 결과입니다. "
        "신뢰도 배지는 같은 상황을 200번 모의 분석해 결론이 얼마나 자주 맞았는지로 매겼습니다.",
        [dict(ic="💬", topic="협상 요청자 대우", rec=rec1, why=why1, conf=c1, who="🎯 TA · 👔 현업 리더"),
         dict(ic="📑", topic="인상 전결 한도", rec=rec2, why=why2, conf=c2, who="🎯 TA · 💰 C&B"),
         dict(ic="🧲", topic="입사 후 관리", rec=rec3, why=why3, conf=c3, who="💰 C&B · 🤝 HRBP")])


def render(ctx):
    """ctx: dashboard.py 가 만든 Context (필터가 적용된 데이터·분석 결과)"""
    cand, hires, strength, pe, re_, acc_by, stay_by, perf_by, cur_type = ctx.cand, ctx.hires, ctx.strength, ctx.pe, ctx.re_, ctx.acc_by, ctx.stay_by, ctx.perf_by, ctx.cur_type
    c = st.columns(4)
    kpis = [
        ("📨 오퍼 수락률", f"{cand.accepted.mean() * 100:.1f}%",
         f"협상 {acc_by.get(1, 0):.1f}% · 비협상 {acc_by.get(0, 0):.1f}%", f"차이 {acc_by.get(1, 0) - acc_by.get(0, 0):+.1f}%p"),
        ("💬 협상 요청률", f"{cand.negotiated.mean() * 100:.1f}%",
         f"오퍼 {len(cand):,}명 중", f"{int(cand.negotiated.sum()):,}명 요청"),
        ("⭐ 1년차 평가", f"{hires.perf_y1.mean():.2f}",
         f"협상 {perf_by.get(1, 0):.2f} · 비협상 {perf_by.get(0, 0):.2f}", f"차이 {perf_by.get(1, 0) - perf_by.get(0, 0):+.2f}점"),
        ("🧲 3년 잔존율", f"{hires.stay_3y.mean() * 100:.1f}%",
         f"협상 {stay_by.get(1, 0):.1f}% · 비협상 {stay_by.get(0, 0):.1f}%", f"차이 {stay_by.get(1, 0) - stay_by.get(0, 0):+.1f}%p"),
    ]
    for i, (col_, (lbl, val, desc, dlt)) in enumerate(zip(c, kpis)):
        with col_:
            ui.metric_card(lbl, val, description=desc, delta=dlt, variant="default", key=f"kpi_{i}")

    sec("🔀", "채용 퍼널 한눈에 보기",
        "비율 기준 — 협상·비협상·거절: 전체 오퍼 대비 · 입사: 각 집단의 수락률 · 3년 잔존·퇴사: 전체 입사자 대비")
    n_all = len(cand)
    n_neg, n_non = int(cand.negotiated.sum()), int((1 - cand.negotiated).sum())
    a_neg = int(cand[(cand.negotiated == 1)].accepted.sum()); a_non = int(cand[(cand.negotiated == 0)].accepted.sum())
    s_neg = int(hires[hires.negotiated == 1].stay_3y.sum()); s_non = int(hires[hires.negotiated == 0].stay_3y.sum())
    rej, hired, stay = n_neg - a_neg + n_non - a_non, a_neg + a_non, s_neg + s_non
    pct = lambda part, whole: part / whole * 100 if whole else 0.0          # noqa: E731
    # 라벨 = 1줄: 단계·인원 / 2줄: 비율 (비율 기준은 소제목 설명 참고)
    labels = [f"📨 오퍼 {n_all:,}명<br>100%",
              f"💬 {T['neg']} {n_neg:,}명<br>오퍼의 {pct(n_neg, n_all):.1f}%",
              f"🙂 {T['non']} {n_non:,}명<br>오퍼의 {pct(n_non, n_all):.1f}%",
              f"❌ 오퍼 거절 {rej:,}명<br>오퍼의 {pct(rej, n_all):.1f}%",
              f"🧑‍💼 {T['neg']} 입사 {a_neg:,}명<br>수락률 {pct(a_neg, n_neg):.1f}%",
              f"🧑‍💼 {T['non']} 입사 {a_non:,}명<br>수락률 {pct(a_non, n_non):.1f}%",
              f"🧲 3년 잔존 {stay:,}명<br>입사자의 {pct(stay, hired):.1f}%",
              f"🚪 3년 내 퇴사 {hired - stay:,}명<br>입사자의 {pct(hired - stay, hired):.1f}%"]
    src_n = [n_all, n_all, n_neg, n_neg, n_non, n_non, a_neg, a_neg, a_non, a_non]
    vals = [n_neg, n_non, a_neg, n_neg - a_neg, a_non, n_non - a_non, s_neg, a_neg - s_neg, s_non, a_non - s_non]
    src_name = ["오퍼", "오퍼", T["neg"], T["neg"], T["non"], T["non"],
                f"{T['neg']} 입사자", f"{T['neg']} 입사자", f"{T['non']} 입사자", f"{T['non']} 입사자"]
    link_pct = [[f"{pct(v, sn):.1f}", nm] for v, sn, nm in zip(vals, src_n, src_name)]   # 흐름별: 출발 집단 대비 비율
    rgba = lambda hx, a: f"rgba({int(hx[1:3], 16)},{int(hx[3:5], 16)},{int(hx[5:7], 16)},{a})"
    halo = ", ".join(f"{x}px {y}px 0 #ffffff" for x in (-2, -1, 0, 1, 2) for y in (-2, -1, 0, 1, 2) if x or y)
    fig = go.Figure(go.Sankey(
        arrangement="snap",
        # 라벨: 진한 글자 + 흰색 외곽선(halo)으로 연한 흐름 띠 위에서도 또렷하게
        textfont=dict(size=15, color=C_TEXT, weight=700, shadow=halo,
                      family="Pretendard, 'Apple SD Gothic Neo', 'Malgun Gothic', sans-serif"),
        node=dict(label=labels, pad=30, thickness=22, line=dict(color="white", width=2),
                  hovertemplate="%{label}<extra></extra>",
                  color=["#666666", C_NEG, C_NON, C_NAIVE, C_NEG, C_NON, GOOD, CRIT],
                  x=[0.01, 0.30, 0.30, 0.62, 0.62, 0.62, 0.99, 0.99], y=[0.5, 0.25, 0.72, 0.93, 0.15, 0.5, 0.3, 0.8]),
        link=dict(source=[0, 0, 1, 1, 2, 2, 4, 4, 5, 5], target=[1, 2, 4, 3, 5, 3, 6, 7, 6, 7],
                  value=vals, customdata=link_pct,
                  color=[rgba(C_NEG, .25), rgba(C_NON, .25), rgba(C_NEG, .25), rgba(C_NAIVE, .22), rgba(C_NON, .25), rgba(C_NAIVE, .22),
                         rgba(C_NEG, .25), rgba(C_NEG, .14), rgba(C_NON, .25), rgba(C_NON, .14)],
                  hovertemplate="%{value:,}명 · %{customdata[1]}의 %{customdata[0]}%<extra></extra>")))
    fig.update_layout(template=TEMPLATE, height=400, margin=dict(l=8, r=8, t=8, b=8))
    show(fig)

    sec("❓", "3대 질문에 대한 답", f"⚖️ {T['adj']} 기준 — 경력·직무·면접점수가 같다고 볼 때")
    q1, q2, q3 = st.columns(3)
    with q1, st.container(border=True):
        g = cand[cand.negotiated == 1].groupby("raise_pct").accepted.mean() * 100
        # 판정: 조건 맞춘 비교(협상자 대상 로지스틱) 인상 +15% vs +0% 수락률 차이 — p<0.05 이면서 실무 최소 차이 이상
        r15 = next((r for r in ctx.acc_eff if r["key"] == f"raise{int(g.index.max())}"), None) if len(g) > 1 else None
        lift = r15["est"] if r15 else 0.0
        ok1 = bool(r15) and r15["p"] < 0.05 and lift >= MIN_ACC
        st.markdown("<div class='qhead'><div class='qnum'>1</div><div class='qtxt'>처우 조건이 수락률을 바꾸나?</div></div>", unsafe_allow_html=True)
        ui.badge("✅ 인상률 효과 있음" if ok1 else "➖ 효과 없음·미미", variant="default" if ok1 else "secondary", key="bq1")
        st.markdown(f"<div class='big'>{lift:+.1f}%p</div><div class='bigsub'>조건 맞춘 비교 · 인상 0% → {int(g.index.max()) if len(g) else 15}% 수락률 차이</div>",
                    unsafe_allow_html=True)
        x = ["비협상"] + [f"+{r}%" for r in g.index]
        y = [acc_by.get(0, 0)] + list(g.values)
        fig = go.Figure(bar(x, y, [C_NON] + [C_NEG] * len(g)))
        show(style(fig, h=170, legend=False, y_suffix="%").update_yaxes(range=[0, 105], showticklabels=False, showgrid=False))
        st.markdown("<span class='owner'>🎯 TA</span><span class='owner'>💰 C&B</span><span class='owner'>📑 인상 전결 한도</span>", unsafe_allow_html=True)
    with q2, st.container(border=True):
        stt, ic, tx = judge(pe["adj"], MIN_PERF)
        st.markdown("<div class='qhead'><div class='qnum'>2</div><div class='qtxt'>협상자가 일을 더 잘하나?</div></div>", unsafe_allow_html=True)
        sbadge(stt, ic, tx, "bq2")
        st.markdown(f"<div class='big'>{pe['adj']['est']:+.2f}점</div><div class='bigsub'>조건 맞춘 비교 · 1년차 평가 차이</div>",
                    unsafe_allow_html=True)
        show(dumbbell(perf_by.get(0, 0), perf_by.get(1, 0), "점", [min(perf_by) - 0.35, max(perf_by) + 0.35], h=170))
        st.markdown("<span class='owner'>🎯 TA</span><span class='owner'>👔 현업 리더</span><span class='owner'>🧠 편견 교정</span>", unsafe_allow_html=True)
    with q3, st.container(border=True):
        stt, ic, tx = judge(re_["adj"], MIN_RET)
        st.markdown("<div class='qhead'><div class='qnum'>3</div><div class='qtxt'>협상자가 더 빨리 떠나나?</div></div>", unsafe_allow_html=True)
        sbadge(stt, ic, tx, "bq3")
        st.markdown(f"<div class='big'>{re_['adj']['est']:+.1f}%p</div><div class='bigsub'>조건 맞춘 비교 · 3년 잔존율 차이</div>",
                    unsafe_allow_html=True)
        show(dumbbell(stay_by.get(0, 0), stay_by.get(1, 0), "%", [min(stay_by) - 12, max(stay_by) + 12], h=170))
        st.markdown("<span class='owner'>💰 C&B</span><span class='owner'>🤝 HRBP</span><span class='owner'>🏁 경쟁사 압력 주의</span>", unsafe_allow_html=True)

    sec("🧭", "결과 유형 & 바로 할 일", "현재 결과를 5가지 유형 중 하나로 자동 판정 · 유형별로 담당 조직이 바로 할 일")
    m1, m2 = st.columns([1.25, 1.6])
    with m1:
        mat = go.Figure()
        # 열: 성과 낮음 | 차이 없음 | 높음  ·  행: 잔존 동일·높음 | 낮음  (성과 낮음 열은 잔존과 무관하게 유형 5)
        cells = [(0, 0, 2, 5), (1, 0, 1, 1), (2, 0, 1, 3), (1, 1, 1, 4), (2, 1, 1, 2)]
        for x, y, hgt, k in cells:
            on = k == cur_type
            mat.add_shape(type="rect", x0=x, x1=x + 0.96, y0=y, y1=y + hgt - 0.04, line=dict(color="white", width=2),
                          fillcolor=C_NEG if on else "#eef2f6", layer="below")
            mat.add_annotation(x=x + 0.48, y=y + (hgt - 0.04) / 2, showarrow=False,
                               text=f"<span style='font-size:22px'>{TYPES[k]['icon']}</span><br><b>{TYPES[k]['name'].split(' · ')[1].replace('-', '-<br>').replace('협상자 ', '협상자<br>')}</b>"
                                    + ("<br>📍 현재" if on else ""), font=dict(color="white" if on else C_SUB, size=12))
        mat.update_xaxes(range=[-0.04, 3], tickvals=[0.48, 1.48, 2.48], ticktext=["⭐ 성과 낮음", "⭐ 차이 없음", "⭐ 성과 높음"],
                         showgrid=False, zeroline=False)
        mat.update_yaxes(range=[2, -0.04], tickvals=[0.48, 1.48], ticktext=["🧲 잔존<br>동일·높음", "🚪 잔존<br>낮음"], showgrid=False, zeroline=False)
        show(style(mat, h=290, legend=False))
    with m2:
        TT = TYPES[cur_type]
        st.markdown(f"<div style='font-size:1.25rem;font-weight:800'>{TT['icon']} {TT['name']}</div>"
                    f"<div style='color:#666;font-size:0.88rem;margin-bottom:10px'>{TT['cond']} → <b>{TT['msg']}</b></div>",
                    unsafe_allow_html=True)
        cols = st.columns(len(TT["acts"]))
        for col_, (who, what, how) in zip(cols, TT["acts"]):
            col_.markdown(f"<div class='act'><div class='who'>{who}</div><div class='what'>{what}</div><div class='how'>{how}</div></div>",
                          unsafe_allow_html=True)
        if strength == "높음":
            st.warning("🏁 경쟁사 오퍼 압력 '높음' — 잔존 결과는 '협상 탓'이 아닌 **리스크 신호**로만 활용")
