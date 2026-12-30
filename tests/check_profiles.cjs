/* Run with node tests/check_profiles.cjs [--write-snapshot] [standalone-report.html ...]. */
"use strict";

const {strict: assert} = require("node:assert");
const path = require("node:path");
const fs = require("node:fs");
const {pathToFileURL} = require("node:url");
const {chromium} = require(process.env.PLAYWRIGHT_MODULE || "playwright");

const options = process.argv.slice(2);
const snapshot = path.join(__dirname, "..", "assets", "chwirut1-profiles.svg");
const pages = [path.join(__dirname, "..", "index.html"), ...options.filter(item => item !== "--write-snapshot")].map(
  file => pathToFileURL(path.resolve(file)).href
);

async function download(page, id, extension) {
  const pending = page.waitForEvent("download");
  await page.locator(id).click();
  const file = await pending;
  assert.ok(file.suggestedFilename().endsWith(extension));
  const stream = await file.createReadStream();
  const chunks = [];
  for await (const chunk of stream) chunks.push(chunk);
  return Buffer.concat(chunks).toString("utf8");
}

async function exercise(browser, url, width) {
  const page = await browser.newPage({
    viewport: {width, height: 900}, offline: true, reducedMotion: "reduce", hasTouch: width <= 390,
  });
  page.setDefaultTimeout(7000);
  const errors = [];
  page.on("pageerror", error => errors.push(error.message));
  page.on("console", message => {
    if (message.type() === "error") errors.push(message.text());
  });
  page.on("request", req => {
    if (/^https?:/.test(req.url())) errors.push(req.url());
  });

  try {
    await page.goto(url);
    const q = selector => page.locator(selector);
    const {datasets} = await q("#profile-data").evaluate(element => JSON.parse(element.textContent));
    assert.ok(datasets.length, "at least one frozen profile dataset");
    assert.equal(await q("#rp-body").isVisible(), true);
    assert.equal(await q("#rp-radars figure").count(), 3);
    const defaultDataset = datasets.find(dataset => dataset.kind === "Observed") || datasets[0];
    assert.equal(await q("#rp-dataset-title").textContent(), defaultDataset.title);
    if (width === 1440 && url === pages[0]) {
      assert.equal(defaultDataset.id, "chwirut1");
      const svg = await download(page, "#rp-svg-export", ".svg");
      assert.ok(svg.includes("12/17 groups within tolerance") && svg.includes("NMSE  0.027404"));
      assert.ok(svg.includes("Operon · route") && svg.includes("NMSE  0.028723"));
      assert.ok(!/<script|<foreignObject|\son\w+=/i.test(svg));
      const content = svg.trim() + "\n";
      if (options.includes("--write-snapshot")) fs.writeFileSync(snapshot, content, "utf8");
      const saved = fs.readFileSync(snapshot, "utf8").replaceAll("\r\n", "\n");
      assert.ok(saved === content, "README visual is out of date. Re-export the reviewed Chwirut1 profiles.");
    }

    for (const [index, dataset] of datasets.entries()) {
      if (datasets.length > 1) {
        const tab = q("#rp-datasets button").nth(index);
        if (width <= 390) await tab.tap();
        else await tab.click();
      }
      assert.equal(await q("#rp-kind").textContent(), dataset.kind);
      assert.equal(await q("#rp-dataset-title").textContent(), dataset.title);
      assert.equal(await q("#rp-formula").isVisible(), Boolean(dataset.method && dataset.formula));
      if (dataset.method && dataset.formula) {
        assert.equal(await q("#rp-equation").textContent(), dataset.formula);
        assert.equal(await q("#rp-equation *").count(), 0, "formula must render as text");
      }
      const summary = await q("#rp-summary").textContent();
      assert.match(summary, /Group-balanced holdout RMSE/);
      if (dataset.holdout?.within_10pct != null) {
        assert.ok(summary.includes(dataset.holdout.within_10pct + "/" + dataset.holdout.rows + " within 10%"));
      }
      if (await q("#observed-fit").count()) {
        const isMeasured = dataset.id === "chwirut1";
        assert.equal(await q("#observed-fit").isVisible(), isMeasured);
        assert.equal(await q("#rp-insight").textContent(), dataset.interpretation);
        if (isMeasured) {
          assert.ok(summary.includes("16/34 within 10%"));
          assert.ok(summary.includes("0/34 within 1%"));
          assert.ok(summary.includes("5 equal-weight groups"));
          assert.ok(summary.includes("1.065"));
          await q("#observed-fit summary").click();
          assert.equal(await q("#observed-fit svg").isVisible(), true);
          assert.match(await q("#response-desc").textContent(), /34 measurements/);
          assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), true);
          await q("#observed-fit summary").click();
        } else {
          assert.match(summary, /PySR and AI Feynman 2.0|AI Feynman 2.0 and PySR/);
          assert.ok(summary.includes("17/17 within 1%"));
          assert.match(await q("#rp-score-table tbody tr[data-method=operon]").textContent(), /2\.23e-14/);
        }
      }
      if (dataset.run_status === "refit_failed") assert.match(summary, /did not produce a refitted equation/);
      if (dataset.run_status === "holdout_failed") assert.match(summary, /did not return a holdout score/);
      assert.equal(await q("#rp-score-table tbody tr").count(), dataset.methods.length);
      const legends = q("#rp-radars .rp-methods button");
      assert.equal(await legends.count(), dataset.methods.length);
      const routed = dataset.methods.find(method => method.id === dataset.method);
      const expectedDefault = dataset.methods.find(method => method.id === dataset.best_predictor) || routed || dataset.methods[0];
      assert.equal(await q("#rp-focus-title").textContent(), expectedDefault?.label || "No method available");

      for (const method of dataset.methods) {
        // Limit scroll work on narrow viewports while covering every plotted record.
        const plotStats = await q("#rp-radars").evaluate((element, id) => {
          const group = [...element.querySelectorAll("svg g[data-method]")].find(g => g.dataset.method === id);
          return group && {
            polygon: Boolean(group.querySelector("polygon:not([data-axis])")),
            axes: [...group.querySelectorAll("[data-axis]")].map(marker => Number(marker.dataset.axis)),
          };
        }, method.id);
        assert.ok(plotStats, "radar series for " + method.id);
        assert.deepEqual(plotStats.axes, [...method.axes.keys()].filter(i => Number.isFinite(method.axes[i])));
        assert.equal(plotStats.polygon, method.axes.every(Number.isFinite), "no filled shape for missing scores");
      }

      const comparator = dataset.methods.find(method => method.id !== dataset.method && method.errors.length) ||
        dataset.methods.find(method => method.id !== dataset.method) || expectedDefault;
      if (comparator) {
        const button = q('#rp-radars .rp-methods button[data-method="' + comparator.id + '"]');
        await button.focus();
        await page.keyboard.press("Enter");
        assert.equal(await button.getAttribute("aria-pressed"), "true");
        assert.equal(await button.evaluate(element => element === document.activeElement), true);
        assert.equal(await q("#rp-focus-title").textContent(), comparator.label);
        const compared = [routed, routed?.id === comparator.id ? null : comparator].filter(m => m?.errors.length);
        assert.equal(await q("#rp-curve path[data-method]").count(), compared.length);
        for (const method of compared) {
          const step = q('#rp-curve path[data-method="' + method.id + '"]');
          assert.equal(Number(await step.getAttribute("data-groups")), method.errors.length);
          const errorsInRange = method.errors.filter(error => error <= 1);
          assert.equal(Number(await step.getAttribute("data-within-one")), errorsInRange.length);
          assert.equal((await step.getAttribute("d")).split("V").length - 1, new Set(errorsInRange).size);
        }
        if (compared.length) {
          await q("#rp-tolerance").focus();
          await page.keyboard.press("End");
          assert.equal(await q("#rp-tolerance-value").textContent(), "1.00");
          const result = await q("#rp-tolerance-readout").textContent();
          for (const method of compared) {
            const count = method.errors.filter(error => error <= 1).length;
            assert.ok(result.includes(method.label + " " + count + "/" + method.errors.length));
          }
        }
      }
      const missing = dataset.methods.find(method => method.id !== dataset.method && !method.errors.length);
      if (missing && missing.id !== comparator?.id) {
        const missingButton = q('#rp-radars .rp-methods button[data-method="' + missing.id + '"]');
        if (width <= 390) await missingButton.tap();
        else await missingButton.click();
        assert.equal(await q("#rp-focus-title").textContent(), missing.label);
        assert.match(await q("#rp-curve-legend").textContent(), /no group errors/);
        assert.equal(await q('#rp-curve path[data-method="' + missing.id + '"]').count(), 0);
        if (routed?.errors.length) assert.equal(await q('#rp-curve path[data-method="' + routed.id + '"]').count(), 1);
        if (comparator) {
          await q('#rp-radars .rp-methods button[data-method="' + comparator.id + '"]').click();
          assert.equal(await q("#rp-focus-title").textContent(), comparator.label);
        }
      }
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), true);
    }

    await q("#rp-scores summary").click();
    assert.equal(await q("#rp-score-table").isVisible(), true);
    const panelPositions = await q("#rp-radars .rp-radar").evaluateAll(els => els.map(el => el.getBoundingClientRect().top));
    assert.equal(new Set(panelPositions).size, width <= 680 ? 3 : 1);
    if (width === 1440) {
      const svg = await download(page, "#rp-svg-export", ".svg");
      const parsed = await page.evaluate(markup => {
        const documentSvg = new DOMParser().parseFromString(markup, "image/svg+xml");
        return {error: Boolean(documentSvg.querySelector("parsererror")), charts: documentSvg.querySelectorAll("svg > svg[role='img']").length};
      }, svg);
      assert.equal(parsed.error, false);
      assert.ok(parsed.charts >= 3);
      if (datasets.at(-1).methods.some(method => method.errors.length) &&
          await q("#rp-curve svg").isVisible()) {
        assert.ok(svg.includes("Validation design") && svg.includes("NMSE limit"));
      }
      const csv = await download(page, "#rp-csv-export", ".csv");
      assert.ok(csv.includes('"nmse","descriptive_se","Fit AUC"'));
      assert.equal(csv.trimEnd().split("\r\n").length, datasets.at(-1).methods.length + 1);
    }
    assert.deepEqual(errors, []);
    console.log("Checked profiles", new URL(url).pathname, width, datasets.length, "datasets");
  } finally {
    await page.close();
  }
}

async function main() {
  const browser = await chromium.launch({
    headless: true, executablePath: process.env.EQUATIONRADAR_BROWSER || process.env.URD_BROWSER || undefined,
  });
  try {
    for (const url of pages) {
      for (const width of [1440, 900, 768, 390, 320]) await exercise(browser, url, width);
    }
  } finally {
    await browser.close();
  }
}

main().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
