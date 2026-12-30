"use strict";
(() => {
  const el = id => document.getElementById(id);
  const data = JSON.parse(el("dataset").textContent);
  const papers = new Map(data.papers.map(p => [p.id, p]));
  const groups = new Map(data.panels.map(p => [p.id, p]));
  const make = (tag, text = "", klass = "") => {
    const obj = document.createElement(tag);
    if (text !== "") obj.textContent = text;
    if (klass) obj.className = klass;
    return obj;
  };
  const link = (text, url) => {
    const a = make("a", text);
    a.href = url;
    return a;
  };
  const normalize = text => text.toLowerCase().normalize("NFKD")
    .replace(/[\u0300-\u036f]/g, "").replace(/[^a-z0-9]+/g, " ").trim();
  const includes = (text, query) => {
    const plain = normalize(text);
    const q = normalize(query);
    return !q || plain.includes(q) || plain.replaceAll(" ", "").includes(q.replaceAll(" ", ""));
  };
  const press = (label, active, action) => {
    const b = make("button", label);
    b.type = "button";
    b.setAttribute("aria-pressed", String(active));
    b.addEventListener("click", action);
    return b;
  };
  const state = {panel: data.panels[0].id, metric: data.panels[0].metrics[0].id, all: false};
  const choices = el("panel");
  for (const name of data.categories) el("category").add(new Option(name, name));
  for (const [id, title] of Object.entries(data.levels)) el("level").add(new Option(title, id));
  for (const status of new Set(data.papers.map(row => row.status))) el("status").add(new Option(status, status));
  const lookup = new Map(data.panels.map(p => {
    const paper = papers.get(p.study);
    return [p.id, [p.caption, paper.title, ...paper.authors, ...paper.tags, p.locator,
      ...p.metrics.map(m => m.label), ...p.metrics[0].entries.flatMap(r => [r.name, r.config])].join(" ")];
  }));
  function matches(p) {
    return includes(lookup.get(p.id), el("query").value) &&
      (!el("category").value || p.metrics.some(m => m.category === el("category").value));
  }
  const target = () => "#board/" + state.panel + "/" + state.metric;
  const metricTitle = m => m.label + (m.direction === "higher" ? " ↑" : " ↓");
  function renderBoard() {
    const p = groups.get(state.panel);
    const paper = papers.get(p.study);
    const metric = p.metrics.find(m => m.id === state.metric) || p.metrics[0];
    state.metric = metric.id;
    choices.value = p.id;
    el("study").textContent = p.source + " · " + p.policy + " · " + paper.status;
    el("target").textContent = p.title;
    el("scope").textContent = p.scope;
    el("budget").textContent = p.budget;
    el("caveat").textContent = p.caveat;
    el("anchor").href = target();
    for (const preset of el("presets").children) {
      if (preset.hash.split("/")[1] === p.id) preset.setAttribute("aria-current", "true");
      else preset.removeAttribute("aria-current");
    }
    const provenance = el("provenance");
    provenance.replaceChildren(link(paper.title, paper.url), make("br"),
      document.createTextNode(paper.venue + " · " + paper.version + " · "), link(p.locator, p.url));
    if (data.agents[paper.id]) provenance.append(make("br"),
      link("Reading agent and edition", "docs/agents.md#read-" + paper.id));
    el("endpoints").replaceChildren(...p.metrics.map((m, i) => press(metricTitle(m), m === metric, () => {
      state.metric = m.id;
      renderBoard();
      el("endpoints").children[i].focus({preventScroll: true});
    })));
    const entries = metric.entries;
    const units = ["%", "ratio"].includes(metric.unit) ? "" : " (" + metric.unit + ")";
    el("unit").textContent = metricTitle(metric) + units;
    el("rank-caption").textContent = p.title + ". " + metric.label + ". " + metric.direction + " is better.";
    const maximum = metric.unit === "%" ? 100 :
      ["trials", "equations"].includes(metric.unit) ? p.n : Math.max(...entries.map(r => r.value));
    el("rank-rows").replaceChildren(...entries.map(r => {
      const tr = make("tr");
      if (r.place === 1) tr.dataset.first = "";
      const label = make("th", r.name);
      label.scope = "row";
      label.append(make("span", r.config));
      const td = make("td");
      td.append(make("span", r.text, "cell-value"));
      const gauge = make("span", "", "gauge");
      gauge.setAttribute("aria-hidden", "true");
      const bar = make("i");
      bar.style.width = (maximum ? 100 * r.value / maximum : 0) + "%";
      gauge.append(bar);
      td.append(gauge);
      tr.append(make("td", String(r.place)), label, td);
      return tr;
    }));
    const scale = metric.unit === "%" ? "100%" :
      ["trials", "equations"].includes(metric.unit) ? p.n + " " + metric.unit : "the largest value shown";
    el("rule").textContent = (metric.direction === "higher" ? "Higher" : "Lower") +
      " is better. Bars show magnitude from zero to " + scale +
      ". Equal values share a rank. Differences are descriptive.";
  }
  function filterBoard(prefer = null) {
    const available = data.panels.filter(matches);
    choices.replaceChildren(...available.map(p => new Option(p.caption, p.id)));
    const empty = available.length === 0;
    choices.disabled = empty;
    el("detail").hidden = empty;
    el("matches").textContent = empty ? "No comparison matches. Clear the filters to see the full list." :
      available.length + " of " + data.panels.length + " comparisons. The table keeps every configuration in the selected comparison.";
    if (empty) return;
    const p = available.find(p => p.id === state.panel) || available[0];
    const previous = state.panel === p.id ? state.metric : "";
    state.panel = p.id;
    state.metric = prefer || p.metrics.find(m => m.category === el("category").value)?.id ||
      previous || p.metrics[0].id;
    renderBoard();
  }
  function selectBoard(id, metric, scroll) {
    state.panel = groups.has(id) ? id : data.panels[0].id;
    el("query").value = "";
    el("category").value = "";
    filterBoard(metric || groups.get(state.panel).metrics[0].id);
    if (scroll) el("detail").scrollIntoView({behavior:"instant"});
  }
  el("query").oninput = () => filterBoard();
  el("category").onchange = () => filterBoard();
  choices.onchange = () => {
    state.panel = choices.value;
    const p = groups.get(state.panel);
    state.metric = p.metrics.find(m => m.category === el("category").value)?.id || p.metrics[0].id;
    renderBoard();
  };
  el("clear").onclick = () => selectBoard(null, null, false);
  function followHash() {
    const [section, id, metric] = location.hash.split("/");
    if (section === "#board" && id) selectBoard(id, metric, true);
  }
  window.addEventListener("hashchange", followHash);
  document.addEventListener("click", e => {
    const a = e.target.closest("a");
    if (a && a.hash.startsWith("#board/") && a.hash === location.hash) followHash();
  });

  const levels = ["000", "001", "010", "100"];
  const labels = ["0%", "0.1%", "1%", "10%"];
  let noise = 0, timer = null;
  const points = Array.from(document.querySelectorAll(".plots svg g > g")).filter(g => g.querySelector("title"));
  function highlight(i) {
    noise = i;
    const p = groups.get("feynman-" + levels[i]);
    for (const [index, b] of Array.from(el("noise").children).entries()) {
      b.setAttribute("aria-pressed", String(index === i));
    }
    points.forEach((g, j) => g.classList.toggle("halo", j % 4 === i));
    const fmt = m => ["AI Feynman 2.0", "Operon"].map(name => {
      const r = m.entries.find(r => r.name === name);
      return r.value.toFixed(2) + "%";
    }).join(" vs ");
    el("readout").replaceChildren(link(labels[i] + " noise", "#board/" + p.id + "/symbolic"),
      document.createTextNode(" · Symbolic " + fmt(p.metrics[0]) + " · High fit " + fmt(p.metrics[1])));
  }
  function pause() {
    clearInterval(timer);
    timer = null;
    el("play").textContent = "Play sweep";
    el("play").setAttribute("aria-pressed", "false");
  }
  labels.forEach((label, i) => el("noise").append(press(label, !i, () => { pause(); highlight(i); })));
  points.forEach((g, i) => {
    g.classList.add("point");
    g.addEventListener("click", () => { pause(); highlight(i % 4); });
  });
  el("play").onclick = () => {
    if (timer !== null) { pause(); return; }
    if (noise === 3) highlight(0);
    el("play").textContent = "Pause";
    el("play").setAttribute("aria-pressed", "true");
    timer = setInterval(() => {
      highlight(noise + 1);
      if (noise === 3) pause();
    }, 1900);
  };
  document.addEventListener("visibilitychange", () => { if (document.hidden) pause(); });
  function publication(p) {
    const article = make("article", "", "paper");
    article.id = "paper-" + p.id;
    const stamp = make("div", "", "stamp");
    const date = make("time", p.date);
    date.dateTime = p.date;
    stamp.append(date, make("span", data.levels[p.level], "label"));
    const main = make("div");
    const title = make("h3");
    title.append(link(p.title, p.url));
    main.append(title, make("div", p.authors.join(", "), "byline"), make("p", p.scope));
    const meta = make("div", "", "meta");
    meta.append(make("b", p.venue + " · " + p.version), make("br"),
      document.createTextNode(p.status), make("br"), document.createTextNode(p.locator));
    if (p.conference_url) meta.append(link("Venue record", p.conference_url));
    const available = data.panels.filter(row => row.study === p.id);
    if (available.length) meta.append(link("View results →", "#board/" + available[0].id + "/" + available[0].metrics[0].id));
    const agent = data.agents[p.id];
    if (agent) {
      const note = make("details");
      note.append(make("summary", "Reading agent"), make("div", agent.edition),
        make("div", agent.review_status.replaceAll("_", " ")),
        make("code", "python scripts/paper_agents.py " + p.id),
        link("Verify source edition", "docs/agents.md#read-" + p.id));
      meta.append(note);
    }
    article.append(stamp, main, meta);
    return article;
  }
  function filterPapers() {
    const filtered = data.papers.filter(p => (!el("agent-only").checked || data.agents[p.id]) &&
      (!el("level").value || p.level === el("level").value) &&
      (!el("status").value || p.status === el("status").value) &&
      includes([p.title, p.id, p.venue, p.arxiv_id, p.date, ...p.tags, ...p.authors, p.scope].join(" "), el("paper-query").value));
    const visible = state.all ? filtered : filtered.slice(0, 6);
    el("citations").replaceChildren(...visible.map(publication));
    el("paper-count").textContent = filtered.length ?
      "Showing " + visible.length + " of " + filtered.length + " matching papers." :
      "No references match. Try an author surname or reset the filters.";
    el("expand").hidden = filtered.length <= 6;
    el("expand").textContent = state.all ? "Show fewer" : "Show all " + filtered.length + " references";
  }
  for (const k of ["paper-query", "level", "status", "agent-only"]) {
    el(k).oninput = () => { state.all = false; filterPapers(); };
  }
  el("all-papers").onclick = () => {
    for (const k of ["paper-query", "level", "status"]) el(k).value = "";
    el("agent-only").checked = false;
    state.all = false;
    filterPapers();
  };
  el("expand").onclick = () => {
    state.all = !state.all;
    filterPapers();
    if (!state.all) el("papers").scrollIntoView();
  };
  function tool(t) {
    const a = make("article");
    const h = make("h3");
    h.append(link(t.tool + " ↗", t.url));
    const version = t.release || (t.status === "no_release" ? "No GitHub release" : "Release unverified");
    const license = t.license === "unidentified" ? "License unclassified" : t.license;
    const latest = t.pushed_at ? " · Pushed " + t.pushed_at.slice(0, 10) : "";
    a.append(h, make("p", version + " · " + license + latest, "meta"), make("p", t.notes));
    return a;
  }
  el("registry").replaceChildren(...data.tools.map(tool));
  filterBoard();
  filterPapers();
  highlight(0);
  followHash();
})();
