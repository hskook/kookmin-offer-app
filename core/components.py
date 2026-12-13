"""core/components.py — 공통 시각 컴포넌트(차트 스타일·표시·소제목·배지·덤벨·차이 비교·구조도)"""
import base64

import numpy as np
import plotly.graph_objects as go
import streamlit as st
import streamlit_shadcn_ui as ui

from core.config import C_NAIVE, C_NEG, C_NON, C_SUB, C_TEXT, C_GRID, CFG, CRIT, GOOD, MIN_PERF, MIN_RET, T, TEMPLATE  # noqa: F401


def style(fig, h=300, y_title=None, x_title=None, legend=True, y_suffix="", title=None):
    """공통 템플릿(plotly_white+pa) 위에 차트별 높이·제목·축 이름만 얹는다"""
    fig.update_layout(
        template=TEMPLATE, height=h, showlegend=legend,
        margin=dict(t=(70 if legend else 40) if title else (34 if legend else 10)),
        title=dict(text=title or "", font=dict(size=14), x=0, xanchor="left", y=0.98, yanchor="top"),
    )
    fig.update_yaxes(title_text=y_title or "", ticksuffix=y_suffix)
    fig.update_xaxes(title_text=x_title or "")
    fig.update_traces(cliponaxis=False, selector=dict(type="bar"))
    fig.update_traces(cliponaxis=False, selector=dict(type="scatter"))
    return fig


def _blank_none_titles(fig):
    """None 으로 남은 제목·축 제목·범례 제목을 빈 문자열로 확정 — 일부 Streamlit/Plotly 버전에서 'undefined' 로 표시되는 것 방지"""
    fig.update_layout(title_text=fig.layout.title.text or "", legend_title_text=fig.layout.legend.title.text or "")
    fig.for_each_xaxis(lambda a: a.update(title_text=a.title.text or ""))
    fig.for_each_yaxis(lambda a: a.update(title_text=a.title.text or ""))
    for tr in fig.data:
        if tr.type == "indicator":
            tr.update(title_text=tr.title.text or "")
        elif tr.type in ("scatter", "bar") and tr.x is not None and len(tr.x) and all(v is None for v in tr.x):
            tr.update(hoverinfo="skip", hovertemplate=None)          # 범례 전용(목표선·허용 범위) 트레이스는 툴팁 없음
        if getattr(tr, "name", None) is None and tr.type not in ("indicator", "sankey", "heatmap"):
            tr.update(name="")
    return fig


def show(fig):
    # theme=None: Streamlit 기본 테마가 공통 템플릿(plotly_white+pa)을 덮어쓰며 빈 제목에 'undefined' 를 넣는 것을 막는다
    st.plotly_chart(_blank_none_titles(fig), width="stretch", config=CFG, theme=None)


def bar(x, y, color, name=None, n=None, fmt="{:.0f}%", hover_unit="%"):
    return go.Bar(x=x, y=y, name=name, marker=dict(color=color, cornerradius=4, line=dict(color="white", width=2)),
                  text=[fmt.format(v) for v in y], textposition="outside", textfont=dict(color=C_TEXT, size=12),
                  customdata=n, hovertemplate="%{x}<br>%{y:.1f}" + hover_unit + ("<br>대상 %{customdata}명" if n is not None else "")
                  + "<extra>" + (name or "") + "</extra>")


def sec(icon, title, note=""):
    st.markdown(f"<div class='sec'>{icon} {title}</div>" + (f"<div class='secnote'>{note}</div>" if note else "<div style='height:8px'></div>"),
                unsafe_allow_html=True)








def sbadge(state, icon, text, key):
    """shadcn 배지 — 상태: up/good=강조, down=경고(빨강), neutral=회색"""
    ui.badge(f"{icon} {text}", variant={'up': 'default', 'good': 'default', 'down': 'destructive', 'neutral': 'secondary'}.get(state, "secondary"), key=key)


def alarm_colors(r):
    """검증표 행 강조 — 🅐: 잘못된 경보율(낮을수록 🟢) / 🅑🅒: 효과 포착률(높을수록 🟢)"""
    out = []
    for c in r.index:
        if c not in ("성과 경보율(%)", "잔존 경보율(%)"):
            out.append("")
            continue
        v, null = r[c], r["시나리오"].startswith("🅐")
        lvl = (0 if v <= 10 else 1 if v <= 20 else 2) if null else (0 if v >= 80 else 1 if v >= 50 else 2)
        out.append(["background-color:#e6f6ea", "background-color:#fff4d6", "background-color:#fde2e2"][lvl])
    return out


def dumbbell(v_non, v_neg, unit, rng_, h=150):
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=[v_non, v_neg], y=["", ""], mode="lines", line=dict(color="#cfcfcf", width=6), hoverinfo="skip"))
    for v, c, nm, pos in [(v_non, C_NON, T["non"], "top center"), (v_neg, C_NEG, T["neg"], "bottom center")]:
        fig.add_trace(go.Scatter(x=[v], y=[""], mode="markers+text", marker=dict(size=18, color=c, line=dict(color="white", width=2)),
                                 text=[f"{nm} {v:.2f}{unit}" if unit == "점" else f"{nm} {v:.1f}{unit}"], textposition=pos,
                                 textfont=dict(size=12, color=C_TEXT), hovertemplate=f"{nm}: %{{x:.2f}}{unit}<extra></extra>"))
    style(fig, h=h, legend=False)
    fig.update_xaxes(range=rng_, showgrid=True, gridcolor=C_GRID, ticksuffix=unit if unit == "%" else "")
    fig.update_yaxes(showgrid=False, showticklabels=False)
    return fig


def forest(effects, unit, x_title):
    rows = [(f"📊 {T['naive']}", effects["naive"], C_NAIVE), (f"⚖️ {T['adj']}", effects["adj"], C_NEG)]
    fig = go.Figure()
    for lbl, e, c in rows:
        fig.add_trace(go.Scatter(
            x=[e["est"]], y=[lbl], mode="markers+text", marker=dict(size=15, color=c, symbol="diamond", line=dict(color="white", width=2)),
            error_x=dict(type="data", symmetric=False, array=[e["hi"] - e["est"]], arrayminus=[e["est"] - e["lo"]], color=c, thickness=3, width=8),
            text=[f"{e['est']:+.2f}{unit}"], textposition="top center", textfont=dict(color=C_TEXT, size=13),
            hovertemplate=f"차이 %{{x:+.2f}}{unit}<br>신뢰 범위 {e['lo']:+.2f} ~ {e['hi']:+.2f}<br>p={e['p']:.3f}<extra></extra>"))
    band = MIN_PERF if unit == "점" else MIN_RET
    fig.add_vrect(x0=-band, x1=band, fillcolor="#f3f4f6", line_width=0, layer="below")
    lo = min(-band, *(e["lo"] for _, e, _ in rows)); hi = max(band, *(e["hi"] for _, e, _ in rows))
    pad = (hi - lo) * 0.12
    fig.update_xaxes(range=[lo - pad, hi + pad])
    fig.add_vline(x=0, line=dict(color=C_TEXT, width=1, dash="dot"))
    style(fig, h=255, legend=False, x_title=f"{x_title}<br><span style='font-size:11px;color:#888'>회색 띠 = 실무상 무의미 구간</span>")
    fig.update_layout(margin=dict(t=36, l=8, r=16, b=14))
    fig.update_yaxes(autorange="reversed", showgrid=False)
    fig.update_xaxes(showgrid=True, gridcolor=C_GRID, zeroline=False)
    return fig


def dag_svg(nodes, edges, w=760, h=210):
    """간단한 구조도(인과 도식). nodes: key→(x,y,label,sub,kind), edges: (a,b,label,kind)"""
    bw, bh = 168, 56
    sty = {"obs": ("#ffffff", "#9c9c9c", ""), "key": ("#eef5fe", C_NEG, ""), "out": ("#f0fbf4", GOOD, ""),
           "hidden": ("#fff5f5", CRIT, "6 4")}
    svg = [f"<svg viewBox='0 0 {w} {h}' width='100%' style='max-width:{w}px;font-family:sans-serif'>",
           "<defs>" + "".join(f"<marker id='ar{i}' markerWidth='10' markerHeight='10' refX='8' refY='5' orient='auto'>"
                              f"<path d='M0,0 L10,5 L0,10 z' fill='{c}'/></marker>" for i, c in enumerate([C_SUB, CRIT, C_NEG])) + "</defs>"]
    for a, b, lbl, kind in edges:
        (x1, y1), (x2, y2) = nodes[a][:2], nodes[b][:2]
        dx, dy = x2 - x1, y2 - y1
        L = max(np.hypot(dx, dy), 1)
        ux, uy = dx / L, dy / L
        t1 = min(bw / 2 / max(abs(ux), 1e-6), bh / 2 / max(abs(uy), 1e-6))
        sx, sy, ex, ey = x1 + ux * t1, y1 + uy * t1, x2 - ux * (t1 + 4), y2 - uy * (t1 + 4)
        c, dash, mk = {"hidden": (CRIT, "6 4", 1), "q": (C_NEG, "5 4", 2)}.get(kind, (C_SUB, "", 0))
        svg.append(f"<line x1='{sx:.0f}' y1='{sy:.0f}' x2='{ex:.0f}' y2='{ey:.0f}' stroke='{c}' stroke-width='2.2' "
                   f"stroke-dasharray='{dash}' marker-end='url(#ar{mk})'/>")
        if lbl:
            mx, my = (sx + ex) / 2, (sy + ey) / 2
            svg.append(f"<rect x='{mx - len(lbl) * 6.5 - 6:.0f}' y='{my - 11:.0f}' width='{len(lbl) * 13 + 12}' height='22' rx='11' fill='white' stroke='{c}'/>"
                       f"<text x='{mx:.0f}' y='{my + 5:.0f}' text-anchor='middle' font-size='12' font-weight='700' fill='{c}'>{lbl}</text>")
    for k, (x, y, lbl, sub, kind) in nodes.items():
        fill, stroke, dash = sty[kind]
        svg.append(f"<rect x='{x - bw / 2}' y='{y - bh / 2}' width='{bw}' height='{bh}' rx='12' fill='{fill}' stroke='{stroke}' "
                   f"stroke-width='2' stroke-dasharray='{dash}'/>"
                   f"<text x='{x}' y='{y - 2}' text-anchor='middle' font-size='14' font-weight='800' fill='{C_TEXT}'>{lbl}</text>"
                   f"<text x='{x}' y='{y + 17}' text-anchor='middle' font-size='11' fill='{C_SUB}'>{sub}</text>")
    svg.append("</svg>")
    b64 = base64.b64encode("".join(svg).replace("<svg ", "<svg xmlns='http://www.w3.org/2000/svg' ", 1).encode()).decode()
    st.markdown(f"<div style='text-align:center'><img src='data:image/svg+xml;base64,{b64}' style='width:100%;max-width:{w}px'/></div>", unsafe_allow_html=True)


def effect_rows_chart(rows, unit, x_title, band, h=None):
    """여러 효과를 한 차트에 — rows: [{label, est, lo, hi, p}] · ◆ = 추정 차이, 가로 막대 = 95% 범위, 회색 띠 = 실무상 무의미 구간
    p<0.05 이면서 회색 띠 밖이면 파랑(의미 있는 차이), 아니면 회색"""
    fig = go.Figure()
    lo_all = min([-band] + [r["lo"] for r in rows]); hi_all = max([band] + [r["hi"] for r in rows])
    for r in rows:
        sig = (r["p"] < 0.05) and abs(r["est"]) >= band
        c = C_NEG if sig else C_NAIVE
        fig.add_trace(go.Scatter(
            x=[r["est"]], y=[r["label"]], mode="markers+text", name="",
            marker=dict(size=14, color=c, symbol="diamond", line=dict(color="white", width=2)),
            error_x=dict(type="data", symmetric=False, array=[r["hi"] - r["est"]], arrayminus=[r["est"] - r["lo"]], color=c, thickness=3, width=7),
            text=[f"{r['est']:+.1f}{unit}"], textposition="top center", textfont=dict(color=C_TEXT, size=12),
            hovertemplate=f"{r['label']}<br>차이 %{{x:+.1f}}{unit}<br>95% 범위 {r['lo']:+.1f} ~ {r['hi']:+.1f}<br>p={r['p']:.3f}<extra></extra>"))
    fig.add_vrect(x0=-band, x1=band, fillcolor="#f3f4f6", line_width=0, layer="below")
    fig.add_vline(x=0, line=dict(color=C_TEXT, width=1, dash="dot"))
    pad = (hi_all - lo_all) * 0.1
    style(fig, h=h or (70 + 52 * len(rows)), legend=False,
          x_title=f"{x_title}<br><span style='font-size:11px;color:#888'>파랑 = 의미 있는 차이 · 회색 띠 = 실무상 무의미 구간 (±{band:g}{unit})</span>")
    fig.update_layout(margin=dict(t=30, l=8, r=16, b=14))
    fig.update_yaxes(autorange="reversed", showgrid=False)
    fig.update_xaxes(range=[lo_all - pad, hi_all + pad], showgrid=True, gridcolor=C_GRID, zeroline=False)
    return fig


# ── 탭별 의사결정 요약 패널 (탭 메뉴 바로 아래)
CONF = {"high": ("🟢", "근거 충분", "#e6f6ea", "#0a7a1c"),
        "mid": ("🟡", "참고 수준", "#fff4d6", "#7a5a00"),
        "low": ("🔴", "판단 보류", "#fde2e2", "#b42318")}


def decision_panel(headline, sub, items, note=None):
    """headline: 한 줄 결론 · sub: 결론 설명 · items: [dict(ic, topic, rec, why, conf, who)] · note: 하단 주의 문구(선택)
    conf = high/mid/low (반복 검증 결과로 매긴 신뢰도) · rec = 권고 행동(굵게) · why = 데이터 근거"""
    cards = ""
    for it in items:
        cic, clab, cbg, cfg = CONF[it["conf"]]
        cards += (
            "<div style='flex:1;min-width:0;display:flex;flex-direction:column;background:#fff;border:1px solid #e3e8ef;border-radius:12px;padding:12px 14px'>"
            f"<div style='font-size:0.76rem;font-weight:700;color:#666'>{it['ic']} {it['topic']}</div>"
            f"<div style='font-size:1.0rem;font-weight:800;color:#191919;line-height:1.35;margin:4px 0 6px 0;word-break:keep-all'>{it['rec']}</div>"
            f"<div style='font-size:0.8rem;color:#555;line-height:1.45;word-break:keep-all'>{it['why']}</div>"
            "<div style='flex:1'></div>"
            "<div style='display:flex;align-items:center;justify-content:space-between;gap:6px;margin-top:10px;flex-wrap:wrap'>"
            f"<span style='font-size:0.74rem;font-weight:700;background:{cbg};color:{cfg};border-radius:999px;padding:2px 9px'>{cic} {clab}</span>"
            f"<span style='font-size:0.74rem;color:#444;background:#f3f4f6;border-radius:6px;padding:2px 8px'>{it['who']}</span></div></div>")
    foot = (f"<div style='font-size:0.78rem;color:#7a5a00;background:#fff8e6;border-radius:8px;padding:6px 10px;margin-top:10px;"
            f"word-break:keep-all'>{note}</div>") if note else ""
    st.html(
        "<div style='border:1px solid #cfe0f7;border-left:5px solid #257de0;border-radius:14px;padding:14px 16px;"
        "background:linear-gradient(120deg,#f5f9ff 0%,#ffffff 80%);margin:2px 0 6px 0'>"
        "<div style='display:flex;align-items:baseline;gap:10px;flex-wrap:wrap'>"
        "<span style='font-size:0.78rem;font-weight:800;color:#fff;background:#257de0;border-radius:6px;padding:2px 9px'>🧭 의사결정 요약</span>"
        f"<span style='font-size:1.08rem;font-weight:800;color:#191919;word-break:keep-all'>{headline}</span></div>"
        f"<div style='font-size:0.84rem;color:#555;margin:4px 0 10px 0;word-break:keep-all'>{sub}</div>"
        f"<div style='display:flex;gap:10px;align-items:stretch'>{cards}</div>{foot}</div>")
