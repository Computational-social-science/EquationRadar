(() => {
  "use strict";

  // The example is fully usable through CSS alone. Only the path of the swap is animated.
  const swap = document.getElementById("z-swap");
  const letters = document.querySelector("#z-demo-output .z-cells");
  if (swap && letters && typeof letters.animate === "function") {
    const motion = window.matchMedia("(prefers-reduced-motion: reduce)");
    const tiles = [letters.children[3], letters.children[5]];
    function stopMotion() {
      for (const tile of tiles) tile.getAnimations().forEach(animation => animation.cancel());
      letters.classList.remove("is-moving");
    }
    motion.addEventListener("change", stopMotion);
    swap.addEventListener("change", () => {
      stopMotion();
      if (motion.matches) return;
      letters.classList.add("is-moving");
      for (const [i, tile] of tiles.entries()) {
        const sign = i ? -1 : 1;
        const origin = swap.checked ? 0 : sign * 200;
        const destination = swap.checked ? sign * 200 : 0;
        const animation = tile.animate([
          {transform: `translateX(${origin}%)`},
          {transform: `translate(${origin * .88 + destination * .12}%, ${sign * 80}%) scale(.74)`},
          {transform: `translate(${sign * 100}%, ${sign * 92}%) scale(.74)`},
          {transform: `translate(${destination * .88 + origin * .12}%, ${sign * 80}%) scale(.74)`},
          {transform: `translateX(${destination}%)`},
        ], {duration: 440, easing: "ease-in-out"});
        if (!i) animation.onfinish = () => letters.classList.remove("is-moving");
      }
    });
  }

  const figure = document.querySelector("#word-order figure");
  if (!figure) return;

  const sets = {
    first: figure.querySelector("#z-a"),
    reserved: figure.querySelector("#z-b"),
  };
  const rules = {
    tier: figure.querySelector("#z-tier"),
    segment: figure.querySelector("#z-segment"),
  };
  const anchor = "#word-order";
  const fragment = /^#word-order\/(first|reserved)\/(tier|segment)$/;

  function restoreSelection() {
    const hash = window.location.hash;
    if (hash && hash !== anchor && !hash.startsWith(anchor + "/")) return;

    const match = fragment.exec(hash);
    const [, set, rule] = match || ["", "reserved", "tier"];
    sets[set].checked = true;
    rules[rule].checked = true;
  }

  figure.addEventListener("change", ({ target }) => {
    if (![...Object.values(sets), ...Object.values(rules)].includes(target)) return;

    const set = sets.first.checked ? "first" : "reserved";
    const rule = rules.segment.checked ? "segment" : "tier";
    const hash = `${anchor}/${set}/${rule}`;
    if (window.location.hash !== hash) window.history.pushState(null, "", hash);
  });

  window.addEventListener("popstate", restoreSelection);
  window.addEventListener("hashchange", restoreSelection);
  restoreSelection();
  if (fragment.test(window.location.hash)) {
    window.requestAnimationFrame(() => {
      if (fragment.test(window.location.hash)) {
        document.getElementById("word-order").scrollIntoView({ behavior: "instant" });
      }
    });
  }
})();

// A finite counterexample, fully separate from the recordings and the six-letter swap.
(() => {
  "use strict";

  const root = document.getElementById("z-placement");
  if (!root) return;
  function showPlacement() {
    if (window.location.hash === "#z-placement") root.open = true;
  }
  window.addEventListener("hashchange", showPlacement);
  showPlacement();
  const original = [..."ABAAAABBABABB"];
  const codes = "3411114222212";
  const runs = [{start: 2, code: "1"}, {start: 7, code: "2"}];
  const withBreak = (run, index, p) => run === 0 ? index !== (p + 2) % 3 : index === Math.floor(p / 3);
  const el = id => root.querySelector("#zb-" + id);
  const signed = x => (x > 0 ? "+" : x < 0 ? "−" : "") + Math.abs(x).toFixed(2);
  let choice = 0;
  let alternate = false;

  // Enumerate the five choices for code 1's B and the ten pairs of A slots for code 2.
  const count = Array(12).fill(0);
  let orders = 0;
  for (const b of [2, 3, 4, 5, 11]) {
    const free = [7, 8, 9, 10, 12];
    for (const a of free) for (const d of free) {
      if (d <= a) continue;
      const words = [...codes].map((code, k) => {
        if (code === "1") return k === b ? "B" : "A";
        if (code === "2") return k === a || k === d ? "A" : "B";
        return original[k];
      });
      for (let k = 0; k < count.length; k++) count[k] += Number(words[k] === words[k + 1]);
      orders++;
    }
  }

  function drawRun(words, run, num) {
    const line = document.createElement("div");
    const label = document.createElement("span");
    label.textContent = "Code " + run.code;
    const values = document.createElement("span");
    values.className = "zb-letters";
    values.setAttribute("role", "img");
    const spoken = [];
    for (let k = 0; k < 4; k++) {
      const letter = document.createElement("b");
      letter.textContent = words[run.start + k];
      spoken.push(letter.textContent);
      if (k < 3 && withBreak(num, k, choice)) {
        letter.className = "zb-end";
        spoken.push("break");
      }
      values.append(letter);
    }
    values.setAttribute("aria-label", spoken.join(" "));
    line.append(label, values);
    return line;
  }

  function update() {
    const words = original.slice();
    if (alternate) [words[5], words[11]] = [words[11], words[5]];
    el("order").textContent = words.join("");
    el("swap").setAttribute("aria-pressed", String(alternate));
    el("runs").replaceChildren(...runs.map((r, k) => drawRun(words, r, k)));
    const statistics = Array.from({length: 9}, (_, p) => {
      let excess = 0;
      runs.forEach((run, i) => {
        for (let j = 0; j < 3; j++) {
          const k = run.start + j;
          if (withBreak(i, j, p)) excess += orders * Number(words[k] === words[k + 1]) - count[k];
        }
      });
      return excess;
    });
    const current = statistics[choice];
    const deviation = (9 * current - statistics.reduce((a, b) => a + b, 0)) / (9 * orders);
    el("readout").textContent = (alternate ? "Swapped" : "Original") +
      " · Placement " + (choice + 1) + " of 9 · Same-code crossing excess " + signed(current / orders) +
      " repeats · Difference from the nine-placement mean " + signed(deviation) + " repeats.";
  }

  el("swap").addEventListener("click", () => { alternate = !alternate; update(); });
  el("move").addEventListener("click", () => { choice = (choice + 1) % 9; update(); });
  update();
  el("demo").hidden = false;
})();
