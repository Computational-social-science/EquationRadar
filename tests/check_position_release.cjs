/* Offline browser acceptance for the published position pilot. */
"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const {pathToFileURL} = require("node:url");

const root = path.join(__dirname, "..");
const release = pathToFileURL(path.join(root, "index.html")).href + "#positions";
const sets = ["first", "reserved"];
const arms = ["position", "crossings"];
const native = ["pysr", "aifeynman", "operon"];
const methods = ["linear", "linear_no_position", ...native];
const seeds = [301211, 301212, 301213, 301214, 301215];
const controls = ["mean", "m1", "m2"];
const lines = ["observed", "m1", "m2", "mean", ...methods];
const names = {
  linear: "OLS", linear_no_position: "OLS without position", pysr: "PySR",
  aifeynman: "AI Feynman 2.0", operon: "Operon",
};
const scores = "#ep-scores";
const number = new Intl.NumberFormat("en", {minimumFractionDigits: 2, maximumFractionDigits: 2});
const integer = new Intl.NumberFormat("en");
const percent = new Intl.NumberFormat("en", {style: "percent", maximumFractionDigits: 1});

const read = name => fs.readFileSync(path.join(root, "data", "phase1", name), "utf8");
const key = ({arm, method, seed}) => [arm, method, seed].join(":");
const trialKey = ({arm, method, seed}) => key({arm, method, seed: native.includes(method) ? seed : null});
const panel = (page, arm) => page.locator(scores + ' .ep-panel[data-arm="' + arm + '"]');

function loadEvidence() {
  const speaker = JSON.parse(read("speaker.json"));
  const summary = JSON.parse(read("position_summary.json"));
  const rows = read("position_trials.jsonl").trim().split(/\r?\n/).map(row => JSON.parse(row));
  const trials = new Map(rows.map(row => [trialKey(row.record), row]));
  assert.equal(rows.length, 34, "position trial ledger length");
  assert.equal(trials.size, rows.length, "unique position trial identities");
  assert.equal(summary.total_attempts, rows.length, "summary attempt count");
  assert.equal(summary.total_scored, rows.filter(row => row.status === "ok").length, "summary scored count");
  const bins = Object.fromEntries(sets.map(set => [set, speaker.sets[set].position_bins]));
  const mean = {arm: "both", method: "mean", seed: null, status: "ok"};
  for (const set of sets) mean[set] = summary.controls.mean[set].by_bin;
  for (const arm of arms) {
    for (const method of methods) {
      const group = (native.includes(method) ? seeds : [seeds[0]]).map(seed => {
        const id = {arm, method, seed};
        const trial = trials.get(trialKey(id));
        assert(trial, "missing scheduled trial " + key(id));
        assert.equal(trial.record.seed, seed, "ledger seed " + key(id));
        return trial;
      });
      const expected = summary.arms[arm][method];
      const statuses = {};
      for (const {status} of group) statuses[status] = (statuses[status] || 0) + 1;
      assert.equal(expected.planned, group.length, key({arm, method}) + " planned");
      assert.equal(expected.scored, statuses.ok || 0, key({arm, method}) + " scored");
      assert.deepEqual(expected.status_counts, statuses, key({arm, method}) + " statuses");
    }
  }
  return {bins, summary, trials, mean};
}

async function verifyEmbedded(page, {bins, trials, mean}) {
  const source = page.locator("script#position-data");
  assert.equal(await source.count(), 1, "one embedded position data script");
  const data = JSON.parse(await source.textContent());
  assert.deepEqual(data.sets, bins, "speaker position bins");
  assert.equal(data.series.length, trials.size + 1, "embedded series count");
  const byId = new Map(data.series.map(row => [trialKey(row), row]));
  assert.equal(byId.size, data.series.length, "unique embedded series identities");
  assert.deepEqual(byId.get(trialKey(mean)), mean, "fixed mean curves");
  for (const [id, {record, status, metrics}] of trials) {
    const row = byId.get(id);
    assert(row, "missing embedded trial " + id);
    assert.equal(row.arm, record.arm, id + " arm");
    assert.equal(row.method, record.method, id + " method");
    assert.equal(row.seed, record.seed, id + " seed");
    assert.equal(row.status, status, id + " status");
    for (const set of sets) {
      assert.deepEqual(row[set], status === "ok" ? metrics[set].by_bin : null, id + " " + set + " curve");
    }
  }
}

function verifyMetric(cell, expected, label) {
  if (expected === null) {
    assert.equal(cell.value, "Incomplete", label);
    return;
  }
  const value = typeof expected === "number" ? expected : expected.median;
  assert.equal(cell.value, value.toFixed(2), label);
  if (cell.range) {
    assert(cell.range.includes(expected.q1.toFixed(2)) && cell.range.includes(expected.q3.toFixed(2)),
      label + " quartiles");
  }
}

async function verifyScoreTable(page, {summary}) {
  assert.equal(await page.locator(scores + " .ep-panel[data-arm]").count(), arms.length, "score arm coverage");
  for (const arm of arms) {
    const group = panel(page, arm);
    assert.equal(await group.count(), 1, arm + " score panel");
    const displayed = await group.locator("tr[data-solver]").evaluateAll(rows => rows.map(row => ({
      method: row.dataset.solver,
      header: row.firstElementChild?.tagName,
      cells: [...row.cells].slice(1).map(cell => ({
        value: [...cell.childNodes].filter(node => node.nodeType === Node.TEXT_NODE)
          .map(node => node.textContent).join("").trim() || cell.textContent.trim(),
        range: cell.querySelector("span")?.textContent,
      })),
    })));
    const byMethod = new Map(displayed.map(row => [row.method, row]));
    assert.deepEqual(displayed.map(row => row.method).sort(), [...controls, ...methods].sort(),
      arm + " score methods");
    for (const method of [...controls, ...methods]) {
      const id = arm + ":" + method;
      const {header, cells} = byMethod.get(method);
      assert.equal(header, "TH", id + " score header");
      assert.equal(cells.length, 6, id + " score columns");
      const [scored, rmse, curve, mae, outside, time] = cells;
      if (controls.includes(method)) {
        const fixed = summary.controls[method].reserved;
        assert.equal(scored.value, "Fixed", id + " fixed coverage");
        verifyMetric(rmse, fixed.rmse, id + " fixed recording RMSE");
        verifyMetric(curve, fixed.curve_rmse, id + " fixed mean curve RMSE");
        verifyMetric(mae, fixed.mae, id + " fixed MAE");
        continue;
      }
      const expected = summary.arms[arm][method];
      assert.equal(scored.value.replace(/\s/g, ""), expected.scored + "/" + expected.planned, id + " score coverage");
      verifyMetric(rmse, expected.rmse, id + " recording RMSE");
      verifyMetric(curve, expected.curve_rmse, id + " mean curve RMSE");
      verifyMetric(mae, expected.mae, id + " MAE");
      const range = expected.scored_predictions ? expected.outside + "/" + expected.scored_predictions : "Unavailable";
      assert.equal(outside.value.replace(/[\s,]/g, ""), range, id + " out-of-range predictions");
      assert.equal(time.value, expected.wall_sec_all_attempts.median.toFixed(2), id + " median seconds");
    }
  }
}

function formatted(value, mode) {
  if (value === 0) return "0.00";
  const sign = value < 0 ? "−" : mode === "residual" ? "+" : "";
  const magnitude = Math.abs(value);
  return sign + (magnitude < .005 ? magnitude.toPrecision(2) : number.format(magnitude));
}

function expectedProfile(evidence, arm, method, seed, set) {
  if (["observed", "m1", "m2"].includes(method)) return evidence.bins[set].map(row => row[method]);
  if (method === "mean") return evidence.mean[set];
  const trial = evidence.trials.get(trialKey({arm, method, seed}));
  return trial.status === "ok" ? trial.metrics[set].by_bin : null;
}

async function verifyBin(page, evidence, {arm, seed, set, bin, mode = "rate", shown = lines}) {
  const id = [arm, seed, set, bin, mode].join(":");
  const expected = evidence.bins[set][bin - 1];
  const note = [
    "Bin " + bin + " of 10", integer.format(expected.recordings) + " recordings",
    integer.format(expected.pairs) + " pairs", integer.format(expected.matches) + " matches",
    percent.format(expected.tier_crossing_fraction) + " tier crossings",
  ].join(" · ");
  assert.equal(await page.locator(".pv-counts").innerText(), note, id + " inspected counts");
  const legend = await page.locator(".pv-method").evaluateAll(rows => rows.map(row => ({
    method: row.dataset.method, available: row.dataset.available, shown: row.dataset.shown,
    text: row.querySelector(".pv-value").textContent,
  })));
  const expectedLegend = lines.map(method => {
    const curve = expectedProfile(evidence, arm, method, seed, set);
    const visible = curve !== null && shown.includes(method);
    const value = curve?.[bin - 1];
    const selected = mode === "residual" ? expected.observed - value : value;
    return {
      method, available: String(curve !== null), shown: String(visible),
      text: !curve ? "Unavailable" : visible ? formatted(selected, mode) : "—",
    };
  });
  assert.deepEqual(legend, expectedLegend, id + " bin values, residual signs and availability");
  const traces = await page.locator(".pv-trace").evaluateAll(traces => traces.map(trace => trace.dataset.method));
  assert.deepEqual(traces.sort(), expectedLegend.filter(row => row.shown === "true").map(row => row.method).sort(),
    id + " drawn trace identities");
}

async function verifyFits(page, {trials}, arm, seed) {
  const active = page.locator(scores + " .ep-panel:visible");
  assert.equal(await active.count(), 1, arm + " one visible score panel");
  assert.equal(await active.getAttribute("data-arm"), arm, arm + " selected score panel");
  const selector = scores + " .ep-fit[data-arm][data-seed]";
  assert.equal(await page.locator(selector).count(), trials.size, "fit record coverage");
  const visible = page.locator(selector + ":not([hidden])");
  const records = await visible.evaluateAll(nodes => nodes.map(node => ({
    arm: node.dataset.arm, seed: Number(node.dataset.seed), heading: node.querySelector("h4")?.textContent.trim(),
    samples: [...node.querySelectorAll("samp")].map(sample => ({
      text: sample.textContent, children: sample.childElementCount,
    })),
    text: node.textContent.replace(/\s+/g, " "),
  })));
  assert.equal(records.length, methods.length, arm + ":" + seed + " selected fit count");
  for (const method of methods) {
    const {record: {fit}} = trials.get(trialKey({arm, method, seed}));
    const id = key({arm, method, seed});
    const heading = names[method] + " ·";
    const matches = records.filter(row => row.heading?.startsWith(heading));
    assert.equal(matches.length, 1, id + " selected fit record");
    const [row] = matches;
    assert.equal(row.arm, arm, id + " fit arm");
    assert.equal(row.seed, native.includes(method) ? seed : 0, id + " fit seed");
    assert.deepEqual(row.samples, [{text: fit.formula || "No expression returned", children: 0}],
      id + " literal equation or absent-expression notice");
    if (fit.reason) assert(row.text.includes(fit.reason.replace(/\s+/g, " ")), id + " visible failure reason");
  }
  const details = visible.locator("xpath=ancestor-or-self::details[not(@open)]");
  for (let closed = await details.first().count(); closed; closed = await details.first().count()) {
    await details.first().locator(":scope > summary").click();
  }
  const samplesVisible = await visible.locator("samp").evaluateAll(nodes =>
    nodes.every(node => node.getBoundingClientRect().height > 0 && getComputedStyle(node).visibility === "visible"));
  assert(samplesVisible, arm + ":" + seed + " selected fit samples can be read");
}

async function verifyHistory(page, evidence) {
  const set = "first";
  const arm = "crossings";
  const seed = seeds.at(-1);
  const mode = "residual";
  await page.locator(".pv-set").selectOption(set);
  await page.locator(".pv-arm").selectOption(arm);
  await page.locator(".pv-seed").selectOption(String(seed));
  await page.locator(".pv-mode").selectOption(mode);
  await page.locator(".pv-all").click();
  const hash = ["#positions", set, arm, seed, mode, lines.join(",")].join("/");
  assert.equal(new URL(page.url()).hash, hash, "serialised position view");
  await page.reload();
  const controls = await page.locator(".pv-toolbar select").evaluateAll(nodes => nodes.map(node => node.value));
  assert.deepEqual(controls, [set, arm, String(seed), mode], "controls restored on reload");
  await verifyBin(page, evidence, {arm, seed, set, bin: 1, mode});
  const scrub = page.locator(".pv-scrub");
  await scrub.press("End");
  assert.equal(new URL(page.url()).hash, hash + "/10", "bin selection in link");
  await page.reload();
  await verifyBin(page, evidence, {arm, seed, set, bin: 10, mode});
  await page.locator(".pv-scrub").press("Home");
  assert.equal(new URL(page.url()).hash, hash, "canonical first bin");
  await page.locator(".pv-focus").click();
  await verifyBin(page, evidence, {arm, seed, set, bin: 1, mode, shown: ["observed"]});
  await page.goBack();
  await page.waitForURL(url => url.hash === hash);
  await verifyBin(page, evidence, {arm, seed, set, bin: 1, mode});
  await page.locator(".pv-scrub").press("End");
  await verifyBin(page, evidence, {arm, seed, set, bin: 10, mode});
}

async function verifySpread(page, evidence) {
  await page.locator(".pv-all").click();
  await page.locator(".pv-scrub").press("Home");
  const range = page.locator(".pv-range");
  for (const arm of arms) {
    await page.locator(".pv-arm").selectOption(arm);
    for (const set of sets) {
      await page.locator(".pv-set").selectOption(set);
      for (const mode of ["rate", "residual"]) {
        await page.locator(".pv-mode").selectOption(mode);
        for (const method of native) {
          await range.selectOption(method);
          const curves = seeds.map(seed => expectedProfile(evidence, arm, method, seed, set)).filter(Boolean);
          const band = page.locator(".pv-range-band");
          const note = await page.locator(".pv-range-note").innerText();
          const id = [arm, method, set, mode].join(" ");
          assert.ok(note.includes(curves.length + "/5"), id + " coverage");
          assert.equal(await band.count(), curves.length === 5 ? 1 : 0, id + " band availability");
          if (curves.length !== 5) continue;
          const {points, x, lo, hi} = await band.evaluate(polygon => {
            const svg = polygon.ownerSVGElement;
            const grid = [...svg.querySelectorAll("line.pv-rule, line.pv-zero")];
            const ticks = grid.map(line => ({
              y: Number(line.getAttribute("y1")),
              value: Number(line.nextElementSibling.textContent.replaceAll(",", "").replaceAll("−", "-")),
            }));
            const x = [...svg.querySelectorAll(".pv-tick[text-anchor=middle]")].map(el => Number(el.getAttribute("x")));
            const points = polygon.getAttribute("points").split(" ").map(pair => pair.split(",").map(Number));
            return {points, x, lo: ticks[0], hi: ticks.at(-1)};
          });
          assert.ok(lo.value < hi.value && lo.y > hi.y, id + " increasing rate scale");
          assert.equal(points.length, 20);
          for (let i = 0; i < 10; i++) {
            const rates = curves.map(row => mode === "rate" ? row[i] : evidence.bins[set][i].observed - row[i]);
            for (const [idx, extreme] of [[i, Math.max(...rates)], [19-i, Math.min(...rates)]]) {
              const [px, py] = points[idx];
              assert.equal(px, x[i], id + " position of range endpoint");
              const actual = lo.value + (hi.value-lo.value)*(py-lo.y)/(hi.y-lo.y);
              assert.ok(Math.abs(actual-extreme) < 1e-8, id + " plotted range differs at bin " + (i+1));
              if (!i) assert.ok(note.includes(formatted(extreme, mode)), id + " endpoint in text");
            }
          }
        }
      }
    }
  }
  await range.selectOption("off");
}

async function verifyMobile(page) {
  for (const width of [390, 320]) {
    await page.setViewportSize({width, height: 900});
    await page.waitForFunction(() => {
      const chart = document.querySelector(".pv-chart");
      return Number(chart.querySelector("svg").getAttribute("width")) === Math.floor(chart.getBoundingClientRect().width);
    });
    const {viewport, documentWidth, left, right} = await page.locator(".pv-plot").evaluate(plot => {
      const bounds = [plot, ...plot.querySelectorAll("text")].map(node => node.getBoundingClientRect());
      return {
        viewport: document.documentElement.clientWidth, documentWidth: document.documentElement.scrollWidth,
        left: Math.min(...bounds.map(rect => rect.left)), right: Math.max(...bounds.map(rect => rect.right)),
      };
    });
    assert.equal(documentWidth, viewport, "release horizontal overflow at " + width + " px");
    assert(left >= 0 && right <= viewport, "position chart labels clipped at " + width + " px");
  }
}

async function run() {
  const evidence = loadEvidence();
  const {chromium} = require(process.env.PLAYWRIGHT_MODULE || "playwright");
  const browser = await chromium.launch({executablePath: process.env.URD_BROWSER || undefined});
  try {
    const context = await browser.newContext({
      offline: true, reducedMotion: "reduce", viewport: {width: 1440, height: 1000}, serviceWorkers: "block",
    });
    await context.route(/^https?:\/\//, route => route.abort());
    const external = new Set();
    context.on("request", request => {
      if (/^https?:\/\//.test(request.url())) external.add(request.url());
    });
    const page = await context.newPage();
    page.setDefaultTimeout(5000);
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    page.on("websocket", socket => external.add(socket.url()));
    await page.goto(release);
    assert.equal(await page.locator("section#positions").count(), 1, "position release section");
    await verifyEmbedded(page, evidence);
    await page.locator(".pv-hit").waitFor();
    await verifyScoreTable(page, evidence);
    await page.locator(".pv-all").click();
    const scale = () => page.locator(".pv-plot .pv-tick").allTextContents();
    const expectedScale = await scale();
    for (const arm of arms) {
      await page.locator(".pv-arm").selectOption(arm);
      for (const seed of seeds) {
        await page.locator(".pv-seed").selectOption(String(seed));
        await verifyFits(page, evidence, arm, seed);
        assert.deepEqual(await scale(), expectedScale, "rate scale shared between inputs and seeds");
        for (const set of sets) {
          await page.locator(".pv-set").selectOption(set);
          const last = set === "first";
          await page.locator(".pv-scrub").press(last ? "End" : "Home");
          await verifyBin(page, evidence, {arm, seed, set, bin: last ? 10 : 1});
        }
      }
    }
    await verifyHistory(page, evidence);
    await verifySpread(page, evidence);
    await verifyMobile(page);
    assert.deepEqual(errors, [], "offline release page errors");
    assert.deepEqual([...external].sort(), [], "external requests from the offline release");
    console.log("Position release browser checks passed.");
  } finally {
    await browser.close();
  }
}

run().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
