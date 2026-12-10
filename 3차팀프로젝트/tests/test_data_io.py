import urllib.error
import zipfile
import io

import numpy as np
import pytest

from heart import config, data_io
from tests.conftest import RAW_LINES


# ---------------------------------------------------------------- 포맷 검사
def test_check_raw_text_counts_rows():
    assert data_io.check_raw_text(RAW_LINES) == 3


def test_check_raw_text_ignores_blank_lines():
    assert data_io.check_raw_text("\n" + RAW_LINES + "\n\n") == 3


@pytest.mark.parametrize("text, msg", [
    ("", "비어"),
    ("   \n\n", "비어"),
    ("1,2,3\n", "개수"),
    (RAW_LINES.replace("?", "abc", 1), "숫자가 아닌"),
    (RAW_LINES.replace("63.0", "", 1), "숫자가 아닌"),      # 빈 값
])
def test_check_raw_text_rejects_bad_format(text, msg):
    with pytest.raises(data_io.DataFormatError, match=msg):
        data_io.check_raw_text(text)


def test_check_raw_text_accepts_html_error_page_as_error():
    with pytest.raises(data_io.DataFormatError):
        data_io.check_raw_text("<html><body>404 Not Found</body></html>")


# ---------------------------------------------------------------- 로딩
def test_load_raw_keeps_question_mark_as_text(tiny_file):
    df_raw = data_io.load_raw(tiny_file)
    assert df_raw.shape == (3, 14)
    assert df_raw["ca"].dtype.kind in "OU" or str(df_raw["ca"].dtype) in ("str", "string")
    assert data_io.count_missing_markers(df_raw).to_dict() == {"ca": 1, "thal": 1}


def test_load_clean_converts_types(tiny_file):
    df = data_io.load_clean(tiny_file)
    assert df["age"].dtype == np.int64          # 63.0 → 63
    assert df["oldpeak"].dtype == np.float64    # 진짜 소수
    assert df["ca"].dtype == np.float64         # NaN 때문에 float
    assert df["ca"].isna().sum() == 1 and df["thal"].isna().sum() == 1
    assert df[config.TARGET].tolist() == [0, 1, 1]


def test_load_clean_without_target(tiny_file):
    assert config.TARGET not in data_io.load_clean(tiny_file, add_target=False)


def test_load_missing_file_gives_guidance(tmp_path):
    with pytest.raises(FileNotFoundError, match="HEART_DATA_DIR"):
        data_io.load_raw(tmp_path / "nope.data")


def test_load_warns_when_row_count_differs(tiny_file, caplog):
    data_io.load_raw(tiny_file)
    assert "303" in caplog.text


def test_clean_rejects_missing_column(df_raw):
    with pytest.raises(data_io.DataFormatError, match="필수 컬럼"):
        data_io.clean(df_raw.drop(columns="chol"))


def test_clean_rejects_empty(df_raw):
    with pytest.raises(data_io.DataFormatError, match="0행"):
        data_io.clean(df_raw.iloc[0:0])


def test_clean_rejects_non_numeric_token(df_raw):
    bad = df_raw.astype(object)
    bad.loc[0, "chol"] = "N/A"
    with pytest.raises(data_io.DataFormatError, match="chol"):
        data_io.clean(bad)


def test_clean_rejects_missing_target(df_raw):
    bad = df_raw.astype(object)
    bad.loc[0, "num"] = "?"
    with pytest.raises(data_io.DataFormatError, match="num"):
        data_io.clean(bad)


def test_is_integral_edge_cases():
    import pandas as pd
    assert data_io.is_integral(pd.Series([1.0, 2.0]))
    assert not data_io.is_integral(pd.Series([1.0, 2.5]))
    assert not data_io.is_integral(pd.Series([1.0, np.nan]))


# ---------------------------------------------------------------- 다운로드
def _zip_bytes(content: bytes) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr(config.DATA_FILENAME, content)
    return buf.getvalue()


def test_download_skips_when_file_exists(tiny_file):
    def fetcher(url, timeout):
        raise AssertionError("다운로드하면 안 됨")
    assert data_io.download_data(tiny_file, fetcher=fetcher) == tiny_file


def test_download_direct_link(tmp_path):
    dest = tmp_path / "sub" / config.DATA_FILENAME
    data_io.download_data(dest, fetcher=lambda url, t: RAW_LINES.encode())
    assert dest.read_text() == RAW_LINES


def test_download_falls_back_to_zip(tmp_path):
    def fetcher(url, timeout):
        if url == config.URL_FILE:
            raise urllib.error.URLError("blocked")
        return _zip_bytes(RAW_LINES.encode())
    dest = tmp_path / config.DATA_FILENAME
    data_io.download_data(dest, fetcher=fetcher)
    assert data_io.check_raw_text(dest.read_text()) == 3


def test_download_rejects_bad_content_and_leaves_no_file(tmp_path):
    def fetcher(url, timeout):
        if url == config.URL_FILE:
            return b"<html>error</html>"
        raise TimeoutError("timeout")
    dest = tmp_path / config.DATA_FILENAME
    with pytest.raises(data_io.DataDownloadError, match="직접 링크"):
        data_io.download_data(dest, fetcher=fetcher)
    assert not dest.exists()
    assert not list(tmp_path.glob(".tmp_*"))     # 임시 파일도 남지 않음


def test_download_force_overwrites(tiny_file):
    new = RAW_LINES.splitlines()[0] + "\n"
    data_io.download_data(tiny_file, force=True, fetcher=lambda u, t: new.encode())
    assert tiny_file.read_text() == new
