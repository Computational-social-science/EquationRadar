/* Offline desktop and narrow-screen acceptance of the human word-order figure. */
"use strict";
const {strict: assert} = require("node:assert");
const {chromium} = require(process.env.PLAYWRIGHT_MODULE || "playwright");
const path = require("node:path");
const {pathToFileURL} = require("node:url");
const data = require("../data/phase1/speech.json");
const url = pathToFileURL(path.join(__dirname, "..", "index.html")).href + "#word-order";
const keys = ["within_unit", "across_units_same_speaker", "across_speakers"];
const signed = x => (x < 0 ? "−" : "+") + Math.abs(x).toFixed(2);

async function check(browser, width, js) {
  const ctx = await browser.newContext({
    viewport: {width, height: 1200}, javaScriptEnabled: js, offline: true,
    hasTouch: width <= 420, reducedMotion: "reduce",
  });
  const page = await ctx.newPage();
  const errors = [];
  page.on("pageerror", err => errors.push(err.message));
  page.on("request", req => {if (/^https?:/.test(req.url())) errors.push(req.url());});
  await page.goto(url);
  const section = page.locator("#word-order");
  assert.equal(await section.count(), 1);
  assert.equal(await page.locator("#z-b").isChecked(), true);
  for (const [key, id] of [["reserved","b"], ["first","a"]]) {
    if (key === "first") {
      if (width <= 420) {
        await section.locator('label[for="z-a"]').tap();
      } else {
        await page.locator("#z-b").focus();
        await page.keyboard.press("ArrowLeft");
      }
    }
    const current = section.locator(".z-plot:visible");
    assert.equal(await current.count(), 1);
    assert.equal(await current.getAttribute("id"), "z-" + key);
    assert.equal(await page.locator("#z-" + id).isChecked(), true);
    const ref = data.sets[key], one = ref.lags["1"];
    const expected = [...keys.map(key => ref.lag_one_partitions[key]), one];
    const values = await current.locator(".z-row strong").allTextContents();
    assert.deepEqual(values, expected.map(row =>
      signed((row.observed_count - row.m1_expected_count) * 10000 / one.opportunities)));
    const interval = await current.locator(".z-interval b").innerText();
    assert.equal(interval, one.bootstrap_interval_per_10000.map(signed).join(" to "));
    const audit = await section.evaluate(root => {
      const nodes = [...root.querySelectorAll("a,label,.z-row,.z-axis,.z-track,small,strong")];
      const clipped = nodes.filter(n => {
        const r = n.getBoundingClientRect();
        return r.width && (r.right > innerWidth + 1 || r.left < -1 || n.scrollWidth > n.clientWidth + 2 && n.clientWidth);
      }).map(n => n.className + " " + n.innerText);
      return {clipped, overflow: document.documentElement.scrollWidth > innerWidth + 1};
    });
    assert.deepEqual(audit, {clipped: [], overflow: false}, width + "px " + key + JSON.stringify(audit));
    if (process.env.SPEECH_PREVIEW && js && key === "reserved" && [1440,390].includes(width)) {
      await section.screenshot({path: path.join(process.env.SPEECH_PREVIEW, "speech-" + width + ".png")});
    }
  }
  assert.deepEqual(errors, []);
  await ctx.close();
}

(async () => {
  const browser = await chromium.launch({headless: true, executablePath: process.env.URD_BROWSER || undefined});
  try {
    for (const w of [1440, 1024, 860, 768, 390, 320]) await check(browser, w, true);
    for (const w of [1440, 320]) await check(browser, w, false);
    console.log("Eight offline speech views passed, including touch, keyboard and disabled JavaScript.");
  } finally {
    await browser.close();
  }
})().catch(error => {console.error(error); process.exitCode = 1;});
