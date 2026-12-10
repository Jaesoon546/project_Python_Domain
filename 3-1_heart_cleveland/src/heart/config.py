"""경로 · URL · 변수 정의를 한곳에서 관리합니다.

경로는 코드에 고정하지 않고 환경변수로 바꿀 수 있습니다.

    HEART_DATA_DIR     원본 데이터 폴더 (기본: <프로젝트>/data)
    HEART_RESULTS_DIR  결과 폴더       (기본: <프로젝트>/results)

변수 정의(코드 집합, 생리적 범위, 실제 타입)는 UCI `heart-disease.names` 문서를 따릅니다.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

# ---------------------------------------------------------------------------
# 경로
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parents[2]

ENV_DATA_DIR = "HEART_DATA_DIR"
ENV_RESULTS_DIR = "HEART_RESULTS_DIR"


@dataclass(frozen=True)
class Paths:
    """실행에 필요한 경로 묶음."""

    data_dir: Path
    results_dir: Path

    @property
    def data_file(self) -> Path:
        return self.data_dir / DATA_FILENAME

    @property
    def tables_dir(self) -> Path:
        return self.results_dir / "tables"

    @property
    def figures_dir(self) -> Path:
        return self.results_dir / "figures"


def load_env_file(path: str | Path = PROJECT_ROOT / ".env") -> dict[str, str]:
    """`.env` 파일(KEY=VALUE)을 읽어 환경변수에 넣습니다. 이미 있는 값은 덮어쓰지 않습니다.

    외부 패키지(python-dotenv) 없이 경로 설정만 분리하기 위한 최소 구현입니다.
    """
    path = Path(path)
    loaded: dict[str, str] = {}
    if not path.exists():
        return loaded
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = (x.strip() for x in line.split("=", 1))
        value = value.strip("'\"")
        if key and value and key not in os.environ:
            os.environ[key] = value
            loaded[key] = value
    return loaded


def get_paths(data_dir: str | Path | None = None,
              results_dir: str | Path | None = None) -> Paths:
    """우선순위: 함수 인자 > 환경변수 > 프로젝트 기본 폴더."""
    d = data_dir or os.environ.get(ENV_DATA_DIR) or PROJECT_ROOT / "data"
    r = results_dir or os.environ.get(ENV_RESULTS_DIR) or PROJECT_ROOT / "results"
    return Paths(Path(d).expanduser(), Path(r).expanduser())


# ---------------------------------------------------------------------------
# 데이터 출처
# ---------------------------------------------------------------------------
DATA_FILENAME = "processed.cleveland.data"
URL_FILE = ("https://archive.ics.uci.edu/ml/machine-learning-databases/"
            "heart-disease/processed.cleveland.data")
URL_ZIP = "https://archive.ics.uci.edu/static/public/45/heart+disease.zip"
DOWNLOAD_TIMEOUT = 30          # 초
EXPECTED_ROWS = 303            # Cleveland 원본 행 수
MISSING_MARKER = "?"           # 원본의 결측 표기

# ---------------------------------------------------------------------------
# 변수 정의
# ---------------------------------------------------------------------------
COLUMNS = ["age", "sex", "cp", "trestbps", "chol", "fbs", "restecg",
           "thalach", "exang", "oldpeak", "slope", "ca", "thal", "num"]
TARGET = "target"              # 분석용 파생 변수: num > 0 → 1 (원본 컬럼 아님)

# 팀 역할 배분 (1번 총괄은 로딩·검증·취합 담당)
PARTS = {
    "2_인구증상": ["age", "sex", "cp", "exang"],
    "3_혈압혈액": ["trestbps", "chol", "fbs"],
    "4_심전도운동부하": ["restecg", "thalach", "oldpeak", "slope"],
    "5_영상타깃": ["ca", "thal", "num"],
}

CONTINUOUS = ["age", "trestbps", "chol", "thalach", "oldpeak"]
CATEGORICAL = ["sex", "cp", "fbs", "restecg", "exang", "slope", "ca", "thal", "num"]

# 범주형: 문서에 정의된 허용 코드 (set이라 포함 여부 확인이 O(1))
VALID_CODES: dict[str, set[int]] = {
    "sex": {0, 1}, "cp": {1, 2, 3, 4}, "fbs": {0, 1}, "restecg": {0, 1, 2},
    "exang": {0, 1}, "slope": {1, 2, 3}, "ca": {0, 1, 2, 3},
    "thal": {3, 6, 7}, "num": {0, 1, 2, 3, 4},
}

# 연속형: 생리적으로 가능한 넓은 범위 (벗어나면 입력 오류 의심)
PLAUSIBLE: dict[str, tuple[float, float, str]] = {
    "age": (18, 100, "세"),
    "trestbps": (70, 250, "mmHg"),
    "chol": (100, 700, "mg/dl"),
    "thalach": (50, 220, "bpm"),
    "oldpeak": (0, 10, "mm"),
}

# 0이 결측 대용으로 쓰일 수 있는 변수 (Switzerland 데이터는 chol=0이 결측)
ZERO_AS_MISSING = ["trestbps", "chol"]

# 실제 타입과 단위/코드 설명 (종합표에 사용)
VAR_TYPES: dict[str, tuple[str, str]] = {
    "age": ("연속형", "세, 정수"),
    "sex": ("이진(명목)", "1 남 / 0 여"),
    "cp": ("명목형", "1 전형적 협심증 ~ 4 무증상"),
    "trestbps": ("연속형", "mmHg"),
    "chol": ("연속형", "mg/dl"),
    "fbs": ("이진(명목)", "1 = 공복혈당 > 120 mg/dl"),
    "restecg": ("명목형", "0 정상 / 1 ST-T 이상 / 2 좌심실 비대"),
    "thalach": ("연속형", "bpm"),
    "exang": ("이진(명목)", "1 = 운동 유발 협심증"),
    "oldpeak": ("연속형", "mm, 소수 1자리"),
    "slope": ("순서형(약)", "1 상승 < 2 평탄 < 3 하강"),
    "ca": ("순서형", "조영된 주요 혈관 수 0~3"),
    "thal": ("명목형", "3 정상 / 6 고정 결손 / 7 가역 결손"),
    "num": ("순서형 → 이진 타깃", "0 정상, 1~4 질환"),
}

# 임상 의미 (그래프 제목·README 변수표와 동일)
VAR_LABELS: dict[str, str] = {
    "age": "나이", "sex": "성별", "cp": "흉통 유형", "trestbps": "안정 시 수축기 혈압",
    "chol": "혈청 콜레스테롤", "fbs": "공복혈당 > 120", "restecg": "안정 시 심전도",
    "thalach": "최대 심박수", "exang": "운동 유발 협심증", "oldpeak": "운동 후 ST 하강",
    "slope": "ST 기울기", "ca": "조영 혈관 수", "thal": "탈륨 관류 스캔", "num": "조영술 진단",
}
