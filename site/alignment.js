(() => {
  const controls = document.querySelector(".al-explore");
  const marks = [...document.querySelectorAll("#al-offsets button")];
  const read = document.getElementById("al-read");
  const play = document.getElementById("al-play");
  const cursor = document.querySelector(".al-plot svg g rect");
  cursor.classList.add("cursor");
  let timer = null;
  function show(i) {
    const button = marks[i];
    marks.forEach((b, j) => b.setAttribute("aria-pressed", String(i === j)));
    cursor.style.transform = "translateX(" + (80 * (i - 3)) + "px)";
    const label = document.createElement("span");
    label.textContent = i === 3 ? "Observed break" : "Shift " + button.textContent;
    read.replaceChildren(label);
    for (const [name, value] of [["Natural", button.dataset.natural], ["Design", button.dataset.task]]) {
      const result = document.createElement("b");
      result.textContent = name + " " + value;
      read.append(result);
    }
  }
  function stop() {
    clearInterval(timer);
    timer = null;
    play.textContent = "Play";
  }
  marks.forEach((b, i) => b.addEventListener("click", () => { stop(); show(i); }));
  play.addEventListener("click", () => {
    if (timer !== null) { stop(); return; }
    let i = 0;
    show(i);
    play.textContent = "Pause";
    timer = setInterval(() => {
      if (++i < marks.length) show(i);
      else { stop(); show(3); }
    }, 950);
  });
  document.addEventListener("visibilitychange", () => { if (document.hidden) stop(); });
  const checks = document.getElementById("al-checks");
  const reveal = () => { checks.open = true; };
  document.querySelector('a[href="#al-checks"]').addEventListener("click", reveal);
  if (location.hash === "#al-checks") reveal();
  show(3);
  controls.hidden = false;
})();
