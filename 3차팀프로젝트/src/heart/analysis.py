"""기술통계 · 타입 구분 · 질환군 비교.

과제 단계와의 대응
- ② dtype·값 범위·단위 대조     : `dtype_comparison()`
- ③ describe/value_counts 해석  : `describe_continuous()`, `value_count_table()`, `explore()`
- ④ int64로 저장된 범주형 구분   : `type_summary()`, `to_typed()`
- (근거 보강) 질환군 비교        : `compare_continuous()`, `category_rates()`, `spearman_with()`

검정 선택 근거 (README '알고리즘 선택'에 비교표)
- 연속형: Mann-Whitney U. chol·oldpeak이 치우쳐 있어 정규성을 가정하는 t-검정보다 안전
- 범주형: 카이제곱 독립성 검정. 기대빈도 < 5 칸이 있으면 `가정 위반` 표시,
  2×2 표는 Fisher 정확검정 p값을 함께 제공
"""
from __future__ import annotations

import pandas as pd
from scipy import stats

from . import config


def _require(df: pd.DataFrame, cols) -> None:
    missing = [c for c in cols if c not in df.columns]
    if missing:
        raise KeyError(f"DataFrame에 없는 컬럼: {missing}")


def _require_target(df: pd.DataFrame, target: str) -> None:
    _require(df, [target])
    groups = set(df[target].dropna().unique().tolist())
    if not groups <= {0, 1}:
        raise ValueError(f"{target}는 0/1이어야 합니다: {sorted(groups)}")
    if len(groups) < 2:
        raise ValueError(f"{target}에 한 집단만 있어 비교할 수 없습니다.")


# ---------------------------------------------------------------------------
# 탐색 (팀 공통 함수)
# ---------------------------------------------------------------------------
def explore(df: pd.DataFrame, cols, max_unique: int = 10) -> str:
    """변수별 dtype·결측·범위·describe·value_counts를 한 번에 문자열로 만듭니다.

    노트북에서는 `print(explore(df, cols))`로 씁니다.
    """
    _require(df, cols)
    out = []
    for col in cols:
        s = df[col]
        out.append("=" * 60)
        out.append(f"[{col}] {config.VAR_LABELS.get(col, '')}  dtype={s.dtype}  "
                   f"결측={s.isna().sum()}  고유값={s.nunique()}  범위=({s.min()} ~ {s.max()})")
        out.append("-" * 60)
        out.append(s.describe().to_string())
        if s.nunique() <= max_unique:
            out.append("-" * 60)
            out.append("value_counts (결측 포함):")
            out.append(s.value_counts(dropna=False).sort_index().to_string())
    out.append("=" * 60)
    return "\n".join(out)


def missing_summary(df: pd.DataFrame) -> pd.DataFrame:
    na = df.isna().sum()
    return pd.DataFrame({"결측수": na, "결측비율(%)": (na / len(df) * 100).round(1)})[na > 0]


def dtype_comparison(df_raw: pd.DataFrame, df: pd.DataFrame) -> pd.DataFrame:
    """원본 vs 정제본 dtype, 결측, 고유값 수."""
    cols = config.COLUMNS
    _require(df_raw, cols)
    _require(df, cols)
    return pd.DataFrame({
        "원본 dtype": df_raw[cols].dtypes.astype(str),
        "정제 dtype": df[cols].dtypes.astype(str),
        "결측수": df[cols].isna().sum(),
        "고유값수": df[cols].nunique(),
    })


def describe_continuous(df: pd.DataFrame, cols=config.CONTINUOUS) -> pd.DataFrame:
    _require(df, cols)
    desc = df[cols].describe().T
    desc["skew"] = df[cols].skew()
    return desc.round(2)


def value_count_table(df: pd.DataFrame, cols=config.CATEGORICAL) -> pd.DataFrame:
    """범주형 변수의 코드별 n, 비율(%)을 긴 형식으로."""
    _require(df, cols)
    rows = []
    n = len(df)
    for col in cols:
        for code, cnt in df[col].value_counts(dropna=False).sort_index().items():
            rows.append({"변수": col, "코드": "결측" if pd.isna(code) else int(code),
                         "n": int(cnt), "비율(%)": round(cnt / n * 100, 1)})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# 타입 구분 (과제 ④)
# ---------------------------------------------------------------------------
def type_summary(df_raw: pd.DataFrame, df: pd.DataFrame) -> pd.DataFrame:
    """숫자로 저장됐지만 실제로는 범주형·순서형인 변수 종합표."""
    t = dtype_comparison(df_raw, df)
    t["실제 타입"] = [config.VAR_TYPES[c][0] for c in t.index]
    t["단위/코드"] = [config.VAR_TYPES[c][1] for c in t.index]
    t["숫자인데 범주?"] = ["" if "연속" in v else "예" for v in t["실제 타입"]]
    return t


def to_typed(df: pd.DataFrame) -> pd.DataFrame:
    """권장 dtype으로 변환: 명목형은 category, 순서형은 ordered category, 결측 정수는 Int64."""
    _require(df, config.COLUMNS)
    out = df.copy()
    for c in ["cp", "restecg", "thal"]:
        out[c] = out[c].astype("Int64").astype("category")
    out["slope"] = pd.Categorical(out["slope"], categories=[1, 2, 3], ordered=True)
    out["ca"] = out["ca"].astype("Int64")
    return out


# ---------------------------------------------------------------------------
# 질환군 vs 정상군
# ---------------------------------------------------------------------------
def compare_continuous(df: pd.DataFrame, cols=config.CONTINUOUS,
                       target: str = config.TARGET) -> pd.DataFrame:
    """연속형 변수의 집단별 평균·중앙값과 Mann-Whitney U p값."""
    _require(df, cols)
    _require_target(df, target)
    rows = []
    for col in cols:
        a = df.loc[df[target] == 0, col].dropna()
        b = df.loc[df[target] == 1, col].dropna()
        p = stats.mannwhitneyu(a, b).pvalue if len(a) and len(b) else float("nan")
        rows.append({"변수": col, "정상_평균": a.mean(), "정상_중앙값": a.median(),
                     "질환_평균": b.mean(), "질환_중앙값": b.median(),
                     "차이(질환-정상)": b.mean() - a.mean(), "MWU p값": p})
    res = pd.DataFrame(rows).set_index("변수")
    res["p<0.05"] = res["MWU p값"] < 0.05
    return res


def category_rates(df: pd.DataFrame, cols=None, target: str = config.TARGET,
                   min_expected: float = 5.0) -> pd.DataFrame:
    """범주형 코드별 질환율과 카이제곱 p값. 기대빈도 가정 위반 여부를 함께 표시합니다."""
    cols = cols or [c for c in config.CATEGORICAL if c != "num"]
    _require(df, cols)
    _require_target(df, target)
    rows = []
    for col in cols:
        ct = pd.crosstab(df[col], df[target])
        if ct.shape[0] < 2:
            raise ValueError(f"{col}의 코드가 하나뿐이라 검정할 수 없습니다.")
        chi2, p, _, expected = stats.chi2_contingency(ct)
        fisher_p = stats.fisher_exact(ct.to_numpy())[1] if ct.shape == (2, 2) else float("nan")
        for code, r in ct.iterrows():
            rows.append({"변수": col, "코드": int(code), "n": int(r.sum()),
                         "질환율(%)": round(r.get(1, 0) / r.sum() * 100, 1),
                         "카이제곱 p": p, "Fisher p(2x2)": fisher_p,
                         "최소 기대빈도": round(float(expected.min()), 1),
                         "가정 위반": bool(expected.min() < min_expected)})
    return pd.DataFrame(rows)


def spearman_with(df: pd.DataFrame, cols=None, target: str = "num") -> pd.Series:
    """순서형·연속형 변수와 num(0~4)의 Spearman 순위상관 (절댓값 큰 순)."""
    cols = cols or config.CONTINUOUS + ["ca", "slope"]
    _require(df, list(cols) + [target])
    corr = df[list(cols) + [target]].corr(method="spearman")[target].drop(target)
    return corr.reindex(corr.abs().sort_values(ascending=False).index).round(3)


def heart_rate_achievement(df: pd.DataFrame) -> pd.Series:
    """최대 심박수 / 연령 예측 최대 심박(220 − 나이)."""
    _require(df, ["thalach", "age"])
    if (df["age"] >= 220).any():
        raise ValueError("age가 220 이상이면 예측 최대 심박을 계산할 수 없습니다.")
    return (df["thalach"] / (220 - df["age"])).rename("hr_pct")
