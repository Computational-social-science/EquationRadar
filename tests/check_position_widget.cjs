/* Offline browser checks against synthetic data only. */
"use strict";

const {strict: assert} = require("node:assert");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const {pathToFileURL} = require("node:url");
const {chromium} = require(process.env.PLAYWRIGHT_MODULE || "playwright");

const site = pathToFileURL(path.join(__dirname, "..", "site")).href + "/";
const seeds = [301211, 301212, 301213, 301214, 301215];
const native = ["pysr", "aifeynman", "operon"];
const bins = Array.from({length: 10}, (_, bin) => bin);

function fixture(allFailed = false) {
  const series = [];
  function add(arm, method, seed, status, first, reserved) {
    series.push({arm, method, seed, status: allFailed ? "failed" : status,
      first: allFailed ? null : first, reserved: allFailed ? null : reserved});
  }
  add("both", "mean", null, "ok", bins.map(() => 43), bins.map(() => 43));
  for (const arm of ["position", "crossings"]) {
    const shift = arm === "crossings" ? 11 : 0;
    add(arm, "linear", null, "ok", bins.map(bin => 31 + 2 * bin + shift), bins.map(bin => -3 + 3 * bin + shift));
    add(arm, "linear_no_position", null, "ok", bins.map(bin => 33 + bin + shift),
      bins.map(bin => 7 + shift - bin));
    for (const method of native) {
      for (const [index, seed] of seeds.entries()) {
        const missing = index === 1 && (method === "pysr" || method === "aifeynman");
        const status = missing ? (method === "pysr" ? "failed" : "too_complex") : "ok";
        const offset = index + 2 * native.indexOf(method) + shift;
        // Non-ok rows with stale finite arrays still must be excluded.
        add(arm, method, seed, status, bins.map(bin => 31 + offset + 3 * bin),
          bins.map(bin => offset + 2 * bin));
      }
    }
  }
  function recordingSet(recordings, shift) {
    return bins.map(bin => ({
      bin: bin + 1,
      recordings,
      pairs: 1234 + 40 * bin + shift,
      matches: bin * 3 + shift,
      observed: shift + 2 * bin,
      m1: shift + 2 * bin,
      m2: shift + 3 * bin + 0.5,
      tier_crossing_fraction: .2 + .04 * bin,
    }));
  }
  const sets = {first: recordingSet(46, 30), reserved: recordingSet(14, 0)};
  if (allFailed) {
    for (const group of Object.values(sets)) {
      for (const row of group) {
        row.observed = row.m1 = row.m2 = 0;
      }
    }
  }
  return {sets, series};
}

function writeFixture(file, data) {
  fs.writeFileSync(file, [
    '<!doctype html><html lang="en"><meta charset="utf-8">',
    '<meta name="viewport" content="width=device-width, initial-scale=1">',
    '<link rel="stylesheet" href="' + site + 'style.css">',
    '<link rel="stylesheet" href="' + site + 'position.css">',
    '<script defer src="' + site + 'position.js"></script>',
    '<section id="positions" class="wrap">',
    '<p id="static-reading">Static reading path</p><div id="position-viz"></div>',
    '<script>window.views=[];document.addEventListener("position-view",',
    'event=>window.views.push(event.detail));</script>',
    '<script id="position-data" type="application/json">' + JSON.stringify(data) + '</script>',
    '</section></html>',
  ].join("\n"));
}

const trace = (page, method) => page.locator('.pv-trace[data-method="' + method + '"]');
const method = (page, id) => page.locator('.pv-method[data-method="' + id + '"]');
const value = (page, id) => method(page, id).locator(".pv-value").innerText();
const counts = page => page.locator(".pv-counts").innerText();

async function openFixture(browser, file, options) {
  const context = await browser.newContext({offline: true, reducedMotion: "reduce", ...options});
  const page = await context.newPage();
  const errors = [];
  const external = [];
  page.on("pageerror", error => errors.push(error.message));
  await context.route(/^https?:\/\//, async route => {
    external.push(route.request().url());
    await route.abort();
  });
  await page.goto(pathToFileURL(file).href);
  return {context, page, verifyOffline() {
    assert.deepEqual(errors, []);
    assert.deepEqual(external, []);
  }};
}

async function point(page, bin) {
  return page.locator(".pv-plot").evaluate((svg, index) => {
    const hit = svg.querySelector(".pv-hit");
    const start = Number(hit.getAttribute("x")) + 10;
    const length = Number(hit.getAttribute("width")) - 20;
    const y = Number(hit.getAttribute("y")) + 15;
    const point = new DOMPoint(start + length * (index - 1) / 9, y).matrixTransform(svg.getScreenCTM());
    return {x: point.x, y: point.y};
  }, bin);
}

async function verifyLayout(page, width) {
  await page.setViewportSize({width, height: 1000});
  const plot = page.locator(".pv-plot");
  await page.waitForFunction(() => {
    const chart = document.querySelector(".pv-chart");
    return Number(chart.querySelector("svg").getAttribute("width")) === Math.floor(chart.getBoundingClientRect().width);
  });
  const layout = await plot.evaluate(svg => {
    const rect = svg.getBoundingClientRect();
    const labels = [...svg.querySelectorAll("text")].map(label => label.getBoundingClientRect());
    return {
      viewport: document.documentElement.clientWidth,
      document: document.documentElement.scrollWidth,
      left: Math.min(rect.left, ...labels.map(label => label.left)),
      right: Math.max(rect.right, ...labels.map(label => label.right)),
      family: getComputedStyle(svg.querySelector("text")).fontFamily,
    };
  });
  assert.equal(layout.document, layout.viewport, "no horizontal overflow at " + width);
  assert(layout.left >= 0 && layout.right <= layout.viewport, "axis labels contained at " + width);
  assert.match(layout.family, /^Arial,/);
}

async function verifyRangeSpread(page) {
  const range = page.locator(".pv-range");
  const note = page.locator(".pv-range-note");
  const band = page.locator(".pv-range-band");
  const data = fixture();

  function expectedExtrema(arm, solver, set, bin, mode) {
    const observed = data.sets[set][bin].observed;
    const values = seeds.map(seed => {
      const row = data.series.find(entry => entry.arm === arm && entry.method === solver && entry.seed === seed);
      assert.equal(row.status, "ok", "complete fixture profile for " + solver + " seed " + seed);
      const prediction = row[set][bin];
      return mode === "residual" ? observed - prediction : prediction;
    });
    return [Math.min(...values), Math.max(...values)].map(value =>
      value < 0 ? "−" + Math.abs(value).toFixed(2) : value.toFixed(2));
  }

  await page.locator(".pv-arm").selectOption("position");
  await page.locator(".pv-set").selectOption("reserved");
  await page.locator(".pv-mode").selectOption("rate");

  assert.deepEqual(await range.locator("option").evaluateAll(options => options.map(option => option.value)),
    ["off", "pysr", "aifeynman", "operon"]);
  assert.equal(await range.inputValue(), "off", "seed spread is off by default");
  assert.equal(await band.count(), 0, "disabled seed spread has no band");
  assert.equal(await note.innerText(), "", "disabled seed spread has no note");

  await range.selectOption("pysr");
  assert.equal(await band.count(), 0, "incomplete seed spread has no band");
  assert.match(await note.innerText(), /4\/5/, "incomplete seed spread reports the number of valid seeds");
  await method(page, "pysr").getByRole("checkbox").uncheck();
  assert.equal(await band.count(), 0, "hidden solver has no band");
  assert.match(await note.innerText(), /show.*PySR|PySR.*show/i, "hidden solver note explains how to show its line");

  await range.selectOption("operon");
  await method(page, "operon").getByRole("checkbox").check();
  await page.locator(".pv-arm").selectOption("crossings");
  assert.equal(await band.count(), 1, "complete seed spread draws one band");
  assert.equal(await band.evaluate(node => node.tagName.toLowerCase()), "polygon");
  let message = await note.innerText();
  assert.match(message, /Operon/);
  assert.match(message, /5\/5/);
  assert.match(message, /Bin 1/);
  for (const extreme of expectedExtrema("crossings", "operon", "reserved", 0, "rate")) {
    assert(message.includes(extreme), "rate note includes fixture-derived extremum " + extreme);
  }

  await page.locator(".pv-mode").selectOption("residual");
  assert.equal(await band.count(), 1, "complete residual spread draws one band");
  message = await note.innerText();
  assert.match(message, /Operon/);
  assert.match(message, /5\/5/);
  assert.match(message, /Bin 1/);
  for (const extreme of expectedExtrema("crossings", "operon", "reserved", 0, "residual")) {
    assert(message.includes(extreme), "residual note includes observed-minus-predicted fixture extremum " + extreme);
  }

  await range.selectOption("off");
  assert.equal(await band.count(), 0, "turning seed spread off hides the band");
  assert.equal(await note.innerText(), "", "turning seed spread off clears the note");
}

async function run() {
  const temp = fs.mkdtempSync(path.join(os.tmpdir(), "position-widget-"));
  const normal = path.join(temp, "position.html");
  const failed = path.join(temp, "position-failed.html");
  writeFixture(normal, fixture());
  writeFixture(failed, fixture(true));
  let browser;
  try {
    browser = await chromium.launch({executablePath: process.env.URD_BROWSER || undefined});
    const desktop = await openFixture(browser, normal, {viewport: {width: 1440, height: 1000}, reducedMotion: "no-preference"});
    const {page} = desktop;
    await page.locator(".pv-hit").waitFor();
    assert.equal(await page.locator("svg.pv-plot").count(), 1);
    assert.equal(await page.locator(".pv-set").inputValue(), "reserved");
    assert.equal(await value(page, "observed"), "0.00");
    assert.equal(await value(page, "linear"), "−3.00");
    assert.equal(await page.locator(".pv-trace").count(), 5);
    for (const id of ["observed", "linear", "pysr", "aifeynman", "operon"]) {
      assert.equal(await trace(page, id).count(), 1);
    }
    await page.locator(".pv-refs").click();
    assert.equal(await page.locator(".pv-trace").count(), 4);
    assert.equal(await trace(page, "observed").getAttribute("points"), await trace(page, "m1").getAttribute("points"));
    await page.locator(".pv-solvers").click();
    assert.equal(await page.locator(".pv-trace").count(), 5);
    assert.match(await counts(page), /Bin 1 of 10 · 14 recordings · 1,234 pairs · 0 matches · 20% tier crossings/);
    assert.deepEqual(await page.evaluate(() => window.views), [{arm: "position", set: "reserved", seed: 301211}]);

    await page.locator(".pv-all").click();
    assert.equal(await page.locator(".pv-trace").count(), 9);
    const originalBounds = await trace(page, "observed").getAttribute("points");
    await page.locator(".pv-seed").selectOption("301212");
    assert.equal(await page.locator(".pv-trace").count(), 7);
    assert.equal(await value(page, "pysr"), "Unavailable");
    assert.equal(await value(page, "aifeynman"), "Unavailable");
    assert.equal(await value(page, "operon"), "5.00");
    await page.locator(".pv-seed").selectOption("301211");
    assert.equal(await trace(page, "observed").getAttribute("points"), originalBounds);
    assert.equal(await value(page, "pysr"), "0.00");

    await page.locator(".pv-scrub").focus();
    await page.keyboard.press("End");
    assert.equal(await page.locator(".pv-scrub").getAttribute("aria-valuetext"), "Bin 10 of 10");
    assert.match(await counts(page), /Bin 10 of 10 · 14 recordings · 1,594 pairs · 27 matches · 56% tier crossings/);
    assert.equal(await value(page, "observed"), "18.00");
    assert.equal(await value(page, "linear"), "24.00");
    await page.locator(".pv-mode").selectOption("residual");
    assert.equal(await value(page, "linear"), "−6.00");
    assert.equal(await value(page, "linear_no_position"), "+20.00");
    assert.match(await page.locator(".pv-note").innerText(), /Positive values indicate underprediction/);
    await page.locator(".pv-set").selectOption("first");
    assert.match(await counts(page), /46 recordings · 1,624 pairs · 57 matches/);
    assert.equal(await value(page, "linear"), "−1.00");
    await page.locator(".pv-arm").selectOption("crossings");
    assert.equal(await value(page, "linear"), "−12.00");
    assert.deepEqual(await page.evaluate(() => window.views.at(-1)), {arm: "crossings", set: "first", seed: 301211});

    await page.locator(".pv-focus").click();
    assert.equal(await page.locator(".pv-trace").count(), 1);
    await method(page, "operon").getByRole("checkbox").check();
    assert.equal(await page.locator(".pv-trace").count(), 2);
    const fourth = await point(page, 4);
    const seventh = await point(page, 7);
    await page.mouse.move(fourth.x, fourth.y);
    await page.mouse.down();
    await page.mouse.move(seventh.x, seventh.y);
    await page.mouse.up();
    assert.match(await counts(page), /Bin 7 of 10/);
    assert.equal(await page.locator(".pv-scrub").inputValue(), "7");
    assert.equal(await page.locator("#static-reading").isVisible(), true);

    await page.clock.install();
    const play = page.locator(".pv-play");
    await page.clock.runFor(1500);
    assert.equal(await page.locator(".pv-scrub").inputValue(), "7", "no autoplay");
    await play.focus();
    await page.keyboard.press("Enter");
    await page.clock.runFor(1450);
    assert.equal(await page.locator(".pv-scrub").inputValue(), "8");
    assert.equal(await play.innerText(), "Pause bins");
    await page.keyboard.press("Enter");
    await page.clock.runFor(1500);
    assert.equal(await page.locator(".pv-scrub").inputValue(), "8", "pause retains selection");
    await play.click();
    await page.locator(".pv-scrub").focus();
    await page.clock.runFor(1500);
    assert.equal(await page.locator(".pv-scrub").inputValue(), "8", "manual focus pauses playback");
    await page.keyboard.press("Home");
    await play.click();
    await page.clock.runFor(9 * 1450);
    assert.equal(await page.locator(".pv-scrub").inputValue(), "10", "ordered playback reaches final bin");
    assert.equal(await play.innerText(), "Play bins", "playback stops at the end");
    await play.click();
    assert.equal(await page.locator(".pv-scrub").inputValue(), "1");
    await page.locator(".pv-seed").selectOption("301215");
    assert.equal(await play.innerText(), "Play bins", "seed change stops playback");
    await page.emulateMedia({reducedMotion: "reduce"});
    await play.waitFor({state: "hidden"});
    await page.emulateMedia({reducedMotion: "no-preference"});
    await play.waitFor({state: "visible"});

    for (const width of [1440, 1024, 768, 585, 390, 320]) await verifyLayout(page, width);
    await page.locator("#positions").evaluate(node => {node.hidden = true;});
    await page.setViewportSize({width: 480, height: 1000});
    await page.locator("#positions").evaluate(node => {node.hidden = false;});
    await verifyLayout(page, 480);
    await verifyRangeSpread(page);
    desktop.verifyOffline();

    const phone = await openFixture(browser, normal,
      {viewport: {width: 320, height: 900}, isMobile: true, hasTouch: true});
    await phone.page.locator(".pv-hit").waitFor();
    assert.equal(await phone.page.locator(".pv-play").isVisible(), false, "reduced motion keeps manual inspection");
    const third = await point(phone.page, 3);
    await phone.page.touchscreen.tap(third.x, third.y);
    assert.match(await counts(phone.page), /Bin 3 of 10/);
    assert.equal(await value(phone.page, "observed"), "4.00");
    phone.verifyOffline();

    const none = await openFixture(browser, failed);
    await none.page.locator(".pv-all").click();
    assert.equal(await none.page.locator(".pv-trace").count(), 3);
    for (const id of ["mean", "linear", "linear_no_position", ...native]) {
      assert.equal(await value(none.page, id), "Unavailable");
    }
    assert.equal(await value(none.page, "observed"), "0.00");
    assert.doesNotMatch(await trace(none.page, "observed").getAttribute("points"), /NaN|Infinity/);
    await none.page.locator(".pv-mode").selectOption("residual");
    assert.doesNotMatch(await trace(none.page, "observed").getAttribute("points"), /NaN|Infinity/);
    none.verifyOffline();

    const staticPage = await openFixture(browser, normal, {javaScriptEnabled: false});
    assert.equal(await staticPage.page.locator("#static-reading").isVisible(), true);
    assert.equal(await staticPage.page.locator(".pv-plot").count(), 0);
    staticPage.verifyOffline();

    console.log("Position widget synthetic offline checks passed.");
  } finally {
    if (browser) await browser.close();
    fs.unlinkSync(normal);
    fs.unlinkSync(failed);
    fs.rmdirSync(temp);
  }
}

run().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
