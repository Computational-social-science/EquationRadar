(() => {
  const controls = document.querySelector(".al-explore");
  const marks = [...document.querySelectorAll("#al-offsets button")];
  const read = document.getElementById("al-read");
  const play = document.getElementById("al-play");
  const choices = [...document.querySelectorAll("#al-views button")];
  const plots = [...document.querySelectorAll(".al-plot")];
  const audio = JSON.parse(document.getElementById("al-data").textContent);
  const cursors = plots.map(plot => plot.querySelector("svg g rect"));
  cursors.forEach(c => c.classList.add("cursor"));
  const tabs = document.getElementById("joint-tabs");
  function setupViews(container, selector) {
    const charts = [...document.querySelectorAll(selector)];
    const options = [...container.querySelectorAll("button")];
    options.forEach((button,i) => button.addEventListener("click", () => {
      options.forEach((item,j) => item.setAttribute("aria-pressed", String(i === j)));
      charts.forEach((chart,j) => { chart.hidden = i !== j; });
    }));
    container.hidden = false;
  }
  setupViews(tabs, ".joint-plot");
  setupViews(document.getElementById("ct-tabs"), ".ct-plot");
  const disclosures = ["al-checks", "calibration", "peak-study", "joint-tests", "headsets", "transfer-tests", "transfer-meetings"];
  let timer = null, selected = 3, mode = 0;
  function show(i) {
    selected = i;
    const button = marks[i];
    marks.forEach((b, j) => b.setAttribute("aria-pressed", String(i === j)));
    cursors.forEach(c => { c.style.transform = "translateX(" + (80 * (i - 3)) + "px)"; });
    const label = document.createElement("span");
    label.textContent = i === 3 ? "Observed position" : "Shift " + button.textContent;
    read.replaceChildren(label);
    const series = mode ? [["Resumption", audio[0][i]], ["1 s later", audio[1][i]]]
                        : [["Natural", button.dataset.natural], ["Design", button.dataset.task]];
    for (const [name, value] of series) {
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
  function switchView(i) {
    stop();
    mode = i;
    choices.forEach((b, j) => b.setAttribute("aria-pressed", String(i === j)));
    plots.forEach((p, j) => { p.hidden = i !== j; });
    document.getElementById("al-export").href = mode ? "assets/ami-sound.svg" : "assets/ami-alignment.svg";
    show(selected);
  }
  choices.forEach((b,i) => b.addEventListener("click", () => switchView(i)));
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
  function selectHash() {
    const target = location.hash;
    if (target === "#sound" || target === "#alignment") switchView(Number(target === "#sound"));
    if (disclosures.includes(target.slice(1))) document.querySelector(target).open = true;
  }
  for (const id of disclosures) {
    document.querySelectorAll('a[href="#' + id + '"]').forEach(a => {
      a.addEventListener("click", () => { document.getElementById(id).open = true; });
    });
  }
  window.addEventListener("hashchange", selectHash);
  document.getElementById("al-views").hidden = false;
  controls.hidden = false;
  switchView(1);
  selectHash();
})();
