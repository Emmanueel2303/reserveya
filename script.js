(function loadReserveYaScripts() {
  if (window.__reserveYaLegacyLoaderRan) return;
  window.__reserveYaLegacyLoaderRan = true;

  const scripts = [
    "./js/app-core.js",
    "./js/auth-page.js",
    "./js/dashboard-page.js",
    "./js/booking-page.js",
    "./js/checkout-page.js",
    "./js/main.js",
  ];

  function appendScript(index) {
    if (index >= scripts.length) return;

    const script = document.createElement("script");
    script.src = scripts[index];
    script.onload = () => appendScript(index + 1);
    document.body.appendChild(script);
  }

  appendScript(0);
})();
