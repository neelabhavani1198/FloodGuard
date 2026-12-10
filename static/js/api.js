/* Shared state, API helpers, and UI utilities for FloodGuard AI */

window.FG = {
  state: {
    selectedLocationId: "guwahati",
    scenario: "live",
    overview: null,
    customWeather: null,
    requests: [],
    selectedCalendarDay: 0,
    weatherHorizon: 24,
    activeView: "dashboard",
  },
  charts: {},

  escapeHtml(str) {
    if (str === null || str === undefined) return "";
    return String(str)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  },

  weatherEmoji(iconKey) {
    const map = {
      sun: "☀️",
      "sun-cloud": "🌤️",
      "cloud-sun": "⛅",
      cloud: "☁️",
      fog: "🌫️",
      drizzle: "🌦️",
      rain: "🌧️",
      "heavy-rain": "⛈️",
      storm: "🌩️",
      snow: "❄️",
    };
    return map[iconKey] || "🌦️";
  },

  formatNumber(n) {
    return Number(n || 0).toLocaleString("en-IN");
  },

  setLoading(isLoading) {
    const loader = document.getElementById("globalLoader");
    if (loader) loader.classList.toggle("hidden", !isLoading);
  },

  showError(message) {
    const box = document.getElementById("globalError");
    const txt = document.getElementById("globalErrorText");
    if (box && txt) {
      txt.textContent = message;
      box.classList.remove("hidden");
    }
  },

  hideError() {
    const box = document.getElementById("globalError");
    if (box) box.classList.add("hidden");
  },

  showToast(message) {
    const toast = document.getElementById("toast");
    if (!toast) return;
    toast.textContent = message;
    toast.classList.remove("hidden");
    clearTimeout(this._toastTimer);
    this._toastTimer = setTimeout(() => {
      toast.classList.add("hidden");
    }, 3200);
  },

  async fetchJson(url, options = {}) {
    const res = await fetch(url, {
      headers: { "Content-Type": "application/json", ...(options.headers || {}) },
      ...options,
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      throw new Error(data.error || `Request failed (${res.status})`);
    }
    return data;
  },
};
