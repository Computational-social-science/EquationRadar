(() => {
  "use strict";

  const root = document.getElementById("profiles");
  const source = document.getElementById("profile-data");
  if (!root) return;
  const get = id => root.querySelector("#rp-" + id);
  const body = get("body");
  let datasets = [];
  try {
    if (source) datasets = JSON.parse(source.textContent).datasets || [];
  } catch (error) {
    get("unavailable").hidden = false;
    return;
  }
  if (!datasets.length) {
    get("unavailable").hidden = false;
    return;
  }

  const families = [
    { name: "Polynomial & sparse", colors: ["#124c46", "#286c5c", "#44805a"] },
    { name: "Transformed response", colors: ["#784918", "#a35728", "#a77012"] },
    { name: "Symbolic search", colors: ["#384078", "#5d5092", "#6c5b8c"] },
  ];
  const styles = [
    { shape: "circle", dash: "" },
    { shape: "square", dash: "7 4" },
    { shape: "diamond", dash: "2 4" },
  ];
  const methodOrder = [
    ["linear", "quadratic", "sparse"],
    ["power", "exponential", "reciprocal"],
    ["pysr", "operon", "aifeynman"],
  ];
  const axes = ["Fit AUC", "Group wins", "Constraints", "Stability", "Simplicity", "Time left"];
  const svgNamespace = "http://www.w3.org/2000/svg";
  const ink = "#162a32";
  const muted = "#4e646d";
  const grid = "#d4e0e2";
  let dataset;
  let focused;
  let panels;

  function node(tag, value, className) {
    const element = document.createElement(tag);
    if (value != null) element.textContent = value;
    if (className) element.className = className;
    return element;
  }

  function svgNode(tag, attrs = {}, value = null) {
    const element = document.createElementNS(svgNamespace, tag);
    for (const [name, attr] of Object.entries(attrs)) element.setAttribute(name, attr);
    if (value != null) element.textContent = value;
    return element;
  }

  function chart(viewBox, title) {
    const element = svgNode("svg", {
      viewBox, role: "img", "aria-label": title, "font-family": "Arial, Helvetica, sans-serif"
    });
    element.append(svgNode("title", {}, title));
    return element;
  }

  function line(x1, y1, x2, y2, stroke, extras = {}) {
    return svgNode("line", {x1, y1, x2, y2, stroke, ...extras});
  }

  function label(x, y, value, attrs = {}) {
    return svgNode("text", {x, y, fill: ink, "font-size": 13, "text-anchor": "middle", ...attrs}, value);
  }

  function look(method) {
    const family = families.findIndex(entry => entry.name === method.family);
    if (family < 0) return {...styles[0], color: muted};
    const slot = Math.max(methodOrder[family].indexOf(method.id), 0);
    return {shape: styles[(slot + family) % styles.length].shape, dash: styles[slot].dash, color: families[family].colors[slot]};
  }

  function marker(x, y, look, size) {
    const attrs = {fill: "#fff", stroke: look.color, "stroke-width": 1.5};
    if (look.shape === "circle") return svgNode("circle", {cx: x, cy: y, r: size, ...attrs});
    if (look.shape === "square") {
      return svgNode("rect", {x: x - size, y: y - size, width: 2 * size, height: 2 * size, ...attrs});
    }
    return svgNode("polygon", {
      points: [x + "," + (y - size), (x + size) + "," + y, x + "," + (y + size), (x - size) + "," + y].join(" "),
      ...attrs,
    });
  }

  function swatch(method, style = look(method)) {
    const icon = svgNode("svg", {viewBox: "0 0 26 12", width: 26, height: 12, "aria-hidden": "true"});
    icon.append(line(0, 6, 26, 6, style.color, {"stroke-width": 1.8, "stroke-dasharray": style.dash}));
    icon.append(marker(13, 6, style, 2.8));
    return icon;
  }

  function number(value, digits = 3) {
    return Number.isFinite(value) ? value.toLocaleString("en", {maximumFractionDigits: digits}) : "—";
  }

  function lossLabel(value, digits = 5) {
    if (Number.isFinite(value) && value !== 0 && Math.abs(value) < 10 ** -digits) {
      return value.toExponential(2);
    }
    return number(value, digits);
  }

  function human(value) {
    if (!value) return "Unavailable";
    return value[0].toUpperCase() + value.slice(1).replaceAll("_", " ");
  }

  function methodById(id) {
    return dataset.methods.find(method => method.id === id);
  }

  function summaryCell(labelText, value, detail) {
    const item = node("div");
    item.append(node("dt", labelText), node("dd", value), node("p", detail));
    return item;
  }

  function renderSummary() {
    const route = methodById(dataset.method);
    const predictor = methodById(dataset.best_predictor);
    const holdout = dataset.holdout;
    const holdoutMeasured = Number.isFinite(holdout?.rmse);
    const decision = human(dataset.decision);
    const refitFailed = dataset.run_status === "refit_failed";
    const holdoutFailed = dataset.run_status === "holdout_failed";
    const leaders = predictor && Number.isFinite(predictor.loss)
      ? dataset.methods.filter(m => m.status === "complete" && m.loss === predictor.loss)
      : [];
    const leaderNames = leaders.map(m => m.label).join(" and ") || predictor?.label || "Unavailable";
    let holdoutDetail = "Separate from validation and route selection.";
    if (holdoutMeasured) {
      holdoutDetail = [
        Number.isFinite(dataset.holdout_groups) ? number(dataset.holdout_groups, 0) + " equal-weight groups" : "",
        Number.isFinite(holdout.baseline_rmse) ? "development mean RMSE " + number(holdout.baseline_rmse) : "",
      ].filter(Boolean).join(" · ");
    } else if (refitFailed) {
      holdoutDetail = "The selected method did not produce a refitted equation.";
    } else if (holdoutFailed) {
      holdoutDetail = "The refitted equation did not return a holdout score.";
    }
    get("summary").replaceChildren(
      summaryCell("Route", route ? route.label : decision, route
        ? [decision + " decision", "constraints " + human(route.mechanism).toLowerCase(),
          refitFailed ? "refit failed" : ""].filter(Boolean).join(" · ")
        : "No method selected."),
      summaryCell("Lowest validation NMSE", leaderNames,
        Number.isFinite(predictor?.loss)
          ? lossLabel(predictor.loss, 6) + " · " + number(dataset.folds, 0) + " folds"
          : "Grouped development validation."),
      summaryCell("Group-balanced holdout RMSE", holdoutMeasured ? number(holdout.rmse) : "Unavailable", holdoutDetail)
    );
    if (holdoutMeasured && Number.isFinite(holdout.rows) &&
        [holdout.row_nmse, holdout.within_10pct, holdout.within_1pct].some(Number.isFinite)) {
      const details = [
        Number.isFinite(holdout.within_10pct) ? holdout.within_10pct + "/" + holdout.rows + " within 10%" : "",
        Number.isFinite(holdout.within_1pct) ? holdout.within_1pct + "/" + holdout.rows + " within 1%" : "",
      ];
      get("summary").append(summaryCell("Row-weighted holdout NMSE", lossLabel(holdout.row_nmse, 3),
        details.filter(Boolean).join(" · ")));
    }
    get("insight").hidden = !dataset.interpretation;
    get("insight").textContent = dataset.interpretation || "";
    get("formula").open = Boolean(dataset.formula && dataset.formula.length <= 72);
    get("equation").textContent = dataset.formula || "";
    const features = Object.entries(dataset.feature_map || {});
    get("feature-map").textContent = features.length
      ? "Feature aliases · " + features.map(([alias, feature]) => alias + " = " + feature).join(" · ")
      : "";
    get("feature-map").hidden = !features.length;
    get("formula").hidden = !(route && dataset.formula);
  }

  function point(index, score) {
    const angle = index * Math.PI / 3;
    return [160 + Math.sin(angle) * score * 76, 109 - Math.cos(angle) * score * 76];
  }

  function seriesFor(method) {
    const style = look(method);
    const selected = method.id === focused;
    const routed = method.id === dataset.method;
    const group = svgNode("g", {"data-method": method.id, opacity: selected || routed ? 1 : 0.76});
    const points = axes.map((axis, index) => Number.isFinite(method.axes[index]) ? point(index, method.axes[index]) : null);
    const complete = points.every(Boolean);
    const stroke = {
      stroke: style.color, "stroke-width": selected ? 2.7 : routed ? 2.2 : 1.55,
      "stroke-dasharray": style.dash, "stroke-linejoin": "round",
    };
    if (complete) {
      group.append(svgNode("polygon", {
        points: points.map(item => item.join(",")).join(" "),
        fill: style.color, "fill-opacity": selected ? ".13" : ".045", ...stroke,
      }));
    } else {
      points.forEach((start, index) => {
        const end = points[(index + 1) % points.length];
        if (start && end) group.append(line(...start, ...end, style.color, stroke));
      });
    }
    points.forEach((coords, index) => {
      if (!coords) return;
      const mark = marker(...coords, style, selected ? 3.7 : 2.9);
      mark.setAttribute("data-axis", index);
      mark.append(svgNode("title", {}, method.label + " · " + axes[index] + " " + number(method.axes[index])));
      group.append(mark);
    });
    if (!complete) group.setAttribute("data-incomplete", "true");
    return group;
  }

  function radar(panel) {
    const svg = chart("0 0 320 219", panel.family.name + " radar profile. Six spoke scores from zero to one. See validation scores for values.");
    for (const radius of [0.25, 0.5, 0.75, 1]) {
      svg.append(svgNode("circle", {cx:160, cy:109, r:radius * 76, fill:"none", stroke:grid}));
    }
    axes.forEach((axis, index) => svg.append(line(160, 109, ...point(index, 1), grid)));
    const labelPos = [[160, 19, "middle"], [235, 68, "start"], [235, 154, "start"],
      [160, 208, "middle"], [85, 154, "end"], [85, 68, "end"]];
    axes.forEach((axis, index) => {
      const [x, y, anchor] = labelPos[index];
      svg.append(label(x, y, axis, {"text-anchor": anchor, "font-weight": 600}));
    });
    const priority = method => (method.id === focused ? 2 : method.id === dataset.method ? 1 : 0);
    [...panel.methods].sort((a, b) => priority(a) - priority(b)).forEach(method => svg.append(seriesFor(method)));
    for (const radius of [0, 0.5, 1]) {
      svg.append(label(153, 106 - radius * 76, String(radius), {
        fill: muted, "font-size": 11, "text-anchor": "end", "paint-order": "stroke",
        stroke: "#fff", "stroke-width": 2.4, "pointer-events": "none",
      }));
    }
    return svg;
  }

  function makePanels() {
    const target = get("radars");
    target.replaceChildren();
    panels = families.map(family => {
      const figure = node("figure", null, "rp-radar");
      figure.style.setProperty("--rp-family", family.colors[0]);
      const caption = node("figcaption");
      caption.append(node("h3", family.name));
      const plot = node("div", null, "rp-radar-plot");
      const controls = node("div", null, "rp-methods");
      controls.setAttribute("role", "group");
      controls.setAttribute("aria-label", family.name + " methods");
      const methods = dataset.methods.filter(method => method.family === family.name);
      for (const method of methods) {
        const button = node("button");
        button.type = "button";
        button.dataset.method = method.id;
        button.setAttribute("aria-controls", "rp-curve rp-focus");
        button.append(swatch(method), node("span", method.label));
        if (method.id === dataset.method) button.append(node("span", "Route", "rp-tag"));
        if (!method.axes.some(Number.isFinite)) button.append(node("span", "No scores", "rp-tag"));
        button.addEventListener("click", () => {
          focused = method.id;
          renderComparison();
        });
        controls.append(button);
      }
      if (!methods.length) controls.append(node("p", "No methods in this dataset.", "rp-note"));
      figure.append(caption, plot, controls);
      target.append(figure);
      return {family, plot, controls, methods};
    });
  }

  function curveMethods() {
    const selected = methodById(focused);
    const routed = methodById(dataset.method);
    return [routed, routed?.id === selected?.id ? null : selected].filter(Boolean);
  }

  function curveLook(method) {
    const style = look(method);
    const routed = method.id === dataset.method;
    return {...style, dash: routed ? style.dash || "7 4" : ""};
  }

  function success(method, tolerance) {
    return method.errors.filter(error => error <= tolerance).length;
  }

  function renderStep() {
    const methods = curveMethods();
    const measured = methods.filter(method => method.errors.length);
    const tolerance = Number(get("tolerance").value);
    const legend = get("curve-legend");
    legend.replaceChildren();
    for (const method of methods) {
      const entry = node("span");
      let role = method.id === dataset.method ? " · route" : "";
      if (!method.errors.length) role += " · no group errors";
      entry.append(swatch(method, curveLook(method)), document.createTextNode(method.label + role));
      legend.append(entry);
    }
    get("tolerance-control").hidden = !measured.length;
    get("tolerance-value").textContent = tolerance.toFixed(2);
    get("tolerance-readout").textContent = measured.map(method => {
      const count = success(method, tolerance);
      const outside = method.errors.length - success(method, 1);
      return method.label + " " + count + "/" + method.errors.length + " (" +
        number(100 * count / method.errors.length, 1) + "%)" +
        (outside ? " · " + outside + " above tolerance 1" : "");
    }).join("  /  ");
    if (!measured.length) {
      get("curve").replaceChildren(node("p", "No measured group errors for this comparison.", "rp-note"));
      return;
    }

    const x = value => 45 + 416 * value;
    const y = fraction => 171 - 146 * fraction;
    const svg = chart("0 0 482 228", "Empirical validation success curves for " + measured.map(method => method.label).join(" and "));
    for (const value of [0, 0.25, 0.5, 0.75, 1]) {
      svg.append(line(x(0), y(value), x(1), y(value), grid));
      svg.append(label(x(0) - 8, y(value) + 4, number(100 * value, 0) + "%", {
        fill:muted, "font-size":14, "text-anchor":"end",
      }));
      svg.append(label(x(value), y(0) + 22, value.toFixed(2), {fill:muted, "font-size":14}));
    }
    svg.append(line(x(0), y(0), x(1), y(0), muted), line(x(0), y(0), x(0), y(1), muted));
    svg.append(label((x(0) + x(1)) / 2, 219, "Tolerated normalized RMSE", {"font-size":15}));
    svg.append(line(x(tolerance), y(0), x(tolerance), y(1), "#81959a", {"stroke-dasharray":"3 3"}));
    // The dashed route is drawn over the solid comparison so shared steps remain visible.
    for (const method of [...measured].reverse()) {
      const style = curveLook(method);
      const total = method.errors.length;
      const jumps = new Map();
      for (const error of method.errors) {
        if (error > 1) break;
        jumps.set(error, (jumps.get(error) || 0) + 1);
      }
      let count = 0;
      let path = "M" + x(0) + " " + y(0);
      for (const [error, ties] of jumps) {
        count += ties;
        path += "H" + x(error) + "V" + y(count / total);
      }
      path += "H" + x(1);
      svg.append(svgNode("path", {
        d:path, fill:"none", stroke:style.color, "stroke-width":2.6, "stroke-dasharray":style.dash,
        "data-method":method.id, "data-groups":total, "data-within-one":count,
      }));
    }
    for (const method of measured) {
      const size = method.id === dataset.method && measured.length > 1 ? 5.5 : 3.5;
      svg.append(marker(x(tolerance), y(success(method, tolerance) / method.errors.length), curveLook(method), size));
    }
    get("curve").replaceChildren(svg);
  }

  function renderFocus() {
    const method = methodById(focused);
    get("focus-title").textContent = method?.label || "No method available";
    const details = get("focus");
    details.replaceChildren();
    if (!method) return;
    const coverage = Number.isFinite(method.valid_folds) && Number.isFinite(dataset.folds)
      ? number(method.valid_folds, 0) + "/" + number(dataset.folds, 0) + " valid folds"
      : "Fold coverage unavailable";
    const constraintPasses = Number.isFinite(method.passes) ? " · " + number(method.passes, 0) + " passing folds" : "";
    details.append(node("p", human(method.status) + " · " + coverage));
    details.append(node("p", "Constraints " + human(method.mechanism).toLowerCase() + constraintPasses));
    const stats = node("dl", null, "rp-stat");
    const values = [
      ["Validation NMSE", lossLabel(method.loss, 6)],
      ["Accuracy limit", lossLabel(dataset.limit, 6)],
      ["Fit AUC", number(method.axes[0], 5)],
      ["Median tree nodes", number(method.nodes, 0)],
      ["Instability", number(method.instability, 3)],
      ["Median time (s)", number(method.seconds, 3)],
    ];
    for (const [name, reading] of values) {
      const cell = node("div");
      cell.append(node("dt", name), node("dd", reading));
      stats.append(cell);
    }
    details.append(stats);
    const reasons = method.reasons || [];
    const explanations = {
      mechanism_failed: "At least one exported equation violated a declared constraint.",
      above_accuracy_limit: "Validation error exceeded the accuracy limit.",
      does_not_beat_baseline: "Validation error did not improve on the cross-fitted mean.",
    };
    if (reasons.length) {
      const list = node("ul");
      for (const reason of reasons) list.append(node("li", explanations[reason] || human(reason)));
      details.append(list);
    } else if (method.mechanism === "unassessed") {
      details.append(node("p", "A constraint score is unavailable for this method."));
    } else if (method.mechanism === "failed") {
      details.append(node("p", "The method did not meet all prespecified constraint checks."));
    }
  }

  function renderComparison() {
    for (const panel of panels) {
      panel.plot.replaceChildren(radar(panel));
      for (const button of panel.controls.querySelectorAll("button")) {
        button.setAttribute("aria-pressed", String(button.dataset.method === focused));
      }
    }
    for (const row of get("score-table").querySelectorAll("tbody tr")) {
      row.classList.toggle("rp-table-current", row.dataset.method === focused);
    }
    renderFocus();
    renderStep();
  }

  function renderTable() {
    const table = get("score-table");
    const head = node("thead");
    const headings = node("tr");
    for (const heading of ["Method", "Status", "Valid folds", "Group errors", "NMSE ± SE", ...axes, "Checks passed", "Instability", "AST nodes", "Seconds"]) {
      const cell = node("th", heading);
      cell.scope = "col";
      headings.append(cell);
    }
    head.append(headings);
    const tableBody = node("tbody");
    for (const method of dataset.methods) {
      const row = node("tr");
      row.dataset.method = method.id;
      const name = node("th", method.label);
      name.scope = "row";
      row.append(name);
      const loss = Number.isFinite(method.loss) ? lossLabel(method.loss, 6) + " ± " + lossLabel(method.se, 6) : "—";
      const cells = [human(method.status), number(method.valid_folds, 0), number(method.errors.length, 0), loss, ...method.axes.map(value => number(value)),
        number(method.passes, 0), number(method.instability), number(method.nodes), number(method.seconds)];
      for (const value of cells) row.append(node("td", value));
      tableBody.append(row);
    }
    table.replaceChildren(head, tableBody);
  }

  function selectDataset(next) {
    dataset = next;
    const fitPanel = document.getElementById("observed-fit");
    if (fitPanel) fitPanel.hidden = dataset.id !== "chwirut1";
    focused = (methodById(dataset.best_predictor) || methodById(dataset.method) || dataset.methods[0])?.id;
    for (const button of get("datasets").querySelectorAll("button")) {
      button.setAttribute("aria-pressed", String(button.dataset.dataset === dataset.id));
    }
    get("kind").textContent = dataset.kind;
    get("dataset-title").textContent = dataset.title;
    const counts = [
      [dataset.observations, "observations"],
      [dataset.development_groups, "development groups"],
      [dataset.holdout_groups, "holdout groups"],
    ].filter(([value]) => Number.isFinite(value)).map(([value, unit]) => number(value, 0) + " " + unit);
    get("caption").textContent = [counts.join(" · "), dataset.caption].filter(Boolean).join(" — ");
    renderSummary();
    makePanels();
    renderTable();
    renderComparison();
  }

  function save(filename, type, content) {
    const url = URL.createObjectURL(new Blob([content], {type}));
    const link = node("a");
    link.download = filename;
    link.href = url;
    link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  function fileStem() {
    return "equationradar-" + String(dataset.id).replace(/[^a-zA-Z0-9_-]+/g, "-").slice(0, 85) + "-profiles";
  }

  function exportCSV() {
    const headings = ["dataset", "method", "family", "status", "mechanism", "valid_folds", "nmse", "descriptive_se",
      ...axes, "constraint_passes", "instability", "median_ast_nodes", "median_attempt_seconds", "normalized_group_rmse"];
    const id = /^[\s\u0000-\u001F]*[=+@-]/u.test(dataset.id) ? "'" + dataset.id : dataset.id;
    const rows = dataset.methods.map(method => [
      id, method.id, method.family, method.status, method.mechanism, method.valid_folds, method.loss, method.se,
      ...method.axes, method.passes, method.instability, method.nodes, method.seconds, method.errors.join(" "),
    ]);
    const csv = [headings, ...rows].map(row => row.map(value => '"' + String(value ?? "").replaceAll('"', '""') + '"').join(",")).join("\r\n");
    save(fileStem() + ".csv", "text/csv;charset=utf-8", csv + "\r\n");
  }

  function embedSVG(target, source, x, y, width, height) {
    const copy = source.cloneNode(true);
    for (const [key, value] of Object.entries({x, y, width, height})) copy.setAttribute(key, value);
    target.append(copy);
  }

  function exportSVG() {
    const page = chart("0 0 984 592", dataset.title + " · Solver ability profiles");
    page.setAttribute("width", "984");
    page.setAttribute("height", "592");
    page.append(svgNode("desc", {}, "Three method families share six axes from zero to one. " +
      "The empirical curve shows the fraction of validation groups meeting each normalized RMSE tolerance. " +
      "The profiles describe the observed folds. Area of the polygons does not determine the choice."));
    page.append(svgNode("rect", {width:984, height:592, fill:"#fff"}));
    const shortTitle = dataset.title.length > 48 ? dataset.title.slice(0, 47) + "…" : dataset.title;
    page.append(label(16, 28, "Solver ability profiles · " + shortTitle, {
      "font-size":20, "font-weight":700, "text-anchor":"start",
    }));
    page.append(label(965, 27, "Validation profiles  /  0 to 1", {
      "font-size":12, fill:muted, "text-anchor":"end",
    }));
    page.append(line(16, 40, 968, 40, grid), line(16, 320, 968, 320, grid));
    panels.forEach((panel, index) => {
      const offset = 18 + index * 324;
      page.append(label(offset, 58, panel.family.name, {"text-anchor":"start", fill:panel.family.colors[0], "font-weight":700}));
      embedSVG(page, panel.plot.querySelector("svg"), offset - 12, 65, 320, 219);
      panel.methods.forEach((method, index) => {
        const x = offset + 100 * index;
        embedSVG(page, swatch(method), x, 295, 22, 12);
        page.append(label(x + 25, 304, method.label, {"font-size":10, "text-anchor":"start"}));
      });
    });
    const step = get("curve").querySelector("svg");
    if (step) {
      page.append(label(249, 340, "Validation success by error tolerance", {"text-anchor":"start", "font-weight":700}));
      embedSVG(page, step, 249, 350, 482, 228);
      const left = {"text-anchor":"start", "font-size":12, fill:muted};
      const heading = {...left, fill:ink, "font-size":13, "font-weight":700};
      page.append(label(18, 357, "Validation design", heading));
      const design = [
        number(dataset.observations, 0) + " observations",
        number(dataset.development_groups, 0) + " development groups",
        number(dataset.folds, 0) + " validation folds",
        number(dataset.holdout_groups, 0) + " separate test groups",
      ];
      design.forEach((reading, i) => page.append(label(18, 382 + i * 19, reading, left)));
      page.append(label(18, 482, "Selection rule", heading));
      page.append(label(18, 506, "NMSE limit  " + lossLabel(dataset.limit, 6), left));
      page.append(label(18, 526, human(dataset.decision) + " decision", left));
      const tolerance = Number(get("tolerance").value);
      page.append(label(744, 357, "At tolerance " + tolerance.toFixed(2), heading));
      curveMethods().filter(method => method.errors.length).forEach((method, index) => {
        const y = 386 + index * 91;
        embedSVG(page, swatch(method, curveLook(method)), 744, y - 10, 24, 12);
        page.append(label(774, y, method.label + (method.id === dataset.method ? " · route" : ""), heading));
        page.append(label(774, y + 18, success(method, tolerance) + "/" + method.errors.length + " groups within tolerance", left));
        page.append(label(774, y + 36, "NMSE  " + lossLabel(method.loss, 6), left));
        page.append(label(774, y + 54, "Fit AUC  " + number(method.axes[0], 5), left));
      });
    } else {
      page.append(label(18, 340, "No measured group errors for this comparison.", {"text-anchor":"start"}));
    }
    save(fileStem() + ".svg", "image/svg+xml;charset=utf-8", new XMLSerializer().serializeToString(page));
  }

  const choices = get("datasets");
  for (const entry of datasets) {
    const button = node("button", entry.title);
    button.type = "button";
    button.dataset.dataset = entry.id;
    button.addEventListener("click", () => selectDataset(entry));
    choices.append(button);
  }
  choices.hidden = datasets.length < 2;
  get("tolerance").addEventListener("input", renderStep);
  get("svg-export").addEventListener("click", exportSVG);
  get("csv-export").addEventListener("click", exportCSV);
  selectDataset(datasets.find(entry => entry.kind === "Observed") || datasets[0]);
  body.hidden = false;
  get("export").hidden = false;
})();
