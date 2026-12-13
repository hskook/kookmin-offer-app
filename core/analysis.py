"""core/analysis.py — 통계 분석(계획서 4.1~4.3)·판정 규칙·결과 유형(표 6-1)"""
import numpy as np
import statsmodels.formula.api as smf

from core.config import MIN_PERF, MIN_RET, T  # noqa: F401


def controls(df):
    t = ["career_years", "interview_score"]
    return t + (["C(job_family)"] if df.job_family.nunique() > 1 else [])


def _sim_effect(res, X1df, X0df, logit=True, draws=1000):
    """평균 효과(X1 − X0)와 95% 범위 — 계수 불확실성을 1,000번 뽑아 계산 (로지스틱: 확률 %p, 선형: 원 단위)"""
    from patsy import build_design_matrices
    di = getattr(res.model.data, "design_info", None) or getattr(res.model.data, "model_spec")   # statsmodels 버전별 이름 차이
    X1 = np.asarray(build_design_matrices([di], X1df)[0]); X0 = np.asarray(build_design_matrices([di], X0df)[0])
    f = (lambda z: 1 / (1 + np.exp(-z))) if logit else (lambda z: z)
    b = res.params.values
    est = (f(X1 @ b) - f(X0 @ b)).mean()
    B = np.random.default_rng(0).multivariate_normal(b, res.cov_params().values, draws)
    sims = (f(X1 @ B.T) - f(X0 @ B.T)).mean(axis=0)
    k = 100 if logit else 1
    return est * k, np.percentile(sims, 2.5) * k, np.percentile(sims, 97.5) * k


def perf_effect(h):
    out = {}
    for k, rhs in [("naive", ["negotiated"]), ("adj", ["negotiated"] + controls(h))]:
        r = smf.ols("perf_y1 ~ " + " + ".join(rhs), data=h).fit()
        lo, hi = r.conf_int().loc["negotiated"]
        out[k] = dict(est=r.params["negotiated"], lo=lo, hi=hi, p=r.pvalues["negotiated"])
    return out


def retention_effect(h):
    """3년 잔존율 차이(%p) — 협상자 기준 효과: 협상자들이 협상하지 않았다면 대비 (검증 정답과 같은 기준)"""
    out = {}
    hn = h[h.negotiated == 1]
    for k, rhs in [("naive", ["negotiated"]), ("adj", ["negotiated"] + controls(h))]:
        r = smf.logit("stay_3y ~ " + " + ".join(rhs), data=h).fit(disp=0)
        est, lo, hi = _sim_effect(r, hn.assign(negotiated=1), hn.assign(negotiated=0))
        out[k] = dict(est=est, lo=lo, hi=hi, p=r.pvalues["negotiated"])
    return out


def acceptance_model(c):
    """처우안 시뮬레이터용 예측 모형 (전체 후보자)"""
    rhs = ["negotiated", "C(raise_pct)"] + (["C(package_type)"] if c.package_type.nunique() > 1 else []) + controls(c) + ["initial_offer"]
    return smf.logit("accepted ~ " + " + ".join(rhs), data=c).fit(disp=0)


def acceptance_effects(c):
    """오퍼 수락 분석 (계획서 4.1) — 조건 맞춘(경력·직무·면접점수·1차 처우안) 기준 수락률 차이(%p)
    · 인상률 효과: 협상자 집단만 따로 분석 (+5·+10·+15% vs +0%)
    · 협상 여부·패키지 효과: 전체 후보자 (협상 여부는 인상 0% 기준 비교)"""
    rows = []
    pk = c.package_type.nunique() > 1
    pkg_term = ["C(package_type, Treatment('기본급 중심형'))"] if pk and "기본급 중심형" in set(c.package_type) else []
    neg = c[c.negotiated == 1]
    if neg.raise_pct.nunique() > 1:
        r = smf.logit("accepted ~ " + " + ".join(["C(raise_pct)"] + pkg_term + controls(neg) + ["initial_offer"]), data=neg).fit(disp=0)
        for rv in sorted(v for v in neg.raise_pct.unique() if v > 0):
            est, lo, hi = _sim_effect(r, neg.assign(raise_pct=rv), neg.assign(raise_pct=0))
            rows.append(dict(key=f"raise{rv}", label=f"📶 인상 +{rv}% (vs +0%)", est=est, lo=lo, hi=hi,
                             p=r.pvalues.get(f"C(raise_pct)[T.{rv}]", np.nan), group="인상률 (협상자)"))
    r = smf.logit("accepted ~ " + " + ".join(["negotiated", "C(raise_pct)"] + pkg_term + controls(c) + ["initial_offer"]), data=c).fit(disp=0)
    est, lo, hi = _sim_effect(r, c.assign(negotiated=1, raise_pct=0), c.assign(negotiated=0, raise_pct=0))
    rows.insert(0, dict(key="neg", label="💬 협상 요청 (인상 0% 기준)", est=est, lo=lo, hi=hi, p=r.pvalues["negotiated"], group="협상 여부"))
    for pkn, ic in [("사이닝 포함형", "🎁 사이닝형"), ("성과급 중심형", "📈 성과급형")]:
        if pkg_term and pkn in set(c.package_type):
            est, lo, hi = _sim_effect(r, c.assign(package_type=pkn), c.assign(package_type="기본급 중심형"))
            rows.append(dict(key=f"pkg_{pkn}", label=f"{ic} (vs 고정급형)", est=est, lo=lo, hi=hi,
                             p=r.pvalues.get(f"C(package_type, Treatment('기본급 중심형'))[T.{pkn}]", np.nan), group="패키지"))
    return rows


def judge(e, small):
    """→ (상태, 아이콘, 문구)"""
    if e["p"] >= 0.05 or abs(e["est"]) < small:
        return "neutral", "➖", "차이 없음"
    return ("up", "🔺", "협상자 높음") if e["est"] > 0 else ("down", "🔻", "협상자 낮음")


def classify(pe, re_, strength):
    """결과 유형 판정 (계획서 표 6-1 + 보완 유형 5)
    유형 5는 표 6-1에 없는 '협상자 성과가 유의하게 낮은' 경우 — 유형 1(협상 페널티 폐지)로 잘못 분류되지 않도록 분리"""
    perf_hi = pe["p"] < 0.05 and pe["est"] >= MIN_PERF
    perf_lo = pe["p"] < 0.05 and pe["est"] <= -MIN_PERF
    ret_lo = re_["p"] < 0.05 and re_["est"] <= -MIN_RET
    if perf_lo:
        return 5
    if perf_hi and (ret_lo or (strength == "높음" and re_["est"] < 0)):
        return 2
    if perf_hi:
        return 3
    if ret_lo:
        return 4
    return 1


# ── 결과 유형별 실행 규칙 (계획서 표 6-1)
TYPES = {
    1: dict(icon="🟰", name="유형 1 · 영향 없음형", cond="성과 차이 없음 · 잔존 차이 없음",
            msg="'협상하면 일찍 나간다'는 통념 근거 없음",
            acts=[("🎯 TA", "협상 페널티 폐지", "협상 요청만으로 탈락·방어 대응 금지, 밴드 상한 내 협상"),
                  ("🤝 HRBP", "역량 기준 온보딩", "협상 여부 무관, 핵심 직군·면접 상위자 90일 집중 관리")]),
    2: dict(icon="⚡", name="유형 2 · 고성과-고이탈형", cond="성과 높음 · 잔존 낮음 (또는 경쟁사 압력 높음)",
            msg="역량은 우수, 외부 유혹에 민감한 핵심 인재",
            acts=[("💰 C&B", "근속 조건부 패키지", "기본급 인상 대신 1~2년 Clawback 사이닝·장기 인센티브"),
                  ("🎯 TA → 🤝 HRBP", "리스크 태깅 인계", "경쟁사 진행 정황 있는 입사자 집중관리 이관"),
                  ("🤝 HRBP", "30·60·90일 1:1", "체크인 미팅 우선 배정")]),
    3: dict(icon="🚀", name="유형 3 · 고성과-고근속형", cond="성과 높음 · 잔존 동일/높음",
            msg="협상이 몰입으로 이어지는 고가치 인재",
            acts=[("🎯 TA · 💰 C&B", "인상 즉시 승인", "면접 4.0↑ 협상 요청 시 효과 확인 구간(📨 오퍼·처우 탭) 인상을 바로 적용"),
                  ("📑 전결", "구간별 전결 한도 명문화", "직무·면접점수 구간별 인상 한도로 오퍼 지연 방지")]),
    4: dict(icon="🛑", name="유형 4 · 저효율-고이탈형", cond="성과 차이 없음 · 잔존 낮음",
            msg="추가 보상 대비 성과 기여 없고 이탈 비용만 큼",
            acts=[("🎯 TA · 💰 C&B", "1차 처우안 고수", "무리한 인상 요구 미수용 (Walk-away)"),
                  ("🎯 TA", "차순위 후보 병행", "Backup Pool 파이프라인 즉시 가동")]),
    5: dict(icon="📉", name="유형 5 · 협상자 저성과형", cond="협상자의 성과가 확실히 낮음",
            msg="협상 요청이 역량 신호가 아님 — 처우보다 역량 검증 우선",
            acts=[("🎯 TA", "역량 검증 강화", "협상 요청 후보자는 레퍼런스·과제 검증 후 처우 확정"),
                  ("🎯 TA · 💰 C&B", "인상 한도 보수적 운영", "인상 즉시 승인 미적용, 1차 처우안 기준으로 협상"),
                  ("🤝 HRBP", "성과 조기 점검", "입사 6개월 시점 성과 체크·코칭")]),
}


def val_row(ctx):
    """현재 압력·표본 규모에 가장 가까운 반복 검증 결과 (🅐 시나리오 · 조건 맞춘 비교) — 의사결정 요약의 신뢰도 배지용 · 없으면 None"""
    v = ctx.val_all
    if v is None:
        return None
    size = v.sample_size.iloc[(v.sample_size - len(ctx.cand)).abs().argmin()]
    r = v[(v.sample_size == size) & (v.scenario == "A") & (v.pressure == ctx.strength) & (v.method == T["adj"])]
    return r.iloc[0] if len(r) else None


def conf_level(x, good, ok, higher_is_better):
    """반복 검증 지표 → 신뢰도 배지 (high/mid/low) · 값이 없으면 mid"""
    if x is None:
        return "mid"
    if higher_is_better:
        return "high" if x >= good else "mid" if x >= ok else "low"
    return "high" if x <= good else "mid" if x <= ok else "low"
