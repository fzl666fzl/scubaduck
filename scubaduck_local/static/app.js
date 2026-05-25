const state = {
  schema: null,
  selectedTable: null,
  mode: "sample",
  history: [],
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
  const contentType = response.headers.get("content-type") || "";
  if (!contentType.toLowerCase().includes("application/json")) {
    throw new Error(`HTTP ${response.status}${response.statusText ? ` ${response.statusText}` : ""}`);
  }
  const payload = await response.json();
  if (!response.ok) {
    throw new Error(payload.detail || payload.error || "Request failed");
  }
  return payload;
}

function quoteIdentifier(name) {
  return `"${String(name).replaceAll('"', '""')}"`;
}

function selectedTableInfo() {
  if (!state.schema || !state.selectedTable) {
    return null;
  }
  return state.schema.tables.find((table) => table.name === state.selectedTable) || null;
}

function makeOption(value, label = value) {
  const node = document.createElement("option");
  node.value = value || "";
  node.textContent = label || "None";
  return node;
}

function fillColumnSelect(select, columns, { includeNone = true, onlyTime = false } = {}) {
  select.replaceChildren();
  if (includeNone) {
    select.append(makeOption("", "None"));
  }

  columns
    .filter((column) => !onlyTime || column.is_time)
    .forEach((column) => select.append(makeOption(column.name, column.name)));
}

function setControlsEnabled(enabled) {
  document
    .querySelectorAll("button, select, textarea")
    .forEach((control) => {
      if (
        !control.classList.contains("mode-button") &&
        control.id !== "clear-history" &&
        !control.classList.contains("history-item")
      ) {
        control.disabled = !enabled;
      }
    });
}

function setEmptyText(container, message) {
  const node = document.createElement("div");
  node.className = "empty-state";
  node.textContent = message;
  container.replaceChildren(node);
}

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
  const modeLabels = {
    sql: "SQL",
    aggregate: "Aggregate",
    timeseries: "Time series",
  };
  const parts = [modeLabels[item.mode] || item.mode];
  if (item.table) parts.push(item.table);
  if (item.createdAt) parts.push(new Date(item.createdAt).toLocaleString());
  return parts.join(" / ");
}

function renderHistory() {
  const list = el("query-history");
  list.replaceChildren();
  el("clear-history").disabled = !state.history.length;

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

function renderSchema() {
  const source = state.schema?.source;
  el("source-label").textContent = source ? `${source.kind}: ${source.path}` : "No source loaded";

  const tables = state.schema?.tables || [];
  el("table-count").textContent = String(tables.length);

  const tableList = el("tables");
  tableList.replaceChildren();
  if (!tables.length) {
    setEmptyText(tableList, "No tables found in this source.");
  } else {
    tables.forEach((table) => {
      const button = document.createElement("button");
      button.type = "button";
      button.className = `table-button${table.name === state.selectedTable ? " active" : ""}`;
      button.textContent = table.name;
      button.setAttribute("aria-current", table.name === state.selectedTable ? "true" : "false");
      button.addEventListener("click", () => selectTable(table.name));
      tableList.append(button);
    });
  }

  renderColumns();
  setControlsEnabled(Boolean(state.selectedTable));
}

function renderColumns() {
  const table = selectedTableInfo();
  el("selected-table").textContent = table ? table.name : "None";

  const columns = el("columns");
  columns.replaceChildren();
  if (!table) {
    setEmptyText(columns, "Select a table to inspect columns.");
    fillColumnSelect(el("aggregate-metric"), []);
    fillColumnSelect(el("aggregate-group"), []);
    fillColumnSelect(el("timeseries-time"), [], { includeNone: false, onlyTime: true });
    fillColumnSelect(el("timeseries-metric"), []);
    fillColumnSelect(el("timeseries-group"), []);
    return;
  }

  table.columns.forEach((column) => {
    const row = document.createElement("div");
    row.className = "column-row";

    const name = document.createElement("span");
    name.className = "column-name";
    name.textContent = column.name;

    const type = document.createElement("span");
    type.className = "column-type";
    type.textContent = column.type;

    row.append(name, type);
    columns.append(row);
  });

  fillColumnSelect(el("aggregate-metric"), table.columns);
  fillColumnSelect(el("aggregate-group"), table.columns);
  fillColumnSelect(el("timeseries-time"), table.columns, { includeNone: false, onlyTime: true });
  fillColumnSelect(el("timeseries-metric"), table.columns);
  fillColumnSelect(el("timeseries-group"), table.columns);
}

function renderTable(payload) {
  const columns = payload.columns || [];
  const rows = payload.rows || [];
  el("row-count").textContent = `${rows.length} rows`;

  const wrap = el("results");
  wrap.replaceChildren();

  if (!columns.length) {
    setEmptyText(wrap, "No columns returned.");
    return;
  }

  const table = document.createElement("table");
  const thead = document.createElement("thead");
  const headRow = document.createElement("tr");
  columns.forEach((column) => {
    const th = document.createElement("th");
    th.scope = "col";
    th.textContent = column;
    headRow.append(th);
  });
  thead.append(headRow);
  table.append(thead);

  const tbody = document.createElement("tbody");
  rows.forEach((row) => {
    const tr = document.createElement("tr");
    columns.forEach((column) => {
      const td = document.createElement("td");
      const value = row[column];
      td.textContent = value === null || value === undefined ? "" : String(value);
      tr.append(td);
    });
    tbody.append(tr);
  });
  table.append(tbody);
  wrap.append(table);
}

function svgNode(name, attributes = {}) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", name);
  Object.entries(attributes).forEach(([key, value]) => node.setAttribute(key, value));
  return node;
}

function renderChartEmpty(message) {
  const svg = el("chart");
  svg.replaceChildren();
  svg.append(
    svgNode("text", {
      x: "360",
      y: "112",
      "text-anchor": "middle",
      class: "chart-empty",
    })
  );
  svg.firstChild.textContent = message;
  el("chart-status").textContent = message;
}

function renderChart(payload) {
  const columns = payload.columns || [];
  const rows = payload.rows || [];
  if (!rows.length || !columns.includes("time") || !columns.includes("value")) {
    renderChartEmpty("No chart data");
    return;
  }
  const groupColumns = columns.filter((column) => column !== "time" && column !== "value");
  if (groupColumns.length) {
    renderChartEmpty("Grouped chart not supported yet");
    return;
  }

  const pointsSource = rows
    .map((row, index) => ({ index, value: Number(row.value) }))
    .filter((point) => Number.isFinite(point.value));
  if (!pointsSource.length) {
    renderChartEmpty("No numeric values");
    return;
  }

  const svg = el("chart");
  svg.replaceChildren();

  const width = 720;
  const height = 220;
  const pad = 30;
  const min = Math.min(...pointsSource.map((point) => point.value));
  const max = Math.max(...pointsSource.map((point) => point.value));
  const span = max - min || 1;
  const denom = Math.max(1, rows.length - 1);
  const points = pointsSource.map((point) => {
    const x = pad + (point.index * (width - pad * 2)) / denom;
    const y = height - pad - ((point.value - min) * (height - pad * 2)) / span;
    return { x, y, pair: `${x},${y}` };
  });

  svg.append(svgNode("path", {
    d: `M ${pad} ${pad} V ${height - pad} H ${width - pad}`,
    fill: "none",
    stroke: "#9aa4b2",
  }));
  svg.append(svgNode("polyline", {
    points: points.map((point) => point.pair).join(" "),
    fill: "none",
    stroke: "#1769aa",
    "stroke-width": "2.5",
    "stroke-linejoin": "round",
    "stroke-linecap": "round",
  }));
  points.forEach((point) => {
    svg.append(svgNode("circle", {
      cx: String(point.x),
      cy: String(point.y),
      r: "3",
      fill: "#1769aa",
    }));
  });
  el("chart-status").textContent = `${pointsSource.length} points`;
}

async function loadSample() {
  if (!state.selectedTable) {
    setEmptyText(el("results"), "No table selected.");
    renderChartEmpty("No chart data");
    return;
  }
  const payload = await requestJson(`/api/sample?table=${encodeURIComponent(state.selectedTable)}&limit=100`);
  renderTable(payload);
  renderChartEmpty("No chart data");
}

async function selectTable(tableName) {
  state.selectedTable = tableName;
  showError("");
  renderSchema();
  if (!el("sql-input").value.trim()) {
    el("sql-input").value = `select * from ${quoteIdentifier(tableName)}`;
  }
  await loadSample();
}

function setMode(mode) {
  state.mode = mode;
  document.querySelectorAll(".mode-button").forEach((button) => {
    const isActive = button.dataset.mode === mode;
    button.classList.toggle("active", isActive);
    button.setAttribute("aria-pressed", isActive ? "true" : "false");
  });
  document.querySelectorAll(".mode-panel").forEach((panel) => panel.classList.add("hidden"));
  if (mode === "sql") el("sql-form").classList.remove("hidden");
  if (mode === "aggregate") el("aggregate-form").classList.remove("hidden");
  if (mode === "timeseries") el("timeseries-form").classList.remove("hidden");
  if (mode === "sample") loadSample().catch((error) => showError(error.message));
}

function requireSelectedTable() {
  if (state.selectedTable) {
    return true;
  }
  showError("Select a table before running this form.");
  return false;
}

function restoreSelectValue(id, value) {
  const control = el(id);
  const normalized = value || "";
  if ([...control.options].some((option) => option.value === normalized)) {
    control.value = normalized;
  }
}

function restoreHistoryTable(tableName) {
  if (!tableName || tableName === state.selectedTable) {
    return true;
  }
  if (!state.schema?.tables.some((table) => table.name === tableName)) {
    showError(`History table is not available in this source: ${tableName}`);
    return false;
  }
  state.selectedTable = tableName;
  renderSchema();
  return true;
}

async function restoreHistoryItem(item) {
  try {
    showError("");
    if (!restoreHistoryTable(item.table)) {
      return;
    }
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

async function runSqlQuery({ record = true } = {}) {
  if (!requireSelectedTable()) return false;
  try {
    showError("");
    const sql = el("sql-input").value;
    const payload = await requestJson("/api/query", {
      method: "POST",
      body: JSON.stringify({ sql, limit: 500 }),
    });
    renderTable(payload);
    renderChartEmpty("No chart data");
    if (record) {
      saveHistoryItem(historyApi().createHistoryItem({
        mode: "sql",
        table: state.selectedTable,
        label: sql,
        payload: { sql },
      }));
    }
    return true;
  } catch (error) {
    showError(error.message);
    return false;
  }
}

function aggregateRequestPayload() {
  return {
    table: state.selectedTable,
    metric: el("aggregate-metric").value || null,
    aggregate: el("aggregate-fn").value,
    group_by: el("aggregate-group").value || null,
  };
}

function aggregateLabel(payload) {
  const metric = payload.metric ? `(${payload.metric})` : "";
  const group = payload.group_by ? ` by ${payload.group_by}` : "";
  return `${payload.aggregate}${metric}${group}`;
}

async function runAggregateQuery({ record = true } = {}) {
  if (!requireSelectedTable()) return false;
  try {
    showError("");
    const query = aggregateRequestPayload();
    const payload = await requestJson("/api/aggregate", {
      method: "POST",
      body: JSON.stringify({ ...query, limit: 1000 }),
    });
    renderTable(payload);
    renderChartEmpty("No chart data");
    if (record) {
      saveHistoryItem(historyApi().createHistoryItem({
        mode: "aggregate",
        table: state.selectedTable,
        label: aggregateLabel(query),
        payload: query,
      }));
    }
    return true;
  } catch (error) {
    showError(error.message);
    return false;
  }
}

function timeSeriesRequestPayload() {
  return {
    table: state.selectedTable,
    time_column: el("timeseries-time").value,
    metric: el("timeseries-metric").value || null,
    aggregate: el("timeseries-fn").value,
    bucket: el("timeseries-bucket").value,
    group_by: el("timeseries-group").value || null,
  };
}

function timeSeriesLabel(payload) {
  const metric = payload.metric ? `(${payload.metric})` : "";
  const group = payload.group_by ? ` by ${payload.group_by}` : "";
  return `${payload.aggregate}${metric} by ${payload.bucket}${group}`;
}

async function runTimeSeriesQuery({ record = true } = {}) {
  if (!requireSelectedTable()) return false;
  if (!el("timeseries-time").value) {
    showError("Select a time column before running time series.");
    return false;
  }
  try {
    showError("");
    const query = timeSeriesRequestPayload();
    const payload = await requestJson("/api/timeseries", {
      method: "POST",
      body: JSON.stringify({ ...query, limit: 1000 }),
    });
    renderTable(payload);
    renderChart(payload);
    if (record) {
      saveHistoryItem(historyApi().createHistoryItem({
        mode: "timeseries",
        table: state.selectedTable,
        label: timeSeriesLabel(query),
        payload: query,
      }));
    }
    return true;
  } catch (error) {
    showError(error.message);
    return false;
  }
}

async function init() {
  try {
    state.history = historyApi().loadFromStorage(historyStorage());
    renderHistory();
    state.schema = await requestJson("/api/schema");
    state.selectedTable = state.schema.tables[0] ? state.schema.tables[0].name : null;
    renderSchema();
    renderChartEmpty("No chart data");
    if (state.selectedTable) {
      el("sql-input").value = `select * from ${quoteIdentifier(state.selectedTable)}`;
      await loadSample();
    } else {
      setEmptyText(el("results"), "No tables found. Choose a DuckDB or Parquet source with at least one table.");
    }
  } catch (error) {
    showError(error.message);
    setControlsEnabled(false);
    setEmptyText(el("results"), "Unable to load data source.");
    renderChartEmpty("No chart data");
  }
}

document.querySelectorAll(".mode-button").forEach((button) => {
  button.addEventListener("click", () => setMode(button.dataset.mode));
});

el("clear-history").addEventListener("click", clearHistory);

el("sql-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  await runSqlQuery();
});

el("aggregate-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  await runAggregateQuery();
});

el("timeseries-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  await runTimeSeriesQuery();
});

init();
