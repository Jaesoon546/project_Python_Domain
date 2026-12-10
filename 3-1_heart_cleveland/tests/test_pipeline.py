"""main.py 전체 흐름 (합성 데이터, 네트워크 없음)."""
import main
from heart import config
from heart.sample import write_sample


def test_demo_runs_end_to_end(tmp_path):
    assert main.main(["demo", "--results-dir", str(tmp_path)]) == 0
    tables = {p.name for p in (tmp_path / "demo" / "tables").glob("*.csv")}
    assert {"01_validation_report.csv", "14_type_summary.csv", "21_category_rates.csv"} <= tables
    assert len(list((tmp_path / "demo" / "figures").glob("*.png"))) == 6
    assert (tmp_path / "run.log").exists()


def test_validate_and_analyze_with_data_dir(tmp_path):
    write_sample(tmp_path / "data" / config.DATA_FILENAME)
    args = ["--data-dir", str(tmp_path / "data"), "--results-dir", str(tmp_path / "out")]
    assert main.main(["validate", *args]) == 0
    assert main.main(["analyze", *args]) == 0


def test_missing_data_returns_error_code(tmp_path):
    rc = main.main(["validate", "--data-dir", str(tmp_path / "empty"),
                    "--results-dir", str(tmp_path / "out")])
    assert rc == 1


def test_check_command(tmp_path):
    assert main.main(["check", "--results-dir", str(tmp_path)]) == 0
