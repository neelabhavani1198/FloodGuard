/* Main application controller for FloodGuard AI */

window.FGMain = {
  viewMeta: {
    dashboard: {
      title: "Main Dashboard",
      subtitle: "Real-time weather, flood risk & community relief needs",
    },
    weather: {
      title: "Rainfall & Weather Monitoring",
      subtitle: "Live Open-Meteo temperature, rainfall, humidity & 72-hour forecasts",
    },
    map: {
      title: "Interactive Flood Risk Map",
      subtitle: "Color-coded AI flood-risk zones vs official authority warning feed",
    },
    report: {
      title: "People's Emergency Needs Reporting",
      subtitle: "Submit urgent water, food, medical, shelter, or clothing requests",
    },
    intelligence: {
      title: "AI Weather & Needs Intelligence",
      subtitle: "Risk prediction, weather-to-needs rules, 24–72h impact & smart supply estimation",
    },
    calendar: {
      title: "3-Day Emergency Need Forecast Calendar",
      subtitle: "Day-by-day weather conditions and pre-disaster supply preparation plan",
    },
    admin: {
      title: "Admin Coordinator Portal",
      subtitle: "Manage citizen requests, verify risk zones & coordinate relief dispatches",
    },
  },

  init() {
    this._bindNavigation();
    this._bindTopbarControls();
    FGDashboard.bindWeatherEvents();
    FGIntelligence.bindEvents();
    FGReport.bindEvents();
    FGAdmin.bindEvents();

    const initialView = document.body.dataset.initialView || "dashboard";
    const hashView = window.location.hash.replace("#", "");
    const startView = this.viewMeta[hashView]
      ? hashView
      : this.viewMeta[initialView]
      ? initialView
      : "dashboard";

    this.jumpTo(startView, false);
    this.refreshAll();
  },

  _bindNavigation() {
    const sidebar = document.getElementById("sidebar");
    const overlay = document.getElementById("sidebarOverlay");
    const menuBtn = document.getElementById("menuToggleBtn");

    const closeDrawer = () => {
      sidebar.classList.remove("open");
      overlay.classList.remove("open");
    };

    menuBtn.addEventListener("click", () => {
      sidebar.classList.toggle("open");
      overlay.classList.toggle("open");
    });
    overlay.addEventListener("click", closeDrawer);

    document.querySelectorAll(".nav-item[data-view]").forEach((btn) => {
      btn.addEventListener("click", () => {
        this.jumpTo(btn.dataset.view);
        closeDrawer();
      });
    });

    document.querySelectorAll("[data-jump]").forEach((btn) => {
      btn.addEventListener("click", () => {
        this.jumpTo(btn.dataset.jump);
      });
    });
  },

  _bindTopbarControls() {
    const locSelect = document.getElementById("globalLocationSelect");
    const scenSelect = document.getElementById("scenarioSelect");
    const refreshBtn = document.getElementById("refreshAllBtn");
    const dismissErr = document.getElementById("dismissErrorBtn");

    locSelect.addEventListener("change", () => {
      FG.state.customWeather = null;
      this.selectLocation(locSelect.value);
    });

    scenSelect.addEventListener("change", () => {
      FG.state.scenario = scenSelect.value;
      FG.state.customWeather = null;
      this.loadOverview();
    });

    refreshBtn.addEventListener("click", () => {
      this.refreshAll();
    });

    dismissErr.addEventListener("click", () => FG.hideError());
  },

  jumpTo(viewName, updateHash = true) {
    if (!this.viewMeta[viewName]) viewName = "dashboard";
    FG.state.activeView = viewName;

    document.querySelectorAll(".nav-item[data-view]").forEach((btn) => {
      btn.classList.toggle("active", btn.dataset.view === viewName);
    });
    document.querySelectorAll(".view-section").forEach((sec) => {
      sec.classList.toggle("active", sec.id === `view-${viewName}`);
    });

    document.getElementById("pageTitle").textContent = this.viewMeta[viewName].title;
    document.getElementById("pageSubtitle").textContent = this.viewMeta[viewName].subtitle;

    if (updateHash) {
      history.replaceState(null, "", `#${viewName}`);
    }

    if (viewName === "map" && FG.state.overview) {
      FGMap.render(FG.state.overview);
      FGMap.invalidate();
    }
  },

  async selectLocation(locationId) {
    FG.state.selectedLocationId = locationId;
    const locSelect = document.getElementById("globalLocationSelect");
    if (locSelect && locSelect.value !== locationId) {
      locSelect.value = locationId;
    }
    await this.loadOverview();
  },

  async refreshAll() {
    await Promise.all([this.loadOverview(), this.loadRequests()]);
  },

  async loadOverview() {
    FG.setLoading(true);
    FG.hideError();
    try {
      const url = `/api/overview?location_id=${encodeURIComponent(
        FG.state.selectedLocationId
      )}&scenario=${encodeURIComponent(FG.state.scenario)}`;
      const data = await FG.fetchJson(url);
      FG.state.overview = data;

      this._updateDataSourceUI(data);
      FGDashboard.renderDashboard(data);
      FGDashboard.renderWeatherView(data);
      FGIntelligence.render(data);
      FGCalendar.render(data);
      FGAdmin.renderOverviewStrips(data);

      if (FG.state.activeView === "map") {
        FGMap.render(data);
        FGMap.invalidate();
      }
      if (FG.state.requests.length) {
        FGAdmin.renderRequestsTable(FG.state.requests, data.request_totals);
      }
    } catch (err) {
      FG.showError(`Unable to load monitoring overview: ${err.message}`);
    } finally {
      FG.setLoading(false);
    }
  },

  async loadRequests() {
    try {
      const data = await FG.fetchJson("/api/requests");
      FG.state.requests = data.requests || [];
      FGReport.renderRecentRequests(FG.state.requests);
      FGAdmin.renderRequestsTable(
        FG.state.requests,
        data.aggregates ? data.aggregates.totals : null
      );
    } catch (err) {
      FG.showError(`Unable to load emergency requests: ${err.message}`);
    }
  },

  _updateDataSourceUI(overview) {
    const badge = document.getElementById("dataSourceBadge");
    const banner = document.getElementById("simulationBanner");
    const bannerText = document.getElementById("simulationBannerText");

    if (overview.scenario !== "live") {
      badge.textContent = "Simulated Demo Mode";
      badge.className = "source-pill source-sim";
      bannerText.textContent =
        `Simulation Mode Active (${overview.data_sources_summary.join(", ")}). Switch back to "Live Weather (Open-Meteo)" for real-time forecasts.`;
      banner.classList.remove("hidden");
    } else if (overview.any_simulated_weather) {
      badge.textContent = "Fallback Simulation";
      badge.className = "source-pill source-sim";
      bannerText.textContent =
        "Open-Meteo API could not be reached right now, so clearly labeled simulated fallback weather data is displayed.";
      banner.classList.remove("hidden");
    } else {
      badge.textContent = "Live: Open-Meteo";
      badge.className = "source-pill source-live";
      banner.classList.add("hidden");
    }
  },
};

document.addEventListener("DOMContentLoaded", () => {
  FGMain.init();
});
