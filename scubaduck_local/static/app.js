const state = {
  schema: null,
  selectedTable: null,
  mode: "sample",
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
      if (!control.classList.contains("mode-button")) {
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

async function init() {
  try {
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

el("sql-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!requireSelectedTable()) return;
  try {
    showError("");
    const payload = await requestJson("/api/query", {
      method: "POST",
      body: JSON.stringify({ sql: el("sql-input").value, limit: 500 }),
    });
    renderTable(payload);
    renderChartEmpty("No chart data");
  } catch (error) {
    showError(error.message);
  }
});

el("aggregate-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!requireSelectedTable()) return;
  try {
    showError("");
    const payload = await requestJson("/api/aggregate", {
      method: "POST",
      body: JSON.stringify({
        table: state.selectedTable,
        metric: el("aggregate-metric").value || null,
        aggregate: el("aggregate-fn").value,
        group_by: el("aggregate-group").value || null,
        limit: 1000,
      }),
    });
    renderTable(payload);
    renderChartEmpty("No chart data");
  } catch (error) {
    showError(error.message);
  }
});

el("timeseries-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!requireSelectedTable()) return;
  if (!el("timeseries-time").value) {
    showError("Select a time column before running time series.");
    return;
  }
  try {
    showError("");
    const payload = await requestJson("/api/timeseries", {
      method: "POST",
      body: JSON.stringify({
        table: state.selectedTable,
        time_column: el("timeseries-time").value,
        metric: el("timeseries-metric").value || null,
        aggregate: el("timeseries-fn").value,
        bucket: el("timeseries-bucket").value,
        group_by: el("timeseries-group").value || null,
        limit: 1000,
      }),
    });
    renderTable(payload);
    renderChart(payload);
  } catch (error) {
    showError(error.message);
  }
});

init();
