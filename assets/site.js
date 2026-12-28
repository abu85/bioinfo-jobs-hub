/* Jobs board. Reads data/jobs.json and data/last_updated.json (written
   nightly by scraper/run.py) and data/job_sites.json (hand-maintained). */
(function () {
  "use strict";
  const { escapeHtml: esc, daysAgo, fmtRelative, fold, matchesAll, getJson, isDown, chips } = window.Hub;
  const $ = (sel) => document.querySelector(sel);
  const PAGE = 60;
  const TOPICS = ["Bioinformatics", "NGS & sequencing", "AI & machine learning", "LLM & agentic AI"];
  const state = { jobs: [], topic: "", shown: PAGE };
  const today = new Date().toISOString().slice(0, 10);

  function renderStatus(meta) {
    const el = $("#status-bar");
    if (!meta) { el.innerHTML = "<span>No update data yet.</span>"; return; }
    const sources = Object.entries(meta.sources || {});
    const bad = sources.filter(([, i]) => i.status !== "ok").length;
    const cls = (i) => i.status === "ok" ? "ok" : ((daysAgo(i.last_success) ?? 99) <= 3 ? "stale" : "fail");
    el.innerHTML = `<span>Updated <b>${esc(fmtRelative(meta.last_run))}</b></span>
      <details><summary>${sources.length} sources${bad ? `, ${bad} not responding` : ""}</summary>
      <div class="source-list">${sources.map(([n, i]) =>
        `<span><span class="status-dot ${cls(i)}"></span>${esc(n)} (${i.count ?? 0})</span>`).join("")}</div></details>`;
    $("#footer-updated").textContent = `Data last updated: ${fmtRelative(meta.last_run)}`;
  }

  function base(ignoreTopic) {
    const q = $("#search").value.trim(), src = $("#filter-source").value, rec = $("#filter-recency").value;
    const level = $("#filter-level").value, remote = $("#only-remote").checked, weak = $("#show-weak").checked;
    return state.jobs.filter((j) =>
      (weak || j.relevance !== "weak") &&
      (!src || j.source === src || (j.also_on || []).includes(src)) &&
      (!level || j.level === level) &&
      (!remote || j.remote) &&
      (!rec || (daysAgo(j.posted_date || j.first_seen) ?? 1e9) <= Number(rec)) &&
      (ignoreTopic || !state.topic || (j.topics || []).includes(state.topic)) &&
      (!q || matchesAll(j._hay, q)));
  }

  function when(j) {
    const line = j.posted_date ? fmtRelative(j.posted_date) : `found ${fmtRelative(j.first_seen)}`;
    if (!j.deadline) return esc(line);
    const left = Math.round((new Date(j.deadline) - new Date(today)) / 86400000);
    const d = new Date(j.deadline + "T00:00:00Z").toLocaleDateString("en-GB", { day: "numeric", month: "short", timeZone: "UTC" });
    return `${esc(line)}<br><span class="${left <= 7 ? "soon" : ""}">closes ${esc(d)}</span>`;
  }

  function card(j) {
    return `<div class="job-card">
      <a class="job-link" href="${esc(j.url)}" target="_blank" rel="noopener"><h3 class="job-title">${esc(j.title)}</h3></a>
      <p class="job-org">${esc([j.org, j.location].filter(Boolean).join(" · "))}</p>
      <div class="job-meta">
        ${(j.topics || []).map((t) => `<span class="tag">${esc(t)}</span>`).join("")}
        ${j.level ? `<span>${esc(j.level)}</span>` : ""}${j.remote ? "<span>Remote</span>" : ""}
        <span>via ${esc([j.source, ...(j.also_on || [])].join(", "))}</span>
      </div>
      <div class="job-when">${when(j)}</div>
    </div>`;
  }

  function render() {
    const pool = base(true);
    chips($("#topic-chips"), [{ value: "", label: "All topics", count: pool.length },
      ...TOPICS.map((t) => ({ value: t, label: t, count: pool.filter((j) => (j.topics || []).includes(t)).length }))],
      state.topic, (v) => { state.topic = v; state.shown = PAGE; render(); });

    const list = base(false);
    const byDeadline = $("#sort").value === "deadline";
    list.sort((a, b) => byDeadline
      ? (a.deadline || "9999").localeCompare(b.deadline || "9999")
      : (b.posted_date || b.first_seen || "").localeCompare(a.posted_date || a.first_seen || ""));

    const hiddenWeak = $("#show-weak").checked ? 0 : state.jobs.filter((j) => j.relevance === "weak").length;
    $("#result-count").textContent = `${list.length} job${list.length === 1 ? "" : "s"}` +
      (hiddenWeak ? `. ${hiddenWeak} loosely related hidden.` : "");
    $("#job-list").innerHTML = list.length
      ? list.slice(0, state.shown).map(card).join("")
      : '<p class="empty-state">No jobs match these filters. Try fewer filters, or tick "Include loosely related".</p>';
    $("#more").hidden = list.length <= state.shown;
  }

  function renderSites(data, status) {
    if (!data) return;
    let current = data.searches[0].q;
    const draw = () => {
      chips($("#site-search"), data.searches.map((s) => ({ value: s.q, label: s.label })), current, (v) => { current = v; draw(); });
      $("#site-groups").innerHTML = data.groups.map((g) => `<div class="site-group"><h3>${esc(g.title)}</h3>
        ${g.note ? `<p>${esc(g.note)}</p>` : ""}<ul>${g.sites.map((s) => {
          const live = s.url.includes("{q}");
          const url = s.url.replace("{q}", encodeURIComponent(current));
          const down = isDown(status, s.url.replace("{q}", "bioinformatics"));
          return `<li class="${down ? "down" : ""}"><a href="${esc(url)}" target="_blank" rel="noopener">${esc(s.name)}</a>${live ? '<span class="live" title="Opens with your search filled in">search filled in</span>' : ""}<span class="where">${esc(s.where || "")}${down ? " · may be down" : ""}</span></li>`;
        }).join("")}</ul></div>`).join("");
    };
    draw();
  }

  function fillSelect(sel, values) {
    for (const v of values) sel.add(new Option(v, v));
  }

  async function init() {
    const [jobs, meta, sites, status] = await Promise.all(
      ["data/jobs.json", "data/last_updated.json", "data/job_sites.json", "data/link_status.json"].map(getJson));
    renderStatus(meta);
    renderSites(sites, status);
    if (!jobs) { $("#job-list").innerHTML = '<p class="empty-state">Couldn\'t load the job list. Please reload the page.</p>'; return; }
    state.jobs = jobs.filter((j) => !j.deadline || j.deadline >= today);
    state.jobs.forEach((j) => {
      j._hay = fold([j.title, j.org, j.location, j.level, ...(j.topics || []), ...(j.tags || [])].join(" "));
    });
    fillSelect($("#filter-source"), [...new Set(state.jobs.map((j) => j.source))].sort());
    render();
  }

  const reset = () => { state.shown = PAGE; render(); };
  $("#search").addEventListener("input", reset);
  ["#filter-source", "#filter-recency", "#filter-level", "#sort", "#only-remote", "#show-weak"]
    .forEach((s) => $(s).addEventListener("change", reset));
  $("#more").addEventListener("click", () => { state.shown += PAGE; render(); });
  init();
})();
