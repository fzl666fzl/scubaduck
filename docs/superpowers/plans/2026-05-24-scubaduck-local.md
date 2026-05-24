# ScubaDuck Local Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a small local ScubaDuck-inspired Flask + DuckDB data explorer that can inspect a startup-configured data source, preview rows, run read-only SQL, and render simple aggregate/time-series results.

**Architecture:** Keep the app as a Flask single-process package with focused backend modules for data access, query construction, and SQL safety. Use server-rendered HTML plus native JavaScript and SVG for the browser UI, with JSON APIs between frontend and backend.

**Tech Stack:** Python 3.10+, Flask, DuckDB, sqlparse, pytest, native HTML/CSS/JavaScript.

---

## Source Spec

Implement the approved design in:

```text
D:\creat\ScubaDuck\docs\superpowers\specs\2026-05-24-scubaduck-local-design.md
```

The target GitHub repository for eventual upload is:

```text
https://github.com/fzl666fzl/scubaduck.git
```

`git ls-remote https://github.com/fzl666fzl/scubaduck.git HEAD` returned no HEAD output during planning, so treat the remote as reachable but possibly empty until verified during the publish task.

## File Map

- `D:\creat\ScubaDuck\upstream\`: clone of `ezyang/scubaduck`, used only as reference.
- `D:\creat\ScubaDuck\pyproject.toml`: package metadata and dependencies.
- `D:\creat\ScubaDuck\README.md`: setup, run, supported sources, limitations, and project explanation.
- `D:\creat\ScubaDuck\scubaduck_local\__init__.py`: package marker and version.
- `D:\creat\ScubaDuck\scubaduck_local\safety.py`: read-only SQL validation and bounded query wrapping.
- `D:\creat\ScubaDuck\scubaduck_local\query.py`: safe aggregate and time-series SQL builders.
- `D:\creat\ScubaDuck\scubaduck_local\data.py`: DuckDB connection, data-source loading, schema/sample/query helpers.
- `D:\creat\ScubaDuck\scubaduck_local\server.py`: Flask app factory, routes, JSON error handling.
- `D:\creat\ScubaDuck\scubaduck_local\templates\index.html`: main data explorer shell.
- `D:\creat\ScubaDuck\scubaduck_local\static\styles.css`: dense local-tool styling.
- `D:\creat\ScubaDuck\scubaduck_local\static\app.js`: schema loading, interactions, table rendering, SVG chart rendering.
- `D:\creat\ScubaDuck\examples\create_example_data.py`: script to generate example data.
- `D:\creat\ScubaDuck\examples\events.parquet`: generated local demo data.
- `D:\creat\ScubaDuck\tests\conftest.py`: test fixtures for temporary data sources.
- `D:\creat\ScubaDuck\tests\test_safety.py`: SQL safety tests.
- `D:\creat\ScubaDuck\tests\test_query.py`: query builder tests.
- `D:\creat\ScubaDuck\tests\test_data.py`: DuckDB/Parquet data-layer tests.
- `D:\creat\ScubaDuck\tests\test_server.py`: Flask API tests.

---

### Task 1: Repository Baseline And Upstream Reference

**Files:**
- Create: `D:\creat\ScubaDuck\upstream\`
- Modify: `D:\creat\ScubaDuck\.git\config` if the repository is not initialized or has no `origin`

- [ ] **Step 1: Check repository state**

Run:

```powershell
Set-Location D:\creat\ScubaDuck
git status --short
```

Expected:

- If this is not a git repository, PowerShell prints a fatal git error.
- If it is a git repository, output may be empty or show the existing design/plan docs.

- [ ] **Step 2: Initialize git if needed**

Run only if Step 1 says this is not a git repository:

```powershell
Set-Location D:\creat\ScubaDuck
git init
git branch -M main
```

Expected:

```text
Initialized empty Git repository in D:/creat/ScubaDuck/.git/
```

The exact path separator may differ.

- [ ] **Step 3: Configure the user's GitHub repository as origin**

Run:

```powershell
Set-Location D:\creat\ScubaDuck
$remote = git remote get-url origin 2>$null
if ($LASTEXITCODE -ne 0) {
  git remote add origin https://github.com/fzl666fzl/scubaduck.git
} elseif ($remote -ne "https://github.com/fzl666fzl/scubaduck.git") {
  git remote set-url origin https://github.com/fzl666fzl/scubaduck.git
}
git remote -v
```

Expected:

```text
origin  https://github.com/fzl666fzl/scubaduck.git (fetch)
origin  https://github.com/fzl666fzl/scubaduck.git (push)
```

- [ ] **Step 4: Clone upstream reference if missing**

Run:

```powershell
Set-Location D:\creat\ScubaDuck
if (-not (Test-Path .\upstream\.git)) {
  git clone --depth 1 https://github.com/ezyang/scubaduck.git upstream
}
```

Expected:

```text
Cloning into 'upstream'...
```

If `upstream` already exists, the command prints nothing.

- [ ] **Step 5: Keep upstream out of the local implementation commit**

Create `D:\creat\ScubaDuck\.gitignore` with:

```gitignore
.venv/
__pycache__/
*.py[cod]
.pytest_cache/
.coverage
htmlcov/
instance/
.env
upstream/
```

- [ ] **Step 6: Commit baseline docs and gitignore**

Run:

```powershell
Set-Location D:\creat\ScubaDuck
git add .gitignore docs/superpowers/specs/2026-05-24-scubaduck-local-design.md docs/superpowers/plans/2026-05-24-scubaduck-local.md
git commit -m "docs: add scubaduck local design and plan"
```

Expected:

```text
[main ...] docs: add scubaduck local design and plan
```

If the files were already committed, `git commit` prints that there is nothing to commit.

---

### Task 2: Python Package Skeleton And Dependencies

**Files:**
- Create: `D:\creat\ScubaDuck\pyproject.toml`
- Create: `D:\creat\ScubaDuck\scubaduck_local\__init__.py`
- Create: `D:\creat\ScubaDuck\tests\test_package.py`

- [ ] **Step 1: Write the failing import test**

Create `D:\creat\ScubaDuck\tests\test_package.py`:

```python
def test_package_exposes_version():
    import scubaduck_local

    assert isinstance(scubaduck_local.__version__, str)
    assert scubaduck_local.__version__
```

- [ ] **Step 2: Run the test to verify it fails**

Run:

```powershell
Set-Location D:\creat\ScubaDuck
python -m pytest tests/test_package.py -v
```

Expected:

```text
ModuleNotFoundError: No module named 'scubaduck_local'
```

If `pytest` is not installed yet, this may fail with `No module named pytest`; continue to Step 3 and Step 5.

- [ ] **Step 3: Create package metadata**

Create `D:\creat\ScubaDuck\pyproject.toml`:

```toml
[build-system]
requires = ["setuptools>=69"]
build-backend = "setuptools.build_meta"

[project]
name = "scubaduck-local"
version = "0.1.0"
description = "A small Flask and DuckDB data explorer inspired by ScubaDuck."
readme = "README.md"
requires-python = ">=3.10"
dependencies = [
  "duckdb>=1.1",
  "Flask>=3.0",
  "sqlparse>=0.5",
]

[project.optional-dependencies]
dev = [
  "pytest>=8.0",
]

[tool.setuptools.packages.find]
include = ["scubaduck_local*"]

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["."]
```

- [ ] **Step 4: Create the package marker**

Create `D:\creat\ScubaDuck\scubaduck_local\__init__.py`:

```python
"""Local ScubaDuck-inspired data explorer."""

__version__ = "0.1.0"
```

- [ ] **Step 5: Install the package in editable dev mode**

Run:

```powershell
Set-Location D:\creat\ScubaDuck
python -m pip install -e ".[dev]"
```

Expected:

```text
Successfully installed scubaduck-local
```

Dependency versions may also be listed.

- [ ] **Step 6: Run the package test to verify it passes**

Run:

```powershell
Set-Location D:\creat\ScubaDuck
python -m pytest tests/test_package.py -v
```

Expected:

```text
tests/test_package.py::test_package_exposes_version PASSED
```

- [ ] **Step 7: Commit the skeleton**

Run:

```powershell
Set-Location D:\creat\ScubaDuck
git add pyproject.toml scubaduck_local/__init__.py tests/test_package.py
git commit -m "chore: add python package skeleton"
```

Expected:

```text
[main ...] chore: add python package skeleton
```

---

### Task 3: SQL Safety Module

**Files:**
- Create: `D:\creat\ScubaDuck\scubaduck_local\safety.py`
- Create: `D:\creat\ScubaDuck\tests\test_safety.py`

- [ ] **Step 1: Write the failing safety tests**

Create `D:\creat\ScubaDuck\tests\test_safety.py`:

```python
import pytest

from scubaduck_local.safety import ReadOnlySqlError, assert_read_only_sql, bounded_select


@pytest.mark.parametrize(
    "sql",
    [
        "select * from events",
        " SELECT count(*) FROM events ",
        "with recent as (select * from events) select * from recent",
        "select 'drop table users' as harmless_text",
        "-- comment containing drop table\nselect * from events",
    ],
)
def test_read_only_sql_is_allowed(sql):
    assert_read_only_sql(sql)


@pytest.mark.parametrize(
    "sql",
    [
        "",
        "   ",
        "insert into events values (1)",
        "update events set value = 1",
        "delete from events",
        "drop table events",
        "create table x as select 1",
        "alter table events add column x int",
        "copy events to 'out.parquet'",
        "attach 'other.duckdb'",
        "detach other",
        "install sqlite",
        "load sqlite",
        "pragma version",
        "select * from events; drop table events",
    ],
)
def test_non_read_only_sql_is_rejected(sql):
    with pytest.raises(ReadOnlySqlError):
        assert_read_only_sql(sql)


def test_bounded_select_wraps_query_with_limit():
    wrapped = bounded_select("select * from events", limit=25)

    assert wrapped == 'select * from (select * from events) as "scubaduck_limited" limit 25'


def test_bounded_select_rejects_invalid_limit():
    with pytest.raises(ValueError):
        bounded_select("select * from events", limit=0)
```

- [ ] **Step 2: Run the tests to verify they fail**

Run:

```powershell
Set-Location D:\creat\ScubaDuck
python -m pytest tests/test_safety.py -v
```

Expected:

```text
ModuleNotFoundError: No module named 'scubaduck_local.safety'
```

- [ ] **Step 3: Implement SQL safety**

Create `D:\creat\ScubaDuck\scubaduck_local\safety.py`:

```python
from __future__ import annotations

import re

import sqlparse


class ReadOnlySqlError(ValueError):
    """Raised when a freeform SQL statement is not safe to run as read-only."""


_ALLOWED_STARTS = {"select", "with"}
_DANGEROUS_WORDS = {
    "alter",
    "attach",
    "call",
    "copy",
    "create",
    "delete",
    "detach",
    "drop",
    "export",
    "import",
    "insert",
    "install",
    "load",
    "pragma",
    "replace",
    "truncate",
    "update",
    "vacuum",
}


def _strip_comments_and_strings(sql: str) -> str:
    without_comments = sqlparse.format(sql, strip_comments=True)
    return re.sub(r"('([^']|'')*'|\"([^\"]|\"\")*\")", "''", without_comments)


def _first_keyword(statement: sqlparse.sql.Statement) -> str:
    cleaned = sqlparse.format(str(statement), strip_comments=True).strip()
    cleaned_statements = sqlparse.parse(cleaned)
    if not cleaned_statements:
        return ""
    for token in cleaned_statements[0].flatten():
        if token.is_whitespace:
            continue
        value = token.value.strip().lower()
        if value:
            return value
    return ""


def assert_read_only_sql(sql: str) -> None:
    """Validate that SQL is a single read-only SELECT/WITH statement."""

    if not sql or not sql.strip():
        raise ReadOnlySqlError("SQL query is empty.")

    statements = [statement for statement in sqlparse.parse(sql) if str(statement).strip()]
    if len(statements) != 1:
        raise ReadOnlySqlError("Only one SQL statement is allowed.")

    first = _first_keyword(statements[0])
    if first not in _ALLOWED_STARTS:
        raise ReadOnlySqlError("Only SELECT and WITH queries are allowed.")

    searchable = _strip_comments_and_strings(sql).lower()
    for word in _DANGEROUS_WORDS:
        if re.search(rf"\b{re.escape(word)}\b", searchable):
            raise ReadOnlySqlError(f"SQL keyword '{word.upper()}' is not allowed.")


def bounded_select(sql: str, limit: int) -> str:
    """Wrap a validated read-only query and enforce a backend result limit."""

    if limit < 1:
        raise ValueError("limit must be positive")

    assert_read_only_sql(sql)
    inner = sql.strip().rstrip(";")
    return f'select * from ({inner}) as "scubaduck_limited" limit {int(limit)}'
```

- [ ] **Step 4: Run the safety tests to verify they pass**

Run:

```powershell
Set-Location D:\creat\ScubaDuck
python -m pytest tests/test_safety.py -v
```

Expected:

```text
tests/test_safety.py::test_read_only_sql_is_allowed[...] PASSED
tests/test_safety.py::test_non_read_only_sql_is_rejected[...] PASSED
tests/test_safety.py::test_bounded_select_wraps_query_with_limit PASSED
tests/test_safety.py::test_bounded_select_rejects_invalid_limit PASSED
```

- [ ] **Step 5: Commit SQL safety**

Run:

```powershell
Set-Location D:\creat\ScubaDuck
git add scubaduck_local/safety.py tests/test_safety.py
git commit -m "feat: add read-only sql safety checks"
```

Expected:

```text
[main ...] feat: add read-only sql safety checks
```

---

### Task 4: Structured Query Builders

**Files:**
- Create: `D:\creat\ScubaDuck\scubaduck_local\query.py`
- Create: `D:\creat\ScubaDuck\tests\test_query.py`

- [ ] **Step 1: Write failing query builder tests**

Create `D:\creat\ScubaDuck\tests\test_query.py`:

```python
import pytest

from scubaduck_local.query import QueryBuildError, build_aggregate_sql, build_timeseries_sql, quote_identifier


def test_quote_identifier_escapes_double_quotes():
    assert quote_identifier('a"b') == '"a""b"'


def test_build_aggregate_sql_for_count_by_group():
    sql = build_aggregate_sql(
        table="events",
        metric=None,
        aggregate="count",
        group_by="kind",
        limit=50,
    )

    assert sql == (
        'select "kind", count(*) as "value" '
        'from "events" group by "kind" order by "value" desc limit 50'
    )


def test_build_aggregate_sql_for_average_metric():
    sql = build_aggregate_sql(
        table="events",
        metric="duration_ms",
        aggregate="avg",
        group_by=None,
        limit=20,
    )

    assert sql == 'select avg("duration_ms") as "value" from "events" limit 20'


def test_build_timeseries_sql_with_daily_bucket_and_group():
    sql = build_timeseries_sql(
        table="events",
        time_column="created_at",
        metric="duration_ms",
        aggregate="avg",
        bucket="day",
        group_by="kind",
        limit=100,
    )

    assert sql == (
        "select date_trunc('day', \"created_at\") as \"time\", "
        '"kind", avg("duration_ms") as "value" '
        'from "events" group by "time", "kind" order by "time" asc limit 100'
    )


@pytest.mark.parametrize("aggregate", ["median", "delete", ""])
def test_rejects_unknown_aggregate(aggregate):
    with pytest.raises(QueryBuildError):
        build_aggregate_sql("events", "duration_ms", aggregate, None, 100)


def test_rejects_metricless_non_count():
    with pytest.raises(QueryBuildError):
        build_aggregate_sql("events", None, "avg", None, 100)


def test_rejects_unknown_bucket():
    with pytest.raises(QueryBuildError):
        build_timeseries_sql("events", "created_at", None, "count", "decade", None, 100)
```

- [ ] **Step 2: Run the tests to verify they fail**

Run:

```powershell
Set-Location D:\creat\ScubaDuck
python -m pytest tests/test_query.py -v
```

Expected:

```text
ModuleNotFoundError: No module named 'scubaduck_local.query'
```

- [ ] **Step 3: Implement query builders**

Create `D:\creat\ScubaDuck\scubaduck_local\query.py`:

```python
from __future__ import annotations


class QueryBuildError(ValueError):
    """Raised when structured query parameters cannot produce safe SQL."""


_AGGREGATES = {"count", "sum", "avg", "min", "max"}
_BUCKETS = {"minute", "hour", "day", "week", "month"}


def quote_identifier(identifier: str) -> str:
    if not identifier or not identifier.strip():
        raise QueryBuildError("Identifier cannot be empty.")
    return '"' + identifier.replace('"', '""') + '"'


def _validate_limit(limit: int) -> int:
    if int(limit) < 1:
        raise QueryBuildError("Limit must be positive.")
    return int(limit)


def _aggregate_expr(metric: str | None, aggregate: str) -> str:
    aggregate = aggregate.lower()
    if aggregate not in _AGGREGATES:
        raise QueryBuildError(f"Unsupported aggregate: {aggregate}")
    if aggregate == "count":
        return 'count(*) as "value"'
    if not metric:
        raise QueryBuildError(f"Aggregate '{aggregate}' requires a metric column.")
    return f"{aggregate}({quote_identifier(metric)}) as \"value\""


def build_aggregate_sql(
    table: str,
    metric: str | None,
    aggregate: str,
    group_by: str | None,
    limit: int,
) -> str:
    limit = _validate_limit(limit)
    table_sql = quote_identifier(table)
    value_sql = _aggregate_expr(metric, aggregate)

    if group_by:
        group_sql = quote_identifier(group_by)
        return (
            f"select {group_sql}, {value_sql} "
            f"from {table_sql} group by {group_sql} order by \"value\" desc limit {limit}"
        )

    return f"select {value_sql} from {table_sql} limit {limit}"


def build_timeseries_sql(
    table: str,
    time_column: str,
    metric: str | None,
    aggregate: str,
    bucket: str,
    group_by: str | None,
    limit: int,
) -> str:
    limit = _validate_limit(limit)
    bucket = bucket.lower()
    if bucket not in _BUCKETS:
        raise QueryBuildError(f"Unsupported time bucket: {bucket}")

    table_sql = quote_identifier(table)
    time_sql = quote_identifier(time_column)
    value_sql = _aggregate_expr(metric, aggregate)
    bucket_sql = f"date_trunc('{bucket}', {time_sql})"

    if group_by:
        group_sql = quote_identifier(group_by)
        return (
            f"select {bucket_sql} as \"time\", {group_sql}, {value_sql} "
            f"from {table_sql} group by \"time\", {group_sql} order by \"time\" asc limit {limit}"
        )

    return (
        f"select {bucket_sql} as \"time\", {value_sql} "
        f"from {table_sql} group by \"time\" order by \"time\" asc limit {limit}"
    )
```

- [ ] **Step 4: Run query builder tests to verify they pass**

Run:

```powershell
Set-Location D:\creat\ScubaDuck
python -m pytest tests/test_query.py -v
```

Expected:

```text
tests/test_query.py::test_quote_identifier_escapes_double_quotes PASSED
tests/test_query.py::test_build_aggregate_sql_for_count_by_group PASSED
tests/test_query.py::test_build_aggregate_sql_for_average_metric PASSED
tests/test_query.py::test_build_timeseries_sql_with_daily_bucket_and_group PASSED
```

- [ ] **Step 5: Commit query builders**

Run:

```powershell
Set-Location D:\creat\ScubaDuck
git add scubaduck_local/query.py tests/test_query.py
git commit -m "feat: add structured query builders"
```

Expected:

```text
[main ...] feat: add structured query builders
```

---

### Task 5: DuckDB Data Layer

**Files:**
- Create: `D:\creat\ScubaDuck\scubaduck_local\data.py`
- Create: `D:\creat\ScubaDuck\tests\conftest.py`
- Create: `D:\creat\ScubaDuck\tests\test_data.py`

- [ ] **Step 1: Write shared test fixtures**

Create `D:\creat\ScubaDuck\tests\conftest.py`:

```python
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
```

- [ ] **Step 2: Write failing data-layer tests**

Create `D:\creat\ScubaDuck\tests\test_data.py`:

```python
from __future__ import annotations

import pytest

from scubaduck_local.data import DataSourceError, ScubaDuckDataStore
from scubaduck_local.safety import ReadOnlySqlError


def test_parquet_schema_uses_data_table(parquet_source):
    store = ScubaDuckDataStore(parquet_source)

    schema = store.schema()

    assert schema["source"]["kind"] == "parquet"
    assert [table["name"] for table in schema["tables"]] == ["data"]
    columns = schema["tables"][0]["columns"]
    assert {column["name"] for column in columns} == {"id", "kind", "created_at", "duration_ms"}
    assert any(column["is_time"] for column in columns if column["name"] == "created_at")


def test_duckdb_schema_lists_tables(duckdb_source):
    store = ScubaDuckDataStore(duckdb_source)

    schema = store.schema()

    assert schema["source"]["kind"] == "duckdb"
    assert [table["name"] for table in schema["tables"]] == ["events"]


def test_sample_table_returns_rows(parquet_source):
    store = ScubaDuckDataStore(parquet_source)

    result = store.sample_table("data", limit=2)

    assert result["columns"] == ["id", "kind", "created_at", "duration_ms"]
    assert len(result["rows"]) == 2
    assert result["rows"][0]["kind"] == "build"
    assert result["rows"][0]["created_at"].startswith("2026-01-01T10:00:00")


def test_run_sql_enforces_read_only(parquet_source):
    store = ScubaDuckDataStore(parquet_source)

    with pytest.raises(ReadOnlySqlError):
        store.run_sql("drop table data")


def test_run_sql_enforces_limit(parquet_source):
    store = ScubaDuckDataStore(parquet_source)

    result = store.run_sql("select * from data order by id", limit=1)

    assert len(result["rows"]) == 1
    assert result["rows"][0]["id"] == 1


def test_missing_source_raises_clear_error(tmp_path):
    with pytest.raises(DataSourceError, match="does not exist"):
        ScubaDuckDataStore(tmp_path / "missing.parquet")
```

- [ ] **Step 3: Run the data tests to verify they fail**

Run:

```powershell
Set-Location D:\creat\ScubaDuck
python -m pytest tests/test_data.py -v
```

Expected:

```text
ModuleNotFoundError: No module named 'scubaduck_local.data'
```

- [ ] **Step 4: Implement the data layer**

Create `D:\creat\ScubaDuck\scubaduck_local\data.py`:

```python
from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

import duckdb

from .query import quote_identifier
from .safety import bounded_select


class DataSourceError(RuntimeError):
    """Raised when the configured data source cannot be loaded."""


_DUCKDB_SUFFIXES = {".duckdb", ".ddb"}
_PARQUET_SUFFIXES = {".parquet", ".pq"}
_TIME_TYPE_MARKERS = {"date", "time", "timestamp"}


def _sql_string(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def _json_safe(value: Any) -> Any:
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, Decimal):
        return float(value)
    return value


def _rows_to_payload(columns: list[str], rows: list[tuple[Any, ...]]) -> dict[str, Any]:
    return {
        "columns": columns,
        "rows": [
            {column: _json_safe(value) for column, value in zip(columns, row)}
            for row in rows
        ],
    }


class ScubaDuckDataStore:
    def __init__(self, source_path: str | Path):
        self.source_path = Path(source_path)
        if not self.source_path.exists():
            raise DataSourceError(f"Data source does not exist: {self.source_path}")

        self.kind = self._detect_kind(self.source_path)
        self.connection = self._connect()

    @staticmethod
    def _detect_kind(path: Path) -> str:
        suffix = path.suffix.lower()
        if suffix in _PARQUET_SUFFIXES:
            return "parquet"
        if suffix in _DUCKDB_SUFFIXES:
            return "duckdb"
        raise DataSourceError(
            f"Unsupported data source extension '{path.suffix}'. Use DuckDB or Parquet."
        )

    def _connect(self) -> duckdb.DuckDBPyConnection:
        if self.kind == "duckdb":
            return duckdb.connect(str(self.source_path), read_only=True)

        con = duckdb.connect(":memory:")
        source = _sql_string(str(self.source_path))
        con.execute(f'create view "data" as select * from read_parquet({source})')
        return con

    def close(self) -> None:
        self.connection.close()

    def schema(self) -> dict[str, Any]:
        tables = self._table_names()
        return {
            "source": {
                "path": str(self.source_path),
                "kind": self.kind,
            },
            "tables": [self._table_info(table) for table in tables],
        }

    def _table_names(self) -> list[str]:
        rows = self.connection.execute(
            """
            select table_name
            from information_schema.tables
            where table_schema = 'main'
            order by table_name
            """
        ).fetchall()
        return [row[0] for row in rows]

    def _table_info(self, table: str) -> dict[str, Any]:
        rows = self.connection.execute(f"describe {quote_identifier(table)}").fetchall()
        columns = []
        for name, column_type, *_ in rows:
            type_text = str(column_type)
            columns.append(
                {
                    "name": name,
                    "type": type_text,
                    "is_time": any(marker in type_text.lower() for marker in _TIME_TYPE_MARKERS),
                }
            )
        return {"name": table, "columns": columns}

    def sample_table(self, table: str, limit: int = 100) -> dict[str, Any]:
        sql = f"select * from {quote_identifier(table)} limit {max(1, int(limit))}"
        return self._execute_payload(sql)

    def run_sql(self, sql: str, limit: int = 500) -> dict[str, Any]:
        return self._execute_payload(bounded_select(sql, limit=max(1, int(limit))))

    def run_trusted_sql(self, sql: str) -> dict[str, Any]:
        return self._execute_payload(sql)

    def _execute_payload(self, sql: str) -> dict[str, Any]:
        cursor = self.connection.execute(sql)
        columns = [description[0] for description in cursor.description or []]
        rows = cursor.fetchall()
        return _rows_to_payload(columns, rows)
```

- [ ] **Step 5: Run the data tests to verify they pass**

Run:

```powershell
Set-Location D:\creat\ScubaDuck
python -m pytest tests/test_data.py -v
```

Expected:

```text
tests/test_data.py::test_parquet_schema_uses_data_table PASSED
tests/test_data.py::test_duckdb_schema_lists_tables PASSED
tests/test_data.py::test_sample_table_returns_rows PASSED
tests/test_data.py::test_run_sql_enforces_read_only PASSED
tests/test_data.py::test_run_sql_enforces_limit PASSED
tests/test_data.py::test_missing_source_raises_clear_error PASSED
```

- [ ] **Step 6: Run all backend unit tests**

Run:

```powershell
Set-Location D:\creat\ScubaDuck
python -m pytest tests/test_package.py tests/test_safety.py tests/test_query.py tests/test_data.py -v
```

Expected:

```text
PASSED
```

All collected tests should pass.

- [ ] **Step 7: Commit data layer**

Run:

```powershell
Set-Location D:\creat\ScubaDuck
git add scubaduck_local/data.py tests/conftest.py tests/test_data.py
git commit -m "feat: add duckdb data source layer"
```

Expected:

```text
[main ...] feat: add duckdb data source layer
```

---

### Task 6: Flask API Layer

**Files:**
- Create: `D:\creat\ScubaDuck\scubaduck_local\server.py`
- Create: `D:\creat\ScubaDuck\tests\test_server.py`

- [ ] **Step 1: Write failing Flask API tests**

Create `D:\creat\ScubaDuck\tests\test_server.py`:

```python
from __future__ import annotations

from scubaduck_local.server import create_app


def test_schema_api_returns_tables(parquet_source):
    app = create_app({"TESTING": True, "SCUBADUCK_DB": str(parquet_source)})
    client = app.test_client()

    response = client.get("/api/schema")

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["tables"][0]["name"] == "data"


def test_missing_source_config_returns_error():
    app = create_app({"TESTING": True, "SCUBADUCK_DB": ""})
    client = app.test_client()

    response = client.get("/api/schema")

    assert response.status_code == 400
    payload = response.get_json()
    assert payload["error"] == "SCUBADUCK_DB is not set"


def test_sample_api_returns_rows(parquet_source):
    app = create_app({"TESTING": True, "SCUBADUCK_DB": str(parquet_source)})
    client = app.test_client()

    response = client.get("/api/sample?table=data&limit=2")

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["columns"] == ["id", "kind", "created_at", "duration_ms"]
    assert len(payload["rows"]) == 2


def test_query_api_rejects_write_sql(parquet_source):
    app = create_app({"TESTING": True, "SCUBADUCK_DB": str(parquet_source)})
    client = app.test_client()

    response = client.post("/api/query", json={"sql": "drop table data"})

    assert response.status_code == 400
    assert "not allowed" in response.get_json()["detail"].lower()


def test_query_api_returns_limited_rows(parquet_source):
    app = create_app({"TESTING": True, "SCUBADUCK_DB": str(parquet_source)})
    client = app.test_client()

    response = client.post("/api/query", json={"sql": "select * from data order by id", "limit": 1})

    assert response.status_code == 200
    assert len(response.get_json()["rows"]) == 1


def test_aggregate_api_returns_grouped_rows(parquet_source):
    app = create_app({"TESTING": True, "SCUBADUCK_DB": str(parquet_source)})
    client = app.test_client()

    response = client.post(
        "/api/aggregate",
        json={"table": "data", "metric": None, "aggregate": "count", "group_by": "kind", "limit": 10},
    )

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["columns"] == ["kind", "value"]
    assert payload["rows"][0]["kind"] == "build"


def test_timeseries_api_returns_time_rows(parquet_source):
    app = create_app({"TESTING": True, "SCUBADUCK_DB": str(parquet_source)})
    client = app.test_client()

    response = client.post(
        "/api/timeseries",
        json={
            "table": "data",
            "time_column": "created_at",
            "metric": "duration_ms",
            "aggregate": "avg",
            "bucket": "day",
            "group_by": None,
            "limit": 10,
        },
    )

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["columns"] == ["time", "value"]
    assert payload["rows"][0]["time"].startswith("2026-01-01")
```

- [ ] **Step 2: Run API tests to verify they fail**

Run:

```powershell
Set-Location D:\creat\ScubaDuck
python -m pytest tests/test_server.py -v
```

Expected:

```text
ModuleNotFoundError: No module named 'scubaduck_local.server'
```

- [ ] **Step 3: Implement the Flask server**

Create `D:\creat\ScubaDuck\scubaduck_local\server.py`:

```python
from __future__ import annotations

import os
from functools import lru_cache
from typing import Any

import duckdb
from flask import Flask, jsonify, render_template, request

from .data import DataSourceError, ScubaDuckDataStore
from .query import QueryBuildError, build_aggregate_sql, build_timeseries_sql
from .safety import ReadOnlySqlError


DEFAULT_SAMPLE_LIMIT = 100
DEFAULT_QUERY_LIMIT = 500
DEFAULT_ANALYSIS_LIMIT = 1000


class ApiError(RuntimeError):
    def __init__(self, message: str, detail: str = "", status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.detail = detail
        self.status_code = status_code


def _positive_int(value: Any, default: int, maximum: int) -> int:
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return default
    return max(1, min(parsed, maximum))


def create_app(config: dict[str, Any] | None = None) -> Flask:
    app = Flask(__name__)
    app.config.update(config or {})

    def configured_source() -> str:
        return str(app.config.get("SCUBADUCK_DB") or os.environ.get("SCUBADUCK_DB") or "").strip()

    @lru_cache(maxsize=1)
    def get_store() -> ScubaDuckDataStore:
        source = configured_source()
        if not source:
            raise ApiError("SCUBADUCK_DB is not set", "Set SCUBADUCK_DB to a DuckDB or Parquet file.")
        return ScubaDuckDataStore(source)

    @app.errorhandler(ApiError)
    def handle_api_error(error: ApiError):
        return jsonify({"error": error.message, "detail": error.detail}), error.status_code

    @app.errorhandler(DataSourceError)
    def handle_data_source_error(error: DataSourceError):
        return jsonify({"error": "Data source error", "detail": str(error)}), 400

    @app.errorhandler(ReadOnlySqlError)
    def handle_sql_safety_error(error: ReadOnlySqlError):
        return jsonify({"error": "SQL is not read-only", "detail": str(error)}), 400

    @app.errorhandler(QueryBuildError)
    def handle_query_build_error(error: QueryBuildError):
        return jsonify({"error": "Invalid query parameters", "detail": str(error)}), 400

    @app.errorhandler(duckdb.Error)
    def handle_duckdb_error(error: duckdb.Error):
        return jsonify({"error": "DuckDB query failed", "detail": str(error)}), 400

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/api/schema")
    def schema():
        return jsonify(get_store().schema())

    @app.get("/api/sample")
    def sample():
        table = request.args.get("table", "").strip()
        if not table:
            raise ApiError("Missing table", "Pass a table query parameter.")
        limit = _positive_int(request.args.get("limit"), DEFAULT_SAMPLE_LIMIT, DEFAULT_SAMPLE_LIMIT)
        return jsonify(get_store().sample_table(table, limit=limit))

    @app.post("/api/query")
    def query():
        payload = request.get_json(silent=True) or {}
        sql = str(payload.get("sql") or "")
        limit = _positive_int(payload.get("limit"), DEFAULT_QUERY_LIMIT, DEFAULT_QUERY_LIMIT)
        return jsonify(get_store().run_sql(sql, limit=limit))

    @app.post("/api/aggregate")
    def aggregate():
        payload = request.get_json(silent=True) or {}
        sql = build_aggregate_sql(
            table=str(payload.get("table") or ""),
            metric=payload.get("metric") or None,
            aggregate=str(payload.get("aggregate") or "count"),
            group_by=payload.get("group_by") or None,
            limit=_positive_int(payload.get("limit"), DEFAULT_ANALYSIS_LIMIT, DEFAULT_ANALYSIS_LIMIT),
        )
        return jsonify(get_store().run_trusted_sql(sql))

    @app.post("/api/timeseries")
    def timeseries():
        payload = request.get_json(silent=True) or {}
        sql = build_timeseries_sql(
            table=str(payload.get("table") or ""),
            time_column=str(payload.get("time_column") or ""),
            metric=payload.get("metric") or None,
            aggregate=str(payload.get("aggregate") or "count"),
            bucket=str(payload.get("bucket") or "day"),
            group_by=payload.get("group_by") or None,
            limit=_positive_int(payload.get("limit"), DEFAULT_ANALYSIS_LIMIT, DEFAULT_ANALYSIS_LIMIT),
        )
        return jsonify(get_store().run_trusted_sql(sql))

    return app


app = create_app()
```

- [ ] **Step 4: Run API tests to verify they pass**

Run:

```powershell
Set-Location D:\creat\ScubaDuck
python -m pytest tests/test_server.py -v
```

Expected:

```text
tests/test_server.py::test_schema_api_returns_tables PASSED
tests/test_server.py::test_missing_source_config_returns_error PASSED
tests/test_server.py::test_sample_api_returns_rows PASSED
tests/test_server.py::test_query_api_rejects_write_sql PASSED
tests/test_server.py::test_query_api_returns_limited_rows PASSED
tests/test_server.py::test_aggregate_api_returns_grouped_rows PASSED
tests/test_server.py::test_timeseries_api_returns_time_rows PASSED
```

- [ ] **Step 5: Run all Python tests**

Run:

```powershell
Set-Location D:\creat\ScubaDuck
python -m pytest -v
```

Expected:

```text
PASSED
```

All collected tests should pass.

- [ ] **Step 6: Commit Flask API**

Run:

```powershell
Set-Location D:\creat\ScubaDuck
git add scubaduck_local/server.py tests/test_server.py
git commit -m "feat: expose flask data exploration api"
```

Expected:

```text
[main ...] feat: expose flask data exploration api
```

---

### Task 7: Example Data Generator

**Files:**
- Create: `D:\creat\ScubaDuck\examples\create_example_data.py`
- Generate: `D:\creat\ScubaDuck\examples\events.parquet`

- [ ] **Step 1: Create the example data script**

Create `D:\creat\ScubaDuck\examples\create_example_data.py`:

```python
from __future__ import annotations

from pathlib import Path

import duckdb


def main() -> None:
    output = Path(__file__).with_name("events.parquet")
    con = duckdb.connect(":memory:")
    con.execute(
        """
        create table events as
        select
          row_number() over () as id,
          kind,
          timestamp '2026-01-01 00:00:00' + hour_offset * interval '1 hour' as created_at,
          duration_ms,
          status
        from (
          values
            ('build', 0, 120.5, 'ok'),
            ('build', 2, 180.0, 'ok'),
            ('test', 4, 75.0, 'ok'),
            ('deploy', 6, 260.0, 'failed'),
            ('build', 24, 210.0, 'ok'),
            ('test', 26, 95.5, 'ok'),
            ('deploy', 30, 320.0, 'ok'),
            ('build', 48, 150.0, 'ok'),
            ('test', 52, 110.0, 'failed'),
            ('deploy', 54, 280.0, 'ok')
        ) as t(kind, hour_offset, duration_ms, status)
        """
    )
    con.execute("copy events to ? (format parquet)", [str(output)])
    con.close()
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Generate the example Parquet file**

Run:

```powershell
Set-Location D:\creat\ScubaDuck
python .\examples\create_example_data.py
```

Expected:

```text
Wrote D:\creat\ScubaDuck\examples\events.parquet
```

- [ ] **Step 3: Verify the example file loads through the data layer**

Run:

```powershell
Set-Location D:\creat\ScubaDuck
python -c "from scubaduck_local.data import ScubaDuckDataStore; store = ScubaDuckDataStore(r'D:\creat\ScubaDuck\examples\events.parquet'); print(store.schema()['tables'][0]['name']); print(store.sample_table('data', limit=1)['rows'][0]['kind'])"
```

Expected:

```text
data
build
```

- [ ] **Step 4: Commit example data**

Run:

```powershell
Set-Location D:\creat\ScubaDuck
git add examples/create_example_data.py examples/events.parquet
git commit -m "testdata: add example parquet dataset"
```

Expected:

```text
[main ...] testdata: add example parquet dataset
```

---

### Task 8: Native Frontend UI

**Files:**
- Create: `D:\creat\ScubaDuck\scubaduck_local\templates\index.html`
- Create: `D:\creat\ScubaDuck\scubaduck_local\static\styles.css`
- Create: `D:\creat\ScubaDuck\scubaduck_local\static\app.js`

- [ ] **Step 1: Create the HTML shell**

Create `D:\creat\ScubaDuck\scubaduck_local\templates\index.html`:

```html
<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>ScubaDuck Local</title>
    <link rel="stylesheet" href="{{ url_for('static', filename='styles.css') }}">
  </head>
  <body>
    <div class="app-shell">
      <aside class="sidebar">
        <header class="brand">
          <h1>ScubaDuck</h1>
          <p id="source-label">Loading source...</p>
        </header>
        <section class="panel">
          <h2>Tables</h2>
          <div id="tables" class="list"></div>
        </section>
        <section class="panel">
          <h2>Columns</h2>
          <div id="columns" class="columns"></div>
        </section>
      </aside>

      <main class="workspace">
        <header class="toolbar">
          <div>
            <div class="eyebrow">Selected table</div>
            <strong id="selected-table">None</strong>
          </div>
          <div class="mode-tabs" role="tablist" aria-label="Explorer mode">
            <button class="mode-button active" data-mode="sample" type="button">Sample</button>
            <button class="mode-button" data-mode="sql" type="button">SQL</button>
            <button class="mode-button" data-mode="aggregate" type="button">Aggregate</button>
            <button class="mode-button" data-mode="timeseries" type="button">Time Series</button>
          </div>
        </header>

        <section id="error-box" class="error hidden"></section>

        <section class="controls">
          <form id="sql-form" class="mode-panel hidden">
            <label for="sql-input">SQL</label>
            <textarea id="sql-input" spellcheck="false">select * from data</textarea>
            <button type="submit">Run SQL</button>
          </form>

          <form id="aggregate-form" class="mode-panel hidden grid-form">
            <label>Metric <select id="aggregate-metric"></select></label>
            <label>Aggregate
              <select id="aggregate-fn">
                <option value="count">count</option>
                <option value="sum">sum</option>
                <option value="avg">avg</option>
                <option value="min">min</option>
                <option value="max">max</option>
              </select>
            </label>
            <label>Group <select id="aggregate-group"></select></label>
            <button type="submit">Run Aggregate</button>
          </form>

          <form id="timeseries-form" class="mode-panel hidden grid-form">
            <label>Time <select id="timeseries-time"></select></label>
            <label>Metric <select id="timeseries-metric"></select></label>
            <label>Aggregate
              <select id="timeseries-fn">
                <option value="count">count</option>
                <option value="sum">sum</option>
                <option value="avg">avg</option>
                <option value="min">min</option>
                <option value="max">max</option>
              </select>
            </label>
            <label>Bucket
              <select id="timeseries-bucket">
                <option value="hour">hour</option>
                <option value="day" selected>day</option>
                <option value="week">week</option>
                <option value="month">month</option>
              </select>
            </label>
            <label>Group <select id="timeseries-group"></select></label>
            <button type="submit">Run Time Series</button>
          </form>
        </section>

        <section class="chart-panel">
          <svg id="chart" viewBox="0 0 720 220" role="img" aria-label="Time series chart"></svg>
        </section>

        <section class="result-panel">
          <div class="result-head">
            <h2>Results</h2>
            <span id="row-count"></span>
          </div>
          <div id="results" class="table-wrap"></div>
        </section>
      </main>
    </div>
    <script src="{{ url_for('static', filename='app.js') }}"></script>
  </body>
</html>
```

- [ ] **Step 2: Create the CSS**

Create `D:\creat\ScubaDuck\scubaduck_local\static\styles.css`:

```css
:root {
  color-scheme: light;
  --bg: #f7f8fb;
  --surface: #ffffff;
  --line: #d9dde7;
  --text: #19202e;
  --muted: #6b7280;
  --accent: #1267c4;
  --accent-soft: #e8f1fc;
  --danger: #b42318;
}

* {
  box-sizing: border-box;
}

body {
  margin: 0;
  font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
  background: var(--bg);
  color: var(--text);
}

button,
select,
textarea {
  font: inherit;
}

.app-shell {
  display: grid;
  grid-template-columns: 280px 1fr;
  min-height: 100vh;
}

.sidebar {
  border-right: 1px solid var(--line);
  background: #fbfcff;
  padding: 18px;
  overflow: auto;
}

.brand h1 {
  margin: 0;
  font-size: 22px;
}

.brand p,
.eyebrow,
#row-count {
  color: var(--muted);
  font-size: 12px;
}

.panel {
  margin-top: 22px;
}

.panel h2,
.result-head h2 {
  margin: 0 0 10px;
  font-size: 14px;
}

.list,
.columns {
  display: grid;
  gap: 6px;
}

.table-button {
  border: 1px solid var(--line);
  border-radius: 6px;
  background: var(--surface);
  color: var(--text);
  padding: 8px 10px;
  text-align: left;
  cursor: pointer;
}

.table-button.active {
  border-color: var(--accent);
  background: var(--accent-soft);
}

.column-row {
  display: grid;
  grid-template-columns: 1fr auto;
  gap: 8px;
  border-bottom: 1px solid var(--line);
  padding: 6px 0;
  font-size: 13px;
}

.column-type {
  color: var(--muted);
  font-size: 11px;
}

.workspace {
  display: grid;
  grid-template-rows: auto auto auto 1fr;
  gap: 14px;
  padding: 18px;
  min-width: 0;
}

.toolbar,
.result-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.mode-tabs {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}

.mode-button,
button[type="submit"] {
  border: 1px solid var(--line);
  border-radius: 6px;
  background: var(--surface);
  padding: 8px 10px;
  cursor: pointer;
}

.mode-button.active,
button[type="submit"] {
  border-color: var(--accent);
  background: var(--accent);
  color: white;
}

.error {
  border: 1px solid #f3b4ad;
  background: #fff2f0;
  color: var(--danger);
  border-radius: 6px;
  padding: 10px 12px;
}

.hidden {
  display: none !important;
}

.controls,
.chart-panel,
.result-panel {
  border: 1px solid var(--line);
  border-radius: 8px;
  background: var(--surface);
  padding: 14px;
}

.mode-panel {
  display: grid;
  gap: 10px;
}

.grid-form {
  grid-template-columns: repeat(5, minmax(120px, 1fr)) auto;
  align-items: end;
}

label {
  display: grid;
  gap: 4px;
  color: var(--muted);
  font-size: 12px;
}

select,
textarea {
  width: 100%;
  border: 1px solid var(--line);
  border-radius: 6px;
  background: white;
  color: var(--text);
  padding: 8px;
}

textarea {
  min-height: 96px;
  resize: vertical;
  font-family: ui-monospace, SFMono-Regular, Consolas, "Liberation Mono", monospace;
  font-size: 13px;
}

.chart-panel {
  min-height: 252px;
}

#chart {
  width: 100%;
  height: 220px;
}

.table-wrap {
  overflow: auto;
  max-height: calc(100vh - 430px);
  border: 1px solid var(--line);
  border-radius: 6px;
}

table {
  width: 100%;
  border-collapse: collapse;
  font-size: 13px;
}

th,
td {
  border-bottom: 1px solid var(--line);
  padding: 8px 10px;
  text-align: left;
  white-space: nowrap;
}

th {
  position: sticky;
  top: 0;
  background: #f1f4f9;
  z-index: 1;
}

@media (max-width: 900px) {
  .app-shell {
    grid-template-columns: 1fr;
  }

  .sidebar {
    border-right: 0;
    border-bottom: 1px solid var(--line);
  }

  .grid-form {
    grid-template-columns: 1fr 1fr;
  }
}
```

- [ ] **Step 3: Create the JavaScript app**

Create `D:\creat\ScubaDuck\scubaduck_local\static\app.js`:

```javascript
const state = {
  schema: null,
  selectedTable: null,
  mode: "sample",
  lastRows: [],
  lastColumns: [],
};

const el = (id) => document.getElementById(id);

function showError(message) {
  const box = el("error-box");
  if (!message) {
    box.classList.add("hidden");
    box.textContent = "";
    return;
  }
  box.textContent = message;
  box.classList.remove("hidden");
}

async function requestJson(url, options = {}) {
  const response = await fetch(url, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const payload = await response.json();
  if (!response.ok) {
    throw new Error(payload.detail || payload.error || "Request failed");
  }
  return payload;
}

function selectedTableInfo() {
  if (!state.schema || !state.selectedTable) return null;
  return state.schema.tables.find((table) => table.name === state.selectedTable) || null;
}

function option(value, label = value) {
  const node = document.createElement("option");
  node.value = value || "";
  node.textContent = label || "None";
  return node;
}

function fillColumnSelect(select, columns, { includeNone = true, onlyTime = false } = {}) {
  select.replaceChildren();
  if (includeNone) select.append(option("", "None"));
  columns
    .filter((column) => !onlyTime || column.is_time)
    .forEach((column) => select.append(option(column.name, column.name)));
}

function renderSchema() {
  el("source-label").textContent = `${state.schema.source.kind}: ${state.schema.source.path}`;
  const tables = el("tables");
  tables.replaceChildren();
  state.schema.tables.forEach((table) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = `table-button${table.name === state.selectedTable ? " active" : ""}`;
    button.textContent = table.name;
    button.addEventListener("click", () => selectTable(table.name));
    tables.append(button);
  });
  renderColumns();
}

function renderColumns() {
  const table = selectedTableInfo();
  el("selected-table").textContent = table ? table.name : "None";
  const columns = el("columns");
  columns.replaceChildren();
  if (!table) return;

  table.columns.forEach((column) => {
    const row = document.createElement("div");
    row.className = "column-row";
    row.innerHTML = `<span>${column.name}</span><span class="column-type">${column.type}</span>`;
    columns.append(row);
  });

  fillColumnSelect(el("aggregate-metric"), table.columns, { includeNone: true });
  fillColumnSelect(el("aggregate-group"), table.columns, { includeNone: true });
  fillColumnSelect(el("timeseries-time"), table.columns, { includeNone: false, onlyTime: true });
  fillColumnSelect(el("timeseries-metric"), table.columns, { includeNone: true });
  fillColumnSelect(el("timeseries-group"), table.columns, { includeNone: true });

  const timeSelect = el("timeseries-time");
  if (!timeSelect.value && timeSelect.options.length > 0) {
    timeSelect.selectedIndex = 0;
  }
}

function renderTable(payload) {
  state.lastColumns = payload.columns || [];
  state.lastRows = payload.rows || [];
  el("row-count").textContent = `${state.lastRows.length} rows`;
  const wrap = el("results");
  wrap.replaceChildren();

  if (!state.lastColumns.length) {
    wrap.textContent = "No columns returned.";
    return;
  }

  const table = document.createElement("table");
  const thead = document.createElement("thead");
  const headRow = document.createElement("tr");
  state.lastColumns.forEach((column) => {
    const th = document.createElement("th");
    th.textContent = column;
    headRow.append(th);
  });
  thead.append(headRow);
  table.append(thead);

  const tbody = document.createElement("tbody");
  state.lastRows.forEach((row) => {
    const tr = document.createElement("tr");
    state.lastColumns.forEach((column) => {
      const td = document.createElement("td");
      td.textContent = row[column] === null || row[column] === undefined ? "" : row[column];
      tr.append(td);
    });
    tbody.append(tr);
  });
  table.append(tbody);
  wrap.append(table);
}

function renderChart(payload) {
  const svg = el("chart");
  svg.replaceChildren();
  const rows = payload.rows || [];
  if (!rows.length || !payload.columns.includes("time") || !payload.columns.includes("value")) return;

  const width = 720;
  const height = 220;
  const pad = 28;
  const values = rows.map((row) => Number(row.value)).filter((value) => Number.isFinite(value));
  if (!values.length) return;

  const min = Math.min(...values);
  const max = Math.max(...values);
  const span = max - min || 1;
  const points = rows.map((row, index) => {
    const x = pad + (index * (width - pad * 2)) / Math.max(1, rows.length - 1);
    const y = height - pad - ((Number(row.value) - min) * (height - pad * 2)) / span;
    return `${x},${y}`;
  });

  const axis = document.createElementNS("http://www.w3.org/2000/svg", "path");
  axis.setAttribute("d", `M ${pad} ${pad} V ${height - pad} H ${width - pad}`);
  axis.setAttribute("fill", "none");
  axis.setAttribute("stroke", "#9aa4b2");
  svg.append(axis);

  const line = document.createElementNS("http://www.w3.org/2000/svg", "polyline");
  line.setAttribute("points", points.join(" "));
  line.setAttribute("fill", "none");
  line.setAttribute("stroke", "#1267c4");
  line.setAttribute("stroke-width", "2.5");
  svg.append(line);
}

async function selectTable(tableName) {
  state.selectedTable = tableName;
  showError("");
  renderSchema();
  if (!el("sql-input").value.trim()) {
    el("sql-input").value = `select * from ${tableName}`;
  }
  await loadSample();
}

async function loadSample() {
  if (!state.selectedTable) return;
  const payload = await requestJson(`/api/sample?table=${encodeURIComponent(state.selectedTable)}&limit=100`);
  renderTable(payload);
  renderChart({ columns: [], rows: [] });
}

function setMode(mode) {
  state.mode = mode;
  document.querySelectorAll(".mode-button").forEach((button) => {
    button.classList.toggle("active", button.dataset.mode === mode);
  });
  document.querySelectorAll(".mode-panel").forEach((panel) => panel.classList.add("hidden"));
  if (mode === "sql") el("sql-form").classList.remove("hidden");
  if (mode === "aggregate") el("aggregate-form").classList.remove("hidden");
  if (mode === "timeseries") el("timeseries-form").classList.remove("hidden");
  if (mode === "sample") loadSample().catch((error) => showError(error.message));
}

async function init() {
  try {
    state.schema = await requestJson("/api/schema");
    state.selectedTable = state.schema.tables[0] ? state.schema.tables[0].name : null;
    renderSchema();
    if (state.selectedTable) {
      el("sql-input").value = `select * from ${state.selectedTable}`;
      await loadSample();
    }
  } catch (error) {
    showError(error.message);
  }
}

document.querySelectorAll(".mode-button").forEach((button) => {
  button.addEventListener("click", () => setMode(button.dataset.mode));
});

el("sql-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    showError("");
    const payload = await requestJson("/api/query", {
      method: "POST",
      body: JSON.stringify({ sql: el("sql-input").value, limit: 500 }),
    });
    renderTable(payload);
    renderChart({ columns: [], rows: [] });
  } catch (error) {
    showError(error.message);
  }
});

el("aggregate-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    showError("");
    const payload = await requestJson("/api/aggregate", {
      method: "POST",
      body: JSON.stringify({
        table: state.selectedTable,
        metric: el("aggregate-metric").value || null,
        aggregate: el("aggregate-fn").value,
        group_by: el("aggregate-group").value || null,
        limit: 1000,
      }),
    });
    renderTable(payload);
    renderChart({ columns: [], rows: [] });
  } catch (error) {
    showError(error.message);
  }
});

el("timeseries-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    showError("");
    const payload = await requestJson("/api/timeseries", {
      method: "POST",
      body: JSON.stringify({
        table: state.selectedTable,
        time_column: el("timeseries-time").value,
        metric: el("timeseries-metric").value || null,
        aggregate: el("timeseries-fn").value,
        bucket: el("timeseries-bucket").value,
        group_by: el("timeseries-group").value || null,
        limit: 1000,
      }),
    });
    renderTable(payload);
    renderChart(payload);
  } catch (error) {
    showError(error.message);
  }
});

init();
```

- [ ] **Step 4: Verify Flask can render the page in a test client**

Append this test to `D:\creat\ScubaDuck\tests\test_server.py`:

```python
def test_index_renders_frontend_shell(parquet_source):
    app = create_app({"TESTING": True, "SCUBADUCK_DB": str(parquet_source)})
    client = app.test_client()

    response = client.get("/")

    assert response.status_code == 200
    assert b"ScubaDuck" in response.data
    assert b"app.js" in response.data
```

- [ ] **Step 5: Run server tests**

Run:

```powershell
Set-Location D:\creat\ScubaDuck
python -m pytest tests/test_server.py -v
```

Expected:

```text
tests/test_server.py::test_index_renders_frontend_shell PASSED
```

All server tests should pass.

- [ ] **Step 6: Commit frontend UI**

Run:

```powershell
Set-Location D:\creat\ScubaDuck
git add scubaduck_local/templates/index.html scubaduck_local/static/styles.css scubaduck_local/static/app.js tests/test_server.py
git commit -m "feat: add native data explorer frontend"
```

Expected:

```text
[main ...] feat: add native data explorer frontend
```

---

### Task 9: README And Usage Documentation

**Files:**
- Create: `D:\creat\ScubaDuck\README.md`

- [ ] **Step 1: Write README**

Create `D:\creat\ScubaDuck\README.md`:

```markdown
# ScubaDuck Local

A small local data exploration app inspired by
[`ezyang/scubaduck`](https://github.com/ezyang/scubaduck). It uses Python,
Flask, and DuckDB to inspect one local data source in a browser.

This repository is an independent learning implementation. The upstream project
can be cloned into `upstream/` for reference, but `upstream/` is ignored by git.

## What It Can Do

- Inspect tables and columns.
- Preview sample rows.
- Run read-only SQL queries.
- Build simple aggregate queries from form controls.
- Build simple time-series queries and render a native SVG line chart.

## Supported Data Sources

First-version support:

- DuckDB files with `.duckdb` or `.ddb` suffixes.
- Parquet files with `.parquet` or `.pq` suffixes.

SQLite is a compatibility goal for later work. It is not required for the first
working version because DuckDB sqlite extension availability can vary by local
environment.

## Setup

```powershell
Set-Location D:\creat\ScubaDuck
python -m pip install -e ".[dev]"
python .\examples\create_example_data.py
```

## Run

```powershell
Set-Location D:\creat\ScubaDuck
$env:SCUBADUCK_DB="D:\creat\ScubaDuck\examples\events.parquet"
flask --app scubaduck_local.server run --debug
```

Open:

```text
http://127.0.0.1:5000
```

## Test

```powershell
Set-Location D:\creat\ScubaDuck
python -m pytest -v
```

## Safety Model

The freeform SQL endpoint accepts only a single `SELECT` or `WITH` statement.
It rejects write or filesystem-related keywords such as `DROP`, `INSERT`,
`UPDATE`, `DELETE`, `COPY`, `ATTACH`, `INSTALL`, and `LOAD`. The backend also
wraps freeform SQL with a result limit.

This is a local development tool, not a hardened multi-user service.

## Project Structure

```text
scubaduck_local/
  data.py       DuckDB data source loading and query execution
  query.py      Structured aggregate and time-series SQL builders
  safety.py     Read-only SQL validation
  server.py     Flask routes and JSON API
  static/       Native frontend JavaScript and CSS
  templates/    Flask HTML template
tests/          Pytest coverage
examples/       Demo data generator and generated Parquet file
```
```

- [ ] **Step 2: Verify README commands**

Run:

```powershell
Set-Location D:\creat\ScubaDuck
python -m pytest -v
```

Expected:

```text
PASSED
```

All collected tests should pass.

- [ ] **Step 3: Commit README**

Run:

```powershell
Set-Location D:\creat\ScubaDuck
git add README.md
git commit -m "docs: add setup and usage guide"
```

Expected:

```text
[main ...] docs: add setup and usage guide
```

---

### Task 10: End-To-End Local Verification

**Files:**
- No code changes expected.
- Use Browser plugin for local UI verification after the Flask server starts.

- [ ] **Step 1: Run the full test suite**

Run:

```powershell
Set-Location D:\creat\ScubaDuck
python -m pytest -v
```

Expected:

```text
PASSED
```

All tests should pass.

- [ ] **Step 2: Start the local Flask server**

Run:

```powershell
Set-Location D:\creat\ScubaDuck
$env:SCUBADUCK_DB="D:\creat\ScubaDuck\examples\events.parquet"
flask --app scubaduck_local.server run --debug
```

Expected:

```text
Running on http://127.0.0.1:5000
```

Keep this terminal session running for the next steps.

- [ ] **Step 3: Verify API manually**

In a second terminal, run:

```powershell
Invoke-RestMethod http://127.0.0.1:5000/api/schema | ConvertTo-Json -Depth 6
```

Expected JSON includes:

```json
{
  "source": {
    "kind": "parquet"
  },
  "tables": [
    {
      "name": "data"
    }
  ]
}
```

- [ ] **Step 4: Verify browser UI**

Use the Browser plugin to open:

```text
http://127.0.0.1:5000
```

Expected visible behavior:

- left sidebar shows table `data`;
- columns include `id`, `kind`, `created_at`, `duration_ms`, and `status`;
- sample mode shows rows;
- SQL mode can run `select kind, count(*) as n from data group by kind`;
- aggregate mode can count rows grouped by `kind`;
- time-series mode can average `duration_ms` by `created_at` with `day` bucket and shows an SVG line.

- [ ] **Step 5: Stop the Flask server**

In the server terminal, press:

```text
Ctrl+C
```

Expected:

```text
The Flask development server exits and returns to the PowerShell prompt.
```

---

### Task 11: Publish To User Repository

**Files:**
- Modify: git remote configuration only if needed.

- [ ] **Step 1: Confirm clean working tree**

Run:

```powershell
Set-Location D:\creat\ScubaDuck
git status --short
```

Expected:

```text

```

No output means the working tree is clean. If there is output, review it and commit intended project files before publishing.

- [ ] **Step 2: Verify origin**

Run:

```powershell
Set-Location D:\creat\ScubaDuck
git remote -v
```

Expected:

```text
origin  https://github.com/fzl666fzl/scubaduck.git (fetch)
origin  https://github.com/fzl666fzl/scubaduck.git (push)
```

- [ ] **Step 3: Push main branch**

Run:

```powershell
Set-Location D:\creat\ScubaDuck
git push -u origin main
```

Expected:

```text
branch 'main' set up to track 'origin/main'
```

If GitHub asks for credentials, use the user's normal authenticated Git setup and do not print tokens or passwords.

---

## Final Verification Checklist

- `python -m pytest -v` passes.
- `examples/events.parquet` exists and loads with `SCUBADUCK_DB`.
- `flask --app scubaduck_local.server run --debug` starts the app.
- Browser UI loads at `http://127.0.0.1:5000`.
- Schema, sample, SQL, aggregate, and time-series flows work.
- `git remote -v` points to `https://github.com/fzl666fzl/scubaduck.git`.
- The implementation is committed and ready to push.
