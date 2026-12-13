"""
dashboard.py — 경력직 처우 협상 인사이트 대시보드 (메인 실행 파일)
==================================================================
계획서: 「경력직 채용의 연봉 협상과 보상 조건이 오퍼 수락과 입사 후 성과 및 근속에 미치는 관계」

▶ 실행  (화면 색상은 코드에서 밝은 테마로 고정 — 별도 설정 파일·숨김 폴더 불필요)
    pip install -r requirements.txt
    streamlit run dashboard.py      # data/ 에 CSV가 없으면 simulation.py 를 자동 실행해 최초 생성

▶ 폴더 구조
    dashboard.py            메인: 페이지 설정 → 데이터 로딩 → 사이드바 → 헤더 → 상단 메뉴 → 선택 탭 render(ctx)
    simulation.py           합성 데이터 생성·반복 검증 → data/*.csv
    core/
        config.py           실무 용어 · 색 · Plotly 공통 템플릿 · CSS · 경로/컬럼 상수
        data.py             CSV 로딩 · 입사자 표 · simulation.py 실행(최초 생성 화면 · 동시 실행 방지 잠금)
        cache.py            조건별 분석·예측 결과 캐시 (서버 CPU 부하 절감)
        analysis.py         통계 분석 · 판정 규칙 · 결과 유형(표 6-1)
        components.py       공통 차트/카드 컴포넌트
        context.py          탭에 넘기는 데이터 묶음(Context)
    tabs/
        overview.py         🏠 한눈에 보기
        offer.py            📨 오퍼·처우 협상
        performance.py      ⭐ 입사 후 성과
        retention.py        🧲 리텐션
        reliability.py      🚦 분석 신뢰도
        guide.py            🧭 실행 가이드
        manual.py           📘 사용 설명서
        project.py          📋 프로젝트 개요 (내용 준비 중)
        __init__.py         탭 등록 순서(TABS) — 탭 추가·삭제·순서 변경은 여기서

▶ 배포(Streamlit Community Cloud 등 CPU가 작은 서버) — 부하 절감 장치
    · data/ 의 CSV 4개를 저장소에 함께 올리면 서버에서 simulation.py(약 2분, CPU 100%)를 돌리지 않는다  ← 가장 중요
    · 분석·예측은 조건별 1회 계산 후 캐시 · 원본 CSV는 서버에서 한 번만 읽어 공유
    · 시뮬레이터·필터 등은 fragment 로 해당 영역만 다시 그림 · 수치 라이브러리 스레드 1개 · 파일 변경 감시 끔
    · simulation.py 는 낮은 우선순위로, 서버 전체에서 한 번에 하나만 실행

※ 모든 수치는 계획서 [표 3-1] 가정으로 생성한 합성(시뮬레이션) 데이터이며 실제 기업 수치가 아니다.
"""
import os

# ── CPU 부하 제한: 수치 라이브러리(NumPy·SciPy·statsmodels)가 코어를 여러 개 동시에 쓰지 않도록 스레드 1개로 고정
#    (numpy 를 불러오기 전에 지정해야 적용됨 · Streamlit Community Cloud 처럼 CPU가 작은 서버에서 순간 과부하 방지)
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "NUMEXPR_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(_v, "1")

import streamlit as st  # noqa: E402

# ── 화면 색상 고정: 브라우저·OS 가 다크 모드여도 항상 밝은(light) 디자인 유지
#    (.streamlit/config.toml 없이 코드에서 직접 지정 — Mac Finder 의 숨김 폴더 문제 회피)
#    테마 값은 화면을 그리기 시작할 때 브라우저로 전달되므로, 처음 지정할 때는 한 번 다시 실행해 첫 화면부터 적용한다.
if st._config.get_option("theme.base") != "light":
    st._config.set_option("theme.base", "light")
    st._config.set_option("client.toolbarMode", "viewer")
    st._config.set_option("server.fileWatcherType", "none")    # 배포 환경: 소스 파일 변경 감시 끔 (주기적 파일 검사 CPU 절감)
    st._config.set_option("server.runOnSave", False)
    st.rerun()

st.set_page_config(page_title="경력직 처우 협상 인사이트 대시보드", page_icon="🤝", layout="wide")

try:  # UI 라이브러리 확인 (미설치 시 설치 명령 안내 후 중단)
    import streamlit_antd_components as sac
    import streamlit_shadcn_ui  # noqa: F401
    import streamlit_extras  # noqa: F401
except ImportError as _e:
    st.error(f"📦 UI 라이브러리가 없습니다: {_e.name}")
    st.code("pip install streamlit-antd-components streamlit-shadcn-ui streamlit-extras", language="bash")
    st.stop()

from core.cache import compute_view, make_key  # noqa: E402
from core.config import (DATA_DIR, JOB_ICON, JOBS, PKG_ICON, PKG_SHORT, PKGS, PRESS_LEVELS, SCEN,  # noqa: E402
                         SIM_DEFAULTS, inject_css)
from core.context import Context  # noqa: E402
from core.data import SIM_BUSY, clear_all, load_data, missing_files, run_simulation, setup_screen  # noqa: E402
from tabs import TABS  # noqa: E402

inject_css()

# ════════════════════════════════════════════════════════════════════
# 1. 데이터 (없으면 simulation.py 자동 실행)
# ════════════════════════════════════════════════════════════════════
if missing_files():
    setup_screen("data/ 폴더에 " + ", ".join(missing_files()) + " 이(가) 없습니다")
try:
    ats_all, hris_all, val_all, dcheck_all = load_data(str(DATA_DIR))
except ValueError as e:                                  # 컬럼 구조가 다르면 재생성 안내
    setup_screen(f"CSV 컬럼 구조가 맞지 않습니다 — {e}")

# ════════════════════════════════════════════════════════════════════
# 2. 사이드바 — 분석 조건 · 필터
# ════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("### 🎛️ 분석 조건")
    scen_opts = [k for k in SCEN if k in set(ats_all.scenario)]
    scen_idx = sac.segmented(
        items=[sac.SegmentedItem(label=SCEN[k]["label"]) for k in scen_opts], label="🧪 검증 시나리오",
        direction="vertical", use_container_width=True, color="blue", size="sm", radius="md", divider=False,
        return_index=True, key="seg_scen")
    scen = scen_opts[scen_idx if scen_idx is not None else 0]
    press_opts = [p for p in PRESS_LEVELS if p in set(ats_all.pressure)]
    p_def = press_opts.index("보통") if "보통" in press_opts else 0
    press_idx = sac.segmented(
        items=[sac.SegmentedItem(label=f"{ic} {p}") for ic, p in zip(["🟢", "🟡", "🔴"], press_opts)],
        label="🏁 경쟁사 오퍼 압력", index=p_def,
        use_container_width=True, color="blue", size="sm", divider=False, return_index=True, key="seg_press")
    strength = press_opts[press_idx if press_idx is not None else p_def]
    st.divider()
    st.markdown("### 🔎 필터")
    jobs_sel = st.multiselect("직무", JOBS, default=JOBS, format_func=lambda j: f"{JOB_ICON[j]} {j}")
    pkgs_sel = st.multiselect("처우 패키지", PKGS, default=PKGS, format_func=lambda p: f"{PKG_ICON[p]} {PKG_SHORT[p]}")

if not jobs_sel or not pkgs_sel:
    st.warning("직무와 처우 패키지를 하나 이상 선택해 주세요.")
    st.stop()

# ════════════════════════════════════════════════════════════════════
# 3. 선택 조건 적용 · 공통 분석 → Context
# ════════════════════════════════════════════════════════════════════
key = make_key(scen, strength, jobs_sel, pkgs_sel)
v = compute_view(key)                                    # 조건별 1회 계산 후 캐시 (core/cache.py)
cand, hires = v["cand"], v["hires"]
ctx = Context(
    ats_all=ats_all, hris_all=hris_all, val_all=val_all,
    scen=scen, strength=strength, jobs_sel=jobs_sel, pkgs_sel=pkgs_sel,
    cand=cand, hires=hires, panel=v["panel"], pe=v["pe"], re_=v["re_"],
    acc_by=v["acc_by"], stay_by=v["stay_by"], perf_by=v["perf_by"],
    cur_type=v["cur_type"], acc_eff=v["acc_eff"],
    dcheck=dcheck_all, key=key,
)

with st.sidebar:
    st.divider()
    st.download_button("⬇️ 후보자 데이터 (ATS)", v["cand_csv"],
                       "ats_candidates_filtered.csv", "text/csv", width="stretch")
    st.download_button("⬇️ 입사자 연차 데이터 (HRIS)", v["panel_csv"],
                       "hris_yearly_filtered.csv", "text/csv", width="stretch")
    with st.expander("🔄 데이터 다시 만들기"):
        rn = st.number_input("👥 조건별 후보자 수", 300, 10000, SIM_DEFAULTS["n"], step=100, key="re_n")
        rr = st.selectbox("🔁 반복 검증 횟수", [0, 50, 100, 200], index=3, key="re_reps")
        rs = st.number_input("🎲 난수 시드", 0, 99999, SIM_DEFAULTS["seed"], key="re_seed")
        st.warning("⚠️ 다시 만들면 화면의 모든 수치가 바뀌어 프로젝트 전체 설명(보고서)의 수치와 달라집니다. "
                   "생성 중 약 2분간 서버 CPU를 많이 씁니다. 배포 화면에서는 가급적 실행하지 마세요.")
        agree = st.checkbox("수치가 바뀌는 것을 이해했습니다", key="re_agree")
        if st.button("▶ simulation.py 실행", width="stretch", disabled=not agree):
            ok, log = run_simulation(int(rn), int(rs), int(rr), SIM_DEFAULTS["sizes"])
            if ok:
                clear_all()
                st.rerun()
            if log == SIM_BUSY:
                st.warning("⏳ 다른 사용자 화면에서 이미 생성 중입니다. 잠시 후 다시 시도해 주세요.")
            else:
                st.error("❌ 생성 실패")
                st.code(log[-2000:] or "(출력 없음)", language="text")
    st.caption("📂 data/ (simulation.py 출력) · 🧪 합성 데이터 · 실제 기업 수치 아님")

# ════════════════════════════════════════════════════════════════════
# 4. 헤더 · 상단 메뉴 → 선택한 탭 실행
# ════════════════════════════════════════════════════════════════════
st.markdown(
    f"""<div class='hero'><div class='t'>🤝 경력직 처우 협상 인사이트 대시보드</div>
    <div class='s'>경력직 처우 협상 요청에 대한 <b>오퍼 인상 한도 · 보상 구성 · 입사 후 관리 대상</b>을 데이터로 결정합니다</div>
    <div class='notice'>🧪 <b>합성(가상) 데이터로 만든 화면입니다 — 실제 기업 수치가 아닙니다.</b>
    실제 자료에 적용하기 전에 쓰는 <b>분석 플레이북</b>으로 활용하며, 현업 데이터를 확보하면 같은 화면을 실제 분석 자료로 활용할 수 있습니다.</div>
    <span class='chip'>{SCEN[scen]['short']}</span><span class='chip'>🏁 경쟁사 오퍼 압력 {strength}</span>
    <span class='chip'>{' '.join(JOB_ICON[j] + j for j in jobs_sel)}</span>
    <span class='chip'>📨 오퍼 {len(cand):,}명 · 🧑‍💼 입사 {len(hires):,}명</span><span class='chip'>🧪 합성 데이터</span></div>""",
    unsafe_allow_html=True)
if len(hires) < 80:
    st.warning(f"⚠️ 입사자 {len(hires)}명 — 표본이 작아 결과가 흔들릴 수 있습니다.")

page = sac.tabs([sac.TabsItem(t.TAB_LABEL, icon=t.TAB_ICON) for t in TABS],      # 탭 8개 → 노트북 너비에서도 한 줄에 들어가도록 sm
                color="blue", size="xs", use_container_width=False, align="start", return_index=True, key="nav")
page = 0 if page is None else page                       # 첫 렌더 직후 컴포넌트 값이 비어 있을 때 기본 탭

summary = getattr(TABS[page], "summary", None)       # 탭별 의사결정 요약 (탭 모듈에 summary(ctx) 가 있으면 메뉴 바로 아래 표시)
if summary is not None:
    summary(ctx)
TABS[page].render(ctx)
