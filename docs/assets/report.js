"use strict";

const byId = (name) => document.getElementById(name);
const choice = byId("choice");
const divider = byId("divider");
const trace = byId("trace-choice");
const hint = byId("hint");
const normalHint = hint.textContent;
let request = 0;
let previous = 0;

function setDivider() {
  const amount = Number(divider.value) / 10;
  byId("frame").style.setProperty("--cut", amount + "%");
  divider.setAttribute("aria-valuetext", amount + "% left");
}

async function switchPair() {
  const ticket = ++request;
  const option = choice.selectedOptions[0];
  const pair = option.dataset;
  const files = [pair.a, pair.b].map((id) => "images/" + id + ".webp");
  const buffers = files.map((src) => {
    const image = new Image();
    image.src = src;
    return image;
  });
  hint.textContent = "Loading both 1440p captures…";
  byId("frame").setAttribute("aria-busy", "true");
  try {
    await Promise.all(buffers.map((image) => image.decode()));
    if (ticket !== request) return;
    if (buffers.some((img) => img.naturalWidth !== 2560 || img.naturalHeight !== 1440)) {
      throw new Error("Invalid image size");
    }
    for (const [index, key, label] of [[0, "a", pair.left], [1, "b", pair.right]]) {
      byId(key).src = files[index];
      byId(key).alt = option.textContent + " · " + label;
      byId("link" + key).href = files[index];
    }
    byId("left").textContent = pair.left;
    byId("right").textContent = pair.right;
    byId("note").textContent = pair.note;
    previous = choice.selectedIndex;
    divider.value = 500;
    setDivider();
    hint.textContent = normalHint;
  } catch {
    if (ticket !== request) return;
    choice.selectedIndex = previous;
    hint.textContent = "Could not load that pair. The previous comparison is still visible.";
  } finally {
    if (ticket === request) byId("frame").removeAttribute("aria-busy");
  }
}

function switchTrace() {
  for (const chart of document.querySelectorAll("[data-trace]")) {
    chart.hidden = chart.dataset.trace !== trace.value;
    if (!chart.hidden) byId("pacing-summary").textContent = chart.dataset.summary;
  }
}

choice.addEventListener("change", switchPair);
divider.addEventListener("input", setDivider);
trace.addEventListener("change", switchTrace);
window.addEventListener("pageshow", () => {
  if (choice.selectedIndex !== previous) switchPair();
  setDivider();
  switchTrace();
});
