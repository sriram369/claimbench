// Set the theme before first paint so there is no flash of the wrong one.
try {
  var t = localStorage.getItem("claimbench-theme");
  if (!t) t = matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark";
  document.documentElement.dataset.theme = t;
  document.documentElement.classList.toggle("dark", t === "dark");
} catch (e) {}
