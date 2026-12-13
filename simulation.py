"""
simulation.py — 경력직 처우 협상 합성 데이터 생성 & 반복 검증
================================================================
계획서 [표 3-1]·[표 4]의 가정으로 ATS(후보자)·HRIS(입사자 연차) 합성 데이터를 만들고,
계획서 4.4의 반복(몬테카를로) 검증 결과까지 CSV로 저장한다. 대시보드는 이 CSV만 읽는다.

실행
    python simulation.py                 # 기본: 후보자 1,000명 × 시나리오 3 × 경쟁사 압력 3, 검증 200회
    python simulation.py --n 1000 --reps 200 --seed 2026 --out data

출력 (data/)
    ats_candidates.csv       후보자 1명 = 1행 (ATS 관측 정보)            → 대시보드 투입
    hris_yearly.csv          입사자 1명의 특정 연차 = 1행 (HRIS 관측 정보) → 대시보드 투입
    validation_summary.csv   조건별 잘못된 경보율·효과 포착률·착시 크기    → 대시보드 투입
    data_check.csv           생성 가정(기댓값) vs 실제 생성 값 대조표       → 대시보드 투입
    latent_competing_offer.csv  경쟁사 오퍼 보유 여부 (생성 전용·미관측)   → 분석·대시보드 미사용
"""
from __future__ import annotations

import argparse
import time
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

# ════════════════════════════════════════════════════════════════════
# 1. 생성 가정 (계획서 [표 3-1], [표 4])
# ════════════════════════════════════════════════════════════════════
JOBS, JOB_P = ["개발", "영업", "기획/지원"], [0.4, 0.3, 0.3]
JOB_BASE = {"개발": 6000, "영업": 5500, "기획/지원": 5000}          # 경력 2년 기준 첫해 목표보상, 만원
PACKAGES = ["기본급 중심형", "성과급 중심형", "사이닝 포함형"]
PKG_ACC = {"기본급 중심형": 0.0, "성과급 중심형": -0.03, "사이닝 포함형": 0.03}
PKG_MIX = {"기본급 중심형": (0.90, 0.10, 0.00),                     # 기본연봉 / 목표 성과급 / 일회성 사이닝
           "성과급 중심형": (0.75, 0.25, 0.00),
           "사이닝 포함형": (0.80, 0.10, 0.10)}
PRESSURE = {  # 경쟁사 오퍼(미관측) 영향력: 협상확률 가산 / 수락확률 차감 / 연간 퇴사확률 가산
    "낮음": dict(neg=0.10, acc=-0.05, quit=0.02),
    "보통": dict(neg=0.25, acc=-0.10, quit=0.06),
    "높음": dict(neg=0.40, acc=-0.20, quit=0.12),
}
SCENARIOS = {  # 협상의 '참' 효과 (수락 / 1년차 성과 / 연간 퇴사)
    "A": dict(name="협상 영향 없음", acc=0.0, perf=0.0, quit=0.0),
    "B": dict(name="협상자 성과↑·조기 이탈↑", acc=0.03, perf=0.20, quit=0.04),
    "C": dict(name="협상자 성과↑·장기 근속↑", acc=0.03, perf=0.20, quit=-0.03),
}
P_COMPETING, BASE_NEG, BASE_ACC, BASE_QUIT = 0.30, 0.40, 0.65, 0.12
RAISE_OPTIONS = [0, 5, 10, 15]

# 데이터 사전 (컬럼 → 실무 용어). 대시보드도 이 정의를 따른다.
DATA_DICT = {
    "ats_candidates": {
        "scenario": "검증 시나리오 (A/B/C)",
        "pressure": "경쟁사 오퍼 압력 (낮음/보통/높음)",
        "candidate_id": "후보자 ID",
        "job_family": "직무 (개발/영업/기획/지원)",
        "career_years": "경력 연수 (2~15년)",
        "interview_score": "면접점수 (1~5점)",
        "negotiated": "처우 협상 요청 (1=협상자, 0=비협상자)",
        "raise_pct": "처우 인상률 (%, 비협상자 0)",
        "initial_offer": "1차 처우안 · 첫해 목표보상 (만원)",
        "final_offer": "최종 처우안 · 첫해 목표보상 (만원)",
        "package_type": "처우 패키지 (기본급/성과급/사이닝)",
        "base_salary": "최종안 기본연봉 (만원)",
        "target_bonus": "최종안 목표 성과급 (만원)",
        "signing_bonus": "최종안 사이닝 보너스 (만원, 1회)",
        "accepted": "오퍼 수락 (1=수락·입사, 0=거절)",
    },
    "hris_yearly": {
        "scenario": "검증 시나리오", "pressure": "경쟁사 오퍼 압력", "candidate_id": "후보자 ID",
        "year": "연차 (1~3)", "perf_score": "연차 평가점수 (1~5점)",
        "left_company": "해당 연차 말 퇴사 (1=퇴사, 0=재직)",
    },
}


# ════════════════════════════════════════════════════════════════════
# 2. 데이터 생성
# ════════════════════════════════════════════════════════════════════
def simulate(n: int, scenario: str, pressure: str, seed: int):
    """→ (ats, hris, latent) 세 개의 DataFrame"""
    rng = np.random.default_rng(seed)
    pr, sc = PRESSURE[pressure], SCENARIOS[scenario]

    job = rng.choice(JOBS, n, p=JOB_P)
    career = rng.integers(2, 16, n)
    interview = np.clip(rng.normal(3, 0.7, n), 1, 5).round(2)
    competing = (rng.random(n) < P_COMPETING).astype(int)                       # 미관측

    p_neg = np.clip(BASE_NEG + competing * pr["neg"] + (interview - 3) * 0.05, 0.01, 0.99)
    negotiated = (rng.random(n) < p_neg).astype(int)
    raise_pct = np.where(negotiated == 1, rng.choice(RAISE_OPTIONS, n), 0)

    initial = (np.vectorize(JOB_BASE.get)(job) + 200 * (career - 2)) * rng.uniform(0.9, 1.1, n)
    final = initial * (1 + raise_pct / 100)
    package = rng.choice(PACKAGES, n)
    mix = np.array([PKG_MIX[p] for p in package])

    p_acc = np.clip(BASE_ACC + raise_pct / 5 * 0.05 + np.vectorize(PKG_ACC.get)(package)
                    + competing * pr["acc"] + negotiated * sc["acc"], 0.10, 0.95)
    accepted = (rng.random(n) < p_acc).astype(int)

    cid = np.array([f"C{i:05d}" for i in range(1, n + 1)])
    ats = pd.DataFrame({
        "scenario": scenario, "pressure": pressure, "candidate_id": cid, "job_family": job,
        "career_years": career, "interview_score": interview, "negotiated": negotiated,
        "raise_pct": raise_pct, "initial_offer": initial.round(0).astype(int), "final_offer": final.round(0).astype(int),
        "package_type": package, "base_salary": (final * mix[:, 0]).round(0).astype(int),
        "target_bonus": (final * mix[:, 1]).round(0).astype(int), "signing_bonus": (final * mix[:, 2]).round(0).astype(int),
        "accepted": accepted,
    })
    latent = pd.DataFrame({"scenario": scenario, "pressure": pressure, "candidate_id": cid, "competing_offer": competing})

    # ── HRIS: 성과평가 → 연말 퇴사 결정 → 재직자만 다음 연차 기록
    hi = np.where(accepted == 1)[0]
    m = len(hi)
    perf = np.clip(3 + 0.3 * (interview[hi] - 3) + rng.normal(0, 0.5, m) + negotiated[hi] * sc["perf"], 1, 5)
    q = np.clip(BASE_QUIT + competing[hi] * pr["quit"] + negotiated[hi] * sc["quit"], 0, 1)
    alive, rows = np.ones(m, bool), []
    for yr in (1, 2, 3):
        if yr > 1:
            perf = np.clip(perf + rng.normal(0, 0.3, m), 1, 5)
        left = (rng.random(m) < q) & alive
        idx = np.where(alive)[0]
        rows.append(pd.DataFrame({"scenario": scenario, "pressure": pressure, "candidate_id": cid[hi][idx],
                                  "year": yr, "perf_score": perf[idx].round(2), "left_company": left[idx].astype(int)}))
        alive &= ~left
    hris = pd.concat(rows, ignore_index=True)
    return ats, hris, latent


def hire_table(ats: pd.DataFrame, hris: pd.DataFrame) -> pd.DataFrame:
    """입사자 1명 = 1행: 1년차 평가점수, 퇴사 연차(0=3년 재직), 3년 잔존 여부"""
    keys = ["scenario", "pressure", "candidate_id"]
    p1 = hris[hris.year == 1][keys + ["perf_score"]].rename(columns={"perf_score": "perf_y1"})
    lq = hris[hris.left_company == 1][keys + ["year"]].rename(columns={"year": "left_year"})
    h = ats[ats.accepted == 1].merge(p1, on=keys).merge(lq, on=keys, how="left")
    h["left_year"] = h.left_year.fillna(0).astype(int)
    h["stay_3y"] = (h.left_year == 0).astype(int)
    return h


# ════════════════════════════════════════════════════════════════════
# 3. 반복 검증 (계획서 4.4) — 경쟁사 오퍼는 모형에 넣지 않는다
# ════════════════════════════════════════════════════════════════════
def _design(h: pd.DataFrame, adjusted: bool) -> np.ndarray:
    cols = [np.ones(len(h)), h.negotiated.values]
    if adjusted:
        cols += [h.career_years.values, h.interview_score.values,
                 (h.job_family.values == "영업"), (h.job_family.values == "기획/지원")]
    return np.column_stack(cols).astype(float)


def _acc_design(c: pd.DataFrame, with_neg: bool) -> np.ndarray:
    """수락 모형 설계행렬: [상수, (협상), 인상 +5/+10/+15, 성과급형, 사이닝형, 경력, 면접, 영업, 기획/지원, 1차 처우안(천만원)]"""
    cols = [np.ones(len(c))] + ([c.negotiated.values] if with_neg else [])
    cols += [(c.raise_pct.values == r) for r in (5, 10, 15)]
    cols += [(c.package_type.values == "성과급 중심형"), (c.package_type.values == "사이닝 포함형")]
    cols += [c.career_years.values, c.interview_score.values, (c.job_family.values == "영업"), (c.job_family.values == "기획/지원"),
             c.initial_offer.values / 1000]
    return np.column_stack(cols).astype(float)


def _ame(res, X, col_set: dict) -> float:
    """설계행렬 X 에서 col_set 의 열 값을 바꿨을 때의 평균 확률 차이(%p) — col_set = {열: (처리값, 기준값)}"""
    X1, X0 = X.copy(), X.copy()
    for j, (v1, v0) in col_set.items():
        X1[:, j], X0[:, j] = v1, v0
    return (res.predict(X1) - res.predict(X0)).mean() * 100


def validate(reps: int, n: int, seed: int) -> pd.DataFrame:
    """반복 검증 (계획서 4.4) — 경쟁사 오퍼는 어떤 모형에도 넣지 않는다
    · 성과: 1년차 평가 선형회귀 · 잔존: 3년 잔존 로지스틱, 효과 = 협상자 기준(정답과 같은 기준)
    · 수락: 협상 여부(인상 0% 기준)·인상률(협상자만)·패키지 효과의 경보율/포착률/편향 (표 5 '계수 회복률')"""
    recs = []
    for sk, sc in SCENARIOS.items():
        for pk, pr in PRESSURE.items():
            print(f"PROGRESS 반복 검증 · 오퍼 {n:,}명 · 시나리오 {sk} · 압력 {pk}", flush=True)
            for b in range(reps):
                ats, hris, latent = simulate(n, sk, pk, seed + 10_000 * b + 7)
                h = hire_table(ats, hris).merge(latent, on=["scenario", "pressure", "candidate_id"])
                neg_mask = h.negotiated.values == 1
                hn = h[neg_mask]
                q0 = BASE_QUIT + hn.competing_offer.values * pr["quit"]
                # 정답: 연간 퇴사 효과(sc['quit'])를 3년 잔존율 차이로 환산한 협상자 기준 값(%p)
                true_ret = np.mean((1 - q0 - sc["quit"]) ** 3 - (1 - q0) ** 3) * 100
                # ── 수락 모형 (회차당 1회, 두 방법 공통)
                try:
                    Xa = _acc_design(ats, True)
                    la = sm.Logit(ats.accepted.values, Xa).fit(disp=0)
                    acc_neg = _ame(la, Xa, {1: (1, 0), 2: (0, 0), 3: (0, 0), 4: (0, 0)})
                    an = ats[ats.negotiated == 1]
                    Xn = _acc_design(an, False)
                    ln = sm.Logit(an.accepted.values, Xn).fit(disp=0)
                    acc_r15 = _ame(ln, Xn, {1: (0, 0), 2: (0, 0), 3: (1, 0)})
                    true_r15 = np.mean(np.clip(BASE_ACC + 0.15 + np.vectorize(PKG_ACC.get)(an.package_type.values)
                                               + latent.set_index("candidate_id").loc[an.candidate_id, "competing_offer"].values * pr["acc"]
                                               + sc["acc"], 0.10, 0.95)
                                       - np.clip(BASE_ACC + np.vectorize(PKG_ACC.get)(an.package_type.values)
                                                 + latent.set_index("candidate_id").loc[an.candidate_id, "competing_offer"].values * pr["acc"]
                                                 + sc["acc"], 0.10, 0.95)) * 100
                    acc = dict(acc_neg_est=acc_neg, acc_neg_p=la.pvalues[1], acc_neg_true=sc["acc"] * 100,
                               acc_r15_est=acc_r15, acc_r15_p=ln.pvalues[3], acc_r15_true=true_r15, acc_r15_coef=ln.params[3],
                               acc_sign_p=la.pvalues[6], acc_sign_coef=la.params[6], acc_perf_p=la.pvalues[5], acc_perf_coef=la.params[5])
                except Exception:          # 드물게 수렴 실패한 회차는 수락 지표만 결측 처리
                    acc = {}
                for adj in (False, True):
                    X = _design(h, adj)
                    ols = sm.OLS(h.perf_y1.values, X).fit()
                    lg = sm.Logit(h.stay_3y.values, X).fit(disp=0)
                    Xn_ = X[neg_mask]
                    X1, X0 = Xn_.copy(), Xn_.copy()
                    X1[:, 1], X0[:, 1] = 1, 0
                    recs.append(dict(scenario=sk, pressure=pk, method="조건 맞춘 비교" if adj else "단순 평균 비교",
                                     perf_est=ols.params[1], perf_p=ols.pvalues[1], perf_true=sc["perf"],
                                     ret_est=(lg.predict(X1) - lg.predict(X0)).mean() * 100, ret_p=lg.pvalues[1],
                                     ret_true=true_ret, **acc))
    mc = pd.DataFrame(recs)

    def agg(g):
        null_p, null_r = g.perf_true.iloc[0] == 0, abs(g.ret_true).max() < 1e-12
        sp, sr = g.perf_p < 0.05, g.ret_p < 0.05
        a = g.dropna(subset=["acc_neg_p"]) if "acc_neg_p" in g else g.iloc[0:0]
        null_a = (a.acc_neg_true.abs() < 1e-12).all() if len(a) else True
        sa = a.acc_neg_p < 0.05 if len(a) else pd.Series(dtype=bool)
        return pd.Series({
            "perf_alarm_pct": (sp.mean() if null_p else (sp & (g.perf_est > 0)).mean()) * 100,
            "perf_bias": (g.perf_est - g.perf_true).mean(),
            "ret_alarm_pct": (sr.mean() if null_r else (sr & (np.sign(g.ret_est) == np.sign(g.ret_true))).mean()) * 100,
            "ret_true_pp": g.ret_true.mean(), "ret_est_pp": g.ret_est.mean(), "ret_bias_pp": (g.ret_est - g.ret_true).mean(),
            # 수락: 협상 여부 효과는 A=잘못된 경보율, B·C=포착률(방향 일치) / 인상률·패키지는 포착률(가정한 방향)
            "acc_neg_alarm_pct": (sa.mean() if null_a else (sa & (a.acc_neg_est > 0)).mean()) * 100 if len(a) else np.nan,
            "acc_neg_true_pp": a.acc_neg_true.mean() if len(a) else np.nan,
            "acc_neg_est_pp": a.acc_neg_est.mean() if len(a) else np.nan,
            "acc_raise_power_pct": ((a.acc_r15_p < 0.05) & (a.acc_r15_coef > 0)).mean() * 100 if len(a) else np.nan,
            "acc_raise_bias_pp": (a.acc_r15_est - a.acc_r15_true).mean() if len(a) else np.nan,
            "acc_sign_power_pct": ((a.acc_sign_p < 0.05) & (a.acc_sign_coef > 0)).mean() * 100 if len(a) else np.nan,
            "acc_perfpkg_power_pct": ((a.acc_perf_p < 0.05) & (a.acc_perf_coef < 0)).mean() * 100 if len(a) else np.nan,
        })
    out = mc.groupby(["scenario", "pressure", "method"], sort=False).apply(agg, include_groups=False).reset_index()
    out.insert(0, "sample_size", n)
    out["reps"] = reps
    return out


def data_check(ats: pd.DataFrame, hris: pd.DataFrame, latent: pd.DataFrame) -> pd.DataFrame:
    """생성 가정(기댓값) vs 실제 생성된 값 대조표 (계획서 7장 '원자료에서 재계산해 대조')
    기댓값 = 각 사람에게 적용된 확률·평균 공식(표 3-1)을 그대로 평균낸 값 · z = (실제 − 기댓값) / 표준오차"""
    rows = []
    keys = ["scenario", "pressure", "candidate_id"]
    for (sk, pk), a in ats.groupby(["scenario", "pressure"], sort=False):
        pr, sc = PRESSURE[pk], SCENARIOS[sk]
        a = a.merge(latent, on=keys)
        ext, neg, intv = a.competing_offer.values, a.negotiated.values, a.interview_score.values
        p_neg = np.clip(BASE_NEG + ext * pr["neg"] + (intv - 3) * 0.05, 0.01, 0.99)
        p_acc = np.clip(BASE_ACC + a.raise_pct.values / 5 * 0.05 + np.vectorize(PKG_ACC.get)(a.package_type.values)
                        + ext * pr["acc"] + neg * sc["acc"], 0.10, 0.95)
        h = hire_table(a.drop(columns="competing_offer"), hris[(hris.scenario == sk) & (hris.pressure == pk)]).merge(latent, on=keys)
        q = np.clip(BASE_QUIT + h.competing_offer.values * pr["quit"] + h.negotiated.values * sc["quit"], 0, 1)
        perf_exp = 3 + 0.3 * (h.interview_score.values - 3) + h.negotiated.values * sc["perf"]
        y1 = hris[(hris.scenario == sk) & (hris.pressure == pk) & (hris.year == 1)]

        def add(metric, unit, exp_v, obs_v, se, n):
            rows.append(dict(scenario=sk, pressure=pk, metric=metric, unit=unit, expected=exp_v, observed=obs_v,
                             diff=obs_v - exp_v, z=(obs_v - exp_v) / se if se > 0 else 0.0, n=n))
        N, H = len(a), len(h)
        add("경쟁사 오퍼 보유율 (미관측)", "%", P_COMPETING * 100, ext.mean() * 100, np.sqrt(P_COMPETING * (1 - P_COMPETING) / N) * 100, N)
        add("처우 협상 요청률", "%", p_neg.mean() * 100, neg.mean() * 100, np.sqrt((p_neg * (1 - p_neg)).sum()) / N * 100, N)
        add("오퍼 수락률", "%", p_acc.mean() * 100, a.accepted.mean() * 100, np.sqrt((p_acc * (1 - p_acc)).sum()) / N * 100, N)
        add("1년차 평가 평균", "점", perf_exp.mean(), h.perf_y1.mean(), 0.5 / np.sqrt(H), H)
        add("1년차 퇴사율", "%", q.mean() * 100, y1.left_company.mean() * 100, np.sqrt((q * (1 - q)).sum()) / H * 100, H)
        s3 = (1 - q) ** 3
        add("3년 잔존율", "%", s3.mean() * 100, h.stay_3y.mean() * 100, np.sqrt((s3 * (1 - s3)).sum()) / H * 100, H)
    return pd.DataFrame(rows)


# ════════════════════════════════════════════════════════════════════
# 4. 실행
# ════════════════════════════════════════════════════════════════════
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=1000, help="조건별 오퍼 대상 후보자 수")
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--reps", type=int, default=200, help="반복 검증 횟수 (0이면 생략, 계획서 4.4: 200회)")
    ap.add_argument("--sizes", type=str, default="500,1000,2000", help="검정력 점검용 연간 오퍼 규모 목록")
    ap.add_argument("--out", type=str, default="data")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    print("PROGRESS ATS·HRIS 합성 데이터 생성 중", flush=True)
    ats_l, hris_l, lat_l = [], [], []
    for i, sk in enumerate(SCENARIOS):
        for j, pk in enumerate(PRESSURE):
            ats, hris, lat = simulate(a.n, sk, pk, a.seed)   # 같은 시드 → 조건 간 후보자 특성 동일, 가정만 다름
            ats_l.append(ats); hris_l.append(hris); lat_l.append(lat)
    ats, hris, lat = (pd.concat(x, ignore_index=True) for x in (ats_l, hris_l, lat_l))
    ats.to_csv(out / "ats_candidates.csv", index=False, encoding="utf-8-sig")
    hris.to_csv(out / "hris_yearly.csv", index=False, encoding="utf-8-sig")
    lat.to_csv(out / "latent_competing_offer.csv", index=False, encoding="utf-8-sig")
    print(f"[OK] ats_candidates.csv {len(ats):,}행 · hris_yearly.csv {len(hris):,}행 · latent {len(lat):,}행")
    dc = data_check(ats, hris, lat)
    dc.to_csv(out / "data_check.csv", index=False, encoding="utf-8-sig")
    print(f"[OK] data_check.csv {len(dc)}행 (생성 가정 vs 실제 값)")

    if a.reps > 0:
        t = time.time()
        val = pd.concat([validate(a.reps, int(s), a.seed) for s in a.sizes.split(",")], ignore_index=True)
        val.to_csv(out / "validation_summary.csv", index=False, encoding="utf-8-sig")
        print(f"[OK] validation_summary.csv {len(val)}행 ({time.time() - t:.0f}초)")

    pd.set_option("display.width", 220, "display.max_columns", 30)
    print("\n[ats_candidates] head(5)\n", ats.head(5).to_string(index=False))
    print("\n[hris_yearly] head(5)\n", hris.head(5).to_string(index=False))


if __name__ == "__main__":
    main()
