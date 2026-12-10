import numpy as np
import pandas as pd
import pytest

from heart import validate


def test_clean_sample_has_no_failures(df):
    report = validate.run_validation(df)
    assert not validate.has_failures(report)
    assert set(report["결과"]) <= {"PASS", "WARN"}


def test_invalid_code_is_failure(make_df):
    df = make_df([{}, {"thal": 4.0}, {"cp": 0}])
    codes = validate.check_codes(df).set_index("변수")
    assert codes.loc["thal", "허용 밖 값"] == [4]
    assert codes.loc["cp", "허용 밖 건수"] == 1
    assert validate.has_failures(validate.run_validation(df, expected_rows=3))


def test_missing_values_are_not_invalid_codes(make_df):
    df = make_df([{"ca": np.nan}, {}])
    codes = validate.check_codes(df).set_index("변수")
    assert codes.loc["ca", "허용 밖 건수"] == 0
    assert codes.loc["ca", "결측"] == 1


@pytest.mark.parametrize("col, value", [("age", 150), ("trestbps", 0), ("chol", 900),
                                        ("thalach", 30), ("oldpeak", -1.0)])
def test_out_of_range_is_failure(make_df, col, value):
    ranges = validate.check_ranges(make_df([{}, {col: value}])).set_index("변수")
    assert ranges.loc[col, "범위 밖 건수"] == 1


def test_range_boundaries_are_inclusive(make_df):
    ranges = validate.check_ranges(make_df([{"age": 18}, {"age": 100}])).set_index("변수")
    assert ranges.loc["age", "범위 밖 건수"] == 0


def test_zero_as_missing_detected(make_df):
    z = validate.check_zero_as_missing(make_df([{"chol": 0}, {}]))
    assert z["chol"] == 1 and z["trestbps"] == 0


def test_decimals_in_integer_unit_warns(make_df):
    report = validate.run_validation(make_df([{"age": 50.5}, {}]), expected_rows=2)
    assert ((report["검사"] == "단위(정수)") & (report["변수"] == "age")).any()


def test_duplicate_rows_warn(make_df):
    report = validate.run_validation(make_df([{}, {}]), expected_rows=2)
    row = report[report["검사"] == "중복 행"].iloc[0]
    assert row["결과"] == "WARN" and row["상세"] == "1건"


def test_missing_column_reports_schema_failure(df):
    report = validate.run_validation(df.drop(columns="thal"))
    assert report.iloc[0]["결과"] == "FAIL"


def test_check_functions_raise_on_missing_column(df):
    with pytest.raises(KeyError):
        validate.check_codes(df.drop(columns="cp"))


# ---------------------------------------------------------------- IQR
def test_iqr_finds_extreme_value():
    s = pd.Series([10, 11, 12, 13, 14, 100])
    assert validate.iqr_outliers(s).tolist() == [100]


def test_iqr_constant_series_has_no_outliers():
    assert validate.iqr_outliers(pd.Series([5] * 10)).empty


def test_iqr_ignores_nan_and_handles_empty():
    assert validate.iqr_outliers(pd.Series([np.nan, np.nan])).empty
    assert validate.iqr_outliers(pd.Series([], dtype=float)).empty


def test_iqr_rejects_negative_k():
    with pytest.raises(ValueError):
        validate.iqr_outliers(pd.Series([1, 2, 3]), k=-1)


def test_iqr_larger_k_finds_fewer(df):
    assert len(validate.iqr_outliers(df["oldpeak"], 3)) <= len(validate.iqr_outliers(df["oldpeak"], 1.5))
