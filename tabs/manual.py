"""tabs/manual.py — 📘 탭별 사용 설명서
대시보드 읽는 순서 · 색·기호 읽는 법 · 차트 해석 예시 · 탭별 설명 카드(구성 요소 · 판단 규칙 · 활용)
"""
import plotly.graph_objects as go
import streamlit as st
import streamlit_antd_components as sac

from core.components import sec, show, style
from core.config import C_NAIVE, C_NEG, C_NON, C_TEXT, MIN_PERF, MIN_RET

TAB_LABEL, TAB_ICON = "사용 설명서", "book"

# ── 탭별 설명 (화면 구성이 바뀌면 여기만 고치면 됨)
GUIDE = [
    dict(icon="🏠", name="한눈에 보기", nav="house-door", file="tabs/overview.py",
         purpose="결론부터 보는 화면 — 핵심 숫자 4개, 3대 질문의 답, 지금 할 일",
         who=["👔 경영진·팀장", "🎯 TA", "💰 C&B", "🤝 HRBP"],
         parts=[("🧭", "의사결정 요약", "탭 메뉴 바로 아래 · 첫 줄 = 결론 · 카드 3장 = 협상 요청자 대우 · 인상 전결 한도 · 입사 후 관리 · 🟢 근거 충분 🟡 참고 수준 🔴 판단 보류"),
                ("📊", "KPI 카드", "큰 숫자 = 전체 평균 · 가운데 줄 = 협상자/비협상자 값 · 아래 칸 = 두 집단 차이"),
                ("🔀", "채용 퍼널", "띠 두께 = 인원 · 둘째 줄 비율 기준: 협상·비협상·거절은 오퍼 대비, 입사는 수락률, 잔존·퇴사는 입사자 대비"),
                ("❓", "3대 질문 카드", "배지 = 판정 · 큰 숫자 = 조건 맞춘 비교 차이(Q1은 인상 0%→15% 수락률 차이) · 회색 칩 = 이 결과를 쓸 담당"),
                ("🧭", "결과 유형 매트릭스", "성과 낮음·차이 없음·높음 × 잔존 · 파란 칸 = 현재 유형 → 오른쪽 카드가 바로 할 일 · 유형 5 = 협상자 성과가 낮은 경우")],
         rules=[("Q2·Q3 배지가 모두 ➖ 차이 없음", "협상 여부로 처우·온보딩을 다르게 할 근거 없음 → 협상 페널티 폐지"),
                ("Q3 🔻 협상자 낮음 + 압력 '높음'", "'협상 탓'으로 단정하지 말 것 → 🚦 분석 신뢰도 탭에서 착시 크기 확인"),
                ("Q1 ✅ 인상률 효과 있음", "📨 오퍼·처우 탭의 구간별 전결 한도표로 직무·면접 구간별 사전 승인 한도 결정"),
                ("유형 5 (협상자 성과 낮음)", "협상 페널티 폐지가 아니라 역량 검증 강화 · 인상 즉시 승인 미적용"),
                ("요약 카드에 🔴 판단 보류", "그 결과로는 정책을 바꾸지 않음 → 🚦 분석 신뢰도 탭에서 이유 확인")],
         use="월간·분기 채용 리뷰 보고, 다음 분기 협상 정책 결정"),
    dict(icon="📨", name="오퍼·처우", nav="envelope-paper", file="tabs/offer.py",
         purpose="처우 인상률·패키지가 오퍼 수락률을 얼마나 바꾸는지, 협상 요청 후보자에게 몇 %를 제시할지",
         who=["🎯 TA", "💰 C&B"],
         parts=[("🧭", "의사결정 요약", "인상 수준 · 보상 구성 · 직무별 기본 전결 한도 — 수락률 효과가 확인된 인상 폭만 권고"),
                ("📊", "협상 여부별 수락률", "파랑 = 협상자 · 주황 = 비협상자"),
                ("📶", "인상률별 수락률", "진한 막대일수록 높은 인상률 · 오른쪽으로 갈수록 오르면 인상 효과 있음"),
                ("🗺️", "인상률 × 패키지 지도", "진할수록 수락률 높음 · 칸별 인원이 적으니 줄·열 전체 흐름으로 읽기"),
                ("⚖️", "조건 맞춘 비교 — 수락률 차이", "◆ 파랑 = 의미 있는 차이 · 인상률은 협상자만 분석 · 오른쪽 카드 = 반복 검증으로 본 신뢰도"),
                ("🧮", "처우안 추천 시뮬레이터", "효과가 확인된 인상 폭 중 목표 수락률을 넘는 가장 낮은 폭 추천 · 곡선의 빈 점 = 근거 없는 인상 폭(추천 제외) · 비용 = 3년 기대 누적(잔존 확률 반영)"),
                ("🔁", "보상 믹스 비교", "같은 인상분을 고정급으로 줄 때 vs 일회성 사이닝으로 줄 때의 3년 기대 비용"),
                ("📑", "구간별 전결 한도표", "직무 × 면접점수 칸마다 목표 수락률에 처음 닿는 인상률 · 효과가 확인된 인상률만 한도로 표시 · ⚡ = 인상 즉시 승인 대상 구간 · 분홍 '미달' = 차순위 후보 병행 · 마우스를 올리면 모든 인상률의 예상 수락 확률")],
         rules=[("+5%·+10%가 '수락률 상승 근거 없음'", "소폭 인상은 하지 않음 → 인상한다면 효과 확인 구간(예: +15%)으로 제시"),
                ("패키지 ◆가 회색", "패키지 차이는 우연일 수 있음 → 패키지 선택은 비용(보상 믹스 비교) 기준으로 결정"),
                ("효과 확인된 인상 폭으로도 목표 미달 ('미달')", "차순위 후보도 함께 진행 · 패키지 변경으로 수락률이 오른다는 근거는 없음"),
                ("면접 4.0점 이상 후보자의 협상 요청", "효과 확인 구간 인상을 결재 없이 바로 적용 (인상 즉시 승인)")],
         use="구간별 전결 한도표로 사전 승인 인상 한도 명문화, 보상 믹스 비교로 고정급 vs 사이닝 결정, 개별 제시안 결정"),
    dict(icon="⭐", name="입사 후 성과", nav="star", file="tabs/performance.py",
         purpose="협상자가 입사 후 일을 더 잘하는지 — 원래 역량(면접점수) 차이를 걸러낸 조건 맞춘 비교로 판단",
         who=["🎯 TA", "👔 현업 리더"],
         parts=[("🧩", "구조도", "면접 역량이 협상과 성과를 함께 높이므로 단순 평균 비교만으로는 부족하다는 그림"),
                ("📈", "연차별 평가점수 추이", "집계 기준 전환: 각 연도 재직자 / 3년 연속 재직자"),
                ("⚖️", "1년차 평가 차이", "◆ = 추정 차이 · 가로 막대 = 신뢰 범위 · 회색 띠 = 실무상 무의미 구간"),
                ("🎚️", "면접점수 구간별 평가", "같은 구간 안에서 두 막대가 비슷하면 협상 자체의 효과는 작음")],
         rules=[("단순 평균 비교에선 차이, 조건 맞춘 비교에선 차이 없음", "차이는 원래 역량 때문 → 협상자라는 이유로 평가를 달리할 근거 없음"),
                ("조건 맞춘 비교에서도 🔺 협상자 높음", "협상 요청을 오히려 긍정 신호로 보고 우수 후보 확보에 활용")],
         use="'협상하는 후보자는 로열티가 낮다'는 현업 편견을 교정하는 설득 자료"),
    dict(icon="🧲", name="리텐션", nav="magnet", file="tabs/retention.py",
         purpose="협상자가 입사 후 더 빨리 떠나는지, 누구를 먼저 챙겨야 하는지",
         who=["💰 C&B", "🤝 HRBP"],
         parts=[("🧲", "잔존 곡선", "입사자 = 100% · 계단이 빨리 내려갈수록 이탈이 빠름"),
                ("🚪", "연차별 이직률", "그해 초 재직자 중 그해 퇴사한 비율 · 어느 연차에서 벌어지는지 확인"),
                ("⚖️", "3년 잔존율 차이", "협상자 기준 효과 · 음수 = 협상자가 덜 남음 · 회색 띠(±3%p) 안이면 차이 없음"),
                ("🗺️", "직무 × 협상 여부 잔존율", "옅은 칸일수록 이탈 위험이 높은 조합"),
                ("🎯", "HRBP 집중관리 명단", "현재 재직자만 · 🔴 핵심인재(면접 4.0↑ + 인상 10%↑) · 🟠 고액 인상(인상 10%↑) · 필터로 좁히기")],
         rules=[("특정 직무의 협상자 칸이 유독 옅음", "그 직무의 협상 타결자에게 근속 조건부 사이닝·장기 인센티브 검토"),
                ("명단의 🔴 핵심인재", "입사 후 30·60·90일 1:1 체크인 우선 배정")],
         use="근속 조건부 패키지 설계, 90일 집중 온보딩 대상 선정"),
    dict(icon="🚦", name="분석 신뢰도", nav="stoplights", file="tabs/reliability.py",
         purpose="정답을 아는 가상 상황을 반복 실행해, 이 분석 결과를 얼마나 믿어도 되는지 채점",
         who=["📊 People Analytics"],
         parts=[("🕵️", "보이지 않는 변수 구조도", "빨간 점선 = 시스템에 없는 경쟁사 오퍼 → 보정 불가, 착시의 원인"),
                ("🚦", "신뢰도 신호등", "잘못된 경보율 · 🟢 ≤10% 🟡 ≤20% 🔴 >20% (목표 5%)"),
                ("🎯", "효과 포착률", "실제 효과를 잡아낸 비율 · 초록 점선 = 목표 80%"),
                ("📨", "수락 분석 신뢰도", "인상률·패키지 효과 포착률 + 협상 요청 효과의 잘못된 경보율"),
                ("🔍", "착시 크기", "추정치가 정답(협상자 기준, 3년 환산)에서 벗어난 정도 · 연한 초록 띠(±3%p) 안이면 정확"),
                ("🧪", "데이터 점검", "생성 가정(기댓값) vs 실제 값 · 🟡🔴 = 이 표본의 우연한 편차 → 해석 시 감안")],
         rules=[("성과 행이 모두 🟢", "성과 비교 결과는 그대로 믿고 써도 됨"),
                ("잔존 행이 압력 '높음'에서 🔴", "잔존 결과는 리스크 신호로만 사용 + ATS에 경쟁사 진행 메모 필드 추가"),
                ("포착률이 80% 미만", "'차이 없음'은 표본 부족일 수 있음 → 여러 해 데이터를 합쳐 분석"),
                ("데이터 점검에 🟡·🔴", "화면 수치가 표본 하나의 편차에 영향받음 → 결론 해석 시 감안 · 다른 시드로 결론이 유지되는지는 PA 담당자가 별도 환경에서 확인 (배포 화면에서 재생성하면 보고서 수치와 달라짐)")],
         use="사내 데이터 분석 전 표본 크기(검정력)·착시 한계 점검"),
    dict(icon="🧭", name="실행 가이드", nav="compass", file="tabs/guide.py",
         purpose="분석 결과를 업무 단계와 담당 조직의 실행 규칙으로 연결",
         who=["🎯 TA", "💰 C&B", "🤝 HRBP", "📊 PA"],
         parts=[("🛤️", "업무 흐름", "오퍼 면담 → 처우 협의 → 수락·입사 → 30·60·90일 체크인 → 1~3년 점검"),
                ("🧭", "유형별 액션 카드", "📍 표시 카드 = 현재 결과의 유형"),
                ("📖", "용어 사전", "화면 표기 ↔ 분석 용어 ↔ 의미")],
         rules=[("새 담당자 교육", "업무 흐름 + 용어 사전으로 대시보드 용어 익히기"),
                ("정책 회의", "현재 유형 카드의 실행 항목을 회의 안건으로 옮기기")],
         use="신규 담당자 교육, 정책 회의 자료"),
    dict(icon="📋", name="프로젝트 개요", nav="clipboard-data", file="tabs/project.py",
         purpose="이 대시보드가 왜 만들어졌고 무엇에 답하는지 — 문제 상황 · 실무질문 · 판정 기준 · 프로젝트 전체 설명",
         who=["👔 경영진·팀장", "📊 People Analytics", "처음 보는 사용자"],
         parts=[("🔥", "문제 상황", "편견에 따른 불이익 vs 기준 없는 수용 · 조직이 거는 사람·비용·시간"),
                ("❓", "핵심 실무질문 · 세부 질문 3가지", "질문마다 확인 지표 · 활용 주체 · 답을 보는 탭"),
                ("📏", "데이터로 답하기 위한 정의", "결과변수 3개와 '차이 있음' 판정 기준 (통계적 유의 AND 실무적 크기)"),
                ("🛤️", "분석 관점", "단순 비교 → 조건 맞춘 비교 → 보이지 않는 변수 점검 → 반복 검증"),
                ("📄", "프로젝트 전체 설명", "이론적 배경 · 가설 · 데이터 생성 규칙 · 분석 방법 · 결론 · 한계 · AI 활용 기록 · 참고문헌 (내려받기 가능)")],
         rules=[("처음 대시보드를 소개할 때", "실무질문과 판정 기준부터 설명한 뒤 한눈에 보기로 이동"),
                ("결과의 이론적 근거·한계를 물을 때", "프로젝트 전체 설명의 2장(이론)·8장(한계)을 근거로 답변")],
         use="대시보드 소개, 경영진 보고의 배경 설명, 분석 근거·한계 확인"),
]


def _flow():
    steps = [("1", "🎛️", "조건 고르기", "사이드바에서 시나리오·경쟁사 압력·직무·패키지 선택"),
             ("2", "🏠", "결론 확인", "한눈에 보기: 의사결정 요약 · KPI · 3대 질문 · 결과 유형"),
             ("3", "🔎", "근거 확인", "오퍼 · 성과 · 리텐션 탭에서 차트로 확인"),
             ("4", "🚦", "믿어도 되나?", "분석 신뢰도 탭에서 신호등 · 착시 크기 확인"),
             ("5", "🧭", "실행", "실행 가이드의 유형 카드대로 담당별 액션")]
    html = "<div style='display:flex;align-items:stretch;flex-wrap:nowrap'>"
    for i, (n, ic, nm, desc) in enumerate(steps):
        html += (f"<div style='flex:1;background:#f5f9ff;border:1px solid #dbe6f5;border-radius:14px;padding:12px 10px;text-align:center'>"
                 f"<div style='display:inline-block;width:24px;height:24px;line-height:24px;border-radius:50%;background:{C_NEG};"
                 f"color:#fff;font-weight:800;font-size:13px'>{n}</div>"
                 f"<div style='font-size:28px;margin-top:4px'>{ic}</div><div style='font-weight:800;font-size:15px;margin:2px 0'>{nm}</div>"
                 f"<div style='font-size:12px;color:#555;line-height:1.4;word-break:keep-all'>{desc}</div></div>")
        if i < len(steps) - 1:
            html += "<div style='display:flex;align-items:center;padding:0 6px;font-size:20px;color:#9c9c9c'>➜</div>"
    st.html(html + "</div>")


def _legend():
    items = [
        ("<span style='display:inline-block;width:14px;height:14px;border-radius:3px;background:%s'></span>" % C_NEG, "협상자", "처우 협상을 요청한 후보자·입사자"),
        ("<span style='display:inline-block;width:14px;height:14px;border-radius:3px;background:%s'></span>" % C_NON, "비협상자", "1차 처우안을 그대로 받은 후보자·입사자"),
        ("<span style='display:inline-block;width:14px;height:14px;border-radius:3px;background:%s'></span>" % C_NAIVE, "📊 단순 평균 비교", "두 집단 평균을 그대로 비교 (조건 미보정)"),
        ("<span style='color:%s;font-size:16px'>◆</span>" % C_NEG, "⚖️ 조건 맞춘 비교", "경력·직무·면접점수가 비슷한 사람끼리 비교한 차이"),
        ("<span style='display:inline-block;width:24px;height:12px;background:#e9ebee'></span>", "회색 띠", f"실무상 무의미 구간 (평가 ±{MIN_PERF}점 · 잔존 ±{MIN_RET:.0f}%p)"),
        ("<b style='font-size:12px;background:#191919;color:#fff;border-radius:999px;padding:1px 8px'>🔺 협상자 높음</b>", "판정 배지", "검정 = 차이 있음 · 빨강 = 협상자 낮음 · 회색 = 차이 없음"),
        ("🟢🟡🔴", "신호등", "분석을 믿어도 되는 정도 (초록일수록 믿을 만함)"),
        ("🔴🟠", "관리등급", "HRBP 집중관리 우선순위 (🔴 핵심인재 먼저)"),
    ]
    cols = st.columns(4)
    for i, (sym, nm, desc) in enumerate(items):
        cols[i % 4].markdown(
            f"<div class='act' style='margin-bottom:10px'><div style='display:flex;align-items:center;gap:8px'>{sym}"
            f"<span style='font-weight:800;font-size:0.92rem'>{nm}</span></div><div class='how' style='margin-top:4px'>{desc}</div></div>",
            unsafe_allow_html=True)


def _example_forest():
    """차이 비교 차트 해석 예시 — 같은 모양의 차트를 세 가지 경우로 보여 준다"""
    ex = [("❶ 차이 없음", 0.04, -0.06, 0.14, C_NAIVE, "신뢰 범위가 0을 걸침 → 우연일 수 있음"),
          ("❷ 차이 미미", 0.07, 0.02, 0.12, C_NAIVE, "0은 벗어났지만 회색 띠 안 → 실무상 무의미"),
          ("❸ 차이 있음", 0.25, 0.15, 0.35, C_NEG, "0도, 회색 띠도 벗어남 → 실제 차이로 판단")]
    fig = go.Figure()
    fig.add_vrect(x0=-MIN_PERF, x1=MIN_PERF, fillcolor="#eceef1", line_width=0, layer="below")
    fig.add_vline(x=0, line=dict(color=C_TEXT, width=1, dash="dot"))
    for lbl, est, lo, hi, c, note in ex:
        fig.add_trace(go.Scatter(
            x=[est], y=[lbl], mode="markers", marker=dict(size=15, color=c, symbol="diamond", line=dict(color="white", width=2)),
            error_x=dict(type="data", symmetric=False, array=[hi - est], arrayminus=[est - lo], color=c, thickness=3, width=8),
            hovertemplate=f"{lbl}<br>{note}<extra></extra>", name=""))
        # 설명 글씨는 막대와 겹치지 않게 차트 오른쪽 고정 열에
        fig.add_annotation(x=0.47, y=lbl, xref="x", yref="y", text=note, showarrow=False, xanchor="left",
                           font=dict(size=12, color=C_TEXT))
    fig.add_vline(x=0.45, line=dict(color="#e6e6e6", width=1))
    style(fig, h=250, legend=False, x_title="협상자 − 비협상자 (점) · 회색 띠 = 실무상 무의미 구간 (±0.1점)")
    fig.update_xaxes(range=[-0.2, 1.05], showgrid=True, zeroline=False, tickvals=[-0.1, 0, 0.1, 0.2, 0.3, 0.4])
    fig.update_yaxes(autorange="reversed", showgrid=False)
    fig.update_layout(margin=dict(t=16, l=8, r=8, b=10))
    show(fig)


def _tab_card(g):
    who = "".join(f"<span class='owner'>{w}</span>" for w in g["who"])
    st.markdown(
        f"<div style='background:linear-gradient(120deg,#f5f9ff,#ffffff);border:1px solid #dbe6f5;border-radius:16px;padding:16px 18px'>"
        f"<div style='display:flex;align-items:center;gap:12px'><div style='font-size:34px'>{g['icon']}</div>"
        f"<div><div style='font-size:1.25rem;font-weight:800'>{g['name']}</div>"
        f"<div style='font-size:0.9rem;color:#333;word-break:keep-all'>{g['purpose']}</div></div></div>"
        f"<div style='margin-top:8px'>{who}<span class='owner' style='background:#eef5fe;color:#257de0'>📁 {g['file']}</span></div></div>",
        unsafe_allow_html=True)

    sec("🧩", "화면 구성 요소", "각 차트·카드를 이렇게 읽으세요")
    cols = st.columns(2)
    for i, (ic, nm, how) in enumerate(g["parts"]):
        cols[i % 2].markdown(
            f"<div class='act' style='margin-bottom:10px;display:flex;gap:12px;align-items:flex-start'>"
            f"<div style='font-size:24px;line-height:1'>{ic}</div><div><div class='what' style='margin-top:0'>{nm}</div>"
            f"<div class='how'>{how}</div></div></div>", unsafe_allow_html=True)

    sec("🧠", "이렇게 판단하세요", "화면에서 이런 모습이 보이면 → 이렇게 행동")
    for cond, act in g["rules"]:
        st.markdown(
            f"<div style='display:flex;align-items:stretch;gap:10px;margin-bottom:8px'>"
            f"<div style='flex:1;background:#fff8e6;border:1px solid #f3e1b5;border-radius:10px;padding:10px 12px;font-size:0.88rem;word-break:keep-all'>"
            f"👀 {cond}</div><div style='display:flex;align-items:center;color:#9c9c9c;font-size:20px'>➜</div>"
            f"<div style='flex:1.3;background:#f0fbf4;border:1px solid #c9ead3;border-radius:10px;padding:10px 12px;font-size:0.88rem;"
            f"word-break:keep-all'>✅ {act}</div></div>", unsafe_allow_html=True)

    st.markdown(f"<div style='margin-top:10px;font-size:0.9rem'>💼 <b>활용</b> — {g['use']}</div>", unsafe_allow_html=True)


def render(ctx):
    """ctx 는 쓰지 않음 (정적 설명 화면)"""
    sec("🗺️", "대시보드 읽는 순서", "처음 쓰는 분은 이 순서대로 보세요")
    _flow()

    sec("🎨", "색·기호 읽는 법", "모든 탭에서 같은 의미로 쓰입니다")
    _legend()

    sec("📐", "차이 비교 차트 해석 예시", "성과·리텐션 탭의 ◆ 차트를 읽는 법 — 0선과 회색 띠를 모두 벗어나야 '차이 있음'")
    _example_forest()

    sec("📘", "탭별 설명", "아래에서 탭을 고르면 그 탭의 구성 요소·판단 규칙·활용법이 나옵니다")
    _tab_picker()


@st.fragment          # 탭 설명 전환 시 이 영역만 다시 그림
def _tab_picker():
    idx = sac.segmented([sac.SegmentedItem(g["name"], icon=g["nav"]) for g in GUIDE], index=0, use_container_width=True,
                        color="blue", size="sm", divider=False, return_index=True, key="manual_tab")
    _tab_card(GUIDE[idx if idx is not None else 0])
