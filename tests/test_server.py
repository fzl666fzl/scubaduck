from __future__ import annotations

from pathlib import Path

from flask import Response

import scubaduck_local.server as server
from scubaduck_local.server import create_app


def test_index_renders_frontend_shell(parquet_source):
    app = create_app({"TESTING": True, "SCUBADUCK_DB": str(parquet_source)})
    client = app.test_client()

    response = client.get("/")

    assert response.status_code == 200
    assert b"ScubaDuck" in response.data
    assert b"history.js" in response.data
    assert b"query-history" in response.data
    assert b"app.js" in response.data
    assert b"styles.css" in response.data


def test_schema_api_returns_tables(parquet_source):
    app = create_app({"TESTING": True, "SCUBADUCK_DB": str(parquet_source)})
    client = app.test_client()

    response = client.get("/api/schema")

    assert response.status_code == 200
    payload = response.get_json()
    assert payload["tables"][0]["name"] == "data"


def test_app_contexts_use_isolated_data_stores(monkeypatch, tmp_path):
    created = []
    closed = []

    class FakeStore:
        def __init__(self, source_path: str | Path):
            self.source_path = source_path
            created.append(self)

        def schema(self):
            return {"source": {"path": str(self.source_path)}, "tables": []}

        def close(self):
            closed.append(self)

    monkeypatch.setattr(server, "ScubaDuckDataStore", FakeStore)
    app = create_app({"TESTING": True, "SCUBADUCK_DB": str(tmp_path / "events.parquet")})

    with app.app_context():
        first = app.view_functions["schema"]()
        assert isinstance(first, Response)
        with app.app_context():
            second = app.view_functions["schema"]()
            assert isinstance(second, Response)
            assert len(created) == 2
            assert created[0] is not created[1]

    assert closed == [created[1], created[0]]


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

    response = client.post(
        "/api/query", json={"sql": "select * from data order by id", "limit": 1}
    )

    assert response.status_code == 200
    assert len(response.get_json()["rows"]) == 1


def test_aggregate_api_returns_grouped_rows(parquet_source):
    app = create_app({"TESTING": True, "SCUBADUCK_DB": str(parquet_source)})
    client = app.test_client()

    response = client.post(
        "/api/aggregate",
        json={
            "table": "data",
            "metric": None,
            "aggregate": "count",
            "group_by": "kind",
            "limit": 10,
        },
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
