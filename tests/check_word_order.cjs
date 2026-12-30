/* Offline desktop and narrow-screen acceptance for the human word-order figure. */
"use strict";
const {strict: assert} = require("node:assert");
const fs = require("node:fs");
const {chromium} = require(process.env.PLAYWRIGHT_MODULE || "playwright");
const path = require("node:path");
const {pathToFileURL} = require("node:url");
const data = require("../data/phase1/speech.json");
const bounds = require("../data/phase1/boundary_bounds.json");
const speaker = require("../data/phase1/speaker.json");
const root = path.join(__dirname, "..");
const url = pathToFileURL(path.join(root, "index.html")).href;
const keys = ["within_unit", "across_units_same_speaker", "across_speakers"];
const sets = ["first", "reserved"];
const rules = ["tier", "segment"];
const setControls = {first: "#z-a", reserved: "#z-b"};
const ruleControls = {tier: "#z-tier", segment: "#z-segment"};
const widths = [1440, 1024, 860, 768, 390, 320];
const signed = x => (x < 0 ? "−" : "+") + Math.abs(x).toFixed(2);
const formatLimits = limits => limits.length === 1 || limits[0] === limits[1]
  ? signed(limits[0]) : limits.map(signed).join(" to ");
const normalized = text => text.replace(/\s+/g, " ").trim();
const residual = row => row.observed_count - row.m1_expected_count;
const combine = rows => ({
  opportunities: rows.reduce((n, row) => n + row.opportunities, 0),
  observed_count: rows.reduce((n, row) => n + row.observed_count, 0),
  m1_expected_count: rows.reduce((n, row) => n + row.m1_expected_count, 0),
});
const contribution = (row, total) => 10000 * residual(row) / total;
function rangesForFirst() {
  const group = data.sets.first, one = group.lags["1"], parts = group.lag_one_partitions;
  const bound = bounds.sets.first.within_residual_bounds;
  const total = residual(one), change = residual(parts.across_speakers), n = one.opportunities;
  return {
    within_unit: bound.map(x => 10000 * x / n),
    across_units_same_speaker: [
      10000 * (total - change - bound[1]) / n,
      10000 * (total - change - bound[0]) / n,
    ],
  };
}
function expectedRows(set, rule) {
  const group = data.sets[set], one = group.lags["1"], total = one.opportunities;
  if (set === "first" && rule === "segment") {
    const ranges = rangesForFirst();
    return [...keys.map(key => ranges[key] || [contribution(group.lag_one_partitions[key], total)]),
      [contribution(one, total)]];
  }
  let parts = group.lag_one_partitions;
  if (set === "reserved" && rule === "segment") {
    const atoms = bounds.sets.reserved.atoms;
    parts = {
      within_unit: atoms.inside,
      across_units_same_speaker: combine([atoms.moved, atoms.same]),
      across_speakers: atoms.change,
    };
  }
  return [...keys.map(key => [contribution(parts[key], total)]), [contribution(one, total)]];
}
function expectedRangeStyle(limits, scale) {
  const [low, high] = limits;
  return {left: `${(50 + 50 * low / scale).toFixed(6)}%`,
    width: `${(50 * (high - low) / scale).toFixed(6)}%`};
}

async function verifyStyle(mark, expected, label) {
  const inline = await mark.getAttribute("style");
  for (const [property, percentage] of Object.entries(expected)) {
    const match = inline?.match(new RegExp("(?:^|;)\\s*" + property + "\\s*:\\s*(-?\\d+(?:\\.\\d+)?%)"));
    assert.equal(match?.[1], percentage, label + " " + property);
  }
}

async function verifyPlot(plot, set, rule, label) {
  const group = data.sets[set], one = group.lags["1"], values = expectedRows(set, rule);
  const rows = plot.locator(".z-row:not(.z-axis):visible");
  assert.equal(await rows.count(), 4, label + " contribution rows");
  const ranges = set === "first" && rule === "segment" ? rangesForFirst() : {};
  assert.equal(await plot.locator(".z-range:visible").count(), Object.keys(ranges).length,
    label + " visible range rows");
  const extra = speaker.sets[set], current = extra.contributions_per_10000[rule];
  let rowIndex = 0;
  for (const key of keys) {
    const row = rows.nth(rowIndex);
    const rowLabel = label + " " + key;
    const expected = values[rowIndex++];
    const band = row.locator(".z-band:visible");
    const bar = row.locator(".z-bar:visible");
    assert.equal(await band.count(), ranges[key] ? 1 : 0, rowLabel + " band count");
    assert.equal(await bar.count(), ranges[key] ? 0 : 1, rowLabel + " bar count");
    assert.equal(normalized(await row.locator("strong").textContent()), formatLimits(expected),
      rowLabel + " signed contribution");
    const m2 = current[key];
    assert.equal(normalized(await row.locator("em").textContent()), formatLimits(m2), rowLabel + " M2 rate");
    const mark = row.locator(m2[0] === m2[1] ? ".z-new-bar:visible" : ".z-new-band:visible");
    assert.equal(await mark.count(), 1);
    await verifyStyle(mark, expectedRangeStyle(m2[0] === m2[1]
      ? [Math.min(m2[0], 0), Math.max(0, m2[0])] : m2, 50), rowLabel + " M2 geometry");
    if (ranges[key]) {
      assert.equal(await row.locator("small").innerText(), "Possible range", rowLabel + " range label");
      assert.doesNotMatch(await row.innerText(), /\d[\d,]* observed|\d[\d,.]* expected/i,
        rowLabel + " range displayed as a point count");
      await verifyStyle(band, expectedRangeStyle(expected, 50), rowLabel + " band");
    } else {
      const [delta] = expected, scale = 50;
      await verifyStyle(bar, {
        left: `${(50 + Math.min(0, 50 * delta / scale)).toFixed(6)}%`,
        width: `${Math.abs(50 * delta / scale).toFixed(6)}%`,
      }, rowLabel + " bar");
    }
  }
  const whole = rows.nth(3);
  assert.equal(await whole.locator("strong").innerText(), signed(contribution(one, one.opportunities)),
    label + " overall signed contribution");
  const observed = one.observed_count.toLocaleString("en-US");
  const expected = one.m1_expected_count.toLocaleString("en-US",
    {minimumFractionDigits: 2, maximumFractionDigits: 2});
  assert.ok((await whole.locator("small").innerText()).includes(observed + " observed · " + expected + " expected"),
    label + " overall observed and expected counts");
  assert.equal(await plot.locator(".z-interval b").innerText(),
    one.bootstrap_interval_per_10000.map(signed).join(" to "), label + " overall interval");
  const dot = plot.locator(".z-dot:visible");
  assert.equal(await dot.count(), 1, label + " overall dot count");
  await verifyStyle(dot, {left: `${(50 + 50 * contribution(one, one.opportunities) / 50).toFixed(6)}%`},
    label + " overall dot");

  const across = values[1].map(value => value + values[2][0]);
  assert.deepEqual((await plot.locator(".z-balance:visible b").allTextContents()).map(normalized),
    ["Within " + formatLimits(values[0]), "Across " + formatLimits(across)], label + " signed balance");
  assert.deepEqual((await plot.locator(".z-next-balance b").allTextContents()).map(normalized),
    ["Within " + formatLimits(current.within_unit), "Across " + formatLimits(current.across)],
    label + " M2 balance");
  const m2 = extra.lags["1"];
  await verifyStyle(plot.locator(".z-new-dot:visible"),
    {left: (50 + m2.deviation_vs_m2_per_10000).toFixed(6) + "%"}, label + " M2 overall");
  await verifyStyle(plot.locator(".z-new-ci:visible"),
    expectedRangeStyle(m2.bootstrap_interval_per_10000, 50), label + " M2 interval");
  assert.equal(await plot.locator(".z-interval span").innerText(),
    formatLimits(m2.bootstrap_interval_per_10000), label + " M2 interval text");
  const influence = plot.locator(".z-influence");
  const summary = influence.getByText("What if we omit one recording?", {exact: true});
  const explanation = influence.locator("p");
  await explanation.waitFor({state: "hidden"});
  await summary.click();
  await explanation.waitFor({state: "visible"});
  const omission = bounds.sets[set].leave_one_out_per_10000[rule];
  assert.deepEqual((await explanation.locator("b").allTextContents()).map(normalized),
    [formatLimits(omission.within), formatLimits(omission.across)], label + " leave-one-recording-out ranges");
  const other = extra.boundaries.leave_one_out_per_10000[rule];
  assert.deepEqual((await explanation.locator("span").allTextContents()).map(normalized),
    [formatLimits(other.within), formatLimits(other.across)], label + " M2 omission ranges");
  await summary.click();
  await explanation.waitFor({state: "hidden"});
  const proof = plot.locator(".z-support");
  await proof.locator("summary").click();
  assert.equal(await proof.locator("b").innerText(), signed(extra.paired_shift.deviation_m2_minus_m1_per_10000));
  await proof.locator("summary").click();
}

function controlLabel(page, selector) {
  return page.locator('label[for="' + selector.slice(1) + '"]');
}

async function selectByLabel(page, set, rule) {
  await controlLabel(page, setControls[set]).click();
  await controlLabel(page, ruleControls[rule]).click();
}

async function verifySelection(page, set, rule, label) {
  const id = "z-" + set + (rule === "segment" ? "-segment" : "");
  const plot = page.locator("#" + id);
  await plot.waitFor({state: "visible"});
  const visiblePlots = page.locator("#word-order .z-plot:visible");
  assert.equal(await visiblePlots.count(), 1, label + " visible plot count");
  assert.equal(await visiblePlots.getAttribute("id"), id, label + " visible plot ID");
  assert.ok(await page.locator(setControls[set]).isChecked(), label + " recording set selected");
  assert.ok(await page.locator(ruleControls[rule]).isChecked(), label + " boundary rule selected");
  return plot;
}

async function verifySwap(page, label) {
  const swap = page.getByRole("checkbox", {name: "Swap positions 4 and 6", exact: true});
  const output = page.locator("#z-demo-output");
  assert.equal(await output.locator(".z-code-labels").textContent(), "112212");
  const before = output.locator(".z-before");
  const after = output.locator(".z-after");
  await before.waitFor({state: "visible"});
  assert.equal(normalized(await before.textContent()), "A A B A B B. 2 repeats", label + " original sequence");
  assert.equal(await after.isVisible(), false, label + " swapped sequence initially hidden");
  await swap.focus();
  await page.keyboard.press("Space");
  await after.waitFor({state: "visible"});
  assert.ok(await swap.isChecked(), label + " swap checked by keyboard");
  assert.equal(await before.isVisible(), false, label + " original sequence hidden after swap");
  assert.equal(normalized(await after.textContent()), "A A B B B A. 3 repeats", label + " swapped sequence");
  await page.keyboard.press("Space");
  await before.waitFor({state: "visible"});
  assert.equal(await swap.isChecked(), false, label + " swap undone by keyboard");
}

async function verifyLayout(section, label) {
  const audit = await section.evaluate(root => {
    const nodes = [...root.querySelectorAll("a,label,.z-row,.z-axis,.z-track,small,strong,.z-values,em,.z-next-balance,.z-balance,.z-support,.z-influence")];
    return {
      clipped: nodes.filter(n => {
        const r = n.getBoundingClientRect();
        return r.width && (r.right > innerWidth + 1 || r.left < -1 ||
          n.scrollWidth > n.clientWidth + 2 && n.clientWidth);
      }).map(n => n.className + " " + n.innerText),
      overflow: document.documentElement.scrollWidth > innerWidth + 1,
    };
  });
  assert.deepEqual(audit, {clipped: [], overflow: false}, label + " layout " + JSON.stringify(audit));
}

async function verifyPlacement(page, label, js, width) {
  const card = page.locator("#z-placement");
  await card.locator("summary").click();
  assert.match(await card.innerText(), /original order.+10\/13/);
  assert.equal(await card.locator("#zb-demo").isVisible(), js, label + " placement interaction");
  if (js) {
    for (const changed of [false, true]) {
      const layouts = new Set();
      if (changed) await page.locator("#zb-swap").click();
      assert.equal(await page.locator("#zb-order").innerText(), changed ? "ABAAABBBABAAB" : "ABAAAABBABABB");
      for (let index = 0; index < 9; index++) {
        const rows = await card.locator("#zb-runs .zb-letters").evaluateAll(nodes => nodes.map(row =>
          [...row.children].map(node => node.textContent + (node.classList.contains("zb-end") ? "|" : "")).join("")
        ));
        assert.equal(rows[0].split("|").length, 3);
        assert.equal(rows[1].split("|").length, 2);
        assert.equal(rows[0].replaceAll("|", ""), changed ? "AAAB" : "AAAA");
        assert.equal(rows[1].replaceAll("|", ""), "BABA");
        assert.ok(!rows.some(row => row.endsWith("|")));
        layouts.add(rows.join(" "));
        const drop = changed && rows[0].endsWith("|B");
        const excess = drop ? "−0.60" : "+0.40";
        const delta = changed ? (drop ? "−0.33" : "+0.67") : "0.00";
        const text = await card.locator("#zb-readout").innerText();
        assert.ok(text.includes("Placement " + (index + 1) + " of 9"), text);
        assert.ok(text.includes("excess " + excess + " repeats"), text);
        assert.ok(text.endsWith("mean " + delta + " repeats."), text);
        await card.locator("#zb-move").click();
      }
      assert.equal(layouts.size, 9);
    }
  }
  assert.ok(await card.evaluate(node =>
    node.scrollWidth <= node.clientWidth + 1 && document.documentElement.scrollWidth <= innerWidth + 1
  ), label + " placement panel fits");
  if (js && process.env.SPEECH_PREVIEW && [1440, 390, 320].includes(width)) {
    await card.screenshot({path: path.join(process.env.SPEECH_PREVIEW, "placement-" + width + ".png")});
  }
  await card.locator("summary").click();
}

async function check(browser, width, js) {
  const ctx = await browser.newContext({
    viewport: {width, height: 1200}, javaScriptEnabled: js, offline: true,
    hasTouch: width <= 420, reducedMotion: "reduce",
  });
  const page = await ctx.newPage(), errors = [];
  page.on("pageerror", err => errors.push(err.message));
  page.on("request", req => {if (/^https?:/.test(req.url())) errors.push(req.url());});
  const section = page.locator("#word-order");
  await page.goto(url + "#word-order");
  assert.equal(await section.count(), 1);
  const contextLabel = width + "px " + (js ? "JavaScript" : "no JavaScript");
  await verifySelection(page, "reserved", "tier", contextLabel + " default");
  for (const set of sets) for (const rule of rules) {
    const label = contextLabel + " " + set + "/" + rule;
    if (js) await page.goto(url + "#word-order/" + set + "/" + rule);
    else await selectByLabel(page, set, rule);
    const visible = await verifySelection(page, set, rule, label);
    await verifyPlot(visible, set, rule, label);
    await verifyLayout(section, label);
    if (process.env.SPEECH_PREVIEW && js && [1440, 390, 320].includes(width)
        && ((set === "reserved" && rule === "tier") || (set === "first" && rule === "segment"))) {
      fs.mkdirSync(process.env.SPEECH_PREVIEW, {recursive: true});
      const view = rule === "tier" ? "reserved-main-tier" : "first-timed-segment";
      await section.screenshot({path: path.join(process.env.SPEECH_PREVIEW,
        `speech-${view}-${width}.png`)});
    }
  }
  if (js) {
    await page.goto(url + "#word-order/not-a-set/tier");
    await verifySelection(page, "reserved", "tier", contextLabel + " invalid share URL");
    await page.goto(url + "#word-order/reserved/tier");
    await verifySelection(page, "reserved", "tier", contextLabel + " before history navigation");
    await selectByLabel(page, "first", "segment");
    await verifySelection(page, "first", "segment", contextLabel + " after label selection");
    assert.equal(page.url(), url + "#word-order/first/segment", contextLabel + " share URL");
    await page.goBack();
    await verifySelection(page, "first", "tier", contextLabel + " after going back");
    assert.equal(page.url(), url + "#word-order/first/tier", contextLabel + " back URL");
    await page.goForward();
    await verifySelection(page, "first", "segment", contextLabel + " after going forward");
  }
  await selectByLabel(page, "reserved", "tier");
  if (width <= 420) {
    await controlLabel(page, "#z-a").tap();
    await controlLabel(page, "#z-segment").tap();
    await verifySelection(page, "first", "segment", contextLabel + " touch selection");
  } else {
    await page.locator("#z-b").focus();
    await page.keyboard.press("ArrowLeft");
    await page.locator("#z-tier").focus();
    await page.keyboard.press("ArrowRight");
    await verifySelection(page, "first", "segment", contextLabel + " keyboard selection");
  }
  await verifySwap(page, contextLabel);
  await verifyPlacement(page, contextLabel, js, width);
  if (js) {
    await page.goto(url + "#z-placement");
    await page.waitForSelector("#z-placement[open]");
  }
  const links = section.locator(".z-links a");
  assert.deepEqual(await links.evaluateAll(nodes => nodes.map(link => link.getAttribute("href"))),
    ["outputs/equation-evaluation-scales.md", "#methods", "data/phase1/boundary-summary.csv"],
    contextLabel + " local evidence links");
  assert.equal(await page.locator("#methods").count(), 1, contextLabel + " Methods link target");
  assert.ok(await links.last().evaluate(link => link.hasAttribute("download")), contextLabel + " CSV download");
  assert.deepEqual(errors, [], contextLabel + " offline requests and script errors");
  await ctx.close();
}

(async () => {
  const html = fs.readFileSync(path.join(root, "index.html"), "utf8");
  const css = fs.readFileSync(path.join(root, "site/word-order.css"), "utf8");
  for (const id of ["word-order", "z-a", "z-b", "z-tier", "z-segment",
    "z-first", "z-first-segment", "z-reserved", "z-reserved-segment", "z-swap"]) {
    assert.match(html, new RegExp(`id=["']${id}["']`), `missing source id ${id}`);
  }
  for (const id of ["z-first", "z-first-segment", "z-reserved", "z-reserved-segment"]) {
    assert.match(css, new RegExp(`#${id}\\s*[,\\{]`), `missing visibility CSS contract ${id}`);
  }
  assert.match(css, /\.z-band[\s\S]*repeating-linear-gradient/);
  for (const relative of ["outputs/equation-evaluation-scales.md", "data/phase1/boundary-summary.csv"]) {
    assert.ok(fs.statSync(path.join(root, relative)).isFile(), "missing evidence file " + relative);
  }
  const browser = await chromium.launch({headless: true, executablePath: process.env.URD_BROWSER || undefined});
  try {
    for (const js of [true, false]) {
      for (const width of widths) await check(browser, width, js);
    }
    console.log("48 offline speech views passed across six widths, both sets and both boundary rules, with and without JavaScript.");
  } finally {
    await browser.close();
  }
})().catch(error => {console.error(error); process.exitCode = 1;});
