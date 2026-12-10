from pathlib import Path

from heart import config


def test_14_columns_unique():
    assert len(config.COLUMNS) == 14
    assert len(set(config.COLUMNS)) == 14


def test_parts_cover_every_column_once():
    assigned = sum(config.PARTS.values(), [])
    assert sorted(assigned) == sorted(config.COLUMNS)


def test_continuous_and_categorical_partition_columns():
    assert set(config.CONTINUOUS) | set(config.CATEGORICAL) == set(config.COLUMNS)
    assert not set(config.CONTINUOUS) & set(config.CATEGORICAL)


def test_definitions_reference_known_columns():
    for mapping in (config.VALID_CODES, config.PLAUSIBLE, config.VAR_TYPES, config.VAR_LABELS):
        assert set(mapping) <= set(config.COLUMNS)
    assert set(config.VAR_TYPES) == set(config.COLUMNS)


def test_plausible_ranges_are_ordered():
    for lo, hi, _ in config.PLAUSIBLE.values():
        assert lo < hi


def test_paths_priority_argument_over_env(monkeypatch, tmp_path):
    monkeypatch.setenv(config.ENV_DATA_DIR, str(tmp_path / "env"))
    assert config.get_paths().data_dir == tmp_path / "env"
    assert config.get_paths(data_dir=tmp_path / "arg").data_dir == tmp_path / "arg"


def test_paths_default_inside_project(monkeypatch):
    monkeypatch.delenv(config.ENV_DATA_DIR, raising=False)
    monkeypatch.delenv(config.ENV_RESULTS_DIR, raising=False)
    p = config.get_paths()
    assert p.data_dir == config.PROJECT_ROOT / "data"
    assert p.data_file.name == config.DATA_FILENAME
    assert isinstance(p.figures_dir, Path)


def test_load_env_file_does_not_override(monkeypatch, tmp_path):
    env = tmp_path / ".env"
    env.write_text("# 주석\nHEART_DATA_DIR='/x/data'\nHEART_RESULTS_DIR=/x/out\nBROKEN_LINE\nEMPTY=\n",
                   encoding="utf-8")
    monkeypatch.delenv(config.ENV_DATA_DIR, raising=False)
    monkeypatch.setenv(config.ENV_RESULTS_DIR, "/keep")
    loaded = config.load_env_file(env)
    assert loaded == {"HEART_DATA_DIR": "/x/data"}
    assert config.get_paths().results_dir == Path("/keep")


def test_load_env_file_missing_is_noop(tmp_path):
    assert config.load_env_file(tmp_path / "none.env") == {}
