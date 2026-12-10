"""그래프. 모든 함수는 Figure를 반환하고, 저장은 `save_fig()`로 합니다."""
from __future__ import annotations

import logging
import os
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from . import config

logger = logging.getLogger(__name__)

C_NORMAL, C_DISEASE = "#257de0", "#f47230"   # 정상 파랑, 질환 주황
NANUM = "/usr/share/fonts/truetype/nanum/NanumGothic.ttf"


def setup_korean_font(font_path: str = NANUM) -> bool:
    """나눔고딕이 있으면 등록합니다. 코랩은 `apt-get install fonts-nanum` 후 사용."""
    from matplotlib import font_manager as fm
    plt.rc("axes", unicode_minus=False)
    if os.path.exists(font_path):
        fm.fontManager.addfont(font_path)
        plt.rc("font", family=fm.FontProperties(fname=font_path).get_name())
        return True
    logger.warning("한글 폰트(%s)가 없어 그래프의 한글이 깨질 수 있습니다.", font_path)
    return False


def plot_cols(df: pd.DataFrame, cols, max_unique: int = 10):
    """값 종류가 적으면 막대그래프, 많으면 히스토그램."""
    fig, axes = plt.subplots(1, len(cols), figsize=(4 * len(cols), 3))
    for ax, col in zip(np.atleast_1d(axes), cols):
        s = df[col]
        if s.nunique() <= max_unique:
            s.value_counts(dropna=False).sort_index().plot.bar(ax=ax, color="steelblue")
        else:
            ax.hist(s.dropna(), bins=20, color="steelblue", edgecolor="white")
        ax.set_ylabel("빈도")
        ax.set_title(f"{col} ({config.VAR_LABELS.get(col, '')})")
    fig.tight_layout()
    return fig


def plot_box_by_target(df: pd.DataFrame, cols=config.CONTINUOUS, target: str = config.TARGET):
    fig, axes = plt.subplots(1, len(cols), figsize=(3.6 * len(cols), 3.4))
    for ax, col in zip(np.atleast_1d(axes), cols):
        data = [df.loc[df[target] == g, col].dropna() for g in (0, 1)]
        bp = ax.boxplot(data, widths=0.5, patch_artist=True, medianprops=dict(color="black"))
        for patch, c in zip(bp["boxes"], [C_NORMAL, C_DISEASE]):
            patch.set_facecolor(c)
            patch.set_alpha(0.75)
        ax.set_xticks([1, 2], ["정상", "질환"])
        ax.set_title(col)
        ax.grid(axis="y", alpha=0.3)
    fig.suptitle("연속형 변수: 정상(num=0) vs 질환(num≥1)")
    fig.tight_layout()
    return fig


def plot_rate_by_code(df: pd.DataFrame, cols=None, target: str = config.TARGET):
    cols = cols or [c for c in config.CATEGORICAL if c != "num"]
    ncol = 4
    nrow = int(np.ceil(len(cols) / ncol))
    fig, axes = plt.subplots(nrow, ncol, figsize=(4.5 * ncol, 3.5 * nrow))
    overall = df[target].mean() * 100
    axes = np.atleast_1d(axes).ravel()
    for ax, col in zip(axes, cols):
        r = df.groupby(col)[target].agg(["mean", "size"])
        x = np.arange(len(r))
        ax.bar(x, r["mean"] * 100, color=C_DISEASE, width=0.6)
        ax.axhline(overall, color="gray", ls="--", lw=1)
        ax.set_xticks(x, [f"{int(k)}\n(n={n})" for k, n in zip(r.index, r["size"])])
        ax.set_ylim(0, 100)
        ax.set_title(f"{col}: 코드별 질환율(%)")
    for ax in axes[len(cols):]:
        ax.set_visible(False)
    fig.suptitle(f"범주형 변수 코드별 질환율 (점선 = 전체 {overall:.1f}%)")
    fig.tight_layout()
    return fig


def save_fig(fig, path: str | Path, dpi: int = 120) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=dpi, bbox_inches="tight")
    plt.close(fig)
    logger.info("그림 저장: %s", path)
    return path
