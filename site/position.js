(() => {
  "use strict";

  const root = document.querySelector("#positions #position-viz");
  const source = document.getElementById("position-data");
  if (!root || !source) return;

  const methods = [
    {id: "observed", label: "Observed", color: "#122f41", shape: "circle"},
    {id: "m1", label: "M1", color: "#657884", shape: "square", dash: "4 4"},
    {id: "m2", label: "M2", color: "#816449", shape: "triangle", dash: "2 4"},
    {id: "mean", label: "Training mean", color: "#695c82", shape: "diamond", dash: "7 5"},
    {id: "linear", label: "OLS", color: "#006b64", shape: "square", dash: "6 2"},
    {id: "linear_no_position", label: "OLS without position", color: "#6b7376", shape: "cross", dash: "10 4 2 4"},
    {id: "pysr", label: "PySR", color: "#ac451c", shape: "triangle", dash: "2 2"},
    {id: "aifeynman", label: "AI Feynman 2.0", color: "#285894", shape: "diamond", dash: "5 2 1 2"},
    {id: "operon", label: "Operon", color: "#8b426c", shape: "cross", dash: "9 2"},
  ];
  const solvers = ["pysr", "aifeynman", "operon"];
  const controls = ["m1", "m2", "mean", "linear_no_position"];
  const setNames = {reserved: "Comparison Part 4", first: "Fit Parts 1–3"};
  const seeds = [301211, 301212, 301213, 301214, 301215];
  const svgNS = "http://www.w3.org/2000/svg";
  const counts = new Intl.NumberFormat("en");
  const format = new Intl.NumberFormat("en", {minimumFractionDigits: 2, maximumFractionDigits: 2});
  const percentages = new Intl.NumberFormat("en", {style: "percent", maximumFractionDigits: 1});

  const state = {
    arm: "position",
    set: "reserved",
    seed: seeds[0],
    mode: "rate",
    range: "off",
    bin: 0,
    shown: new Set(["observed", "linear", ...solvers]),
  };
  let width = 0;
  let frame;
  let plotSeries = [];
  let seedRange = null;
  let activePointer = null;
  let playback = null;

  function available(values) {
    return Array.isArray(values) && values.length === 10 && values.every(Number.isFinite);
  }

  function hasBins(rows, recordings) {
    return Array.isArray(rows) && rows.length === 10 && rows.every((row, index) =>
      row?.bin === index + 1 && row.recordings === recordings &&
      ["observed", "m1", "m2", "tier_crossing_fraction"].every(key => Number.isFinite(row[key])) &&
      ["pairs", "matches"].every(key => Number.isSafeInteger(row[key]) && row[key] >= 0));
  }

  let data;
  try {
    data = JSON.parse(source.textContent);
  } catch {
    return;
  }
  if (!hasBins(data?.sets?.first, 46) || !hasBins(data?.sets?.reserved, 14) ||
      !Array.isArray(data?.series)) return;

  function trialFor(id) {
    const arm = id === "mean" ? "both" : state.arm;
    return data.series.find(entry => entry?.method === id && entry.arm === arm &&
      (!solvers.includes(id) || entry.seed === state.seed));
  }

  function hasProfile(row) {
    return row?.status === "ok" && available(row.first) && available(row.reserved);
  }

  function profile(id, set) {
    if (["observed", "m1", "m2"].includes(id)) return data.sets[set].map(row => row[id]);
    const row = trialFor(id);
    return hasProfile(row) ? row[set] : null;
  }

  function valuesInMode(values, set) {
    if (state.mode === "rate" || !values) return values;
    return values.map((prediction, index) => data.sets[set][index].observed - prediction);
  }

  function valuesFor(id, set) {
    return valuesInMode(profile(id, set), set);
  }

  function rangeForView() {
    if (!solvers.includes(state.range)) return null;
    const method = methods.find(({id}) => id === state.range);
    const visible = state.shown.has(method.id);
    const validRows = data.series.filter(row => hasProfile(row) &&
      row.method === method.id && row.arm === state.arm);
    const profiles = [];
    for (const seed of seeds) {
      const matches = validRows.filter(row => row.seed === seed);
      if (matches.length === 1) profiles.push(valuesInMode(matches[0][state.set], state.set));
    }

    const range = {method, visible, count: profiles.length};
    if (!visible || profiles.length !== seeds.length) return range;
    range.bins = data.sets[state.set].map((_, bin) => {
      const values = profiles.map(profile => profile[bin]);
      return {min: Math.min(...values), max: Math.max(...values)};
    });
    return range;
  }

  function describeRange() {
    if (!seedRange) return "";
    const {method, visible, count, bins} = seedRange;
    const label = method.label + " · " + count + "/" + seeds.length + " seeds";
    if (!visible) return label + ". Show " + method.label + " in Chart lines to view the seed range.";
    if (!bins) return label + ". Seed range unavailable because the schedule is incomplete.";

    const {min, max} = bins[state.bin];
    const signed = state.mode === "residual";
    const values = number(min, signed) + " to " + number(max, signed);
    const identical = min === max ? (bins.every(bin => bin.min === bin.max) ?
      " All five seed profiles are identical." : " All five seeds agree in this bin.") : "";
    return label + " · Bin " + (state.bin + 1) + " min–max " + values +
      " per 10,000 word pairs. Descriptive search spread." + identical;
  }

  function number(value, signed = false) {
    if (value === 0) return format.format(0);
    const prefix = value < 0 ? "−" : signed ? "+" : "";
    const magnitude = Math.abs(value);
    const digits = magnitude < .005 ? magnitude.toPrecision(2) : format.format(magnitude);
    return prefix + digits;
  }

  function svg(tag, attributes = {}, label) {
    const element = document.createElementNS(svgNS, tag);
    for (const [attribute, value] of Object.entries(attributes)) element.setAttribute(attribute, value);
    if (label !== undefined) element.textContent = label;
    return element;
  }

  function marker({shape, color}, x, y, radius) {
    const filled = shape === "circle";
    const common = {fill: filled ? color : "#fff", stroke: color, "stroke-width": filled ? 1 : 1.5};
    if (filled) return svg("circle", {...common, cx: x, cy: y, r: radius});
    if (shape === "square") {
      return svg("rect", {...common, x: x - radius, y: y - radius, width: 2 * radius, height: 2 * radius});
    }
    const paths = {
      diamond: "M0,-1 L1,0 L0,1 L-1,0 Z",
      triangle: "M0,-1.15 L1,0.85 L-1,0.85 Z",
      cross: "M-1,-1 L1,1 M-1,1 L1,-1",
    };
    return svg("path", {...common, d: paths[shape], transform: "translate(" + x + " " + y + ") scale(" + radius + ")",
      "vector-effect": "non-scaling-stroke"});
  }

  root.innerHTML = [
    '<div class="pv-toolbar">',
    '<label>Recording set<select class="pv-set"><option value="reserved">Part 4</option>',
    '<option value="first">Parts 1–3 · fit</option></select></label>',
    '<label>Inputs<select class="pv-arm"><option value="position">M2 + position</option>',
    '<option value="crossings">Add crossings</option></select></label>',
    '<label>Solver seed<select class="pv-seed">' + seeds.map(seed =>
      '<option value="' + seed + '">' + seed + '</option>').join("") + '</select></label>',
    '<label>Quantity<select class="pv-mode"><option value="rate">Repeat rate</option>',
    '<option value="residual">Signed error</option></select></label>',
    '</div>',
    '<div class="pv-body">',
    '<div class="pv-main">',
    '<div class="pv-chart"><svg class="pv-plot" role="img" aria-labelledby="pv-title pv-desc"></svg></div>',
    '<div class="pv-inspect">',
    '<div class="pv-scrub-wrap"><label for="pv-scrub">Inspect position bin</label>',
    '<button type="button" class="pv-play" aria-label="Play position bins in order">Play bins</button>',
    '<input class="pv-scrub" id="pv-scrub" type="range" min="1" max="10" step="1" value="1"></div>',
    '<p class="pv-counts" role="status"></p>',
    '</div>',
    '<p class="pv-note"></p>',
    '<div class="pv-range-control"><label>Seed range <select class="pv-range" aria-describedby="pv-range-note">',
    '<option value="off">Off</option>' + methods.filter(({id}) => solvers.includes(id))
      .map(({id, label}) => '<option value="' + id + '">' + label + '</option>').join("") + '</select></label>',
    '<p class="pv-range-note" id="pv-range-note" role="status"></p></div>',
    '</div>',
    '<div class="pv-key" role="group" aria-label="Chart lines and selected bin values">',
    '<div class="pv-key-head"><strong>Chart lines</strong><span class="pv-key-bin"></span></div>',
    '<ul class="pv-methods"></ul>',
    '<div class="pv-key-actions"><button type="button" class="pv-solvers">Solvers</button>',
    '<button type="button" class="pv-refs">References</button>',
    '<button type="button" class="pv-all">Show all</button>',
    '<button type="button" class="pv-focus">Observed only</button></div>',
    '</div>',
    '</div>',
  ].join("");

  const elements = Object.fromEntries(["set", "arm", "seed", "mode", "chart", "plot", "scrub", "counts",
    "play", "note", "range", "range-note", "key-bin", "methods", "all", "focus", "refs", "solvers"]
    .map(key => [key, root.querySelector(".pv-" + key)]));
  const legend = methods.map(method => {
    const row = document.createElement("li");
    row.className = "pv-method";
    row.dataset.method = method.id;
    const label = document.createElement("label");
    let check;
    if (method.id === "observed") {
      label.append(document.createElement("span"));
    } else {
      check = document.createElement("input");
      check.type = "checkbox";
      check.checked = state.shown.has(method.id);
      check.addEventListener("change", () => {
        if (check.checked) state.shown.add(method.id);
        else state.shown.delete(method.id);
        pausePlayback();
        render();
        saveView();
      });
      label.append(check);
    }
    const symbol = svg("svg", {viewBox: "0 0 29 16", class: "pv-symbol", "aria-hidden": "true"});
    symbol.append(svg("line", {x1: 0, x2: 29, y1: 8, y2: 8, stroke: method.color,
      "stroke-width": method.id === "observed" ? 2.5 : 1.6, "stroke-dasharray": method.dash || ""}),
      marker(method, 14.5, 8, 2.8));
    const name = document.createElement("span");
    name.textContent = method.label;
    label.append(symbol, name);
    const value = document.createElement("span");
    value.className = "pv-value";
    if (check) {
      value.id = "pv-value-" + method.id;
      check.setAttribute("aria-describedby", value.id);
    }
    row.append(label, value);
    elements.methods.append(row);
    return {row, value, check, id: method.id};
  });

  function boundsForVisibleLines() {
    // Use a common scale when moving between sets, feature sets and scheduled seeds.
    const values = [];
    for (const set of ["first", "reserved"]) {
      for (const id of ["observed", "m1", "m2"]) {
        if (state.shown.has(id)) values.push(...valuesFor(id, set));
      }
      for (const row of data.series) {
        if (!hasProfile(row) || !state.shown.has(row.method)) continue;
        values.push(...valuesInMode(row[set], set));
      }
    }
    let low = Math.min(...values);
    let high = Math.max(...values);
    if (state.mode === "residual") {
      const absolute = Math.max(Math.abs(low), Math.abs(high)) || 1;
      low = -absolute;
      high = absolute;
    } else if (low === high) {
      const pad = Math.abs(low) * .05 || 1;
      low = low === 0 ? 0 : low - pad;
      high += pad;
    }

    const rough = (high - low) / 4;
    const base = 10 ** Math.floor(Math.log10(rough));
    const step = [1, 2, 2.5, 5, 10].find(multiplier => multiplier * base >= rough) * base;
    const minimum = Math.floor(low / step);
    const maximum = Math.ceil(high / step);
    const ticks = Array.from({length: maximum - minimum + 1}, (_, index) => (minimum + index) * step);
    return {low: ticks[0], high: ticks[ticks.length - 1], ticks, step};
  }

  function tickLabel(value, step) {
    if (Math.abs(value) >= 10000 || (value !== 0 && step < .001)) {
      return value.toExponential(1).replace("-", "−");
    }
    const digits = Math.min(4, Math.max(0, -Math.floor(Math.log10(step)) + 1));
    return new Intl.NumberFormat("en", {maximumFractionDigits: digits})
      .format(value).replace("-", "−");
  }

  function draw() {
    if (width < 120) return;
    const {low, high, ticks, step} = boundsForVisibleLines();
    const labels = ticks.map(value => tickLabel(value, step));
    const left = Math.max(39, Math.max(...labels.map(label => label.length)) * 7 + 14);
    const top = 50;
    const right = width - 16;
    const height = width >= 680 ? 367 : width >= 430 ? 324 : 286;
    const bottom = height - 62;
    const x = bin => left + (right - left) * bin / 9;
    const y = value => bottom - (bottom - top) * (value - low) / (high - low);
    const error = state.mode === "residual";
    const plot = elements.plot;
    plot.setAttribute("viewBox", "0 0 " + width + " " + height);
    plot.setAttribute("width", width);
    plot.setAttribute("height", height);
    plot.replaceChildren(
      svg("title", {id: "pv-title"}, error ? "Prediction errors by recording-relative position" :
        "Adjacent repeats by recording-relative position"),
      svg("desc", {id: "pv-desc"}, "Ten bins for " + setNames[state.set] +
        ". The position control reports the plotted values and counts for each bin."),
      svg("text", {x: left, y: 15, class: "pv-axis-title"}, error ? "Observed − prediction" : "Adjacent repeats"),
      svg("text", {x: left, y: 31, class: "pv-units"}, "Per 10,000 word pairs"),
    );

    for (const [index, value] of ticks.entries()) {
      plot.append(
        svg("line", {x1: left, x2: right, y1: y(value), y2: y(value),
          class: error && value === 0 ? "pv-zero" : "pv-rule"}),
        svg("text", {x: left - 8, y: y(value) + 4, "text-anchor": "end", class: "pv-tick"}, labels[index]),
      );
    }
    plot.append(svg("path", {d: "M" + left + " " + top + "V" + bottom + "H" + right, class: "pv-axis"}));
    for (let bin = 0; bin < 10; bin++) {
      plot.append(
        svg("line", {x1: x(bin), x2: x(bin), y1: bottom, y2: bottom + 5, class: "pv-axis"}),
        svg("text", {x: x(bin), y: bottom + 20, "text-anchor": "middle", class: "pv-tick"}, bin + 1),
      );
    }
    const center = (left + right) / 2;
    plot.append(
      svg("text", {x: center, y: bottom + 40, "text-anchor": "middle", class: "pv-axis-title pv-x-title"},
        "Recording-relative position"),
      svg("text", {x: center, y: bottom + 56, "text-anchor": "middle", class: "pv-units"}, "Word-pair bin"),
    );
    const guide = svg("line", {y1: top, y2: bottom, class: "pv-guide"});
    const selection = svg("g", {class: "pv-selection"});
    if (seedRange?.bins) {
      const {method, bins} = seedRange;
      const upper = bins.map(({max}, bin) => x(bin) + "," + y(max));
      const lower = bins.map(({min}, bin) => x(bin) + "," + y(min)).reverse();
      plot.append(svg("polygon", {class: "pv-range-band", "data-method": method.id,
        points: [...upper, ...lower].join(" "), fill: method.color, stroke: method.color}));
    }
    plot.append(guide);
    for (const {values, ...method} of [...plotSeries].reverse()) {
      const observed = method.id === "observed";
      const points = values.map((value, bin) => x(bin) + "," + y(value)).join(" ");
      plot.append(svg("polyline", {points, fill: "none", stroke: method.color,
        "stroke-width": observed ? 2.6 : controls.includes(method.id) ? 1.35 : 1.8,
        "stroke-dasharray": method.dash || "", "stroke-linejoin": "round", class: "pv-trace",
        "data-method": method.id}));
      if (observed) plot.append(...values.map((value, bin) => marker(method, x(bin), y(value), 2.5)));
    }
    plot.append(selection, svg("rect", {x: left - 10, y: top, width: right - left + 20, height: bottom - top + 24,
      class: "pv-hit"}));
    frame = {left, right, x, y, guide, selection};
    drawBin();
  }

  function drawBin() {
    if (!frame) return;
    const {x, y, guide, selection} = frame;
    guide.setAttribute("x1", x(state.bin));
    guide.setAttribute("x2", x(state.bin));
    selection.replaceChildren();
    for (const {values, ...method} of [...plotSeries].reverse()) {
      const primary = method.id === "observed";
      const px = x(state.bin);
      const py = y(values[state.bin]);
      if (primary) selection.append(svg("circle", {cx: px, cy: py, r: 6, fill: "none",
        stroke: method.color, "stroke-width": 1.4}));
      else selection.append(marker(method, px, py, 3.3));
    }
  }

  function readBin() {
    const row = data.sets[state.set][state.bin];
    const delta = state.mode === "residual";
    elements.scrub.value = row.bin;
    elements.scrub.setAttribute("aria-valuetext", "Bin " + row.bin + " of 10");
    elements["key-bin"].textContent = "Bin " + row.bin;
    elements.counts.textContent = [
      "Bin " + row.bin + " of 10",
      counts.format(row.recordings) + " recordings",
      counts.format(row.pairs) + " pairs",
      counts.format(row.matches) + " matches",
      percentages.format(row.tier_crossing_fraction) + " tier crossings",
    ].join(" · ");
    const rangeNote = describeRange();
    if (elements["range-note"].textContent !== rangeNote) elements["range-note"].textContent = rangeNote;
    for (const {row, value, id} of legend) {
      const series = plotSeries.find(method => method.id === id);
      const missing = !profile(id, state.set);
      row.dataset.available = String(!missing);
      row.dataset.shown = String(Boolean(series));
      value.textContent = missing ? "Unavailable" : series ? number(series.values[state.bin], delta) : "—";
    }
  }

  function selectBin(bin) {
    if (bin === state.bin) return;
    state.bin = bin;
    drawBin();
    readBin();
  }

  function pausePlayback() {
    if (playback === null) return;
    window.clearInterval(playback);
    playback = null;
    elements.play.textContent = "Play bins";
    elements.play.setAttribute("aria-label", "Play position bins in order");
    elements.counts.setAttribute("aria-live", "polite");
    elements["range-note"].setAttribute("aria-live", "polite");
  }

  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)");

  function setMotionPreference() {
    elements.play.hidden = reduceMotion.matches;
    if (reduceMotion.matches) pausePlayback();
  }

  function togglePlayback() {
    if (playback !== null) {
      pausePlayback();
      return;
    }
    if (reduceMotion.matches || document.hidden) return;
    if (state.bin === 9) selectBin(0);
    elements.play.textContent = "Pause bins";
    elements.play.setAttribute("aria-label", "Pause position playback");
    elements.counts.setAttribute("aria-live", "off");
    elements["range-note"].setAttribute("aria-live", "off");
    playback = window.setInterval(() => {
      selectBin(state.bin + 1);
      if (state.bin === 9) pausePlayback();
    }, 1450);
  }

  function render() {
    plotSeries = methods.filter(method => state.shown.has(method.id))
      .map(method => ({...method, values: valuesFor(method.id, state.set)}))
      .filter(method => method.values);
    seedRange = rangeForView();
    elements.note.textContent = state.mode === "residual"
      ? "Positive values indicate underprediction. The zero line marks exact agreement."
      : "Rates weight recordings equally. Lines connect adjacent bins.";
    const missing = methods.filter(m => state.shown.has(m.id) && !profile(m.id, state.set));
    const messages = {timeout: "time limit reached", failed: "fit failed",
      unavailable: "runtime unavailable", unsupported: "unsupported input",
      undefined_on_comparison: "undefined on Part 4"};
    if (missing.length) {
      elements.note.textContent += " " + missing.map(m =>
        m.label + " (" + (messages[trialFor(m.id)?.status] || "no score") + ")"
      ).join(", ") + ". Missing fits have no curve.";
    }
    draw();
    readBin();
  }

  function announceView() {
    const {arm, set, seed} = state;
    for (const element of document.querySelectorAll("#ep-scores [data-arm]")) {
      const job = Number(element.dataset.seed || 0);
      element.hidden = element.dataset.arm !== arm || (job !== 0 && job !== seed);
    }
    document.dispatchEvent(new CustomEvent("position-view", {detail: {arm, set, seed}}));
  }

  for (const key of ["set", "arm", "seed", "mode"]) {
    elements[key].addEventListener("change", () => {
      pausePlayback();
      state[key] = key === "seed" ? Number(elements[key].value) : elements[key].value;
      render();
      if (key !== "mode") announceView();
      saveView();
    });
  }
  elements.range.addEventListener("change", () => {
    pausePlayback();
    state.range = elements.range.value;
    render();
  });

  const presets = {all: methods.map(m => m.id), focus: [], solvers: ["linear", ...solvers],
    refs: ["m1", "m2", "mean"]};

  function changeLines(ids) {
    state.shown = new Set(["observed", ...ids]);
    for (const {id, check} of legend) {
      if (check) check.checked = state.shown.has(id);
    }
  }

  for (const [key, values] of Object.entries(presets)) {
    elements[key].addEventListener("click", () => {
      pausePlayback();
      changeLines(values);
      render();
      saveView();
    });
  }

  function saveView(replace = false) {
    if (!document.getElementById("ep-scores")) return;
    const selection = methods.filter(m => state.shown.has(m.id)).map(m => m.id).join(",");
    const parts = ["#positions", state.set, state.arm, state.seed, state.mode, selection];
    if (state.bin) parts.push(state.bin + 1);
    const hash = parts.join("/");
    if (location.hash !== hash) {
      if (replace) history.replaceState(null, "", hash);
      else history.pushState(null, "", hash);
    }
  }

  function restoreView() {
    const [name, set, arm, seed, mode, lines, slot = "1", ...extra] = location.hash.split("/");
    if (name !== "#positions") return;
    pausePlayback();
    const ids = (lines || "").split(",");
    const allowed = !extra.length && /^(?:[1-9]|10)$/.test(slot) && ["first", "reserved"].includes(set) &&
      ["position", "crossings"].includes(arm) && seeds.includes(Number(seed)) &&
      ["rate", "residual"].includes(mode) && ids[0] === "observed" &&
      ids.every(id => methods.some(m => m.id === id));
    Object.assign(state, allowed ? {set, arm, seed: Number(seed), mode} :
      {set: "reserved", arm: "position", seed: seeds[0], mode: "rate"});
    for (const key of ["set", "arm", "seed", "mode"]) elements[key].value = String(state[key]);
    state.bin = allowed ? Number(slot) - 1 : 0;
    changeLines(allowed ? ids : presets.solvers);
    render();
    announceView();
  }

  window.addEventListener("hashchange", restoreView);
  window.addEventListener("popstate", restoreView);
  elements.scrub.addEventListener("input", () => {
    pausePlayback();
    selectBin(Number(elements.scrub.value) - 1);
  });
  elements.scrub.addEventListener("change", () => saveView(true));
  elements.play.addEventListener("click", togglePlayback);
  root.addEventListener("focusin", event => {
    if (event.target !== elements.play) pausePlayback();
  });
  root.addEventListener("focusout", event => {
    if (!root.contains(event.relatedTarget)) pausePlayback();
  });
  document.addEventListener("visibilitychange", pausePlayback);
  reduceMotion.addEventListener("change", setMotionPreference);
  setMotionPreference();

  if (window.IntersectionObserver) {
    new IntersectionObserver(([entry]) => {
      if (!entry.isIntersecting) pausePlayback();
    }).observe(elements.chart);
  }

  function scrubPointer(event) {
    const matrix = elements.plot.getScreenCTM();
    if (!matrix || !frame) return;
    const local = new DOMPoint(event.clientX, event.clientY).matrixTransform(matrix.inverse());
    const fraction = (local.x - frame.left) / (frame.right - frame.left);
    selectBin(Math.min(9, Math.max(0, Math.round(fraction * 9))));
  }
  elements.plot.addEventListener("pointerdown", event => {
    if (!event.isPrimary || event.button !== 0 || !event.target.classList.contains("pv-hit")) return;
    pausePlayback();
    activePointer = event.pointerId;
    elements.plot.setPointerCapture(event.pointerId);
    scrubPointer(event);
  });
  elements.plot.addEventListener("pointermove", event => {
    if (event.pointerId === activePointer) scrubPointer(event);
  });
  elements.plot.addEventListener("lostpointercapture", () => {
    activePointer = null;
    saveView(true);
  });

  function resize() {
    const next = Math.floor(elements.chart.getBoundingClientRect().width);
    if (next === width) return;
    width = next;
    draw();
  }
  if (window.ResizeObserver) new ResizeObserver(resize).observe(elements.chart);
  else window.addEventListener("resize", resize);

  if (location.hash.startsWith("#positions/")) {
    restoreView();
    requestAnimationFrame(() => root.closest("section").scrollIntoView({behavior: "instant"}));
  } else {
    render();
    announceView();
  }
  resize();
})();
