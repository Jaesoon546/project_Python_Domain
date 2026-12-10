"""데이터 다운로드 · 포맷 검사 · 로딩.

원본 `processed.cleveland.data`의 특징
- 헤더가 없는 쉼표 구분 텍스트, 한 줄에 14개 값
- 정수도 `63.0`처럼 소수점으로 기록됨
- 결측은 `?` (ca 4건, thal 2건)

로딩 함수는 두 가지입니다.
- `load_raw()`   : 원본 그대로 (`?`가 문자열로 남아 ca·thal이 object)
- `load_clean()` : `?` → NaN, 정수 컬럼은 int64, 분석용 `target` 추가
"""
from __future__ import annotations

import io
import logging
import os
import tempfile
import urllib.error
import urllib.request
import zipfile
from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd

from . import config

logger = logging.getLogger(__name__)

Fetcher = Callable[[str, int], bytes]


class HeartDataError(Exception):
    """이 패키지의 데이터 관련 오류의 부모 클래스."""


class DataDownloadError(HeartDataError):
    """모든 다운로드 경로가 실패했을 때."""


class DataFormatError(HeartDataError):
    """파일 내용이 기대한 포맷(14열, 숫자 또는 '?')과 다를 때."""


# ---------------------------------------------------------------------------
# 다운로드
# ---------------------------------------------------------------------------
def http_get(url: str, timeout: int = config.DOWNLOAD_TIMEOUT) -> bytes:
    """URL 내용을 bytes로 받습니다. 타임아웃을 두어 무한 대기를 막습니다."""
    with urllib.request.urlopen(url, timeout=timeout) as resp:  # noqa: S310 (고정 https URL)
        return resp.read()


def _extract_from_zip(blob: bytes, member: str = config.DATA_FILENAME) -> bytes:
    with zipfile.ZipFile(io.BytesIO(blob)) as zf:
        return zf.read(member)


def _atomic_write(dest: Path, content: bytes) -> None:
    """임시 파일에 쓴 뒤 이름을 바꿔, 중간에 끊겨도 깨진 파일이 남지 않게 합니다."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=dest.parent, prefix=".tmp_", suffix=".part")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(content)
        os.replace(tmp, dest)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise


def download_data(dest: str | Path, *, force: bool = False,
                  fetcher: Fetcher = http_get,
                  url_file: str = config.URL_FILE,
                  url_zip: str = config.URL_ZIP,
                  timeout: int = config.DOWNLOAD_TIMEOUT) -> Path:
    """원본 파일을 `dest`에 내려받습니다.

    1) 직접 링크 → 2) UCI zip 순서로 시도하고, 받은 내용이 포맷 검사를 통과할 때만 저장합니다.
    이미 파일이 있으면 다시 받지 않습니다(`force=True`면 덮어씀).

    Raises:
        DataDownloadError: 두 경로가 모두 실패한 경우. 메시지에 수동 배치 방법을 안내합니다.
    """
    dest = Path(dest)
    if dest.exists() and dest.stat().st_size > 0 and not force:
        logger.info("이미 파일이 있어 다운로드를 건너뜁니다: %s", dest)
        return dest

    attempts = [
        ("직접 링크", lambda: fetcher(url_file, timeout)),
        ("UCI zip", lambda: _extract_from_zip(fetcher(url_zip, timeout))),
    ]
    errors: list[str] = []
    for name, get in attempts:
        try:
            content = get()
            check_raw_text(content.decode("utf-8"))
        except (urllib.error.URLError, OSError, TimeoutError, zipfile.BadZipFile,
                KeyError, UnicodeDecodeError, DataFormatError) as exc:
            logger.warning("%s 실패: %s", name, exc)
            errors.append(f"{name}: {exc}")
            continue
        _atomic_write(dest, content)
        logger.info("다운로드 완료 (%s) → %s (%d bytes)", name, dest, len(content))
        return dest

    raise DataDownloadError(
        "데이터를 내려받지 못했습니다.\n  - " + "\n  - ".join(errors)
        + f"\n파일을 직접 받아 {dest} 에 두거나, 코랩에서는 노트북의 업로드 셀을 쓰세요."
    )


# ---------------------------------------------------------------------------
# 포맷 검사
# ---------------------------------------------------------------------------
def _is_number(token: str) -> bool:
    try:
        float(token)
    except ValueError:
        return False
    return True


def check_raw_text(text: str, n_cols: int = len(config.COLUMNS),
                   missing: str = config.MISSING_MARKER) -> int:
    """원본 텍스트가 '줄마다 n_cols개 값, 각 값은 숫자 또는 결측표기'인지 확인합니다.

    한 번 훑는 O(행 × 열) 검사입니다. 데이터 행 수를 반환합니다.

    Raises:
        DataFormatError: 비어 있거나, 열 개수가 다르거나, 숫자가 아닌 값이 있을 때.
    """
    lines = [ln for ln in text.splitlines() if ln.strip()]
    if not lines:
        raise DataFormatError("파일이 비어 있습니다.")
    for i, line in enumerate(lines, start=1):
        tokens = [t.strip() for t in line.split(",")]
        if len(tokens) != n_cols:
            raise DataFormatError(f"{i}번째 줄의 값 개수가 {len(tokens)}개입니다 (기대: {n_cols}개).")
        bad = [t for t in tokens if t != missing and not _is_number(t)]
        if bad:
            raise DataFormatError(f"{i}번째 줄에 숫자가 아닌 값이 있습니다: {bad}")
    return len(lines)


def _read_text(path: str | Path) -> str:
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(
            f"데이터 파일이 없습니다: {path}\n"
            "`python main.py download`로 받거나 HEART_DATA_DIR 환경변수로 위치를 지정하세요."
        )
    return path.read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# 로딩
# ---------------------------------------------------------------------------
def load_raw(path: str | Path) -> pd.DataFrame:
    """원본 그대로 읽습니다. `?` 때문에 ca·thal은 문자열(object) 컬럼이 됩니다."""
    text = _read_text(path)
    n = check_raw_text(text)
    df = pd.read_csv(io.StringIO(text), header=None, names=config.COLUMNS)
    if n != config.EXPECTED_ROWS:
        logger.warning("행 수가 %d입니다 (Cleveland 원본은 %d행).", n, config.EXPECTED_ROWS)
    return df


def count_missing_markers(df_raw: pd.DataFrame,
                          marker: str = config.MISSING_MARKER) -> pd.Series:
    """컬럼별 결측 표기(`?`) 개수. 결측이 있는 컬럼만 반환합니다."""
    counts = (df_raw.astype(str).apply(lambda s: s.str.strip()) == marker).sum()
    return counts[counts > 0]


def is_integral(s: pd.Series) -> bool:
    """결측이 없고 모든 값이 정수인지 (예: 63.0 → True)."""
    return bool(s.notna().all() and np.all(np.mod(s.to_numpy(dtype=float), 1) == 0))


def clean(df_raw: pd.DataFrame, add_target: bool = True) -> pd.DataFrame:
    """원본 DataFrame → 분석용 DataFrame.

    - `?` → NaN, 모든 컬럼 숫자형으로 변환 (변환 불가 값이 있으면 오류)
    - 결측 없는 정수 컬럼은 int64, 결측이 있는 ca·thal과 소수인 oldpeak은 float64
    - `target = (num > 0)` 추가 (원본 컬럼 아님)
    """
    missing = [c for c in config.COLUMNS if c not in df_raw.columns]
    if missing:
        raise DataFormatError(f"필수 컬럼이 없습니다: {missing}")
    if df_raw.empty:
        raise DataFormatError("데이터가 0행입니다.")

    # '?'를 포함한 숫자가 아닌 값은 NaN이 되고, 아래에서 '?'가 아니었던 값만 골라 오류 처리
    df = df_raw[config.COLUMNS].apply(pd.to_numeric, errors="coerce")

    # to_numeric이 새로 만든 NaN = 원래 '?'도 결측도 아닌 이상한 값
    introduced = df.isna() & df_raw[config.COLUMNS].notna() & (
        df_raw[config.COLUMNS].astype(str).apply(lambda s: s.str.strip()) != config.MISSING_MARKER)
    if introduced.any().any():
        cols = introduced.any()[lambda s: s].index.tolist()
        raise DataFormatError(f"숫자로 바꿀 수 없는 값이 있는 컬럼: {cols}")

    for col in df.columns:
        if is_integral(df[col]):
            df[col] = df[col].astype("int64")

    if add_target:
        if df["num"].isna().any():
            raise DataFormatError("타깃(num)에 결측이 있어 target을 만들 수 없습니다.")
        df[config.TARGET] = (df["num"] > 0).astype("int64")
    return df


def load_clean(path: str | Path, add_target: bool = True) -> pd.DataFrame:
    """파일 → 원본 로딩 → `clean()`."""
    return clean(load_raw(path), add_target=add_target)


def upload_in_colab(dest: str | Path) -> Path:  # pragma: no cover - 코랩 전용
    """코랩에서 파일 업로드 창을 띄워 `dest`에 저장합니다 (다운로드가 막혔을 때)."""
    try:
        from google.colab import files  # type: ignore
    except ImportError as exc:
        raise RuntimeError("코랩 환경에서만 쓸 수 있습니다.") from exc
    uploaded = files.upload()
    if not uploaded:
        raise DataDownloadError("업로드된 파일이 없습니다.")
    content = next(iter(uploaded.values()))
    check_raw_text(content.decode("utf-8"))
    _atomic_write(Path(dest), content)
    return Path(dest)
