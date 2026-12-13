"""tabs/project.py — 📋 프로젝트 개요
프로젝트 배경(문제 상황) · 핵심 실무질문 · 세부 질문 3가지 · 데이터로 답하기 위한 정의(결과변수·판정 기준) · 분석 관점
· 최종보고서 전문 (content/final_report.md — 보고서를 고치면 이 파일만 바꿔 넣으면 됨)
(최종보고서 1장 「프로젝트 개요와 실무질문」을 화면용으로 옮긴 정적 탭 — 계산 없음)
"""
import re

import streamlit as st

from core.components import sec
from core.config import APP_DIR, C_NEG, C_NON, MIN_ACC, MIN_PERF, MIN_RET

TAB_LABEL, TAB_ICON = "프로젝트 개요", "clipboard-data"

REPORT_FILE = APP_DIR / "content" / "final_report.md"

TITLE = "경력직 채용의 연봉 협상과 보상 조건이 오퍼 수락과 입사 후 성과 및 근속에 미치는 관계"

# 세부 질문 3가지 (계획서 표 1) — 질문 · 확인 지표 · 활용 주체와 결정 · 답을 보는 탭
QUESTIONS = [
    dict(n="Q1", ic="📨", q="협상과 보상 조건에 따라 오퍼 수락률이 다른가?",
         kpi=["오퍼 수락률", "인상률·패키지별 수락률 차이", "예상 수락 확률"],
         who="🎯 TA · 💰 C&B", use="오퍼 협상 플레이북 · 구간별 전결 한도 설정", tab="📨 오퍼·처우"),
    dict(n="Q2", ic="⭐", q="협상 입사자는 비협상 입사자보다 성과가 높은가?",
         kpi=["1년차 평가점수", "1~3년 평가 추이", "조건 맞춘 비교 차이"],
         who="🎯 TA · 👔 현업 리더", use="협상 페널티 배제 · 면접관 편견 교정 근거", tab="⭐ 입사 후 성과"),
    dict(n="Q3", ic="🧲", q="협상 여부에 따라 근속이 다른가? (경쟁사 오퍼 압력 포함)",
         kpi=["연차별 이직률", "3년 잔존율", "잘못된 경보율 · 착시 크기"],
         who="💰 C&B · 🤝 HRBP", use="근속 조건부 패키지 설계 · 30·60·90일 온보딩 대상 선정", tab="🧲 리텐션 · 🚦 분석 신뢰도"),
]


def _banner():
    st.html(
        "<div style='border:1px solid #dbe6f5;border-radius:16px;padding:18px 22px;"
        "background:linear-gradient(120deg,#f5f9ff 0%,#ffffff 70%)'>"
        "<div style='font-size:0.78rem;font-weight:700;color:#257de0;letter-spacing:0.02em'>📋 PEOPLE ANALYTICS 개인 프로젝트</div>"
        f"<div style='font-size:1.35rem;font-weight:800;color:#191919;line-height:1.35;margin-top:4px;word-break:keep-all'>{TITLE}</div>"
        "<div style='margin-top:10px;display:flex;flex-wrap:wrap;gap:6px'>"
        + "".join(f"<span style='font-size:0.78rem;font-weight:600;background:{bg};color:{fg};border-radius:999px;padding:3px 11px'>{t}</span>"
                  for t, bg, fg in [("🧪 가상(합성) 데이터 · 실제 기업 수치 아님", "#fff4d6", "#7a5a00"),
                                    ("🗂️ ATS(채용) · HRIS(인사) 관측 변수만 분석", "#eef5fe", "#1757ac"),
                                    ("👥 조건별 후보자 1,000명 · 반복 검증 200회", "#f3f4f6", "#444")])
        + "</div></div>")


def _problem():
    """문제 상황 — 두 가지 잘못된 대응 + 조직이 거는 세 가지"""
    card = ("<div style='flex:1;border-radius:14px;padding:14px 16px;background:{bg};border:1px solid {bd}'>"
            "<div style='font-size:30px;line-height:1'>{ic}</div>"
            "<div style='font-weight:800;font-size:1.02rem;margin:6px 0 2px 0;color:#191919'>{nm}</div>"
            "<div style='font-size:0.85rem;color:#444;line-height:1.45;word-break:keep-all'>{desc}</div>"
            "<div style='margin-top:10px;font-size:0.82rem;font-weight:700;color:{fg}'>➜ {res}</div></div>")
    left = card.format(bg="#fff3ec", bd="#f8d5c2", fg="#c2410c", ic="🚫", nm="편견에 따른 불이익",
                       desc="“협상을 요청하는 후보자는 더 좋은 제안이 오면 떠난다”는 경험칙으로 협상자를 불리하게 대한다.",
                       res="우수 인재 손실 · 재채용 비용 증가")
    right = card.format(bg="#eef5fe", bd="#cfe0f7", fg="#1757ac", ic="💸", nm="기준 없는 수용",
                        desc="이탈이 두려워 객관적 기준 없이 인상 요구를 그대로 받아들인다.",
                        res="고정 인건비 상승 · 내부 형평성 훼손")
    mid = ("<div style='display:flex;flex-direction:column;align-items:center;justify-content:center;padding:0 10px'>"
           "<div style='font-size:26px'>⚖️</div><div style='font-size:0.72rem;color:#888;font-weight:700'>양 극단</div></div>")
    stakes = "".join(
        f"<div style='flex:1;display:flex;align-items:center;gap:10px;border:1px solid #e6e6e6;border-radius:12px;padding:10px 14px;background:#fff'>"
        f"<div style='font-size:24px'>{ic}</div><div><div style='font-weight:800;font-size:0.95rem'>{nm}</div>"
        f"<div style='font-size:0.8rem;color:#666'>{d}</div></div></div>"
        for ic, nm, d in [("🧑‍💼", "사람", "핵심 인재 확보·유지"), ("💰", "비용", "고정 인건비·재채용 비용"), ("⏱️", "시간", "오퍼 결재 지연·채용 리드타임")])
    st.html(f"<div style='display:flex;align-items:stretch'>{left}{mid}{right}</div>"
            "<div style='font-size:0.82rem;color:#666;font-weight:700;margin:14px 0 6px 0'>조직이 이 결정에 동시에 거는 것</div>"
            f"<div style='display:flex;gap:10px'>{stakes}</div>")


def _main_question():
    st.html(
        "<div style='display:flex;gap:16px;align-items:stretch;background:linear-gradient(120deg,#0e3d7e 0%,#257de0 100%);"
        "border-radius:16px;padding:20px 24px;color:#fff'>"
        "<div style='font-size:44px;line-height:1;opacity:0.9'>❝</div>"
        "<div style='font-size:1.08rem;font-weight:700;line-height:1.6;word-break:keep-all'>"
        "ATS·HRIS에서 <u>관측 가능한 변수만으로</u> 협상과 보상 조건에 따른 "
        "<b style='background:rgba(255,255,255,0.18);border-radius:6px;padding:0 6px;white-space:nowrap'>수락률</b> · "
        "<b style='background:rgba(255,255,255,0.18);border-radius:6px;padding:0 6px;white-space:nowrap'>입사 후 성과</b> · "
        "<b style='background:rgba(255,255,255,0.18);border-radius:6px;padding:0 6px;white-space:nowrap'>3년 재직률</b>의 차이를 판단할 수 있는가?<br>"
        "관측되지 않는 <b>타사 오퍼의 영향력</b>에 따라 그 판단은 얼마나 흔들리며, "
        "이를 <b>협상 전결 규정</b>과 <b>온보딩</b>에 어떻게 반영할 것인가?</div></div>")


def _sub_questions():
    chip = ("<span style='display:inline-block;font-size:0.74rem;color:#444;background:#f3f4f6;border-radius:6px;"
            "padding:2px 8px;margin:6px 4px 0 0'>{}</span>")
    lab = "<div style='font-size:0.74rem;color:#888;font-weight:700;margin-top:12px'>{}</div>"
    cards = ""
    for q in QUESTIONS:
        cards += (
            "<div style='flex:1;display:flex;flex-direction:column;border:1px solid #e6e6e6;border-radius:12px;padding:14px 16px;background:#fff'>"
            "<div style='display:flex;align-items:center;gap:10px'>"
            f"<div style='width:30px;height:30px;border-radius:50%;background:{C_NEG};color:#fff;display:flex;align-items:center;"
            f"justify-content:center;font-weight:800;font-size:0.85rem'>{q['n']}</div><div style='font-size:24px'>{q['ic']}</div></div>"
            f"<div style='font-weight:800;font-size:1.0rem;line-height:1.4;margin-top:8px;word-break:keep-all;min-height:2.8em'>{q['q']}</div>"
            + lab.format("📏 확인 지표") + "<div>" + "".join(chip.format(k) for k in q["kpi"]) + "</div>"
            + lab.format("👥 활용 주체 → 결정")
            + f"<div style='font-size:0.84rem;color:#555;line-height:1.45;margin-top:4px;word-break:keep-all'><b style='color:#191919'>{q['who']}</b> → {q['use']}</div>"
            "<div style='flex:1'></div>"
            "<div style='margin-top:12px;padding-top:10px;border-top:1px dashed #e6e6e6;font-size:0.82rem;display:flex;align-items:center;gap:6px;flex-wrap:wrap'>"
            f"🔎 답을 보는 탭 <span style='background:#eef5fe;color:#1757ac;font-weight:700;border-radius:6px;padding:2px 8px'>{q['tab']}</span></div></div>")
    st.html(f"<div style='display:flex;gap:14px;align-items:stretch'>{cards}</div>")


def _definitions():
    rows = [("📨", "오퍼 수락", "수락 1 · 거절 0", "후보자 전원"),
            ("⭐", "입사 후 성과", "1년차 평가점수 (1~5점)", "입사자"),
            ("🧲", "근속", "3년차 말 재직 1 · 그 외 0", "입사자")]
    body = "".join(
        f"<div style='flex:1;display:flex;align-items:center;gap:12px;padding:10px 14px;{'border-top:1px solid #f0f0f0;' if k else ''}'>"
        f"<div style='font-size:24px;width:30px;text-align:center'>{ic}</div>"
        f"<div style='width:100px;font-weight:800'>{nm}</div>"
        f"<div style='flex:1;font-size:0.9rem'>{how}</div>"
        f"<span style='font-size:0.74rem;color:#444;background:#f3f4f6;border-radius:6px;padding:2px 8px;white-space:nowrap'>대상: {who}</span></div>"
        for k, (ic, nm, how, who) in enumerate(rows))
    box = "<div style='flex:1;word-break:keep-all;white-space:nowrap;background:#f3f4f6;border-radius:10px;padding:8px 12px;font-weight:800;font-size:0.95rem'>{}<div style='font-weight:500;font-size:0.8rem;color:#666;margin-top:2px'>{}</div></div>"
    thr = "".join(
        f"<div style='display:flex;justify-content:space-between;font-size:0.88rem;padding:5px 2px;{'border-top:1px solid #f3f3f3;' if k else ''}'>"
        f"<span>{ic} {nm}</span><b>{v} 이상</b></div>"
        for k, (ic, nm, v) in enumerate([("⭐", "성과 (1년차 평가)", f"{MIN_PERF:.2f}점"), ("📨", "수락률", f"{MIN_ACC:.0f}%p"),
                                         ("🧲", "3년 잔존율", f"{MIN_RET:.0f}%p")]))
    head = "<div style='font-size:0.85rem;font-weight:800;margin-bottom:6px'>{}</div>"
    left = (f"<div style='flex:1.2;display:flex;flex-direction:column'>{head.format('🎯 결과변수 — 무엇으로 답하나')}"
            f"<div style='flex:1;display:flex;flex-direction:column;border:1px solid #e6e6e6;border-radius:12px;background:#fff'>{body}</div></div>")
    right = (f"<div style='flex:1;display:flex;flex-direction:column'>{head.format('✅ 판정 기준 — 언제 ‘차이 있음’인가')}"
             "<div style='flex:1;border:1px solid #e6e6e6;border-radius:12px;background:#fff;padding:12px 14px'>"
             "<div style='display:flex;align-items:center;gap:8px'>"
             + box.format("📐 통계적 유의", "p &lt; 0.05")
             + "<span style='font-weight:800;color:#257de0'>AND</span>"
             + box.format("💼 실무적 크기", "아래 기준 이상")
             + f"</div><div style='margin-top:8px'>{thr}</div>"
             "<div style='font-size:0.78rem;color:#888;margin-top:6px;word-break:keep-all'>둘 중 하나라도 못 미치면 ‘차이 없음’ — 우연한 차이·미미한 차이로 정책을 바꾸지 않기 위함</div></div></div>")
    st.html(f"<div style='display:flex;gap:16px;align-items:stretch'>{left}{right}</div>")


def _approach():
    steps = [("1", "📊", "단순 비교", "협상자 vs 비협상자 평균 그대로", "#f3f4f6"),
             ("2", "⚖️", "조건 맞춘 비교", "경력·직무·면접점수가 비슷한 사람끼리", "#eef5fe"),
             ("3", "🏁", "보이지 않는 변수 점검", "기록 안 되는 경쟁사 오퍼 압력 낮음·보통·높음", "#fff4d6"),
             ("4", "🚦", "믿을 수 있나?", "정답을 아는 가상 데이터로 200회 반복 검증", "#e6f6ea")]
    html = "<div style='display:flex;align-items:stretch'>"
    for i, (n, ic, nm, d, bg) in enumerate(steps):
        html += (f"<div style='flex:1;background:{bg};border-radius:14px;padding:12px 10px;text-align:center;border:1px solid #e3e8ef'>"
                 f"<div style='display:inline-block;width:22px;height:22px;line-height:22px;border-radius:50%;background:#191919;color:#fff;"
                 f"font-weight:800;font-size:12px'>{n}</div><div style='font-size:28px;margin-top:4px'>{ic}</div>"
                 f"<div style='font-weight:800;font-size:15px;margin:2px 0'>{nm}</div>"
                 f"<div style='font-size:12px;color:#555;line-height:1.4;word-break:keep-all'>{d}</div></div>")
        if i < len(steps) - 1:
            html += "<div style='display:flex;align-items:center;padding:0 6px;font-size:20px;color:#9c9c9c'>➜</div>"
    st.html(html + "</div>")
    st.markdown(
        f"<div style='display:flex;gap:16px;flex-wrap:wrap;font-size:0.82rem;color:#555;margin-top:8px'>"
        f"<span><span style='display:inline-block;width:10px;height:10px;border-radius:2px;background:{C_NEG};margin-right:5px'></span>협상자 = 처우 조정을 요청한 후보자</span>"
        f"<span><span style='display:inline-block;width:10px;height:10px;border-radius:2px;background:{C_NON};margin-right:5px'></span>비협상자 = 1차 처우안을 그대로 받은 후보자</span>"
        "<span>🏁 경쟁사 오퍼는 데이터 생성에만 쓰고 분석에는 넣지 않음 (현실 ATS와 같은 조건)</span></div>",
        unsafe_allow_html=True)


@st.cache_data(show_spinner=False)
def _load_report(path: str, mtime: float) -> str:
    """보고서 마크다운을 읽어 탭 디자인에 맞게 제목 단계만 두 단계 낮춘다 (# → ###). mtime: 파일이 바뀌면 다시 읽기 위한 캐시 열쇠"""
    md = open(path, encoding="utf-8").read()
    md = re.sub(r"^(#{1,4}) ", lambda m: "#" * min(len(m.group(1)) + 2, 6) + " ", md, flags=re.M)
    # 굵게(**…**) 바로 뒤에 한글 조사가 붙으면(예: **유형 5(…)**로) 마크다운이 굵게 처리하지 못함 → HTML 굵게로 변환
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", md)


def _report():
    if not REPORT_FILE.exists():
        st.info("📄 content/final_report.md 파일이 없습니다. 프로젝트 전체 설명 마크다운 파일을 이 위치에 넣으면 여기에 표시됩니다.")
        return
    md = _load_report(str(REPORT_FILE), REPORT_FILE.stat().st_mtime)
    with st.container(border=True):
        st.markdown(md, unsafe_allow_html=True)
    st.download_button("⬇️ 프로젝트 전체 설명 내려받기 (.md)", REPORT_FILE.read_bytes(), "final_report.md", "text/markdown")


def render(ctx):
    """ctx 는 쓰지 않음 (정적 설명 화면)"""
    _banner()

    sec("🔥", "왜 이 프로젝트인가 — 문제 상황", "경력직 처우 협상에 대한 현장의 대응은 두 극단을 오간다")
    _problem()

    sec("❓", "핵심 실무질문", "이 대시보드가 답하려는 한 가지 질문")
    _main_question()

    sec("🧩", "세부 질문 3가지", "질문마다 확인 지표 · 활용 주체 · 답을 보는 탭")
    _sub_questions()

    sec("📏", "데이터로 답하기 위한 정의", "결과변수와 ‘차이 있음’ 판정 기준")
    _definitions()

    sec("🛤️", "분석 관점", "단순 비교에서 시작해 ‘이 결과를 믿어도 되는가’까지")
    _approach()

    sec("📄", "프로젝트 전체 설명", "실무질문 · 이론적 배경과 가설 · 데이터 · 분석 방법 · 결론 · 한계 · AI 활용 기록 · 참고문헌 (전문)")
    _report()
