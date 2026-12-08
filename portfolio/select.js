// Project select on the home page: each pick shows its detail panel and hides the others.
// Without JavaScript every panel stays visible, so nothing is lost.
document.addEventListener("DOMContentLoaded", () => {
  const picks = [...document.querySelectorAll(".pick[aria-controls]")];
  if (!picks.length) return;
  const show = (pick, focusPanel) => {
    picks.forEach((p) => {
      const on = p === pick;
      p.setAttribute("aria-pressed", String(on));
      document.getElementById(p.getAttribute("aria-controls")).hidden = !on;
    });
    if (focusPanel) document.getElementById(pick.getAttribute("aria-controls")).scrollIntoView({ block: "nearest", behavior: "smooth" });
  };
  picks.forEach((pick, i) => {
    pick.addEventListener("click", () => show(pick, window.innerWidth < 900));
    pick.addEventListener("keydown", (e) => {
      const step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key];
      if (!step) return;
      e.preventDefault();
      const next = picks[(i + step + picks.length) % picks.length];
      next.focus();
      show(next, false);
    });
  });
  show(picks.find((p) => p.getAttribute("aria-pressed") === "true") || picks[0], false);
});
