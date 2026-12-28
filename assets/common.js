/* Shared helpers for all pages. */
window.Hub = (function () {
  "use strict";

  const escapeHtml = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({
    "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;",
  }[c]));

  function daysAgo(isoDate) {
    if (!isoDate) return null;
    const then = new Date(isoDate).getTime();
    return Number.isNaN(then) ? null : Math.floor((Date.now() - then) / 86400000);
  }

  function fmtRelative(isoDate) {
    const d = daysAgo(isoDate);
    if (d === null) return "date unknown";
    if (d <= 0) return "today";
    return d === 1 ? "1 day ago" : `${d} days ago`;
  }

  // Accent-insensitive, so "malaga" finds "Málaga".
  const fold = (s) => String(s ?? "").normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLowerCase();
  const matchesAll = (haystack, query) => fold(query).split(/\s+/).filter(Boolean).every((w) => haystack.includes(w));

  const getJson = async (url) => {
    try {
      const res = await fetch(url, { cache: "no-store" });
      return res.ok ? await res.json() : null;
    } catch { return null; }
  };

  function parseCsv(text) {
    const rows = [];
    let row = [], cell = "", quoted = false;
    for (let i = 0; i < text.length; i++) {
      const c = text[i];
      if (quoted) {
        if (c === '"' && text[i + 1] === '"') { cell += '"'; i++; }
        else if (c === '"') quoted = false;
        else cell += c;
      } else if (c === '"') quoted = true;
      else if (c === ",") { row.push(cell); cell = ""; }
      else if (c === "\n") { row.push(cell); rows.push(row); row = []; cell = ""; }
      else if (c !== "\r") cell += c;
    }
    if (cell || row.length) { row.push(cell); rows.push(row); }
    const head = rows.shift() || [];
    return rows.filter((r) => r.length === head.length)
      .map((r) => Object.fromEntries(head.map((h, i) => [h, r[i]])));
  }

  // A link counts as down only after two failed weekly checks in a row.
  const isDown = (status, url) => (status?.links?.[url]?.fails || 0) > 1;

  function chips(container, options, current, onPick) {
    container.innerHTML = options.map((o) =>
      `<button type="button" class="chip" aria-pressed="${o.value === current}" data-v="${escapeHtml(o.value)}">${escapeHtml(o.label)}${o.count === undefined ? "" : ` <span>${o.count}</span>`}</button>`).join("");
    container.onclick = (e) => {
      const b = e.target.closest("button.chip");
      if (b) onPick(b.dataset.v);
    };
  }

  return { escapeHtml, daysAgo, fmtRelative, fold, matchesAll, getJson, parseCsv, isDown, chips };
})();
