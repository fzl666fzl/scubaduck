from __future__ import annotations

from pathlib import Path

import duckdb
import pytest


@pytest.fixture
def parquet_source(tmp_path: Path) -> Path:
    path = tmp_path / "events.parquet"
    con = duckdb.connect(":memory:")
    con.execute(
        """
        create table events as
        select *
        from (
          values
            (1, 'build', timestamp '2026-01-01 10:00:00', 120.5),
            (2, 'test', timestamp '2026-01-01 11:00:00', 80.0),
            (3, 'build', timestamp '2026-01-02 09:30:00', 200.0)
        ) as t(id, kind, created_at, duration_ms)
        """
    )
    con.execute("copy events to ? (format parquet)", [str(path)])
    con.close()
    return path


@pytest.fixture
def duckdb_source(tmp_path: Path) -> Path:
    path = tmp_path / "events.duckdb"
    con = duckdb.connect(str(path))
    con.execute(
        """
        create table events as
        select *
        from (
          values
            (1, 'build', timestamp '2026-01-01 10:00:00', 120.5),
            (2, 'test', timestamp '2026-01-01 11:00:00', 80.0)
        ) as t(id, kind, created_at, duration_ms)
        """
    )
    con.close()
    return path
