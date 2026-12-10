// Runs before first paint: a saved choice wins, otherwise the OS setting, and it keeps following
// the OS until the visitor picks a theme.
(function () {
  try {
    var d = document.documentElement;
    var m = matchMedia("(prefers-color-scheme: dark)");
    function apply() {
      var saved = null;
      try {
        saved = localStorage.getItem("cb-theme");
      } catch (e) {}
      d.dataset.theme = saved === "light" || saved === "dark" ? saved : m.matches ? "dark" : "light";
    }
    apply();
    m.addEventListener("change", apply);
  } catch (e) {
    document.documentElement.dataset.theme = "light";
  }
})();
