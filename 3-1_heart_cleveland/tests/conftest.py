"""공통 fixture. 네트워크 없이 합성 데이터와 작은 손수 만든 표로 테스트합니다."""
import pandas as pd
import pytest

from heart import config, data_io
from heart.sample import write_sample

# 원본 포맷 그대로의 3줄 (실제 Cleveland 파일 첫 줄들과 같은 형식, 두 번째 줄에 '?' 결측)
RAW_LINES = (
    "63.0,1.0,1.0,145.0,233.0,1.0,2.0,150.0,0.0,2.3,3.0,0.0,6.0,0\n"
    "67.0,1.0,4.0,160.0,286.0,0.0,2.0,108.0,1.0,1.5,2.0,?,3.0,2\n"
    "67.0,1.0,4.0,120.0,229.0,0.0,2.0,129.0,1.0,2.6,2.0,2.0,?,1\n"
)


@pytest.fixture
def tiny_file(tmp_path):
    p = tmp_path / config.DATA_FILENAME
    p.write_text(RAW_LINES, encoding="utf-8")
    return p


@pytest.fixture(scope="session")
def sample_file(tmp_path_factory):
    return write_sample(tmp_path_factory.mktemp("data") / config.DATA_FILENAME, n=120, seed=1)


@pytest.fixture
def df_raw(sample_file):
    return data_io.load_raw(sample_file)


@pytest.fixture
def df(sample_file):
    return data_io.load_clean(sample_file)


@pytest.fixture
def make_df():
    """원하는 값만 바꾼 정상 1~n행 DataFrame을 만드는 도우미."""
    base = {"age": 50, "sex": 1, "cp": 4, "trestbps": 130, "chol": 240, "fbs": 0,
            "restecg": 0, "thalach": 150, "exang": 0, "oldpeak": 1.0, "slope": 1,
            "ca": 0.0, "thal": 3.0, "num": 0}

    def _make(rows):
        return pd.DataFrame([{**base, **r} for r in rows])[config.COLUMNS]
    return _make
