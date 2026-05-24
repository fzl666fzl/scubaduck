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
