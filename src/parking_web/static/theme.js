(function () {
  const STORAGE_KEY = "parking_theme";
  const THEMES = ["dark", "light"];

  function iconSvg(name) {
    if (name === "sun") {
      return `
        <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
          <circle cx="12" cy="12" r="4" fill="none" stroke="currentColor" stroke-width="2" />
          <g stroke="currentColor" stroke-width="2" stroke-linecap="round">
            <line x1="12" y1="2.5" x2="12" y2="5" />
            <line x1="12" y1="19" x2="12" y2="21.5" />
            <line x1="2.5" y1="12" x2="5" y2="12" />
            <line x1="19" y1="12" x2="21.5" y2="12" />
            <line x1="5.1" y1="5.1" x2="6.9" y2="6.9" />
            <line x1="17.1" y1="17.1" x2="18.9" y2="18.9" />
            <line x1="5.1" y1="18.9" x2="6.9" y2="17.1" />
            <line x1="17.1" y1="6.9" x2="18.9" y2="5.1" />
          </g>
        </svg>
      `.trim();
    }
    return `
      <svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">
        <path d="M16.8 15.6c-1.2.7-2.5 1-3.9 1a7 7 0 0 1-7-7c0-2.7 1.5-5.1 3.8-6.3c.4-.2.3-.8-.2-.8c-4.4.3-7.9 4-7.9 8.5c0 4.7 3.8 8.5 8.5 8.5c3.9 0 7.2-2.6 8.2-6.2c.1-.5-.4-.8-.8-.4Z" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round"/>
      </svg>
    `.trim();
  }

  function preferredTheme() {
    const saved = (window.localStorage && localStorage.getItem(STORAGE_KEY)) || "";
    if (THEMES.includes(saved)) return saved;
    return window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  }

  function applyTheme(theme) {
    const t = THEMES.includes(theme) ? theme : "dark";
    document.documentElement.dataset.theme = t;
    try {
      localStorage.setItem(STORAGE_KEY, t);
    } catch (_) {}

    const btn = document.getElementById("themeToggle");
    if (btn) {
      const next = t === "dark" ? "light" : "dark";
      btn.innerHTML = next === "dark" ? iconSvg("moon") : iconSvg("sun");
      const label = `切换到${next === "dark" ? "深色" : "明亮"}模式`;
      btn.setAttribute("aria-label", label);
      btn.setAttribute("title", label);
      btn.dataset.theme = t;
    }
  }

  function toggle() {
    const current = document.documentElement.dataset.theme || preferredTheme();
    applyTheme(current === "dark" ? "light" : "dark");
  }

  document.addEventListener("DOMContentLoaded", function () {
    applyTheme(preferredTheme());
    const btn = document.getElementById("themeToggle");
    if (btn) btn.addEventListener("click", toggle);
  });
})();
