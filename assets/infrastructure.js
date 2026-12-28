/* Infrastructure Directory. Reads data/infrastructure.csv (hand-maintained)
   and data/link_status.json (written weekly by scraper/check_links.py). */
(function () {
  "use strict";
  const { escapeHtml: esc, fmtRelative, fold, matchesAll, getJson, parseCsv, isDown, chips } = window.Hub;
  const $ = (sel) => document.querySelector(sel);
  const REGIONS = ["Global", "Europe", "North America", "Latin America", "Asia", "Middle East", "Africa", "Oceania"];
  const state = { rows: [], region: "", status: null };

  const filtered = (ignoreRegion) => {
    const q = $("#search").value.trim(), c = $("#filter-country").value, t = $("#filter-type").value;
    return state.rows.filter((r) => (ignoreRegion || !state.region || r.region === state.region) &&
      (!c || r.country === c) && (!t || r.type === t) && (!q || matchesAll(r._hay, q)));
  };

  function entry(r) {
    const link = state.status?.links?.[r.url];
    const down = isDown(state.status, r.url);
    const unchecked = !link && r.source.includes("not yet checked");
    return `<li class="infra-item${down ? " down" : ""}">
      <div><a href="${esc(r.url)}" target="_blank" rel="noopener">${esc(r.name)}</a>${r.institution ? `<span class="inst">${esc(r.institution)}</span>` : ""}
      <p>${esc(r.description)}</p></div>
      <div class="side"><span class="tag">${esc(r.type)}</span><span>${esc(r.place)}</span>${down ? "<span class='flag'>link may be down</span>" : unchecked ? "<span>link not yet checked</span>" : ""}</div></li>`;
  }

  function render() {
    const pool = filtered(true);
    chips($("#region-chips"), [{ value: "", label: "All regions", count: pool.length },
      ...REGIONS.map((x) => ({ value: x, label: x, count: pool.filter((r) => r.region === x).length }))],
      state.region, (v) => { state.region = v; $("#filter-country").value = ""; render(); });
    const list = filtered(false);
    const n = new Set(list.map((r) => r.country).filter((c) => c !== "International")).size;
    $("#result-count").textContent = `${list.length} ${list.length === 1 ? "entry" : "entries"} in ${n} ${n === 1 ? "country" : "countries"}`;
    $("#infra-list").innerHTML = REGIONS.map((region) => {
      const inRegion = list.filter((r) => r.region === region);
      if (!inRegion.length) return "";
      if (region === "Global") return `<section class="category"><h2>International bodies</h2><ul class="infra">${inRegion.map(entry).join("")}</ul></section>`;
      const countries = [...new Set(inRegion.map((r) => r.country))]
        .sort((a, b) => (a !== "International") - (b !== "International") || a.localeCompare(b));
      return `<section class="category"><h2>${esc(region)}</h2>${countries.map((c) => {
        const rows = inRegion.filter((r) => r.country === c);
        return `<h3 class="country">${esc(c === "International" ? "Region-wide" : c)} <span>${rows.length}</span></h3><ul class="infra">${rows.map(entry).join("")}</ul>`;
      }).join("")}</section>`;
    }).join("") || '<p class="empty-state">Nothing matches these filters.</p>';
  }

  async function init() {
    const [text, status] = await Promise.all([
      fetch("data/infrastructure.csv", { cache: "no-store" }).then((r) => (r.ok ? r.text() : null)).catch(() => null),
      getJson("data/link_status.json"),
    ]);
    if (!text) { $("#infra-list").innerHTML = '<p class="empty-state">Couldn\'t load the directory. Please reload the page.</p>'; return; }
    state.rows = parseCsv(text);
    state.status = status;
    state.rows.forEach((r) => { r._hay = fold([r.name, r.institution, r.place, r.country, r.region, r.type, r.description].join(" ")); });
    for (const c of [...new Set(state.rows.map((r) => r.country))].filter((c) => c !== "International").sort()) $("#filter-country").add(new Option(c, c));
    for (const t of [...new Set(state.rows.map((r) => r.type))].sort()) $("#filter-type").add(new Option(t, t));
    if (status?.checked) $("#footer-checked").textContent = `Links checked ${fmtRelative(status.checked)}`;
    render();
  }

  $("#search").addEventListener("input", render);
  $("#filter-type").addEventListener("change", render);
  $("#filter-country").addEventListener("change", () => { if ($("#filter-country").value) state.region = ""; render(); });
  init();
})();
