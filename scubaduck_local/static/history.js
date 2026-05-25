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
