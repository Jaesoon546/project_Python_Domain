"""원본과 같은 포맷의 합성 데이터 (테스트·데모용, 실제 환자 데이터 아님).

네트워크 없이도 파이프라인 전체를 시험할 수 있게 합니다.
원본처럼 헤더 없음, 정수도 `63.0` 형식, ca·thal에 `?` 결측을 넣습니다.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from . import config


def make_sample_text(n: int = 120, seed: int = 0, n_missing_ca: int = 2,
                     n_missing_thal: int = 1) -> str:
    if n < 10:
        raise ValueError("n은 10 이상이어야 합니다 (두 집단이 모두 나오도록).")
    rng = np.random.default_rng(seed)
    num = rng.choice([0, 1, 2, 3, 4], size=n, p=[0.54, 0.18, 0.12, 0.12, 0.04])
    num[:2] = [0, 1]                              # 두 집단 보장
    sick = (num > 0).astype(int)
    cols = {
        "age": rng.integers(29, 78, n),
        "sex": rng.choice([0, 1], n, p=[0.32, 0.68]),
        "cp": np.where(sick, rng.choice([1, 2, 3, 4], n, p=[.05, .1, .15, .7]),
                       rng.choice([1, 2, 3, 4], n, p=[.1, .25, .4, .25])),
        "trestbps": rng.integers(94, 201, n),
        "chol": rng.integers(126, 565, n),
        "fbs": rng.choice([0, 1], n, p=[0.85, 0.15]),
        "restecg": rng.choice([0, 1, 2], n, p=[0.5, 0.02, 0.48]),
        "thalach": np.clip(rng.normal(158 - 19 * sick, 20), 71, 202).round().astype(int),
        "exang": (rng.random(n) < 0.15 + 0.4 * sick).astype(int),
        "oldpeak": np.clip(rng.exponential(0.6 + 1.0 * sick), 0, 6.2).round(1),
        "slope": rng.choice([1, 2, 3], n, p=[0.47, 0.46, 0.07]),
        "ca": np.minimum(rng.poisson(0.3 + 1.0 * sick), 3),
        "thal": np.where(sick, rng.choice([3, 6, 7], n, p=[.3, .1, .6]),
                         rng.choice([3, 6, 7], n, p=[.8, .04, .16])),
        "num": num,
    }
    lines = []
    for i in range(n):
        tokens = []
        for c in config.COLUMNS:
            v = cols[c][i]
            tokens.append(str(int(v)) if c == "num" else f"{float(v):.1f}")
        lines.append(tokens)
    ci, ti = config.COLUMNS.index("ca"), config.COLUMNS.index("thal")
    for r in rng.choice(np.arange(2, n), n_missing_ca, replace=False):
        lines[r][ci] = config.MISSING_MARKER
    for r in rng.choice(np.arange(2, n), n_missing_thal, replace=False):
        lines[r][ti] = config.MISSING_MARKER
    return "\n".join(",".join(t) for t in lines) + "\n"


def write_sample(path: str | Path, **kwargs) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(make_sample_text(**kwargs), encoding="utf-8")
    return path
