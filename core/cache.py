"""core/cache.py — 계산 결과 캐시 (서버 CPU 부하 절감)

화면을 다시 그릴 때마다(위젯 클릭·탭 이동) 회귀분석·예측을 반복하지 않도록,
사이드바 선택 조건(시나리오·압력·직무·패키지)을 열쇠(key)로 결과를 한 번만 계산해 서버 메모리에 보관한다.
· 계산 방식·결과값은 그대로 — 같은 입력이면 같은 결과를 꺼내 쓸 뿐이다 (분석의 난수도 시드 고정).
· 조건 조합 수가 많아도 메모리가 계속 늘지 않도록 보관 개수(max_entries)를 제한한다.
· 데이터를 다시 만들면 clear_all() 로 모두 비운다.
"""
import numpy as np
import pandas as pd
import streamlit as st

from core.analysis import acceptance_effects, acceptance_model, classify, perf_effect, retention_effect
from core.config import DATA_DIR
from core.data import build_hires, clear_all, load_data  # noqa: F401 — clear_all 재노출

MAX_VIEWS = 64      # 시나리오 3 × 압력 3 = 9 + 직무·패키지 필터 조합 여유분


def make_key(scen: str, strength: str, jobs_sel, pkgs_sel) -> tuple:
    """캐시 열쇠 — 목록은 순서가 바뀌어도 같은 조건이 되도록 원래 표시 순서를 유지한 튜플로"""
    return scen, strength, tuple(jobs_sel), tuple(pkgs_sel)


@st.cache_data(max_entries=MAX_VIEWS, show_spinner=False)
def compute_view(key: tuple) -> dict:
    """선택 조건 적용 + 공통 분석 (dashboard.py 3절의 계산을 그대로 옮긴 것)"""
    scen, strength, jobs_sel, pkgs_sel = key
    ats_all, hris_all, _, _ = load_data(str(DATA_DIR))
    sel = (ats_all.scenario == scen) & (ats_all.pressure == strength)
    hris_sel = hris_all[(hris_all.scenario == scen) & (hris_all.pressure == strength)]
    cand = ats_all[sel & ats_all.job_family.isin(jobs_sel) & ats_all.package_type.isin(pkgs_sel)]
    hires = build_hires(cand, hris_sel)
    panel = hris_sel.merge(cand[["candidate_id", "negotiated", "job_family", "package_type"]], on="candidate_id")
    pe, re_ = perf_effect(hires), retention_effect(hires)
    return dict(
        cand=cand, hires=hires, panel=panel, pe=pe, re_=re_,
        acc_by=cand.groupby("negotiated").accepted.mean() * 100,
        stay_by=hires.groupby("negotiated").stay_3y.mean() * 100,
        perf_by=hires.groupby("negotiated").perf_y1.mean(),
        cur_type=classify(pe["adj"], re_["adj"], strength),
        acc_eff=acceptance_effects(cand),
        # 사이드바 다운로드 파일도 미리 만들어 둔다 (매번 CSV 변환하지 않도록)
        cand_csv=cand.to_csv(index=False).encode("utf-8-sig"),
        panel_csv=panel.to_csv(index=False).encode("utf-8-sig"),
    )


@st.cache_resource(max_entries=MAX_VIEWS, show_spinner=False)
def _acc_model(key: tuple):
    """처우안 시뮬레이터용 수락 예측 모형 (조건별 1회 학습 후 재사용)"""
    return acceptance_model(compute_view(key)["cand"])


@st.cache_data(max_entries=512, show_spinner=False)
def predict_accept(key: tuple, rows: tuple) -> np.ndarray:
    """수락 확률(%) 예측 — rows: (negotiated, raise_pct, job_family, career_years, interview_score, package_type, initial_offer) 튜플들"""
    cols = ["negotiated", "raise_pct", "job_family", "career_years", "interview_score", "package_type", "initial_offer"]
    return np.asarray(_acc_model(key).predict(pd.DataFrame(list(rows), columns=cols))) * 100

