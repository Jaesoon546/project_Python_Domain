import numpy as np
import pandas as pd
import pytest

from heart import analysis, config
from heart.db import NUM_SUMMARY_SQL, HeartDB


def test_explore_contains_every_column(df):
    text = analysis.explore(df, ["age", "cp"])
    assert "[age]" in text and "[cp]" in text and "value_counts" in text


def test_dtype_comparison_shows_raw_vs_clean(df_raw, df):
    t = analysis.dtype_comparison(df_raw, df)
    assert t.loc["age", "원본 dtype"] == "float64"
    assert t.loc["age", "정제 dtype"] == "int64"
    assert t.loc["num", "원본 dtype"] == "int64"


def test_missing_summary_only_lists_missing(df):
    m = analysis.missing_summary(df)
    assert set(m.index) == {"ca", "thal"}


def test_value_count_table_percent_sums_to_100(df):
    vc = analysis.value_count_table(df, ["sex", "ca"])
    for _, g in vc.groupby("변수"):
        assert g["n"].sum() == len(df)
        assert abs(g["비율(%)"].sum() - 100) < 0.5
    assert "결측" in vc["코드"].tolist()


def test_type_summary_flags_nine_coded_variables(df_raw, df):
    t = analysis.type_summary(df_raw, df)
    assert (t["숫자인데 범주?"] == "예").sum() == 9
    assert set(t.index[t["숫자인데 범주?"] == ""]) == set(config.CONTINUOUS)


def test_to_typed_dtypes(df):
    typed = analysis.to_typed(df)
    assert isinstance(typed["cp"].dtype, pd.CategoricalDtype)
    assert typed["slope"].cat.ordered
    assert str(typed["ca"].dtype) == "Int64"
    assert df["cp"].dtype == np.int64           # 원본은 바뀌지 않음


def test_compare_continuous_detects_shift(df):
    res = analysis.compare_continuous(df)
    assert res.loc["thalach", "차이(질환-정상)"] < 0   # 합성 데이터: 질환군 심박 낮게 생성
    assert res["MWU p값"].between(0, 1).all()


def test_compare_requires_two_groups(df):
    with pytest.raises(ValueError, match="한 집단"):
        analysis.compare_continuous(df[df[config.TARGET] == 0])


def test_compare_rejects_non_binary_target(df):
    with pytest.raises(ValueError, match="0/1"):
        analysis.compare_continuous(df, target="num")


def test_category_rates_flags_small_expected_counts(make_df):
    rows = [{"restecg": 0, "num": i % 2} for i in range(40)] + [{"restecg": 1, "num": 1}]
    df = make_df(rows)
    df[config.TARGET] = (df["num"] > 0).astype(int)
    rates = analysis.category_rates(df, ["restecg"])
    assert rates["가정 위반"].all()
    assert rates["Fisher p(2x2)"].notna().all()     # 2x2라 Fisher 정확검정 제공


def test_category_rates_rejects_single_code(make_df):
    df = make_df([{"num": 0}, {"num": 1}])
    df[config.TARGET] = [0, 1]
    with pytest.raises(ValueError, match="하나뿐"):
        analysis.category_rates(df, ["sex"])


def test_spearman_sorted_by_abs(df):
    rho = analysis.spearman_with(df)
    assert list(rho.abs()) == sorted(rho.abs(), reverse=True)
    assert "num" not in rho.index


def test_heart_rate_achievement(make_df):
    hr = analysis.heart_rate_achievement(make_df([{"age": 60, "thalach": 160}]))
    assert hr.iloc[0] == pytest.approx(1.0)


# ---------------------------------------------------------------- DuckDB
def test_duckdb_query_matches_pandas(df):
    with HeartDB(df) as db:
        out = db.sql(NUM_SUMMARY_SQL)
        assert out["n"].sum() == len(df)
        assert db.sql("SELECT COUNT(ca) AS c FROM heart")["c"][0] == df["ca"].notna().sum()


def test_duckdb_rejects_bad_table_name(df):
    with HeartDB() as db, pytest.raises(ValueError):
        db.register(df, "heart; DROP TABLE x")


def test_duckdb_bad_sql_message_includes_query(df):
    with HeartDB(df) as db, pytest.raises(RuntimeError, match="SELEKT"):
        db.sql("SELEKT 1")
