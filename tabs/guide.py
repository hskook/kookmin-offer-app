"""tabs/guide.py — 🧭 실행 가이드
채용→온보딩 업무 흐름 · 유형별 액션 카드 · 용어 사전 · 데이터 생성 가정
"""
import pandas as pd
import streamlit as st

from core.config import MIN_PERF, MIN_RET, SCEN
from core.analysis import TYPES
from core.components import sec

TAB_LABEL, TAB_ICON = "실행 가이드", "compass"


def render(ctx):
    """ctx: dashboard.py 가 만든 Context (필터가 적용된 데이터·분석 결과)"""
    cand, scen, strength, cur_type = ctx.cand, ctx.scen, ctx.strength, ctx.cur_type
    sec("🛤️", "채용 → 온보딩 → 리텐션 업무 흐름", "단계별 담당 · 이 대시보드 활용 지점")
    steps = [("📝", "오퍼 면담", "🎯 TA", "경쟁사 진행 정황 메모", "#eef5fe"),
             ("💬", "처우 협의", "🎯 TA · 💰 C&B", "📨 처우안 시뮬레이터", "#eef5fe"),
             ("✅", "수락 · 입사", "🎯 TA → 🤝 HRBP", "리스크 태그 인계", "#f0fbf4"),
             ("🤝", "30·60·90일 체크인", "🤝 HRBP", "🎯 집중관리 명단", "#f0fbf4"),
             ("📊", "1~3년 성과·잔존 점검", "📊 PA", "⭐ 성과 · 🧲 리텐션 탭", "#fff8e6")]
    html = "<div style='display:flex;align-items:stretch;gap:0;flex-wrap:nowrap;font-family:sans-serif'>"
    for i, (ic, nm, who, use, bg) in enumerate(steps):
        html += (f"<div style='flex:1;background:{bg};border-radius:14px;padding:14px 10px;text-align:center;border:1px solid #e3e8ef'>"
                 f"<div style='font-size:30px'>{ic}</div><div style='font-weight:800;font-size:15px;margin:4px 0'>{nm}</div>"
                 f"<div style='font-size:12px;color:#257de0;font-weight:700'>{who}</div>"
                 f"<div style='font-size:11.5px;color:#555;margin-top:6px;background:white;border-radius:8px;padding:4px'>{use}</div></div>")
        if i < len(steps) - 1:
            html += "<div style='display:flex;align-items:center;padding:0 6px;font-size:22px;color:#9c9c9c'>➜</div>"
    st.html(html + "</div>")

    sec("🧭", "결과 유형별 액션 카드", "📍 = 현재 분석 결과")
    cols = st.columns(len(TYPES))
    for col_, (k, TT) in zip(cols, TYPES.items()):
        acts = "".join(f"<li><b>{w}</b> {what}</li>" for w, what, _ in TT["acts"])
        col_.markdown(f"<div class='tcard {'on' if k == cur_type else ''}'><div class='ico'>{TT['icon']}"
                      f"{' 📍' if k == cur_type else ''}</div><div class='nm'>{TT['name']}</div><div class='cond'>{TT['cond']}</div>"
                      f"<ul>{acts}</ul></div>", unsafe_allow_html=True)

    sec("📖", "용어 사전", "분석 용어 → 현업에서는 이렇게")
    st.dataframe(pd.DataFrame([
        ["📊 단순 평균 비교", "통제 전 비교", "협상자·비협상자 평균을 그대로 비교"],
        ["⚖️ 조건 맞춘 비교", "통제 후 회귀분석 (보고서: 관측 특성 통제)", "경력·직무·면접점수가 비슷한 사람끼리 비교 · 요약 카드의 '조건이 비슷한 사람끼리 비교'와 같은 뜻"],
        ["🧲 3년 잔존율", "3년 재직률", "입사자 중 3년 차 말까지 남은 비율"],
        ["🚪 연차별 이직률", "연도별 퇴사율", "해당 연차 초 재직자 중 그해 퇴사한 비율"],
        ["⚡ 인상 즉시 승인", "패스트트랙", "면접 4.0점 이상 후보자의 협상 요청에 효과 확인 구간 인상을 결재 없이 바로 적용"],
        ["📶 처우 인상률", "제안 인상률", "1차 처우안 대비 최종 처우안 인상 폭"],
        ["🏁 경쟁사 오퍼 압력", "미관측 교란변수 강도", "기록은 안 되지만 협상·퇴사를 함께 끌어올리는 힘"],
        ["🚨 잘못된 경보율", "1종 오류 · 오탐률", "실제 효과가 없는데 '있다'고 판정한 비율 (≤5% 목표)"],
        ["🎯 효과 포착률", "검정력 (Power)", "실제 효과가 있을 때 잡아낸 비율 (≥80% 목표)"],
        ["🔍 착시 크기", "편향 (Bias)", "추정치가 정답에서 벗어난 정도"],
        ["⬜ 실무상 무의미 구간", "최소 의미 차이", f"평가 ±{MIN_PERF}점 · 잔존 ±{MIN_RET:.0f}%p 이내 차이는 '차이 없음'"],
    ], columns=["화면 표기", "분석 용어", "의미"]), hide_index=True, width="stretch")
    with st.expander("🧪 데이터 생성 가정 (이 화면의 합성 데이터를 만든 규칙)"):
        st.markdown(f"""
| 항목 | 가정 |
|---|---|
| 👥 후보자 | 💻개발 40% · 📞영업 30% · 📋기획/지원 30%, 경력 2~15년, 면접 평균 3점(SD 0.7) |
| 🏁 경쟁사 오퍼 | 보유 30% · 압력 낮음/보통/높음 → 협상 +10/+25/+40%p, 수락 −5/−10/−20%p, 이직 +2/+6/+12%p |
| 💬 협상 | 기본 40% + 면접 1점당 ±5%p · 인상률 0/5/10/15% 균등 |
| 💵 1차 처우안 | 경력 2년 기준 개발 6,000·영업 5,500·기획/지원 5,000만원 + 1년당 200만원 (±10%) |
| 📨 수락 | 65% + 인상 5%당 +5%p, 📈성과급형 −3%p, 🎁사이닝형 +3%p (🅑🅒 협상 +3%p) |
| ⭐ 성과 | 3 + 0.3×(면접−3) + 개인차 (🅑🅒 협상 +0.2점), 이후 전년 + 변동 |
| 🚪 이직 | 연 12% (🅑 협상 +4%p / 🅒 협상 −3%p) |
| 🧲 3년 환산 | 연간 퇴사 효과를 3년 잔존율로 환산해 판정 (협상자 기준, 압력 보통: 🅑 약 −8.4%p · 🅒 약 +6.9%p) |
| ⚖️ 판정 기준 | p<0.05 + 실무 최소 차이 (평가 ±0.1점 · 잔존 ±3%p · 수락 ±3%p) · 협상자 성과가 낮으면 유형 5 |
| 🔁 반복 검증 | 조건별 200회 · 오퍼 규모 500·1,000·2,000명 |
| ⚙️ 현재 | {SCEN[scen]['label']} · 압력 {strength} · 오퍼 {len(cand):,}명 (data/ats_candidates.csv) |
""")
