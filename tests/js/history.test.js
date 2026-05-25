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
