# ScubaDuck v0.2 History And Demo Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a browser-side query history panel, improve the GitHub-facing README demo, and publish the local project knowledge report.

**Architecture:** Keep the backend unchanged. Add a small testable JavaScript history helper that owns localStorage serialization, duplicate handling, and list limits; wire it into the existing vanilla JS app; expose history through a compact sidebar panel. Documentation changes stay in README and docs only.

**Tech Stack:** Python 3.10+, Flask, DuckDB, pytest, vanilla HTML/CSS/JavaScript, Node.js built-in `node:test` for frontend utility tests, Chrome headless for screenshot capture.

---

## File Structure

- Create `scubaduck_local/static/history.js`: pure browser/Node-compatible history helper. It exports via CommonJS in Node tests and attaches `window.ScubaDuckHistory` in the browser.
- Create `tests/js/history.test.js`: Node tests for parse safety, deduplication, most-recent ordering, and 10-item limit.
- Create `tests/test_frontend_history.py`: pytest wrapper that runs Node frontend tests and skips cleanly if Node is missing.
- Modify `tests/test_server.py`: assert the rendered shell includes the new history script and panel hooks.
- Modify `scubaduck_local/templates/index.html`: add the sidebar history panel and load `history.js` before `app.js`.
- Modify `scubaduck_local/static/app.js`: record successful SQL, aggregate, and time-series actions; restore and rerun history items; clear history.
- Modify `scubaduck_local/static/styles.css`: style the history list, metadata, and clear action using the current restrained design system.
- Modify `README.md`: add Quick Demo, screenshot, history feature notes, and clearer "how to talk about this project" material.
- Create `docs/assets/scubaduck-demo.png`: headless Chrome screenshot generated from the sample dataset.
- Track `docs/project-framework-and-knowledge-report.md`: keep the existing UTF-8 Chinese report as project learning material.

---

### Task 1: Create Safety Branch And RED Frontend Tests

**Files:**
- Create: `tests/js/history.test.js`
- Create: `tests/test_frontend_history.py`
- Modify: `tests/test_server.py`

- [ ] **Step 1: Create a feature branch**

Run:

```powershell
git switch -c codex/v02-history-demo
```

Expected: command exits 0 and `git branch --show-current` prints `codex/v02-history-demo`.

- [ ] **Step 2: Add Node behavior tests for the planned history helper**

Create `tests/js/history.test.js` with:

```javascript
const assert = require("node:assert/strict");
const test = require("node:test");

const history = require("../../scubaduck_local/static/history.js");

test("loadHistory returns an empty list for invalid JSON", () => {
  assert.deepEqual(history.loadHistoryFromText("{bad json"), []);
});

test("addHistoryItem keeps newest matching payload first without duplicates", () => {
  const first = history.createHistoryItem({
    mode: "sql",
    table: "data",
    label: "select * from data",
    payload: { sql: "select * from data" },
    now: "2026-05-25T01:00:00.000Z",
  });
  const second = history.createHistoryItem({
    mode: "sql",
    table: "data",
    label: "select * from data",
    payload: { sql: "select * from data" },
    now: "2026-05-25T02:00:00.000Z",
  });

  const list = history.addHistoryItem([first], second);

  assert.equal(list.length, 1);
  assert.equal(list[0].createdAt, "2026-05-25T02:00:00.000Z");
});

test("addHistoryItem limits the list to ten items", () => {
  const items = Array.from({ length: 12 }, (_, index) =>
    history.createHistoryItem({
      mode: "sql",
      table: "data",
      label: `query ${index}`,
      payload: { sql: `select ${index}` },
      now: `2026-05-25T00:${String(index).padStart(2, "0")}:00.000Z`,
    })
  );

  const list = items.reduce((current, item) => history.addHistoryItem(current, item), []);

  assert.equal(list.length, 10);
  assert.equal(list[0].label, "query 11");
  assert.equal(list[9].label, "query 2");
});

test("serializeHistory and loadHistoryFromText round-trip valid items", () => {
  const item = history.createHistoryItem({
    mode: "aggregate",
    table: "data",
    label: "count by kind",
    payload: { aggregate: "count", metric: null, group_by: "kind" },
    now: "2026-05-25T03:00:00.000Z",
  });

  const restored = history.loadHistoryFromText(history.serializeHistory([item]));

  assert.deepEqual(restored, [item]);
});
```

- [ ] **Step 3: Add pytest wrapper for Node tests**

Create `tests/test_frontend_history.py` with:

```python
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest


def test_frontend_history_helpers_with_node():
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node.js is not installed; skipping frontend helper tests.")

    test_file = Path("tests/js/history.test.js")
    result = subprocess.run(
        [node, "--test", str(test_file)],
        check=False,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 0, result.stdout + result.stderr
```

- [ ] **Step 4: Extend the Flask shell test for static hooks**

In `tests/test_server.py`, update `test_index_renders_frontend_shell` so it also asserts:

```python
    assert b"history.js" in response.data
    assert b"query-history" in response.data
```

- [ ] **Step 5: Run RED tests**

Run:

```powershell
python -m pytest tests/test_frontend_history.py tests/test_server.py::test_index_renders_frontend_shell -v
```

Expected: FAIL because `scubaduck_local/static/history.js` and the template hooks do not exist yet.

---

### Task 2: GREEN History Utility Module

**Files:**
- Create: `scubaduck_local/static/history.js`
- Test: `tests/js/history.test.js`, `tests/test_frontend_history.py`

- [ ] **Step 1: Implement the helper module**

Create `scubaduck_local/static/history.js` with:

```javascript
(function historyFactory(root, factory) {
  if (typeof module === "object" && module.exports) {
    module.exports = factory();
  } else {
    root.ScubaDuckHistory = factory();
  }
})(typeof self !== "undefined" ? self : this, function makeHistoryApi() {
  const STORAGE_KEY = "scubaduck.queryHistory.v1";
  const MAX_ITEMS = 10;

  function stableText(value) {
    return JSON.stringify(value, Object.keys(value || {}).sort());
  }

  function normalizeLabel(label) {
    const text = String(label || "Untitled query").replace(/\s+/g, " ").trim();
    return text.length > 96 ? `${text.slice(0, 93)}...` : text;
  }

  function createHistoryItem({ mode, table, label, payload, now = new Date().toISOString() }) {
    const normalizedPayload = payload && typeof payload === "object" ? payload : {};
    return {
      id: `${mode}:${table || ""}:${stableText(normalizedPayload)}`,
      mode,
      table: table || null,
      label: normalizeLabel(label),
      payload: normalizedPayload,
      createdAt: now,
    };
  }

  function isValidItem(item) {
    return (
      item &&
      typeof item === "object" &&
      typeof item.id === "string" &&
      typeof item.mode === "string" &&
      typeof item.label === "string" &&
      item.payload &&
      typeof item.payload === "object"
    );
  }

  function loadHistoryFromText(text) {
    if (!text) return [];
    try {
      const parsed = JSON.parse(text);
      return Array.isArray(parsed) ? parsed.filter(isValidItem).slice(0, MAX_ITEMS) : [];
    } catch (_error) {
      return [];
    }
  }

  function serializeHistory(items) {
    return JSON.stringify((Array.isArray(items) ? items : []).filter(isValidItem).slice(0, MAX_ITEMS));
  }

  function addHistoryItem(items, item) {
    if (!isValidItem(item)) return Array.isArray(items) ? items.slice(0, MAX_ITEMS) : [];
    const existing = Array.isArray(items) ? items : [];
    return [item, ...existing.filter((candidate) => candidate.id !== item.id)].slice(0, MAX_ITEMS);
  }

  function loadFromStorage(storage) {
    if (!storage) return [];
    try {
      return loadHistoryFromText(storage.getItem(STORAGE_KEY));
    } catch (_error) {
      return [];
    }
  }

  function saveToStorage(storage, items) {
    if (!storage) return;
    try {
      storage.setItem(STORAGE_KEY, serializeHistory(items));
    } catch (_error) {
      /* Ignore unavailable private-mode storage. */
    }
  }

  function clearStorage(storage) {
    if (!storage) return;
    try {
      storage.removeItem(STORAGE_KEY);
    } catch (_error) {
      /* Ignore unavailable private-mode storage. */
    }
  }

  return {
    STORAGE_KEY,
    MAX_ITEMS,
    createHistoryItem,
    loadHistoryFromText,
    serializeHistory,
    addHistoryItem,
    loadFromStorage,
    saveToStorage,
    clearStorage,
  };
});
```

- [ ] **Step 2: Run GREEN helper tests**

Run:

```powershell
python -m pytest tests/test_frontend_history.py -v
```

Expected: PASS for `test_frontend_history_helpers_with_node`.

---

### Task 3: Add History Panel Markup And Styles

**Files:**
- Modify: `scubaduck_local/templates/index.html`
- Modify: `scubaduck_local/static/styles.css`
- Test: `tests/test_server.py`

- [ ] **Step 1: Add sidebar history markup**

In `scubaduck_local/templates/index.html`, add this panel after the Columns panel:

```html
      <section class="panel" aria-labelledby="history-heading">
        <div class="panel-title">
          <h2 id="history-heading">History</h2>
          <button type="button" id="clear-history" class="link-button">Clear</button>
        </div>
        <div id="query-history" class="history-list"></div>
      </section>
```

Before the existing `app.js` script, add:

```html
  <script src="{{ url_for('static', filename='history.js') }}" defer></script>
```

- [ ] **Step 2: Add compact history styles**

In `scubaduck_local/static/styles.css`, add:

```css
.link-button {
  min-height: 0;
  border: 0;
  background: transparent;
  color: var(--accent);
  padding: 0;
  cursor: pointer;
  font-size: 12px;
  font-weight: 700;
}

.link-button:hover {
  text-decoration: underline;
}

.history-list {
  display: grid;
  gap: 8px;
}

.history-item {
  width: 100%;
  min-height: 54px;
  border: 1px solid var(--line);
  border-radius: 6px;
  background: var(--surface);
  color: var(--text);
  padding: 8px 10px;
  cursor: pointer;
  text-align: left;
}

.history-item:hover {
  border-color: var(--line-strong);
  background: var(--surface-muted);
}

.history-label {
  display: block;
  overflow-wrap: anywhere;
  font-weight: 700;
}

.history-meta {
  display: block;
  margin-top: 4px;
  color: var(--muted);
  font-size: 11px;
}
```

- [ ] **Step 3: Run shell test**

Run:

```powershell
python -m pytest tests/test_server.py::test_index_renders_frontend_shell -v
```

Expected: PASS and confirms the page loads `history.js` and includes `query-history`.

---

### Task 4: Wire History Into Existing App Behavior

**Files:**
- Modify: `scubaduck_local/static/app.js`
- Test: browser smoke, `python -m pytest -v`

- [ ] **Step 1: Extend state and storage loading**

At the top of `app.js`, add a `history` array to state:

```javascript
  history: [],
```

Add helper functions after `setEmptyText`:

```javascript
function historyApi() {
  return window.ScubaDuckHistory;
}

function historyStorage() {
  try {
    return window.localStorage;
  } catch (_error) {
    return null;
  }
}

function historyMeta(item) {
  const parts = [item.mode];
  if (item.table) parts.push(item.table);
  if (item.createdAt) parts.push(new Date(item.createdAt).toLocaleString());
  return parts.join(" / ");
}

function renderHistory() {
  const list = el("query-history");
  list.replaceChildren();
  if (!state.history.length) {
    setEmptyText(list, "Run SQL, Aggregate, or Time Series to save recent actions.");
    return;
  }

  state.history.forEach((item) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "history-item";
    button.dataset.historyId = item.id;

    const label = document.createElement("span");
    label.className = "history-label";
    label.textContent = item.label;

    const meta = document.createElement("span");
    meta.className = "history-meta";
    meta.textContent = historyMeta(item);

    button.append(label, meta);
    button.addEventListener("click", () => restoreHistoryItem(item));
    list.append(button);
  });
}

function saveHistoryItem(item) {
  const api = historyApi();
  state.history = api.addHistoryItem(state.history, item);
  api.saveToStorage(historyStorage(), state.history);
  renderHistory();
}

function clearHistory() {
  const api = historyApi();
  state.history = [];
  api.clearStorage(historyStorage());
  renderHistory();
}
```

- [ ] **Step 2: Extract run functions from form handlers**

Create `runSqlQuery`, `runAggregateQuery`, and `runTimeSeriesQuery` functions that contain the current submit logic. Each function accepts `{ record = true } = {}`. After a successful API response, it calls `saveHistoryItem(...)` only when `record` is true.

Use these labels:

```javascript
const sqlLabel = el("sql-input").value;
const aggregateLabel = `${el("aggregate-fn").value}${el("aggregate-metric").value ? `(${el("aggregate-metric").value})` : ""}${el("aggregate-group").value ? ` by ${el("aggregate-group").value}` : ""}`;
const timeSeriesLabel = `${el("timeseries-fn").value}${el("timeseries-metric").value ? `(${el("timeseries-metric").value})` : ""} by ${el("timeseries-bucket").value}`;
```

History payloads must exactly mirror the API request body, excluding `limit` for compactness:

```javascript
{ sql: el("sql-input").value }
```

```javascript
{
  table: state.selectedTable,
  metric: el("aggregate-metric").value || null,
  aggregate: el("aggregate-fn").value,
  group_by: el("aggregate-group").value || null,
}
```

```javascript
{
  table: state.selectedTable,
  time_column: el("timeseries-time").value,
  metric: el("timeseries-metric").value || null,
  aggregate: el("timeseries-fn").value,
  bucket: el("timeseries-bucket").value,
  group_by: el("timeseries-group").value || null,
}
```

- [ ] **Step 3: Implement history restore**

Add:

```javascript
function restoreSelectValue(id, value) {
  const control = el(id);
  if ([...control.options].some((option) => option.value === (value || ""))) {
    control.value = value || "";
  }
}

async function restoreHistoryTable(tableName) {
  if (!tableName || tableName === state.selectedTable) return;
  if (!state.schema?.tables.some((table) => table.name === tableName)) {
    showError(`History table is not available in this source: ${tableName}`);
    return;
  }
  state.selectedTable = tableName;
  renderSchema();
}

async function restoreHistoryItem(item) {
  try {
    showError("");
    await restoreHistoryTable(item.table);
    setMode(item.mode);
    if (item.mode === "sql") {
      el("sql-input").value = item.payload.sql || "";
      await runSqlQuery({ record: false });
    }
    if (item.mode === "aggregate") {
      restoreSelectValue("aggregate-fn", item.payload.aggregate);
      restoreSelectValue("aggregate-metric", item.payload.metric);
      restoreSelectValue("aggregate-group", item.payload.group_by);
      await runAggregateQuery({ record: false });
    }
    if (item.mode === "timeseries") {
      restoreSelectValue("timeseries-time", item.payload.time_column);
      restoreSelectValue("timeseries-bucket", item.payload.bucket);
      restoreSelectValue("timeseries-fn", item.payload.aggregate);
      restoreSelectValue("timeseries-metric", item.payload.metric);
      restoreSelectValue("timeseries-group", item.payload.group_by);
      await runTimeSeriesQuery({ record: false });
    }
  } catch (error) {
    showError(error.message);
  }
}
```

- [ ] **Step 4: Update initialization and event listeners**

In `init()`, load and render history before loading schema:

```javascript
    state.history = historyApi().loadFromStorage(historyStorage());
    renderHistory();
```

Add:

```javascript
el("clear-history").addEventListener("click", clearHistory);
```

Update form submit handlers so they call:

```javascript
await runSqlQuery();
await runAggregateQuery();
await runTimeSeriesQuery();
```

- [ ] **Step 5: Run full Python test suite**

Run:

```powershell
python -m pytest -v
```

Expected: all tests pass.

---

### Task 5: README, Report, And Demo Screenshot

**Files:**
- Modify: `README.md`
- Create: `docs/assets/scubaduck-demo.png`
- Track: `docs/project-framework-and-knowledge-report.md`

- [ ] **Step 1: Generate screenshot from sample data**

Run:

```powershell
New-Item -ItemType Directory -Force docs\assets
python .\examples\create_example_data.py
$env:SCUBADUCK_DB="D:\creat\ScubaDuck\examples\events.parquet"
$job = Start-Job -ScriptBlock {
  Set-Location "D:\creat\ScubaDuck"
  $env:SCUBADUCK_DB="D:\creat\ScubaDuck\examples\events.parquet"
  python -m flask --app scubaduck_local.server run --host 127.0.0.1 --port 5000
}
Start-Sleep -Seconds 4
& "C:\Program Files\Google\Chrome\Application\chrome.exe" --headless --disable-gpu --window-size=1440,1000 --screenshot="D:\creat\ScubaDuck\docs\assets\scubaduck-demo.png" "http://127.0.0.1:5000"
Stop-Job $job
Remove-Job $job
```

Expected: `docs/assets/scubaduck-demo.png` exists and is non-empty.

- [ ] **Step 2: Update README demo content**

Update `README.md` so it includes:

```markdown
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
```

Also add a note under "What It Can Do":

```markdown
- Save the last 10 SQL, aggregate, and time-series actions in browser localStorage.
```

Add a "Learning Notes" section linking to:

```markdown
See `docs/project-framework-and-knowledge-report.md` for a Chinese walkthrough of the project architecture and interview talking points.
```

- [ ] **Step 3: Verify README references**

Run:

```powershell
Test-Path docs\assets\scubaduck-demo.png
Test-Path docs\project-framework-and-knowledge-report.md
```

Expected: both commands print `True`.

---

### Task 6: Browser Smoke And Final Verification

**Files:**
- No direct edits unless verification reveals a defect.

- [ ] **Step 1: Run backend and test through browser manually/headlessly**

Run:

```powershell
$env:SCUBADUCK_DB="D:\creat\ScubaDuck\examples\events.parquet"
python -m flask --app scubaduck_local.server run --host 127.0.0.1 --port 5000
```

In the browser, verify:

1. Page loads without visible error.
2. SQL query returns rows and creates a History item.
3. Aggregate query returns rows and creates a History item.
4. Time series query returns rows, chart shows points, and creates a History item.
5. Clicking a History item restores its form and reruns the query.
6. Clear removes all History items.

- [ ] **Step 2: Run full automated verification**

Run:

```powershell
python -m pytest -v
git status --short
```

Expected: pytest exits 0 and git shows only the intentional v0.2 files changed/added.

- [ ] **Step 3: Commit**

Run:

```powershell
git add README.md docs scubaduck_local tests
git commit -m "feat: add query history demo"
```

Expected: commit exits 0.

- [ ] **Step 4: Push**

Run:

```powershell
git push -u origin codex/v02-history-demo
```

Expected: push exits 0 and GitHub has the `codex/v02-history-demo` branch.

---

## Self-Review

- Spec coverage: history panel, localStorage persistence, README demo, screenshot, and existing Chinese knowledge report are each mapped to a task.
- Placeholder scan: no TBD/TODO/later placeholders remain.
- Type consistency: history item fields are `id`, `mode`, `table`, `label`, `payload`, and `createdAt` throughout tests, helper, and app integration.
