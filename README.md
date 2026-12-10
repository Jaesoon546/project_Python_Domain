# 3차 팀 프로젝트 (3-1차) — UCI Heart Disease (Cleveland) 도메인 이해 · 포맷/단위 검증

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![pandas](https://img.shields.io/badge/pandas-150458?logo=pandas&logoColor=white)
![DuckDB](https://img.shields.io/badge/DuckDB-FFF000?logo=duckdb&logoColor=black)
![Google Colab](https://img.shields.io/badge/Google%20Colab-F9AB00?logo=googlecolab&logoColor=white)
![tests](https://img.shields.io/badge/pytest-71%20passed-2ea44f)

관상동맥 조영술을 받은 환자 303명의 임상 변수 14개를 **의미 → 포맷·단위 → 기술통계 → 실제 타입** 순서로 검증합니다.
메인 3차 프로젝트(시계열·의료 데이터·DB) 전에 데이터 검증 흐름을 먼저 맞춰 보는 예비 프로젝트입니다.
미래융합교육원 바이오메디컬 인공지능 과정 직업훈련 2조. 코드는 모두 [`3차팀프로젝트/`](3차팀프로젝트/) 폴더에 있습니다.

## 목차

1. [목적과 과제 단계](#1-목적과-과제-단계)
2. [빠른 시작 (Google Colab)](#2-빠른-시작-google-colab)
3. [로컬 실행](#3-로컬-실행)
4. [폴더 구조와 모듈 설계](#4-폴더-구조와-모듈-설계)
5. [데이터 설명](#5-데이터-설명)
6. [결과 요약](#6-결과-요약)
7. [알고리즘 · 자료구조 선택](#7-알고리즘--자료구조-선택)
8. [오류 처리와 로그](#8-오류-처리와-로그)
9. [테스트](#9-테스트)
10. [재현성](#10-재현성)
11. [보안 · 데이터 취급 방침](#11-보안--데이터-취급-방침)
12. [한계](#12-한계)
13. [팀 작업 중 실제 실수와 해결](#13-팀-작업-중-실제-실수와-해결)
14. [팀 역할](#14-팀-역할)

## 1. 목적과 과제 단계

| 과제 단계 | 구현 위치 | 결과 파일 (`results/tables/`) |
|---|---|---|
| ① 임상 변수명의 실제 의미 정리 | [5장 변수표](#변수-사전), `config.VAR_LABELS` | - |
| ② dtype · 값 범위 · 단위 대조 | `validate.run_validation()` | `01_validation_report.csv` ~ `04_iqr_outliers.csv` |
| ③ `info()` · `describe()` · `value_counts()` 해석 | `analysis.dtype_comparison()`, `describe_continuous()`, `value_count_table()` | `10_` ~ `13_` |
| ④ int64로 저장된 범주형 · 순서형 코드 구분 | `analysis.type_summary()`, `to_typed()` | `14_type_summary.csv` |
| (추가) 질환군 vs 정상군 근거 보강 | `analysis.compare_continuous()`, `category_rates()`, `spearman_with()` | `20_` ~ `22_` |
| (추가) SQL 교차 확인 | `db.HeartDB` (DuckDB) | `23_num_summary_sql.csv` |

## 2. 빠른 시작 (Google Colab)

1. [`3차팀프로젝트/notebooks/01_colab_run.ipynb`](3차팀프로젝트/notebooks/01_colab_run.ipynb)를 코랩에서 엽니다.
   (코랩 `파일 > 노트 열기 > GitHub`에 `Jaesoon546/project_Python_Domain` 입력)
2. `런타임 > 모두 실행`을 누릅니다.

노트북이 하는 일: 저장소 clone → `pip install -r requirements.txt` · 나눔 폰트 설치 → `pytest` → `python main.py all` → 검증 보고서 · 종합표 · 그래프를 노트북 안에서 표시.

UCI 서버가 막혀 다운로드가 실패하면 노트북의 업로드 셀(`data_io.upload_in_colab`)로 `processed.cleveland.data`를 직접 올리면 됩니다. 올린 파일도 같은 포맷 검사를 통과해야 저장됩니다.

전체 분석 해설과 실행 결과가 담긴 참고 노트북: [`3차팀프로젝트/notebooks/02_reference_full_analysis.ipynb`](3차팀프로젝트/notebooks/02_reference_full_analysis.ipynb)

## 3. 로컬 실행

```bash
git clone https://github.com/Jaesoon546/project_Python_Domain.git
cd project_Python_Domain/3차팀프로젝트
pip install -r requirements.txt          # 또는 conda env create -f environment.yml

python main.py check      # 패키지 · 경로 · 데이터 파일 점검
python main.py all        # download → validate → analyze
python -m pytest          # 자동 테스트
```

| 명령 | 하는 일 | 종료 코드 |
|---|---|---|
| `check` | 필요한 패키지 버전, 데이터 파일 위치, 결과 폴더 확인 | 패키지 누락 시 1 |
| `download` | UCI 직접 링크 → 실패 시 UCI zip. 포맷 검사 통과 시에만 저장 | 실패 시 1 |
| `validate` | 코드 · 범위 · 단위 · 결측 · 중복 · 이상치 검증 보고서 | FAIL 있으면 2 |
| `analyze` | 기술통계 · 타입 종합표 · 집단 비교 · SQL · 그래프 6장 | 오류 시 1 |
| `all` (기본) | `download` → `validate` → `analyze` | 가장 큰 값 |
| `demo` | 합성 데이터로 전체 흐름 시험 (네트워크 불필요) | - |

옵션: `--data-dir`, `--results-dir`, `--log-level DEBUG`

출력 형식 (`python main.py validate`, 실제 데이터 기준 일부 행):

```
[18:40:02] INFO heart: ── validate ──
[18:40:02] INFO heart: 원본 '?' 결측 표기: {'ca': 4, 'thal': 2}
   검사       변수     결과   상세
  스키마       전체    PASS   14개 컬럼 확인
  행 수        전체    PASS   303행 (기대 303행)
  범주 코드    thal    PASS   관측 [3, 6, 7]
  생리적 범위  chol    PASS   126~564 mg/dl
  결측         ca      WARN   4건 (1.3%)
```

## 4. 폴더 구조와 모듈 설계

```
project_Python_Domain/
├── README.md                   # 이 문서 (저장소 메인 화면)
├── .github/workflows/tests.yml # push마다 pytest 자동 실행
└── 3차팀프로젝트/
    ├── main.py                 # 실행 진입점 (check / download / validate / analyze / all / demo)
    ├── src/heart/
    │   ├── config.py           # 경로(환경변수) · URL · 변수 정의(코드 집합, 생리적 범위, 실제 타입)
    │   ├── data_io.py          # 다운로드 · 포맷 검사 · 원본/정제 로딩 · 사용자 정의 예외
    │   ├── validate.py         # 코드 · 범위 · 단위 · 결측 · 중복 · IQR 검증 → 보고서
    │   ├── analysis.py         # explore · 기술통계 · 타입 종합표 · 집단 비교 검정
    │   ├── db.py               # DuckDB 메모리 DB SQL 조회
    │   ├── plots.py            # 그래프 (Figure 반환, 저장 분리)
    │   └── sample.py           # 원본과 같은 포맷의 합성 데이터 (테스트 · 데모용)
    ├── tests/                  # pytest 71개 (네트워크 없이 실행)
    ├── notebooks/
    │   ├── 01_colab_run.ipynb               # 코랩 실행용
    │   └── 02_reference_full_analysis.ipynb # 14개 변수 전체 해설 + 실제 실행 결과
    ├── requirements.txt · environment.yml · pyproject.toml
    ├── .env.example            # 경로 설정 예시 (비밀값 없음)
    ├── data/                   # 실행 시 생성, git 제외
    └── results/                # 실행 시 생성, git 제외
```

```mermaid
flowchart LR
  A[UCI processed.cleveland.data] -->|download_data<br/>직접 링크 → zip| B[check_raw_text<br/>14열 · 숫자 또는 ?]
  B --> C[load_raw<br/>df_raw]
  C --> D[clean<br/>? → NaN · int64 · target]
  D --> E[validate<br/>PASS / WARN / FAIL]
  D --> F[analysis<br/>기술통계 · 종합표 · 검정]
  D --> G[(DuckDB heart)]
  E & F & G --> H[results/ tables · figures · run.log]
```

**설계 원칙**
- **계층 분리:** 설정(`config`) → 입출력(`data_io`) → 검증(`validate`) → 분석(`analysis`) → 표현(`plots`, `main`). 아래 계층은 위 계층을 모릅니다.
- **순수 함수:** 검증 · 분석 함수는 DataFrame을 받아 DataFrame을 돌려주고 파일을 쓰지 않습니다. 저장은 `main.py`만 합니다. 그래서 노트북과 테스트에서 그대로 재사용됩니다.
- **설정 한곳:** 허용 코드 · 생리적 범위 · 타입은 `config.py`의 dict 하나만 고치면 모든 검사와 표에 반영됩니다. 다른 UCI 병원 데이터(Hungarian 등)로 확장할 때도 이 파일만 바꿉니다.
- **의존성 주입:** `download_data(fetcher=...)`로 네트워크 함수를 바꿔 끼울 수 있어 테스트가 인터넷 없이 돕니다.

## 5. 데이터 설명

| 항목 | 내용 |
|---|---|
| 출처 | UCI Machine Learning Repository, Heart Disease (Janosi · Steinbrunn · Pfisterer · Detrano, 1988), DOI [10.24432/C52P4X](https://doi.org/10.24432/C52P4X) |
| 파일 | `processed.cleveland.data` (Cleveland Clinic Foundation) |
| 라이선스 | CC BY 4.0 |
| 크기 | 303행 × 14열 (원래 76개 변수 중 연구에서 쓰는 14개) |
| 포맷 | 헤더 없는 쉼표 구분 텍스트, 정수도 `63.0`처럼 기록, 결측은 `?` |
| 결측 | `ca` 4건, `thal` 2건 (6행, 2.0%) |
| 타깃 | `num` 0 = 협착 < 50%, 1~4 = 협착 > 50% → 분석용 `target = (num > 0)` |

### 변수 사전

| 변수 | 임상 의미 | 단위 / 코드 | 실제 타입 |
|---|---|---|---|
| `age` | 나이 | 세 | 연속형 |
| `sex` | 성별 | 1 남, 0 여 | 이진 |
| `cp` | 흉통 유형 | 1 전형적 협심증, 2 비전형적, 3 비협심성, 4 무증상 | 명목형 |
| `trestbps` | 입원 시 안정 수축기 혈압 | mmHg | 연속형 |
| `chol` | 혈청 총콜레스테롤 | mg/dl | 연속형 |
| `fbs` | 공복혈당 > 120 mg/dl | 1 예, 0 아니오 | 이진 |
| `restecg` | 안정 시 심전도 | 0 정상, 1 ST-T 이상, 2 좌심실 비대 | 명목형 |
| `thalach` | 운동부하 최대 심박수 | bpm | 연속형 |
| `exang` | 운동 유발 협심증 | 1 예, 0 아니오 | 이진 |
| `oldpeak` | 운동 후 ST 분절 하강 | mm (0.1 mV) | 연속형 |
| `slope` | 최대 운동 시 ST 기울기 | 1 상승, 2 평탄, 3 하강 | 순서형(약) |
| `ca` | 형광투시로 조영된 주요 혈관 수 | 0~3 개 | 순서형 |
| `thal` | 탈륨 심근관류 스캔 | 3 정상, 6 고정 결손, 7 가역 결손 | 명목형 |
| `num` | 관상동맥 조영술 진단 | 0~4 | 순서형 → 이진 타깃 |

## 6. 결과 요약

실제 Cleveland 데이터로 실행한 결과입니다. 자세한 해설과 표 · 그래프는 [참고 노트북](3차팀프로젝트/notebooks/02_reference_full_analysis.ipynb)에 있습니다.

1. **포맷:** 원본을 그대로 읽으면 11개 컬럼이 float64, `?` 때문에 `ca` · `thal`은 object, `num`만 int64입니다. `non-null 303`은 결측이 숨은 착시이고, `?`를 결측으로 읽어야 `ca` 299 · `thal` 301이 드러납니다.
2. **단위 · 코드 검증:** 9개 범주형 모두 문서에 정의된 코드만 있고, 5개 연속형 모두 생리적 범위 안입니다(FAIL 0건). `chol = 0` 같은 결측 대용 값과 중복 행도 없습니다.
3. **이상치:** IQR 이상치(혈압 200, 콜레스테롤 564, ST 하강 6.2, 최대 심박 71)는 같은 환자의 다른 소견과 앞뒤가 맞아 **실제 환자값으로 유지**합니다.
4. **타입 구분:** 정제 후 숫자형 14개 중 진짜 연속형은 5개뿐이고, 9개는 이진 · 명목 · 순서형 코드입니다. 예를 들어 `thal`(3 · 6 · 7)의 평균 4.73은 의미가 없습니다.
5. **질환과의 관련성:** 검사 결과 변수(`ca`, `thal`, `oldpeak`, `thalach`, `exang`, `cp`)가 위험인자 변수(`chol`, `trestbps`, `fbs`)보다 강하게 관련됩니다. `cp = 4`(무증상)의 질환율이 72.9%로 가장 높아, `cp`를 숫자 크기순이 아닌 명목형으로 다뤄야 합니다.

### 실제 코랩 실행 결과

UCI 원본 303행으로 코랩에서 실행한 코드와 출력입니다. 그래프 두 장은 [참고 노트북](3차팀프로젝트/notebooks/02_reference_full_analysis.ipynb)의 실행 결과를 그대로 꺼냈고, 나머지는 파트별 코드와 출력 표입니다.

**① 로딩과 `info()` 비교 (1번)** — 원본은 float64·object, 정제본은 int64로 정리되고 `?`는 `ca` 4건, `thal` 2건

![로딩과 dtype 비교](3차팀프로젝트/docs/images/01_loading_info.png)

**② 포맷·단위 검증 (1번)** — 9개 범주 코드와 5개 연속형 범위 모두 위반 0건

![코드·범위 검증](3차팀프로젝트/docs/images/07_validation.png)

**③ 숫자로 저장됐지만 실제로는 범주형·순서형인 변수 (종합표)**

![타입 종합표](3차팀프로젝트/docs/images/08_type_summary.png)

**④ 연속형 분포: 정상 vs 질환** — 질환군은 `thalach`가 낮고 `oldpeak`가 높음

![연속형 박스플롯](3차팀프로젝트/docs/images/09_box_by_target.png)

**⑤ 범주형 코드별 질환율** — `cp = 4`(무증상) 73%, `ca`는 0→3으로 단조 증가

![코드별 질환율](3차팀프로젝트/docs/images/10_rate_by_code.png)

<details>
<summary><b>파트별 코드와 실행 결과 펼치기 (2번 ~ 5번)</b></summary>

**2번 · 인구·증상 (`age`, `sex`, `cp`, `exang`)**

![2번 파트](3차팀프로젝트/docs/images/02_part2_demographics.png)

**3번 · 혈압·혈액 (`trestbps`, `chol`, `fbs`): 임상 기준 구간별 질환율**

![3번 파트 구간별](3차팀프로젝트/docs/images/03_part3_bp_chol_bins.png)

**3번 · IQR 이상치와 상관계수**

![3번 파트 IQR](3차팀프로젝트/docs/images/04_part3_iqr_corr.png)

**4번 · 심전도·운동부하 (`restecg`, `thalach`, `oldpeak`, `slope`), DuckDB 집계 포함**

![4번 파트](3차팀프로젝트/docs/images/05_part4_ecg_exercise.png)

**5번 · 영상·타깃 (`ca`, `thal`, `num`)**

![5번 파트](3차팀프로젝트/docs/images/06_part5_imaging_target.png)

</details>

## 7. 알고리즘 · 자료구조 선택

| 작업 | 선택 | 대안과 비교 | 복잡도 (n = 행, p = 열) |
|---|---|---|---|
| 포맷 검사 | 한 줄씩 1회 훑기 (`check_raw_text`) | `read_csv` 후 검사하면 열 개수 오류가 조용히 NaN으로 바뀜 | O(n·p) |
| 허용 코드 검사 | `set` 차집합 | 리스트 `in`은 O(k), 집합은 O(1) 조회 | O(n) |
| 정수 컬럼 판정 | `np.mod(x, 1) == 0` 벡터 연산 | 파이썬 반복문보다 수십 배 빠름 | O(n) |
| 이상치 후보 | IQR 1.5배 규칙 | z-score는 정규분포 가정, `chol` · `oldpeak`이 치우쳐 부적합 | O(n log n) (분위수) |
| 연속형 집단 비교 | Mann-Whitney U | t-검정은 정규성 가정, 치우친 분포 · 이상치에 민감 | O(n log n) |
| 범주형 집단 비교 | 카이제곱 + 기대빈도 점검, 2×2는 Fisher 정확검정 병기 | 기대빈도 < 5(예: `restecg = 1`, 4명)면 카이제곱 근사가 부정확해 `가정 위반` 표시 | O(n) + 표 크기 |
| 순서 관계 | Spearman 순위상관 | Pearson은 선형 · 등간격 가정, `ca` · `slope`는 순서만 의미 | O(n log n) |
| SQL 조회 | DuckDB 메모리 DB | MySQL 서버 대비 설치 · 계정이 필요 없어 코랩에서 바로 실행 | 열 기반 벡터 실행 |

데이터가 303행이라 모든 단계가 1초 안에 끝나지만, 반복문 대신 벡터 연산을 쓰는 원칙은 메인 3차 프로젝트의 대용량 시계열에도 그대로 적용됩니다.

## 8. 오류 처리와 로그

| 상황 | 처리 |
|---|---|
| 네트워크 차단 · 타임아웃(30초) | 직접 링크 → zip 순서로 재시도, 둘 다 실패하면 `DataDownloadError`에 원인과 수동 배치 방법 안내 |
| 받은 내용이 HTML 오류 페이지 등 | 포맷 검사 실패로 저장하지 않음 (`DataFormatError`) |
| 다운로드 중 끊김 | 임시 파일에 쓴 뒤 이름 변경(atomic write)이라 깨진 파일이 남지 않음 |
| 파일 없음 | `FileNotFoundError`에 `download` 명령과 `HEART_DATA_DIR` 안내 |
| 열 개수가 다른 줄, `?` 외의 문자 | 몇 번째 줄인지와 값을 담은 `DataFormatError` |
| 필수 컬럼 누락, 0행, 타깃 결측 | `clean()`에서 즉시 `DataFormatError` |
| 행 수가 303이 아님 | 경고 로그 + 보고서 WARN |
| 한 집단만 있음, 코드가 하나뿐, 타깃이 0/1이 아님 | `ValueError` (검정 불가) |
| 잘못된 SQL, 위험한 테이블 이름 | 쿼리를 담은 `RuntimeError`, 이름은 정규식으로 검증 |

모든 단계는 `logging`으로 시각 · 수준 · 모듈과 함께 화면과 `results/run.log`에 기록됩니다. `main.py`는 오류를 잡아 종료 코드(1, 2)로 돌려줘 스크립트 · CI에서 실패를 알 수 있습니다.

## 9. 테스트

```bash
python -m pytest            # 71 passed
```

| 파일 | 검증 내용 |
|---|---|
| `test_config.py` | 14개 컬럼 · 파트 배분 누락 없음, 정의 dict 일관성, 경로 우선순위(인자 > 환경변수 > 기본), `.env` 로딩 |
| `test_data_io.py` | `?` 결측 처리 · dtype 변환, 빈 파일 · 열 개수 오류 · 문자 값 · HTML 응답 거부, 다운로드 건너뛰기 · zip 대체 · 실패 시 파일 미생성 |
| `test_validate.py` | 허용 밖 코드 · 범위 밖 값 감지, 경계값 포함, 결측은 코드 위반 아님, 0 결측 대용 · 중복 · 정수 단위 소수, IQR 경계(상수 · 빈 · NaN · 음수 k) |
| `test_analysis.py` | 타입 종합표 9개 범주 표시, 권장 dtype 변환, 집단 비교 오류 경계, 기대빈도 가정 위반 표시 · Fisher, DuckDB 결과 = pandas 결과 |
| `test_pipeline.py` | `main.py` 전체 흐름(데모), 데이터 없을 때 종료 코드 1 |

테스트는 원본과 같은 포맷의 합성 데이터(`sample.py`)와 손으로 만든 3행 파일로 돌기 때문에 네트워크가 없어도 됩니다. 저장소에 push하면 GitHub Actions가 Python 3.10 · 3.12에서 자동으로 실행합니다.

## 10. 재현성

- **의존성:** `requirements.txt`(코랩 · pip), `environment.yml`(conda, Python 3.12). 코랩 기본 버전(numpy 2.0 · pandas 2.2)과 최신 버전(pandas 3.0) 양쪽에서 테스트를 통과했습니다.
- **데이터 위치:** 코드에 경로를 고정하지 않습니다. 우선순위는 `--data-dir` 인자 > `HEART_DATA_DIR` 환경변수(또는 `.env`) > `./data`.
- **데이터 버전:** UCI 공식 파일을 그대로 쓰고 행 수(303) · 결측 개수(6)를 검증 보고서로 확인합니다.
- **난수:** 합성 데이터는 `seed`로 고정되어 같은 결과가 나옵니다.

## 11. 보안 · 데이터 취급 방침

- 이 프로젝트는 **비밀번호 · API 키 · 토큰이 필요 없습니다.** DuckDB는 계정 없는 메모리 DB입니다.
- 경로 설정은 `.env`로 분리하고 `.env`는 `.gitignore`로 제외합니다. 예시는 `.env.example`에만 둡니다.
- 데이터는 이름 · 생년월일 같은 식별 정보가 없는 공개 연구 데이터(CC BY 4.0)지만, 의료 데이터 취급 습관을 위해 **원본 데이터와 결과 파일은 저장소에 올리지 않고**(`data/`, `results/`, `*.csv` 제외) 실행할 때 내려받습니다.
- 다운로드는 고정된 UCI https 주소만 쓰고, 받은 내용은 포맷 검사를 통과해야 저장됩니다.
- 메인 3차 프로젝트에서 실제 DB 접속 정보가 필요해지면 코랩 `보안 비밀(userdata)` 또는 환경변수로 읽고 코드 · 노트북에 직접 쓰지 않습니다.

## 12. 한계

**데이터의 한계**

- **선택 편향:** 일반 인구가 아니라 이미 조영술을 받으러 온 환자 집단이라 결과를 일반 인구로 일반화할 수 없습니다(`cp = 4` 역설이 대표적).
- **작은 표본:** 1988년 단일 병원 303명이고, 일부 코드는 n이 매우 작습니다(`restecg = 1` 4명, `slope = 3` 21명, `num = 4` 13명). 해당 칸의 결론은 불안정합니다.
- **정보 부족:** 복약(스타틴 · 베타차단제), 흡연, 폐경 여부가 없어 `chol` · `thalach` 해석에 한계가 있습니다. `num` 1~4 등급의 정확한 정의도 문서에 없습니다.
- **측정 시점 · 기준:** `trestbps`는 입원 시 측정이라 긴장으로 높게 나왔을 수 있고, `fbs`는 120 mg/dl 기준이라 현재 당뇨 기준(126)과 다릅니다.
- **인과 판단 불가:** 상관계수와 집단별 비율만으로는 인과관계를 말할 수 없습니다. 이번 단계는 검증 · 탐색까지이며 예측 모델은 다루지 않습니다.

**작업 과정의 한계 (팀 보고서)**

- 변수명이 가진 세부 임상 의미를 파악하는 데 시간이 오래 걸렸습니다.
- 팀원 모두가 같은 공간에서 실행할 수 있도록 공용 코랩 환경을 구성했지만, 백업되는 경우가 있었습니다.
- 결측치 · 이상치가 가진 의미를 파악하고, 전처리를 어떤 기준으로 해야 하는지 정하는 데 시간이 오래 걸렸습니다.
- 명목형 · 이진형 · 순서형 · 연속형 중 실제로 어떤 구조인지 구분하는 데 어려움이 있었습니다.

## 13. 팀 작업 중 실제 실수와 해결

파트별 분석을 취합하면서 1번(총괄)이 코드 출력과 대조해 찾은 오류입니다. 모두 보고서 제출 전에 바로잡았고, 같은 실수가 다시 나오지 않도록 이 저장소의 코드와 테스트에 반영했습니다.

| 파트 | 항목 | 처음 기재 | 확인 결과 | 확인 방법 | 재발 방지 (이 저장소) |
|---|---|---|---|---|---|
| 2번 | `age` 최빈값 | 57세 | **58세 (19명)** | `df['age'].value_counts().head()` | 수치는 손으로 옮기지 않고 출력 표를 그대로 첨부 (`results/tables/`) |
| 4번 | `restecg` 결측 | 1개 | **0개** | `df['restecg'].isna().sum()` | 결측은 `validate.run_validation()`이 변수별로 자동 집계 |
| 4번 | `oldpeak` 단위 | mV | **mm (= 0.1 mV)** | UCI `.names` 문서, ST 하강은 mm로 기록하는 관례 | 단위를 `config.PLAUSIBLE`에 한 번만 정의하고 보고서가 그 값을 사용 |
| 4번 | `restecg` 의미 | 운동 중 최대 심박수 (`thalach`와 혼동) | **안정 시 심전도 결과** | `.names` 문서 | 변수 의미를 `config.VAR_LABELS` 한곳에서 관리 |
| 4번 | `oldpeak` 값 범위 | 0~0.6 | **0~6.2** | `df['oldpeak'].max()` | 범위는 `check_ranges()`가 관측값에서 직접 계산 |
| 5번 | `ca` 실제 타입 | 연속형 | **순서형** | 0~3 개수 코드이고 질환율이 26→68→82→85%로 단조 증가 | 타입을 `config.VAR_TYPES`에 정의, 테스트가 범주형 9개 · 연속형 5개를 확인 |
| 5번 | `num` 의미 · 단위 | `thal`과 같은 설명, 단위 "명" | **관상동맥 조영술 진단, 순서형 → 이진 타깃** | `.names` 문서 | 위와 같음 |
| 5번 | `ca` · `num` 코드 | "코드가 0, 1, 2, 4" | **`ca` 0~3, `num` 0~4** | `value_counts()` | `check_codes()`가 허용 코드 집합과 관측 코드를 나란히 출력 |
| 공통 | dtype 기준 | 원본과 정제본 dtype을 섞어 기재 | **원본은 float64 · object, 정제본은 int64** | `df_raw.dtypes` vs `df.dtypes` | `dtype_comparison()`이 두 기준을 한 표에 나란히 표시, 보고서 표에는 "int64 (원본 float64)"로 병기 |
| 2번 · 5번 | 공용 코랩 셀 | `NameError`로 실행이 멈춘 상태 | **`df`, `explore()` 같은 이름이 정의되기 전에 파트 셀이 실행됨 (공통 세팅 셀 미실행 또는 런타임 재시작 후 일부만 실행)** | `런타임 > 모두 실행`으로 재실행 | 함수를 `src/heart` 모듈로 분리해 셀 실행 순서에 의존하지 않게 하고, 실행 노트북은 위에서부터 한 번에 돌도록 구성. `pytest`와 GitHub Actions가 매 push마다 전체 흐름을 검증 |

**정리하면** 실수는 대부분 ① 출력값을 손으로 옮겨 적다가 생긴 오기, ② 비슷한 변수(`restecg` · `thalach`, `ca` · `num` · `thal`)의 의미 혼동, ③ 원본 · 정제본 기준 혼동, ④ 노트북 셀 실행 순서 문제였습니다. 그래서 정의는 `config.py` 한곳에, 수치는 코드가 직접 만든 표로, 실행은 모듈 import와 자동 테스트로 바꿨습니다.

## 14. 팀 역할

직업훈련 2조 5명. 각 파트는 `config.PARTS`와 그림 `results/figures/part*.png`에 대응합니다.

| 파트 | 담당 영역 | 변수 |
|---|---|---|
| 1번 (총괄, Jaesoon) | 로딩 · `info()` 해석 · 결측 처리 · 검증 · 종합표 · 취합 | 전체 |
| 2번 | 인구 · 증상 | `age`, `sex`, `cp`, `exang` |
| 3번 | 혈압 · 혈액 | `trestbps`, `chol`, `fbs` |
| 4번 | 심전도 · 운동부하 | `restecg`, `thalach`, `oldpeak`, `slope` |
| 5번 | 영상 · 타깃 | `ca`, `thal`, `num` |
