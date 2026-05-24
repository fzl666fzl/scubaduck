from __future__ import annotations

from datetime import date, datetime, time, timedelta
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
    if isinstance(value, time):
        return value.isoformat()
    if isinstance(value, timedelta):
        return str(value)
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, bytes):
        return value.hex()
    return value


def _validate_limit(limit: int) -> int:
    if not isinstance(limit, int) or isinstance(limit, bool):
        raise ValueError("limit must be a positive integer")
    if limit < 1:
        raise ValueError("limit must be a positive integer")
    return limit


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

    def __enter__(self) -> ScubaDuckDataStore:
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()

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
                    "is_time": any(
                        marker in type_text.lower() for marker in _TIME_TYPE_MARKERS
                    ),
                }
            )
        return {"name": table, "columns": columns}

    def sample_table(self, table: str, limit: int = 100) -> dict[str, Any]:
        limit = _validate_limit(limit)
        sql = f"select * from {quote_identifier(table)} limit {limit}"
        return self._execute_payload(sql)

    def run_sql(self, sql: str, limit: int = 500) -> dict[str, Any]:
        return self._execute_payload(bounded_select(sql, limit=_validate_limit(limit)))

    def run_trusted_sql(self, sql: str) -> dict[str, Any]:
        return self._execute_payload(sql)

    def _execute_payload(self, sql: str) -> dict[str, Any]:
        cursor = self.connection.execute(sql)
        columns = [description[0] for description in cursor.description or []]
        rows = cursor.fetchall()
        return _rows_to_payload(columns, rows)
