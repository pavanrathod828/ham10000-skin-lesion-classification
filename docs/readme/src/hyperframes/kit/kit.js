// Shared by every film: the theme switch, Emil Kowalski's two easing curves.
const vars = window.__hyperframes && window.__hyperframes.getVariables ? window.__hyperframes.getVariables() : {};
document.getElementById("root").classList.toggle("light", vars.theme === "light");

const bezier = (x1, y1, x2, y2) => (x) => {
  if (x <= 0 || x >= 1) return Math.min(1, Math.max(0, x));
  const at = (t, a, b) => 3 * a * t * (1 - t) ** 2 + 3 * b * t * t * (1 - t) + t ** 3;
  let lo = 0, hi = 1;
  for (let i = 0; i < 30; i++) { const m = (lo + hi) / 2; at(m, x1, x2) < x ? (lo = m) : (hi = m); }
  return at(lo, y1, y2);
};
const OUT = bezier(0.23, 1, 0.32, 1), MOVE = bezier(0.77, 0, 0.175, 1);   // things arriving, things travelling

const $ = (id) => document.getElementById(id);
const html = (parent, markup) => { $(parent).insertAdjacentHTML("beforeend", markup); return $(parent).lastElementChild; };
const num = (n) => Math.round(n).toLocaleString("en-US");
