from __future__ import annotations

import pytest

from scubaduck_local.data import DataSourceError, ScubaDuckDataStore
from scubaduck_local.safety import ReadOnlySqlError


def test_parquet_schema_uses_data_table(parquet_source):
    with ScubaDuckDataStore(parquet_source) as store:
        schema = store.schema()

    assert schema["source"]["kind"] == "parquet"
    assert [table["name"] for table in schema["tables"]] == ["data"]
    columns = schema["tables"][0]["columns"]
    assert {column["name"] for column in columns} == {
        "id",
        "kind",
        "created_at",
        "duration_ms",
    }
    assert any(column["is_time"] for column in columns if column["name"] == "created_at")


def test_duckdb_schema_lists_tables(duckdb_source):
    with ScubaDuckDataStore(duckdb_source) as store:
        schema = store.schema()

    assert schema["source"]["kind"] == "duckdb"
    assert [table["name"] for table in schema["tables"]] == ["events"]


def test_sample_table_returns_rows(parquet_source):
    with ScubaDuckDataStore(parquet_source) as store:
        result = store.sample_table("data", limit=2)

    assert result["columns"] == ["id", "kind", "created_at", "duration_ms"]
    assert len(result["rows"]) == 2
    assert result["rows"][0]["kind"] == "build"
    assert result["rows"][0]["created_at"].startswith("2026-01-01T10:00:00")


def test_run_sql_enforces_read_only(parquet_source):
    with ScubaDuckDataStore(parquet_source) as store:
        with pytest.raises(ReadOnlySqlError):
            store.run_sql("drop table data")


def test_run_sql_enforces_limit(parquet_source):
    with ScubaDuckDataStore(parquet_source) as store:
        result = store.run_sql("select * from data order by id", limit=1)

    assert len(result["rows"]) == 1
    assert result["rows"][0]["id"] == 1


def test_missing_source_raises_clear_error(tmp_path):
    with pytest.raises(DataSourceError, match="does not exist"):
        ScubaDuckDataStore(tmp_path / "missing.parquet")


def test_sample_table_rejects_non_positive_limit(parquet_source):
    with ScubaDuckDataStore(parquet_source) as store:
        with pytest.raises(ValueError, match="limit must be a positive integer"):
            store.sample_table("data", limit=0)


@pytest.mark.parametrize("limit", [0, 1.5, "2", True])
def test_run_sql_rejects_invalid_limits(parquet_source, limit):
    with ScubaDuckDataStore(parquet_source) as store:
        with pytest.raises(ValueError, match="limit must be a positive integer"):
            store.run_sql("select 1", limit=limit)


def test_rows_are_json_safe_for_time_duration_and_bytes(parquet_source):
    with ScubaDuckDataStore(parquet_source) as store:
        result = store.run_trusted_sql(
            """
            select
              time '12:34:56' as event_time,
              interval '1 day 02:03:04' as elapsed,
              blob 'ScubaDuck' as payload
            """
        )

    assert result["rows"] == [
        {
            "event_time": "12:34:56",
            "elapsed": "1 day, 2:03:04",
            "payload": "53637562614475636b",
        }
    ]


def test_context_manager_closes_connection(parquet_source):
    with ScubaDuckDataStore(parquet_source) as store:
        store.run_sql("select 1")

    with pytest.raises(Exception, match="Connection already closed"):
        store.connection.execute("select 1")
