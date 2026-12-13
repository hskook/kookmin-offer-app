"""core/data.py — CSV 로딩·입사자 표 생성·simulation.py 실행(최초 데이터 생성 화면)"""
import os
import subprocess
import sys
import time
from pathlib import Path

import pandas as pd
import streamlit as st

from core.config import (T, ATS_COLS, DATA_DIR, DCHECK_COLS, HRIS_COLS, REQUIRED_FILES, SIM_DEFAULTS,
                         SIM_SCRIPT, APP_DIR, VAL_COLS)


def missing_files(data_dir: Path = DATA_DIR) -> list[str]:
    return [f for f in REQUIRED_FILES if not (data_dir / f).exists()]


def clear_all():
    """데이터를 다시 만든 뒤 호출 — 원본 CSV·분석·예측 캐시를 모두 비운다"""
    st.cache_data.clear()
    st.cache_resource.clear()


# ── 동시 실행 방지: 여러 사용자(세션)가 동시에 접속해도 simulation.py 는 서버에서 한 번에 하나만 실행
SIM_BUSY = "__SIM_BUSY__"
LOCK_FILE = DATA_DIR / ".simulation.lock"
LOCK_STALE_SEC = 30 * 60          # 비정상 종료로 남은 잠금은 30분 뒤 무시


def _acquire_lock() -> bool:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    for _ in range(2):
        try:
            fd = os.open(LOCK_FILE, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, str(os.getpid()).encode())
            os.close(fd)
            return True
        except FileExistsError:
            try:
                if time.time() - LOCK_FILE.stat().st_mtime < LOCK_STALE_SEC:
                    return False
                LOCK_FILE.unlink()
            except FileNotFoundError:
                pass
    return False


def simulation_running() -> bool:
    try:
        return time.time() - LOCK_FILE.stat().st_mtime < LOCK_STALE_SEC
    except FileNotFoundError:
        return False


def _low_priority():                # 자식 프로세스 우선순위 낮춤 (POSIX) — 화면 응답이 먼저
    try:
        os.nice(10)
    except Exception:  # noqa: BLE001
        pass


def run_simulation(n: int, seed: int, reps: int, sizes: str) -> tuple[bool, str]:
    """같은 폴더의 simulation.py 를 별도 프로세스로 실행해 data/ 에 CSV를 만든다. 진행 상황을 화면에 실시간 표시."""
    if not SIM_SCRIPT.exists():
        return False, f"simulation.py 를 찾을 수 없습니다: {SIM_SCRIPT}"
    cmd = [sys.executable, "-u", str(SIM_SCRIPT), "--n", str(n), "--seed", str(seed),
           "--reps", str(reps), "--sizes", sizes, "--out", str(DATA_DIR)]
    if not _acquire_lock():
        return False, SIM_BUSY
    env = {**os.environ, "PYTHONIOENCODING": "utf-8",             # Windows 콘솔(cp949)에서도 한글 출력이 깨지지 않도록
           "OMP_NUM_THREADS": "1", "OPENBLAS_NUM_THREADS": "1",   # 수치 라이브러리 스레드 1개 — CPU 순간 과부하 방지
           "MKL_NUM_THREADS": "1", "NUMEXPR_NUM_THREADS": "1", "VECLIB_MAXIMUM_THREADS": "1"}
    log = []
    steps_total = 1 + (9 * len(sizes.split(",")) if reps > 0 else 0)
    bar = st.progress(0.0, text="⏳ simulation.py 시작…")
    try:
        proc = subprocess.Popen(cmd, cwd=APP_DIR, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                text=True, encoding="utf-8", errors="replace", env=env,
                                preexec_fn=_low_priority if os.name == "posix" else None)
        done = 0
        for line in proc.stdout:
            line = line.rstrip()
            log.append(line)
            if line.startswith("PROGRESS"):
                done += 1
                bar.progress(min(done / steps_total, 0.99), text=f"⏳ {line.removeprefix('PROGRESS ').strip()}  ({done}/{steps_total})")
        proc.wait(timeout=3600)
    except Exception as e:  # noqa: BLE001 — 실행 실패 사유를 화면에 그대로 보여 준다
        bar.empty()
        return False, "\n".join(log + [f"실행 오류: {e}"])
    finally:
        LOCK_FILE.unlink(missing_ok=True)
    bar.empty()
    ok = proc.returncode == 0 and not missing_files()
    return ok, "\n".join(log)


def setup_screen(reason: str):
    """CSV가 없거나 깨졌을 때: simulation.py 를 자동 실행(최초 1회)하고, 실패 시 설정 변경 후 재시도할 수 있게 한다."""
    st.markdown("<div class='hero'><div class='t'>🤝 경력직 처우 협상 인사이트 대시보드</div>"
                "<div class='s'>처음 실행하셨네요 — 대시보드에 필요한 합성 데이터를 먼저 만듭니다</div></div>", unsafe_allow_html=True)
    c1, c2, c3 = st.columns(3)
    for col_, ic, nm, ok in [(c1, "📂", "data/ 폴더", DATA_DIR.exists()),
                             (c2, "🧾", "ATS·HRIS CSV", not missing_files()),
                             (c3, "🐍", "simulation.py", SIM_SCRIPT.exists())]:
        col_.markdown(f"<div class='act'><div class='who'>{ic} {nm}</div><div class='what'>{'🟢 있음' if ok else '🔴 없음'}</div></div>",
                      unsafe_allow_html=True)
    st.caption(f"사유: {reason}")

    with st.form("sim_form"):
        st.markdown("**⚙️ 생성 설정** — 기본값 그대로 두면 후보자 1,000명 · 검증 200회로 만들어집니다")
        f1, f2, f3, f4 = st.columns(4)
        n = f1.number_input("👥 조건별 후보자 수", 300, 10000, SIM_DEFAULTS["n"], step=100)
        reps = f2.selectbox("🔁 반복 검증 횟수", [0, 50, 100, 200], index=3, help="0이면 🚦 분석 신뢰도 검증표를 만들지 않습니다(빠름)")
        sizes = f3.text_input("🏢 검정력 점검 규모", SIM_DEFAULTS["sizes"], help="쉼표로 구분한 연간 오퍼 규모 목록")
        seed = f4.number_input("🎲 난수 시드", 0, 99999, SIM_DEFAULTS["seed"])
        go_ = st.form_submit_button("▶ 데이터 생성", type="primary")

    if simulation_running():                                          # 다른 사용자 화면에서 이미 생성 중 → 중복 실행하지 않고 대기
        st.info("⏳ 다른 사용자 화면에서 데이터를 만드는 중입니다. 완료되면 자동으로 대시보드가 열립니다.")
        time.sleep(10)                                                # 대기(sleep)는 CPU를 쓰지 않음
        st.rerun()
    auto = not st.session_state.get("auto_sim_tried", False)          # 최초 1회는 기본값으로 자동 실행
    if go_ or auto:
        st.session_state["auto_sim_tried"] = True
        params = dict(n=int(n), seed=int(seed), reps=int(reps), sizes=sizes.replace(" ", "")) if go_ else SIM_DEFAULTS
        st.info(f"🐍 `python simulation.py --n {params['n']} --reps {params['reps']} --sizes {params['sizes']}` 실행 중… "
                "(기본 설정 기준 2분 내외)")
        ok, log = run_simulation(**params)
        if log == SIM_BUSY:
            st.rerun()
        if ok:
            clear_all()
            st.success("✅ 데이터 생성 완료 — 대시보드를 불러옵니다")
            st.rerun()
        st.error("❌ 데이터 생성에 실패했습니다. 아래 로그를 확인하고 설정을 바꿔 다시 시도해 주세요.")
        with st.expander("📜 실행 로그", expanded=True):
            st.code(log or "(출력 없음)", language="text")
    st.stop()


@st.cache_resource(show_spinner=False)          # 원본 CSV는 서버에서 한 번만 읽어 모든 사용자가 공유 (복사 없음 · 읽기 전용)
def load_data(data_dir: str):
    d = Path(data_dir)
    ats = pd.read_csv(d / "ats_candidates.csv", encoding="utf-8-sig")
    hris = pd.read_csv(d / "hris_yearly.csv", encoding="utf-8-sig")
    vp, cp = d / "validation_summary.csv", d / "data_check.csv"
    val = pd.read_csv(vp, encoding="utf-8-sig") if vp.exists() else None
    dck = pd.read_csv(cp, encoding="utf-8-sig") if cp.exists() else None
    for df, cols, nm in [(ats, ATS_COLS, "ats_candidates"), (hris, HRIS_COLS, "hris_yearly")] + \
                        ([(val, VAL_COLS, "validation_summary")] if val is not None else []) + \
                        ([(dck, DCHECK_COLS, "data_check")] if dck is not None else []):
        miss = set(cols) - set(df.columns)
        if miss:
            raise ValueError(f"{nm}.csv 에 필요한 컬럼이 없습니다: {sorted(miss)}")
    if val is not None:      # 검증표의 분석 방법 이름을 화면 용어로 통일 (이전 CSV의 '동일 스펙 비교'도 그대로 읽힘)
        val["method"] = val["method"].replace({"동일 스펙 비교": T["adj"], "단순 평균 비교": T["naive"]})
    return ats, hris, val, dck


def build_hires(ats, hris):
    """입사자 1명 = 1행: perf_y1(1년차 평가), left_year(퇴사 연차, 0=3년 재직), stay_3y(3년 잔존)"""
    keys = ["scenario", "pressure", "candidate_id"]
    p1 = hris[hris.year == 1][keys + ["perf_score"]].rename(columns={"perf_score": "perf_y1"})
    lq = hris[hris.left_company == 1][keys + ["year"]].rename(columns={"year": "left_year"})
    h = ats[ats.accepted == 1].merge(p1, on=keys).merge(lq, on=keys, how="left")
    h["left_year"] = h.left_year.fillna(0).astype(int)
    h["stay_3y"] = (h.left_year == 0).astype(int)
    return h
