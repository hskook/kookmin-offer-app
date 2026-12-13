"""core/config.py — 실무 용어·디자인 토큰·Plotly 공통 템플릿·CSS·경로/컬럼 상수 (화면 호출 없음)"""
from pathlib import Path

import plotly.graph_objects as go
import plotly.io as pio

# ════════════════════════════════════════════════════════════════════
# 0. 실무 용어 사전 · 디자인 토큰
# ════════════════════════════════════════════════════════════════════
T = dict(  # 화면에 쓰는 실무 용어 (통계 용어 → 현업 용어)
    neg="협상자", non="비협상자", acc="오퍼 수락률", neg_rate="처우 협상 요청률",
    perf="1년차 평가점수", stay="3년 잔존율", quit="연간 이직률", raise_="처우 인상률",
    base="1차 처우안", final="최종 처우안", naive="단순 평균 비교", adj="조건 맞춘 비교",
    ext="경쟁사 오퍼 압력", fp="잘못된 경보율", power="효과 포착률", bias="착시 크기",
)
JOB_ICON = {"개발": "💻", "영업": "📞", "기획/지원": "📋"}
PKG_ICON = {"기본급 중심형": "💰", "성과급 중심형": "📈", "사이닝 포함형": "🎁"}
PKG_SHORT = {"기본급 중심형": "고정급형", "성과급 중심형": "성과급형", "사이닝 포함형": "사이닝형"}

C_NEG, C_NON = "#257de0", "#f47230"          # 협상자 / 비협상자 (categorical 1·2)
C_3 = "#00b894"                               # categorical 3
C_NAIVE, C_TEXT, C_SUB, C_GRID = "#9c9c9c", "#191919", "#666666", "#ececec"
GOOD, WARN, SERIOUS, CRIT = "#0aac23", "#fbb315", "#f18a59", "#dc3c3d"
BLUES = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
CFG = {"displayModeBar": False}

# Plotly 공통 템플릿: plotly_white 위에 폰트·색 순서·격자선·여백·호버 툴팁을 한 번에 정의
pio.templates["pa"] = go.layout.Template(layout=dict(
    font=dict(family="Pretendard, 'Apple SD Gothic Neo', 'Malgun Gothic', sans-serif", size=13, color=C_TEXT),
    colorway=[C_NEG, C_NON, C_3, "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"],
    paper_bgcolor="#ffffff", plot_bgcolor="#ffffff",          # 배경 흰색 고정 (다크 모드에서도 동일)
    margin=dict(l=8, r=8, t=34, b=8), bargap=0.32, bargroupgap=0.08,
    hoverlabel=dict(bgcolor="white", bordercolor="#e6e6e6", font=dict(size=13, color=C_TEXT)),
    legend=dict(orientation="h", y=1.0, yanchor="bottom", x=0, title=None, font=dict(size=12)),
    xaxis=dict(showgrid=False, linecolor="#d9d9d9", ticks="", tickangle=0, automargin=True, title=dict(font=dict(size=12, color=C_SUB))),
    yaxis=dict(gridcolor=C_GRID, zerolinecolor="#d9d9d9", ticks="", title=dict(font=dict(size=12, color=C_SUB))),
))
# plotly_white + pa 를 미리 한 번 합쳐 "pa_white" 로 등록 — "plotly_white+pa" 문자열은 차트를 만들 때마다
# 두 템플릿을 다시 합쳐 CPU를 쓴다. 합친 결과는 완전히 같으므로 화면은 바뀌지 않는다.
TEMPLATE = "pa_white"
pio.templates[TEMPLATE] = pio.templates.merge_templates(pio.templates["plotly_white"], pio.templates["pa"])
pio.templates.default = TEMPLATE

# ── 판정 기준
MIN_PERF, MIN_RET = 0.10, 3.0  # 실무상 의미 있는 최소 차이 (평가 0.1점, 잔존율 3%p) — 사내 기준에 맞게 조정
MIN_ACC = 3.0                  # 수락률의 실무상 의미 있는 최소 차이 (%p)

# ── 경로 · 데이터 상수
APP_DIR = Path(__file__).resolve().parent.parent          # dashboard.py 가 있는 폴더
DATA_DIR = APP_DIR / "data"
SIM_SCRIPT = APP_DIR / "simulation.py"
REQUIRED_FILES = ["ats_candidates.csv", "hris_yearly.csv"]          # 없으면 대시보드 실행 불가
OPTIONAL_FILES = ["validation_summary.csv", "data_check.csv"]       # 없으면 🚦 분석 신뢰도 탭 일부만 비활성
SIM_DEFAULTS = dict(n=1000, seed=2026, reps=200, sizes="500,1000,2000")   # 반복 200회 (계획서 4.4)
JOBS = ["개발", "영업", "기획/지원"]
PKGS = ["기본급 중심형", "성과급 중심형", "사이닝 포함형"]
PRESS_LEVELS = ["낮음", "보통", "높음"]
SCEN = {
    "A": dict(label="🅐 협상 영향 없음 (기본 가정)", short="🅐 영향 없음"),
    "B": dict(label="🅑 협상자 성과↑ · 조기 이탈↑", short="🅑 성과↑ 이탈↑"),
    "C": dict(label="🅒 협상자 성과↑ · 장기 근속↑", short="🅒 성과↑ 근속↑"),
}
ATS_COLS = ["scenario", "pressure", "candidate_id", "job_family", "career_years", "interview_score", "negotiated",
            "raise_pct", "initial_offer", "final_offer", "package_type", "base_salary", "target_bonus", "signing_bonus", "accepted"]
HRIS_COLS = ["scenario", "pressure", "candidate_id", "year", "perf_score", "left_company"]
VAL_COLS = ["sample_size", "scenario", "pressure", "method", "perf_alarm_pct", "perf_bias",
            "ret_alarm_pct", "ret_true_pp", "ret_est_pp", "ret_bias_pp", "reps",
            # 오퍼 수락 분석 회복 검증 (계획서 표 5: 인상률·패키지 계수 회복률)
            "acc_neg_alarm_pct", "acc_neg_true_pp", "acc_neg_est_pp", "acc_raise_power_pct", "acc_raise_bias_pp",
            "acc_sign_power_pct", "acc_perfpkg_power_pct"]
DCHECK_COLS = ["scenario", "pressure", "metric", "unit", "expected", "observed", "diff", "z", "n"]

# ── 공통 CSS (dashboard.py 에서 inject_css() 로 1회 주입)
CSS = """
<style>
:root, html, body {color-scheme: light !important;}   /* 브라우저 다크 모드에서도 스크롤바·입력창을 밝게 고정 */
.stApp {background-color:#ffffff !important; color:#31333F;}
.block-container {padding-top: 2.8rem; padding-bottom: 2rem; max-width: 1480px;}
h1, h2, h3, h4 {letter-spacing: -0.02em;}
div[data-testid="stTabs"] button p {font-size: 1.0rem; font-weight: 600;}
.hero {background: linear-gradient(120deg,#0e3d7e 0%,#257de0 100%); color:#fff; border-radius:16px;
       padding:18px 24px; margin-bottom:14px;}
.hero .t {font-size:1.55rem; font-weight:800; letter-spacing:-0.03em;}
.hero .s {font-size:0.88rem; opacity:0.9; margin-top:2px;}
.hero .notice {font-size:0.8rem; line-height:1.5; margin-top:10px; padding:7px 12px; border-radius:10px; word-break:keep-all;
               background:rgba(255,255,255,0.14); border:1px dashed rgba(255,255,255,0.55);}
.chip {display:inline-block; padding:3px 11px; border-radius:999px; font-size:0.8rem; font-weight:600;
       margin:8px 6px 0 0; background:rgba(255,255,255,0.16); border:1px solid rgba(255,255,255,0.35);}
.kpi {border:1px solid #e6e6e6; border-radius:14px; padding:14px 16px; background:#fff; height:100%;}
.kpi .top {display:flex; align-items:center; gap:10px;}
.kpi .ic {width:38px; height:38px; border-radius:10px; background:#eef5fe; display:flex;
          align-items:center; justify-content:center; font-size:1.25rem;}
.kpi .lbl {font-size:0.85rem; color:#666; font-weight:600;}
.kpi .val {font-size:2rem; font-weight:800; color:#191919; line-height:1.1; margin:8px 0 8px 0;}
.mrow {display:flex; align-items:center; gap:8px; font-size:0.78rem; color:#444; margin-top:4px;}
.mrow .nm {width:52px;} .mrow .v {width:48px; text-align:right; font-weight:700;}
.mbar {flex:1; height:7px; background:#f0f0f0; border-radius:4px; overflow:hidden;}
.mbar i {display:block; height:100%; border-radius:4px;}
.qhead {display:flex; align-items:center; gap:10px; margin-bottom:6px;}
.qnum {width:30px; height:30px; border-radius:50%; background:#191919; color:#fff; display:flex;
       align-items:center; justify-content:center; font-weight:800; font-size:0.9rem;}
.qtxt {font-weight:700; font-size:0.98rem; line-height:1.35; word-break:keep-all;}
.badge {display:inline-flex; align-items:center; gap:6px; padding:4px 12px; border-radius:999px;
        font-weight:700; font-size:0.85rem; border:1.5px solid;}
.big {font-size:1.7rem; font-weight:800; margin:6px 0 0 0; line-height:1.2; white-space:nowrap;}
.bigsub {font-size:0.78rem; color:#666; margin-top:2px;}
.owner {display:inline-block; font-size:0.74rem; color:#444; background:#f3f4f6; border-radius:6px;
        padding:2px 8px; margin:6px 4px 0 0;}
.act {border:1px solid #e6e6e6; border-radius:12px; padding:12px 14px; background:#fff; height:100%;}
.act .who {font-size:0.75rem; font-weight:700; color:#257de0;}
.act .what {font-size:0.98rem; font-weight:700; margin:4px 0;}
.act .how {font-size:0.82rem; color:#555; word-break:keep-all;}
.sec {font-size:1.12rem; font-weight:800; margin:20px 0 2px 0; line-height:1.35; word-break:keep-all;}
.secnote {font-size:0.8rem; color:#888; font-weight:500; margin:0 0 10px 0; line-height:1.4; word-break:keep-all;}
.tcard {border-radius:14px; padding:14px; border:1px solid #e6e6e6; background:#fff; height:100%; word-break:keep-all;}
.tcard.on {border:2px solid #257de0; background:#f5f9ff;}
.tcard .ico {font-size:1.8rem;} .tcard .nm {font-weight:800; font-size:1.0rem; margin-top:4px;}
.tcard .cond {font-size:0.78rem; color:#666; margin-bottom:6px;}
.tcard ul {padding-left:16px; margin:0; font-size:0.82rem;}
</style>
"""


def inject_css():
    import streamlit as st
    st.markdown(CSS, unsafe_allow_html=True)
