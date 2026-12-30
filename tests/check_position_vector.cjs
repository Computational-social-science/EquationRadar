"use strict";

const assert = require("node:assert/strict");
const path = require("node:path");
const {pathToFileURL} = require("node:url");

const svgFile = path.join(__dirname, "..", "assets", "speech-position.svg");
const tolerance = 0.3;

function inspectGeometry(svg) {
  const tolerance = 0.3;
  const view = svg.viewBox.baseVal;
  const texts = [...svg.querySelectorAll("text")].map((node, index) => ({
    node, index, box: node.getBBox(), text: node.textContent.trim(),
  }));
  const markers = ["panel-c", "panel-d"].flatMap(id => {
    const panel = svg.querySelector("#" + id);
    return [...panel.children]
      .filter(node => ["circle", "rect"].includes(node.localName))
      .map((node, index) => {
        const box = node.getBBox();
        const stroke = Number.parseFloat(getComputedStyle(node).strokeWidth) || 0;
        const pad = stroke / 2;
        return {panel: id, index, node, box: {
          x: box.x - pad, y: box.y - pad, width: box.width + stroke, height: box.height + stroke,
        }};
      });
  });
  const outside = texts.filter(({box}) => box.x < view.x - tolerance || box.y < view.y - tolerance ||
    box.x + box.width > view.x + view.width + tolerance ||
    box.y + box.height > view.y + view.height + tolerance);
  const overlaps = [];
  const intersects = (a, b) => Math.min(a.x + a.width, b.x + b.width) - Math.max(a.x, b.x) > tolerance &&
    Math.min(a.y + a.height, b.y + b.height) - Math.max(a.y, b.y) > tolerance;
  for (let i = 0; i < texts.length; i++) {
    for (let j = i + 1; j < texts.length; j++) {
      if (intersects(texts[i].box, texts[j].box)) overlaps.push([texts[i], texts[j]]);
    }
  }
  const markerOverlaps = markers.flatMap(marker => texts
    .filter(text => intersects(marker.box, text.box))
    .map(text => ({marker, text})));
  return {
    outside: outside.map(({index, text, box}) => ({index, text, box})),
    overlaps: overlaps.map(([a, b]) => [a.index, b.index, a.text, b.text]),
    markerOverlaps: markerOverlaps.map(({marker, text}) => [marker.panel, marker.index, text.index]),
    markers: markers.map(({panel, index}) => ({panel, index})),
  };
}

async function run() {
  const {chromium} = require(process.env.PLAYWRIGHT_MODULE || "playwright");
  const browser = await chromium.launch({executablePath: process.env.URD_BROWSER || undefined});
  try {
    const context = await browser.newContext({offline: true, serviceWorkers: "block"});
    await context.route(/^https?:\/\//, route => route.abort());
    const page = await context.newPage();
    await page.goto(pathToFileURL(svgFile).href);
    const root = page.locator("svg");
    assert.equal(await root.count(), 1, "one SVG root");
    const result = await root.evaluate(inspectGeometry);
    assert.deepEqual(result.outside, [],
      "text boxes stay inside the SVG viewBox");
    assert.deepEqual(result.overlaps, [],
      "text boxes do not overlap");
    assert.equal(result.markers.length, 4, "two header markers in each error panel");
    assert.deepEqual(result.markerOverlaps, [],
      "panel c/d header markers do not overlap text");

    const original = await root.evaluate(svg => {
      const marker = svg.querySelector("#panel-c > circle");
      const saved = {cx: marker.getAttribute("cx"), cy: marker.getAttribute("cy")};
      const text = svg.querySelector("#panel-c > text").getBBox();
      marker.setAttribute("cx", String(text.x + text.width / 2));
      marker.setAttribute("cy", String(text.y + text.height / 2));
      return saved;
    });
    try {
      const probe = await root.evaluate(inspectGeometry);
      assert(probe.markerOverlaps.some(([panel]) => panel === "panel-c"),
        "the same geometry checker detects a temporary marker/text collision");
    } finally {
      await root.evaluate((svg, saved) => {
        const marker = svg.querySelector("#panel-c > circle");
        marker.setAttribute("cx", saved.cx);
        marker.setAttribute("cy", saved.cy);
      }, original);
    }
    console.log("Position SVG geometry checks passed (including the temporary collision probe).");
  } finally {
    await browser.close();
  }
}

run().catch(error => {
  console.error(error);
  process.exitCode = 1;
});
