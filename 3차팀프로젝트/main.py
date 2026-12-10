"""3-1차 프로젝트 실행 진입점.

    python main.py check      # 패키지 · 경로 · 데이터 파일 점검
    python main.py download   # UCI에서 원본 내려받기
    python main.py validate   # 포맷 · 단위 · 코드 검증 보고서
    python main.py analyze    # 기술통계 · 타입 구분 · 질환군 비교 · 그래프
    python main.py all        # download → validate → analyze (기본값)
    python main.py demo       # 합성 데이터로 전체 흐름 시험 (네트워크 불필요)

옵션: --data-dir, --results-dir (환경변수 HEART_DATA_DIR, HEART_RESULTS_DIR 대신)
결과: results/tables/*.csv, results/figures/*.png, results/run.log
"""
from __future__ import annotations

import argparse
import importlib
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from heart import analysis, config, data_io, validate  # noqa: E402

logger = logging.getLogger("heart")

REQUIRED = ["numpy", "pandas", "scipy", "matplotlib", "duckdb"]


def setup_logging(results_dir: Path, level: str = "INFO") -> None:
    results_dir.mkdir(parents=True, exist_ok=True)
    fmt = logging.Formatter("[%(asctime)s] %(levelname)s %(name)s: %(message)s", "%H:%M:%S")
    root = logging.getLogger()
    root.handlers.clear()
    root.setLevel(level)
    for h in (logging.StreamHandler(sys.stdout),
              logging.FileHandler(results_dir / "run.log", encoding="utf-8")):
        h.setFormatter(fmt)
        root.addHandler(h)


def save_table(df, paths: config.Paths, name: str, index: bool = True) -> Path:
    paths.tables_dir.mkdir(parents=True, exist_ok=True)
    out = paths.tables_dir / f"{name}.csv"
    df.to_csv(out, index=index, encoding="utf-8-sig")   # 엑셀에서 한글이 깨지지 않게
    logger.info("표 저장: %s", out)
    return out


# ---------------------------------------------------------------------------
# 명령
# ---------------------------------------------------------------------------
def cmd_check(paths: config.Paths) -> int:
    ok = True
    for name in REQUIRED:
        try:
            mod = importlib.import_module(name)
            logger.info("패키지 %-10s %s", name, getattr(mod, "__version__", "?"))
        except ImportError:
            logger.error("패키지 %s 없음 → pip install -r requirements.txt", name)
            ok = False
    logger.info("데이터 파일: %s (%s)", paths.data_file,
                "있음" if paths.data_file.exists() else "없음 → python main.py download")
    logger.info("결과 폴더 : %s", paths.results_dir)
    return 0 if ok else 1


def cmd_download(paths: config.Paths) -> int:
    data_io.download_data(paths.data_file)
    return 0


def cmd_validate(paths: config.Paths) -> int:
    df_raw = data_io.load_raw(paths.data_file)
    logger.info("원본 '?' 결측 표기: %s", data_io.count_missing_markers(df_raw).to_dict())
    df = data_io.clean(df_raw)
    report = validate.run_validation(df)
    save_table(report, paths, "01_validation_report", index=False)
    save_table(validate.check_codes(df), paths, "02_code_check", index=False)
    save_table(validate.check_ranges(df), paths, "03_range_check", index=False)
    save_table(validate.outlier_table(df), paths, "04_iqr_outliers", index=False)
    print(report.to_string(index=False))
    if validate.has_failures(report):
        logger.error("FAIL 항목이 있습니다. 01_validation_report.csv를 확인하세요.")
        return 2
    return 0


def cmd_analyze(paths: config.Paths) -> int:
    import matplotlib
    matplotlib.use("Agg")          # 화면 없이 파일로만 저장 (서버·코랩 !python 실행)
    from heart import plots
    from heart.db import NUM_SUMMARY_SQL, HeartDB

    df_raw = data_io.load_raw(paths.data_file)
    df = data_io.clean(df_raw)

    save_table(analysis.dtype_comparison(df_raw, df), paths, "10_dtype_comparison")
    save_table(analysis.missing_summary(df), paths, "11_missing")
    save_table(analysis.describe_continuous(df), paths, "12_describe_continuous")
    save_table(analysis.value_count_table(df), paths, "13_value_counts", index=False)
    save_table(analysis.type_summary(df_raw, df), paths, "14_type_summary")
    save_table(analysis.compare_continuous(df), paths, "20_compare_continuous")
    save_table(analysis.category_rates(df), paths, "21_category_rates", index=False)
    save_table(analysis.spearman_with(df).to_frame("spearman_rho"), paths, "22_spearman_num")
    with HeartDB(df) as db:
        save_table(db.sql(NUM_SUMMARY_SQL), paths, "23_num_summary_sql", index=False)

    plots.setup_korean_font()
    for part, cols in config.PARTS.items():
        plots.save_fig(plots.plot_cols(df, cols), paths.figures_dir / f"part{part}.png")
    plots.save_fig(plots.plot_box_by_target(df), paths.figures_dir / "box_by_target.png")
    plots.save_fig(plots.plot_rate_by_code(df), paths.figures_dir / "rate_by_code.png")

    logger.info("종합표(숫자인데 범주형):\n%s",
                analysis.type_summary(df_raw, df)[["정제 dtype", "실제 타입"]].to_string())
    return 0


def cmd_demo(paths: config.Paths) -> int:
    from heart.sample import write_sample
    demo_paths = config.Paths(paths.results_dir / "demo_data", paths.results_dir / "demo")
    write_sample(demo_paths.data_file)
    logger.info("합성 데이터로 실행합니다 (실제 환자 데이터 아님): %s", demo_paths.data_file)
    rc = cmd_validate(demo_paths)
    return max(rc if rc != 2 else 0, cmd_analyze(demo_paths))   # 합성 데이터는 FAIL 허용


COMMANDS = {"check": cmd_check, "download": cmd_download, "validate": cmd_validate,
            "analyze": cmd_analyze, "demo": cmd_demo}


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="UCI Heart Disease (Cleveland) 검증·분석")
    p.add_argument("command", nargs="?", default="all", choices=[*COMMANDS, "all"])
    p.add_argument("--data-dir", help="원본 데이터 폴더 (기본: HEART_DATA_DIR 또는 ./data)")
    p.add_argument("--results-dir", help="결과 폴더 (기본: HEART_RESULTS_DIR 또는 ./results)")
    p.add_argument("--log-level", default="INFO", choices=["DEBUG", "INFO", "WARNING"])
    args = p.parse_args(argv)

    config.load_env_file()          # .env가 있으면 경로 설정을 읽음 (없으면 무시)
    paths = config.get_paths(args.data_dir, args.results_dir)
    setup_logging(paths.results_dir, args.log_level)

    steps = ["download", "validate", "analyze"] if args.command == "all" else [args.command]
    try:
        rc = 0
        for step in steps:
            logger.info("── %s ──", step)
            rc = max(rc, COMMANDS[step](paths))
        return rc
    except FileNotFoundError as exc:
        logger.error("%s", exc)
        return 1
    except data_io.HeartDataError as exc:
        logger.error("%s: %s", type(exc).__name__, exc)
        return 1


if __name__ == "__main__":
    sys.exit(main())
