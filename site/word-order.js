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
