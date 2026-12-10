"""포맷 · 단위 · 코드 검증.

각 검사는 DataFrame(표)을 돌려주고, `run_validation()`이 이를 모아
`검사 | 변수 | 결과(PASS/WARN/FAIL) | 상세` 형식의 보고서를 만듭니다.

- FAIL : 문서 정의와 다른 값 (허용 코드 밖, 생리적 범위 밖, 필수 컬럼 누락)
- WARN : 확인이 필요한 값 (행 수 차이, 결측, 0 결측 대용 의심, 중복 행, IQR 이상치)
- PASS : 문제 없음
"""
from __future__ import annotations

import logging

import pandas as pd

from . import config

logger = logging.getLogger(__name__)

PASS, WARN, FAIL = "PASS", "WARN", "FAIL"


def _require_columns(df: pd.DataFrame, cols) -> None:
    missing = [c for c in cols if c not in df.columns]
    if missing:
        raise KeyError(f"DataFrame에 없는 컬럼: {missing}")


# ---------------------------------------------------------------------------
# 개별 검사
# ---------------------------------------------------------------------------
def check_codes(df: pd.DataFrame,
                valid_codes: dict[str, set[int]] = config.VALID_CODES) -> pd.DataFrame:
    """범주형 변수가 허용 코드 집합 안에만 있는지. (결측은 따로 셈)"""
    _require_columns(df, valid_codes)
    rows = []
    for col, codes in valid_codes.items():
        s = df[col].dropna()
        observed = {int(v) if float(v).is_integer() else v for v in s.unique().tolist()}
        invalid = sorted(observed - codes)
        rows.append({
            "변수": col, "허용 코드": sorted(codes), "관측 코드": sorted(observed),
            "허용 밖 값": invalid, "허용 밖 건수": int(s.isin(invalid).sum()),
            "결측": int(df[col].isna().sum()),
        })
    return pd.DataFrame(rows)


def check_ranges(df: pd.DataFrame,
                 plausible: dict[str, tuple[float, float, str]] = config.PLAUSIBLE) -> pd.DataFrame:
    """연속형 변수가 생리적으로 가능한 범위 [lo, hi] 안에 있는지."""
    _require_columns(df, plausible)
    rows = []
    for col, (lo, hi, unit) in plausible.items():
        s = df[col].dropna()
        out = s[(s < lo) | (s > hi)]
        rows.append({
            "변수": col, "단위": unit, "허용 범위": f"{lo}~{hi}",
            "관측 범위": f"{s.min()}~{s.max()}" if len(s) else "값 없음",
            "범위 밖 값": sorted(out.tolist()), "범위 밖 건수": len(out),
            "결측": int(df[col].isna().sum()),
        })
    return pd.DataFrame(rows)


def check_decimals(df: pd.DataFrame, cols=config.CONTINUOUS) -> pd.DataFrame:
    """소수값 개수. 정수 단위로 측정되는 변수에 소수가 있으면 단위 오류를 의심합니다."""
    _require_columns(df, cols)
    rows = []
    for col in cols:
        s = df[col].dropna()
        frac = s[s % 1 != 0]
        rows.append({"변수": col, "소수값 개수": len(frac), "예시": frac.unique()[:5].tolist()})
    return pd.DataFrame(rows)


def check_zero_as_missing(df: pd.DataFrame, cols=config.ZERO_AS_MISSING) -> pd.Series:
    """0이 결측 대신 기록됐는지 (생리적으로 0이 될 수 없는 변수)."""
    _require_columns(df, cols)
    return (df[cols] == 0).sum().rename("0 개수")


def iqr_outliers(s: pd.Series, k: float = 1.5) -> pd.Series:
    """IQR k배 규칙의 이상치 후보. NaN은 무시합니다.

    분위수 계산이 정렬 기반이라 O(n log n)입니다. 정규성을 가정하지 않아
    치우친 분포(chol, oldpeak)에 z-score보다 적합합니다.
    """
    if k < 0:
        raise ValueError("k는 0 이상이어야 합니다.")
    s = s.dropna()
    if s.empty:
        return s
    q1, q3 = s.quantile([0.25, 0.75])
    iqr = q3 - q1
    return s[(s < q1 - k * iqr) | (s > q3 + k * iqr)]


def outlier_table(df: pd.DataFrame, cols=config.CONTINUOUS, k: float = 1.5) -> pd.DataFrame:
    _require_columns(df, cols)
    rows = []
    for col in cols:
        o = iqr_outliers(df[col], k)
        rows.append({"변수": col, "IQR 이상치 개수": len(o), "값": sorted(o.tolist())})
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# 종합 보고서
# ---------------------------------------------------------------------------
def run_validation(df: pd.DataFrame, expected_rows: int = config.EXPECTED_ROWS) -> pd.DataFrame:
    """모든 검사를 실행해 한 장의 보고서로 만듭니다. `df`는 `clean()` 결과여야 합니다."""
    report: list[dict] = []

    def add(check, col, status, detail):
        report.append({"검사": check, "변수": col, "결과": status, "상세": detail})

    missing_cols = [c for c in config.COLUMNS if c not in df.columns]
    if missing_cols:
        add("스키마", ",".join(missing_cols), FAIL, "필수 컬럼 누락")
        return pd.DataFrame(report)
    add("스키마", "전체", PASS, f"{len(config.COLUMNS)}개 컬럼 확인")

    n = len(df)
    add("행 수", "전체", PASS if n == expected_rows else WARN, f"{n}행 (기대 {expected_rows}행)")

    for _, r in check_codes(df).iterrows():
        add("범주 코드", r["변수"], FAIL if r["허용 밖 건수"] else PASS,
            f"허용 밖 {r['허용 밖 값']}" if r["허용 밖 건수"] else f"관측 {r['관측 코드']}")

    for _, r in check_ranges(df).iterrows():
        add("생리적 범위", r["변수"], FAIL if r["범위 밖 건수"] else PASS,
            f"범위 밖 {r['범위 밖 값']}" if r["범위 밖 건수"] else f"{r['관측 범위']} {r['단위']}")

    na = df[config.COLUMNS].isna().sum()
    for col, cnt in na[na > 0].items():
        add("결측", col, WARN, f"{int(cnt)}건 ({cnt / n:.1%})")
    if not (na > 0).any():
        add("결측", "전체", PASS, "결측 없음")

    for col, cnt in check_zero_as_missing(df).items():
        add("0 결측 대용", col, WARN if cnt else PASS, f"0 값 {int(cnt)}건")

    dec = check_decimals(df)
    for _, r in dec.iterrows():
        if r["변수"] != "oldpeak" and r["소수값 개수"]:
            add("단위(정수)", r["변수"], WARN, f"정수 단위인데 소수 {r['소수값 개수']}건")

    dup = int(df[config.COLUMNS].duplicated().sum())
    add("중복 행", "전체", WARN if dup else PASS, f"{dup}건")

    for _, r in outlier_table(df).iterrows():
        if r["IQR 이상치 개수"]:
            add("IQR 이상치", r["변수"], WARN, f"{r['IQR 이상치 개수']}개: {r['값']}")

    result = pd.DataFrame(report)
    logger.info("검증 결과: %s", result["결과"].value_counts().to_dict())
    return result


def has_failures(report: pd.DataFrame) -> bool:
    return bool((report["결과"] == FAIL).any())
