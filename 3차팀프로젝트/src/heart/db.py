"""DuckDB 메모리 DB에 DataFrame을 테이블로 등록하고 SQL로 조회합니다.

서버·계정이 필요 없는 메모리 DB라 비밀번호나 접속 정보가 없습니다.
"""
from __future__ import annotations

import logging
import re

import pandas as pd

logger = logging.getLogger(__name__)

_IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


class HeartDB:
    """`with HeartDB(df) as db: db.sql('SELECT ...')` 형태로 씁니다."""

    def __init__(self, df: pd.DataFrame | None = None, table: str = "heart"):
        try:
            import duckdb
        except ImportError as exc:  # pragma: no cover
            raise ImportError("duckdb가 필요합니다: pip install duckdb") from exc
        self._duckdb = duckdb
        self.con = duckdb.connect()  # 메모리 DB
        if df is not None:
            self.register(df, table)

    def register(self, df: pd.DataFrame, table: str = "heart") -> None:
        if not _IDENT.match(table):
            raise ValueError(f"테이블 이름은 영문·숫자·밑줄만 쓸 수 있습니다: {table!r}")
        self.con.register(table, df)
        logger.info("DuckDB 테이블 등록: %s (%d행)", table, len(df))

    def sql(self, query: str) -> pd.DataFrame:
        """SQL 결과를 DataFrame으로. 실패하면 쿼리를 메시지에 담아 다시 던집니다."""
        try:
            return self.con.execute(query).df()
        except self._duckdb.Error as exc:
            raise RuntimeError(f"SQL 실행 실패: {exc}\n쿼리: {query.strip()}") from exc

    def close(self) -> None:
        self.con.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


# 과제에서 쓰는 예시 쿼리 (num 등급별 분포와 평균)
NUM_SUMMARY_SQL = """
SELECT num, COUNT(*) AS n,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct,
       ROUND(AVG(age), 1) AS avg_age, ROUND(AVG(thalach), 1) AS avg_thalach
FROM heart GROUP BY num ORDER BY num
"""
