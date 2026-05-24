from __future__ import annotations

import os
from typing import Any

import duckdb
from flask import Flask, g, jsonify, render_template, request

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
        return str(
            app.config.get("SCUBADUCK_DB") or os.environ.get("SCUBADUCK_DB") or ""
        ).strip()

    def get_store() -> ScubaDuckDataStore:
        store = g.get("scubaduck_store")
        if store is not None:
            return store

        source = configured_source()
        if not source:
            raise ApiError(
                "SCUBADUCK_DB is not set",
                "Set SCUBADUCK_DB to a DuckDB or Parquet file.",
            )
        store = ScubaDuckDataStore(source)
        g.scubaduck_store = store
        return store

    @app.teardown_appcontext
    def close_store(_error: BaseException | None = None) -> None:
        store = g.pop("scubaduck_store", None)
        if store is not None:
            store.close()

    @app.errorhandler(ApiError)
    def handle_api_error(error: ApiError):
        return jsonify({"error": error.message, "detail": error.detail}), error.status_code

    @app.errorhandler(DataSourceError)
    def handle_data_source_error(error: DataSourceError):
        return jsonify({"error": "Data source error", "detail": str(error)}), 400

    @app.errorhandler(ReadOnlySqlError)
    def handle_sql_safety_error(error: ReadOnlySqlError):
        return (
            jsonify({"error": "SQL is not read-only", "detail": f"SQL not allowed: {error}"}),
            400,
        )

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
        limit = _positive_int(
            request.args.get("limit"), DEFAULT_SAMPLE_LIMIT, DEFAULT_SAMPLE_LIMIT
        )
        return jsonify(get_store().sample_table(table, limit=limit))

    @app.post("/api/query")
    def query():
        payload = request.get_json(silent=True) or {}
        sql = str(payload.get("sql") or "")
        limit = _positive_int(
            payload.get("limit"), DEFAULT_QUERY_LIMIT, DEFAULT_QUERY_LIMIT
        )
        return jsonify(get_store().run_sql(sql, limit=limit))

    @app.post("/api/aggregate")
    def aggregate():
        payload = request.get_json(silent=True) or {}
        sql = build_aggregate_sql(
            table=str(payload.get("table") or ""),
            metric=payload.get("metric") or None,
            aggregate=str(payload.get("aggregate") or "count"),
            group_by=payload.get("group_by") or None,
            limit=_positive_int(
                payload.get("limit"), DEFAULT_ANALYSIS_LIMIT, DEFAULT_ANALYSIS_LIMIT
            ),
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
            limit=_positive_int(
                payload.get("limit"), DEFAULT_ANALYSIS_LIMIT, DEFAULT_ANALYSIS_LIMIT
            ),
        )
        return jsonify(get_store().run_trusted_sql(sql))

    return app


app = create_app()
