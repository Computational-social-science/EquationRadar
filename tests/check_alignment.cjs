/* Offline acceptance of the AMI comparison, including the released files. */
"use strict";
const {strict: assert} = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");
const {pathToFileURL} = require("node:url");
const {chromium} = require(process.env.PLAYWRIGHT_MODULE || "playwright");
const root = path.join(__dirname, "..");
const home = pathToFileURL(path.join(root, "index.html")).href;
const file = name => fs.readFileSync(path.join(root, name), "utf8");
const report = JSON.parse(file("data/phase1/alignment.json"));
const format = x => (x > 0 ? "+" : "") + x.toFixed(2).replace("-", "−");
const csv = file("data/phase1/alignment-offsets.csv").trim().split("\n").slice(1);
assert.equal(csv.length, 7);
assert(file("index.html").includes(file("assets/ami-alignment.svg").trim()));
for (const [i, row] of csv.entries()) {
  assert.deepEqual(row.split(",").map(Number),
    [i-3, report.natural.word.offsets[i], report.scenario.word.offsets[i]]);
}

async function check(browser, width, js) {
  const page = await browser.newPage({viewport: {width, height: 900}, offline: true,
    javaScriptEnabled: js, reducedMotion: "reduce"});
  const problems = [];
  page.on("pageerror", e => problems.push(e.message));
  page.on("request", r => { if (!r.url().startsWith("file:")) problems.push(r.url()); });
  await page.goto(home + "#alignment");
  const section = page.locator("#alignment");
  assert.equal(await section.count(), 1);
  const scope = await section.innerText();
  for (const claim of ["7/8", "6/8", "23/28", "+176.23", "+63.82"]) assert(scope.includes(claim));
  if (js) {
    for (let i = 0; i < 7; i++) {
      await page.locator("#al-offsets button").nth(i).click();
      const output = await page.locator("#al-read").innerText();
      for (const k of ["natural", "scenario"]) assert(output.includes(format(report[k].word.offsets[i])));
      assert.equal(await page.locator('#al-offsets [aria-pressed="true"]').count(), 1);
    }
    await page.locator("#al-views button").nth(1).click();
    const mc = JSON.parse(file("data/phase1/conditional.json"));
    for (let i = 0; i < 7; i++) {
      await page.locator("#al-offsets button").nth(i).click();
      const output = await page.locator("#al-read").innerText();
      for (const m of ["audio", "delayed"]) assert(output.includes(format(mc.natural[m].all.observed[i])));
    }
    assert.equal(await page.locator("#al-export").getAttribute("href"), "assets/ami-sound.svg");
    await page.locator('a[href="#calibration"]').click();
    const dataRows = page.locator("#calibration tbody tr");
    assert.equal(await dataRows.count(), 6);
    const panels = [mc.natural.transcript, mc.scenario.transcript, mc.natural.audio,
                    mc.natural.short, mc.natural.long, mc.natural.delayed];
    for (const [i, panel] of panels.entries()) {
      const values = await dataRows.nth(i).locator("td").allTextContents();
      const expected = [panel.all, panel.clean].flatMap(a => [format(a.observed[3]),
        a.max7.exceedances.toLocaleString("en-US"), a.max7.p.toFixed(4)]);
      assert.deepEqual(values, expected);
    }
    await page.locator('a[href="#peak-study"]').click();
    assert.equal(await page.locator("#peak-study tbody tr").count(), 9);
    assert.match(await page.locator("#peak-study").innerText(), /0\.012170/);
    await page.locator("#al-views button").first().click();
    await page.locator("#al-play").click();
    await page.waitForFunction(() => document.querySelectorAll("#al-offsets button")[1].getAttribute("aria-pressed") === "true");
    await page.locator("#al-play").click();
    assert.equal(await page.locator("#al-play").innerText(), "Play");
    await page.locator('a[href="#al-checks"]').click();
  } else {
    assert.equal(await page.locator(".al-explore").isVisible(), false);
    await page.locator("#al-checks summary").click();
  }
  assert(await page.locator("#al-checks table").isVisible());
  const rows = page.locator("#al-checks tbody tr");
  assert.equal(await rows.count(), 6);
  for (const [i,key] of ["word","omit_issues","reverse_tie","casefold","segment","isolated"].entries()) {
    for (const [j,kind] of ["natural","scenario"].entries()) {
      const panel = report[kind];
      const m = key === "isolated" ? panel.word.isolated : panel[key].primary;
      const cell = await rows.nth(i).locator("td").nth(j).innerText();
      assert(cell.includes(format(m.median)) && cell.includes(m.positive + "/" + m.n));
    }
  }
  assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth+1));
  for (const view of js ? [0, 1] : [0]) {
    if (js) await page.locator("#al-views button").nth(view).click();
    assert(await page.locator(".al-plot:visible svg").evaluate(svg => {
      const b = svg.getBoundingClientRect();
      return [...svg.querySelectorAll("text")].every(t => {
        const r = t.getBoundingClientRect();
        return r.left >= b.left - 1 && r.right <= b.right + 1;
      });
    }));
  }
  assert.deepEqual(problems, []);
  await page.close();
}

(async () => {
  const browser = await chromium.launch({headless:true, executablePath: process.env.URD_BROWSER});
  try {
    for (const width of [320,390,768,1024,1440]) await check(browser, width, true);
    await check(browser, 390, false);
    console.log("AMI figure, 7 shifts, 6 checks, offline controls and fallback passed.");
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exitCode = 1; });
