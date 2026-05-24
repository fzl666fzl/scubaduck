# ScubaDuck Local

ScubaDuck Local is an independent learning implementation inspired by
[ezyang/scubaduck](https://github.com/ezyang/scubaduck). It is a small local
Python + Flask + DuckDB tool for inspecting analytical data files in a browser.

This project is intended as a local development and study tool, not a hardened
multi-user service.

## What It Can Do

- Inspect tables and columns from a supported data source.
- Preview sample rows.
- Run read-only SQL queries.
- Build simple aggregate queries from the UI.
- Render a simple time-series SVG chart.

## Supported Data Sources

- DuckDB database files: `.duckdb`, `.ddb`
- Parquet files: `.parquet`, `.pq`

SQLite compatibility is a future target, but it is not guaranteed in the first
version.

## Setup

Run these commands from PowerShell:

```powershell
Set-Location D:\creat\ScubaDuck
python -m pip install -e ".[dev]"
python .\examples\create_example_data.py
```

## Run

Run the local Flask app with the included example data:

```powershell
Set-Location D:\creat\ScubaDuck
$env:SCUBADUCK_DB="D:\creat\ScubaDuck\examples\events.parquet"
python -m flask --app scubaduck_local.server run --debug
```

Then open:

```text
http://127.0.0.1:5000
```

If your shell PATH points to the same Python environment where the package and
dependencies are installed, `flask --app scubaduck_local.server run --debug`
also works. On this machine, using `python -m flask` is safer because a bare
`flask` command may resolve to another Python environment, such as Anaconda,
that does not have `duckdb` installed.

## Test

```powershell
Set-Location D:\creat\ScubaDuck
python -m pytest -v
```

Use `python -m pytest` for the same reason as `python -m flask`: it keeps the
test runner tied to the active Python interpreter.

## Safety Model

Freeform SQL is intentionally limited. The app only accepts a single `SELECT`
or `WITH` statement and rejects mutating or environment-changing operations,
including `DROP`, `INSERT`, `UPDATE`, `DELETE`, `COPY`, `ATTACH`, `INSTALL`,
and `LOAD`.

This is still a local development tool. Do not expose it as a hardened
multi-user service without additional authentication, isolation, resource
limits, audit logging, and deployment hardening.

## Project Structure

```text
scubaduck_local/
  data.py       Data source detection, connection, and schema inspection.
  query.py      Read-only query helpers, previews, aggregates, and chart data.
  safety.py     SQL safety checks for freeform queries.
  server.py     Flask routes and JSON API endpoints.
  static/       Browser JavaScript and CSS.
  templates/    Flask HTML templates.
tests/          Pytest coverage for package, data, query, safety, and server behavior.
examples/       Example data generator and generated Parquet file.
```
