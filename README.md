# ScubaDuck Local

ScubaDuck Local is an independent learning implementation inspired by
[ezyang/scubaduck](https://github.com/ezyang/scubaduck). It is a small local
Python + Flask + DuckDB tool for inspecting analytical data files in a browser.

This project is intended as a local development and study tool, not a hardened
multi-user service.

## Quick Demo

![ScubaDuck Local demo](docs/assets/scubaduck-demo.png)

Try the included Parquet dataset:

```powershell
Set-Location D:\creat\ScubaDuck
python -m pip install -e ".[dev]"
python .\examples\create_example_data.py
$env:SCUBADUCK_DB="D:\creat\ScubaDuck\examples\events.parquet"
python -m flask --app scubaduck_local.server run --debug
```

Open `http://127.0.0.1:5000`, then:

1. Use **Sample** to inspect the first rows.
2. Use **SQL** with `select kind, count(*) as n from data group by kind order by n desc`.
3. Use **Aggregate** with `count` grouped by `kind`.
4. Use **Time series** with `created_at`, bucket `day`, aggregate `avg(duration_ms)`.
5. Re-run any saved action from the **History** panel.

## What It Can Do

- Inspect tables and columns from a supported data source.
- Preview sample rows.
- Run read-only SQL queries.
- Build simple aggregate queries from the UI.
- Render a simple time-series SVG chart.
- Save the last 10 SQL, aggregate, and time-series actions in browser localStorage.

## Supported Data Sources

- DuckDB database files: `.duckdb`, `.ddb`
- Parquet files: `.parquet`, `.pq`

Single Parquet files are registered in the app as a table named `data`, so SQL
examples can use `select * from data`.

SQLite compatibility is a future target, but it is not guaranteed in the first
version.

## Setup

Requires Python 3.10+.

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

You can replace `$env:SCUBADUCK_DB` with the path to your own `.duckdb` or
`.parquet` file.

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

## Learning Notes

See `docs/project-framework-and-knowledge-report.md` for a Chinese walkthrough
of the project architecture, request flow, core files, and interview talking
points.

Useful interview summary:

- DuckDB gives the app fast local analytical SQL over `.duckdb` and Parquet files.
- Flask keeps the backend small: one HTML route plus JSON APIs for schema, sample, SQL, aggregate, and time series.
- Freeform SQL is intentionally limited to read-only `SELECT` / `WITH` statements and blocks common file-read bypasses.
- The frontend is framework-free JavaScript that manages schema browsing, query forms, SVG chart rendering, and local history.

## Safety Model

Freeform SQL is intentionally limited. The app only accepts a single `SELECT`
or `WITH` statement and rejects mutating or environment-changing operations,
such as `DROP`, `INSERT`, `UPDATE`, `DELETE`, `CREATE`, `ALTER`, `COPY`,
`ATTACH`, `INSTALL`, `LOAD`, `PRAGMA`, and `VACUUM`.

This is still a local development tool. Do not expose it as a hardened
multi-user service without additional authentication, isolation, resource
limits, audit logging, and deployment hardening.

## Project Structure

```text
scubaduck_local/
  data.py       Data source detection, connection, and schema inspection.
  query.py      Structured aggregate and time-series SQL builders.
  safety.py     SQL safety checks for freeform queries.
  server.py     Flask routes and JSON API endpoints.
  static/       Browser JavaScript and CSS.
  templates/    Flask HTML templates.
tests/          Pytest coverage for package, data, query, safety, and server behavior.
examples/       Example data generator and generated Parquet file.
```
