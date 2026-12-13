"""core/context.py — 메인(dashboard.py)이 만들어 각 탭 render(ctx) 에 넘기는 공용 데이터 묶음"""
from dataclasses import dataclass
from typing import Optional

import pandas as pd


@dataclass
class Context:
    # 원본 (simulation.py 출력 CSV 전체)
    ats_all: pd.DataFrame                 # data/ats_candidates.csv
    hris_all: pd.DataFrame                # data/hris_yearly.csv
    val_all: Optional[pd.DataFrame]       # data/validation_summary.csv (없으면 None)
    # 사이드바 선택값
    scen: str                             # 검증 시나리오 A/B/C
    strength: str                         # 경쟁사 오퍼 압력 낮음/보통/높음
    jobs_sel: list
    pkgs_sel: list
    # 선택 조건이 적용된 데이터
    cand: pd.DataFrame                    # 후보자(ATS)
    hires: pd.DataFrame                   # 입사자 1명 = 1행 (perf_y1, left_year, stay_3y)
    panel: pd.DataFrame                   # 입사자 연차(HRIS) + 협상 여부·직무·패키지
    # 공통 분석 결과
    pe: dict                              # 1년차 평가 차이 (naive / adj)
    re_: dict                             # 3년 잔존율 차이 (naive / adj)
    acc_by: pd.Series                     # 협상 여부별 오퍼 수락률(%)
    stay_by: pd.Series                    # 협상 여부별 3년 잔존율(%)
    perf_by: pd.Series                    # 협상 여부별 1년차 평가
    cur_type: int                         # 결과 유형 1~5 (계획서 표 6-1 + 보완 유형 5)
    acc_eff: list                         # 동일 스펙 기준 수락률 차이 (협상 여부·인상률·패키지)
    dcheck: Optional[pd.DataFrame] = None # data/data_check.csv (생성 가정 vs 실제 값, 없으면 None)
    key: tuple = ()                       # 캐시 열쇠 (시나리오·압력·직무·패키지) — core/cache.py
