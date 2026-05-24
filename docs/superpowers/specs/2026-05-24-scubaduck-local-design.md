# ScubaDuck Local Design

Date: 2026-05-24

## Goal

Build a local learning implementation inspired by `ezyang/scubaduck`.
The upstream repository will live under `D:\creat\ScubaDuck\upstream` as
read-only reference material. Our implementation will be separate and small
enough to understand, run, test, and explain in an interview.

The first version is a Flask + DuckDB web app that opens a browser UI for
exploring one local data source specified at startup. It should let a user:

- inspect tables and columns;
- preview sample rows;
- run read-only SQL queries;
- configure simple aggregations and time-series views;
- see query results in a table and a lightweight native SVG chart.

## Non-Goals

- No file upload UI in the first version.
- No React, Vue, ECharts, or large frontend framework.
- No multi-user authentication, permissions, or server deployment hardening.
- No complex URL state persistence in the first pass.
- No guarantee that SQLite support works in every environment if DuckDB's
  sqlite extension cannot be installed or loaded.

## Recommended Approach

Use a Flask single-process app with a small Python package:

```text
D:\creat\ScubaDuck
  upstream\                 # ezyang/scubaduck read-only reference
  scubaduck_local\
    __init__.py
    server.py               # Flask app factory and routes
    data.py                 # DuckDB connection, source loading, schema/sample/query
    query.py                # aggregate and time-series SQL construction
    safety.py               # read-only SQL checks and limit protection
    static\
      app.js
      styles.css
    templates\
      index.html
  tests\
  examples\
  pyproject.toml
  README.md
```

The app should run in a way that stays close to upstream ScubaDuck:

```powershell
$env:SCUBADUCK_DB="D:\creat\ScubaDuck\examples\events.parquet"
flask --app scubaduck_local.server run --debug
```

## Data Source Scope

The first version prioritizes:

- DuckDB database files;
- Parquet files.

SQLite is a compatibility target. It may be supported by loading DuckDB's
sqlite extension when available, but SQLite must not block the first usable
version.

The backend reads `SCUBADUCK_DB` at startup. If the variable is missing, points
to a missing path, or cannot be loaded, the UI should show a clear error.

## Backend Design

### `server.py`

Responsibilities:

- create the Flask app;
- serve the main HTML page;
- expose JSON API routes;
- translate Python exceptions into stable JSON error responses.

Proposed API routes:

- `GET /` renders `templates/index.html`;
- `GET /api/schema` returns tables, columns, types, and time-column hints;
- `GET /api/sample?table=<name>&limit=100` returns sample rows;
- `POST /api/query` runs read-only SQL and returns rows;
- `POST /api/aggregate` returns grouped aggregate results;
- `POST /api/timeseries` returns time-bucketed aggregate results.

### `data.py`

Responsibilities:

- open a DuckDB connection;
- register or attach the configured data source;
- list tables and columns;
- run bounded read-only queries;
- convert DuckDB results to JSON-safe values.

For a Parquet file, register a logical table name such as `data` backed by
`read_parquet(<path>)`. For a DuckDB file, connect directly in read-only mode
when possible.

### `query.py`

Responsibilities:

- build safe SQL from structured UI parameters;
- quote identifiers correctly;
- implement aggregate functions such as `count`, `sum`, `avg`, `min`, and
  `max`;
- build time-series queries from table, time column, metric column, aggregate
  function, optional group column, and bucket size.

This module should not accept raw SQL from the frontend for aggregate routes.
It receives structured parameters and returns SQL plus bound values when
needed.

### `safety.py`

Responsibilities:

- allow only read-only freeform SQL;
- reject statements with write or filesystem side effects;
- enforce result limits for freeform queries;
- provide small, focused functions that are easy to unit test.

Freeform SQL should allow `SELECT` and `WITH` queries. It should reject
statements containing dangerous operations such as `INSERT`, `UPDATE`,
`DELETE`, `DROP`, `CREATE`, `ALTER`, `COPY`, `ATTACH`, `DETACH`, `INSTALL`,
`LOAD`, `EXPORT`, `IMPORT`, `CALL`, and `PRAGMA`.

## Frontend Design

Use server-rendered HTML plus native JavaScript.

The first screen should be the working data explorer, not a landing page.
Suggested layout:

- left sidebar: table list and selected table columns;
- top toolbar: selected table, sample/query/aggregate mode, refresh;
- main area: result table;
- lower or side panel: SQL editor or aggregate/time-series controls;
- chart area: native SVG line chart for time-series output.

`static/app.js` handles:

- initial schema loading;
- table selection;
- sample preview requests;
- SQL submission;
- aggregate/time-series form submission;
- result table rendering;
- simple SVG chart rendering;
- displaying API errors without a page reload.

The UI should be dense and practical, closer to a local data tool than a
marketing site.

## Data Flow

1. Flask starts and reads `SCUBADUCK_DB`.
2. The browser loads `/`.
3. `app.js` calls `/api/schema`.
4. The user selects a table.
5. `app.js` calls `/api/sample` for preview rows.
6. The user either submits freeform SQL or configures an aggregate/time-series
   query.
7. Flask validates the request, DuckDB executes the query, and JSON rows return.
8. The frontend renders the result table and, for time-series output, updates
   the SVG chart.

## Error Handling

All API errors should return JSON with this shape:

```json
{"error": "Short message", "detail": "Optional practical detail"}
```

Important errors:

- `SCUBADUCK_DB` is not set;
- configured file does not exist;
- data source cannot be opened;
- table or column does not exist;
- SQL is not read-only;
- SQL has a syntax or execution error;
- result set is too large;
- time-series request is missing a time or metric column.

The app must avoid exposing secrets or irrelevant local environment details in
browser-visible errors. File paths may appear only when they are the configured
data file path and help the user fix the problem.

## Limits

Default limits:

- sample preview: 100 rows;
- freeform SQL: 500 rows;
- aggregate/time-series output: 1000 rows.

The backend, not the frontend, is responsible for enforcing these limits.

## Testing

Use `pytest`.

Test layers:

- `data.py`: temporary DuckDB and Parquet fixtures for schema, sample, and
  query behavior;
- `query.py`: generated SQL for aggregate and time-series requests;
- `safety.py`: allowed `SELECT`/`WITH` queries and rejected write or side-effect
  statements;
- Flask API: success and error paths for `/api/schema`, `/api/sample`,
  `/api/query`, and `/api/timeseries`.

Verification commands for implementation should include:

```powershell
python -m pytest
flask --app scubaduck_local.server run --debug
```

## Acceptance Criteria

- `D:\creat\ScubaDuck\upstream` contains the upstream repository for reference.
- The local app runs with `SCUBADUCK_DB` pointing to an example Parquet or
  DuckDB file.
- The browser UI can show schema, preview rows, run a read-only SQL query, and
  render at least one time-series chart.
- Dangerous SQL statements are rejected by tests and by the API.
- README documents setup, run commands, supported data sources, and first-version
  limitations.
