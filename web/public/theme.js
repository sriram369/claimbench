// Set the theme before first paint so there is no flash of the wrong one.
try {
  var t = localStorage.getItem("claimbench-theme");
  if (t !== "dark" && t !== "light") t = matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  document.documentElement.dataset.theme = t;
  document.documentElement.classList.toggle("dark", t === "dark");
} catch (e) {
  document.documentElement.dataset.theme = "light";
}
