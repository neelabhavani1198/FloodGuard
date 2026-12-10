/* Main Dashboard & Rainfall/Weather Monitoring views */

window.FGDashboard = {
  renderDashboard(overview) {
    const { kpis, selected, weather_alerts, network_predicted_supplies } = overview;
    const weather = selected.weather;
    const current = weather.current;
    const risk = selected.risk;

    document.querySelectorAll(".selected-loc-name").forEach((el) => {
      el.textContent = selected.location.name;
    });

    // KPI Cards
    document.getElementById("dashWeatherIcon").textContent = FG.weatherEmoji(current.icon);
    document.getElementById("dashTempValue").textContent = `${current.temperature_c}°C`;
    document.getElementById("dashWeatherMeta").textContent = `${current.condition} • Humidity ${current.humidity_pct}%`;
    document.getElementById("dashRainNowTag").textContent = `Now: ${current.precipitation_mm} mm/h`;
    document.getElementById("dashRain24Tag").textContent = `24h: ${weather.summary.rain_24h_mm} mm`;

    document.getElementById("dashHighRiskCount").textContent = `${kpis.high_risk_areas} / ${kpis.total_monitored_areas}`;
    const selRiskTag = document.getElementById("dashSelectedRiskTag");
    selRiskTag.textContent = `${selected.location.name.split(" ")[0]}: ${risk.risk_level} (${risk.risk_score}/100)`;
    selRiskTag.className = `tag risk-${risk.risk_level}`;

    document.getElementById("dashAffectedPeople").textContent = FG.formatNumber(kpis.reported_affected_people);
    document.getElementById("dashAffectedMeta").textContent =
      `Active requests (${FG.formatNumber(kpis.total_people_all_requests)} total incl. completed)`;

    document.getElementById("dashTotalRequests").textContent = FG.formatNumber(kpis.total_requests);
    document.getElementById("dashPendingMeta").textContent = `${kpis.pending_requests} pending coordinator review`;

    // Weather Alerts list
    const alertsEl = document.getElementById("dashAlertsList");
    if (!weather_alerts.length) {
      alertsEl.innerHTML = `
        <div class="alert-item">
          <div class="alert-item-head">
            <strong>All Monitored Zones Stable</strong>
            <span class="tag tag-green">Low Alert</span>
          </div>
          <p>No severe flood, extreme heat, or cold alerts triggered currently.</p>
        </div>`;
    } else {
      alertsEl.innerHTML = weather_alerts
        .slice(0, 5)
        .map(
          (a) => `
          <div class="alert-item" style="border-left-color: ${FG.escapeHtml(a.color)}">
            <div class="alert-item-head">
              <strong>${FG.escapeHtml(a.location_name)}</strong>
              <span class="tag" style="background:${FG.escapeHtml(a.color)}22;color:${FG.escapeHtml(a.color)}">
                ${FG.escapeHtml(a.type)}
              </span>
            </div>
            <p>${FG.escapeHtml(a.message)}</p>
            ${
              a.official_active
                ? `<p style="margin-top:4px;font-weight:700;color:#991b1b;">Official Sample Feed: Active advisory</p>`
                : ""
            }
          </div>`
        )
        .join("");
    }

    // Quick Weather-to-Needs Brief
    const quickNeedsEl = document.getElementById("dashQuickNeeds");
    quickNeedsEl.innerHTML = selected.weather_to_needs
      .map(
        (item) => `
        <div class="quick-need-item">
          <div>
            <strong>${FG.escapeHtml(item.trigger)}</strong>
            <p>${FG.escapeHtml(item.supplies.join(" • "))}</p>
            <p class="muted">${FG.escapeHtml(item.reasoning)}</p>
          </div>
          <span class="tag" style="background:${FG.escapeHtml(item.badge_color)}22;color:${FG.escapeHtml(item.badge_color)}">
            ${FG.escapeHtml(item.priority)}
          </span>
        </div>`
      )
      .join("");

    this._renderDashRainChart(weather.hourly_24h);
    this._renderDashNeedsChart(network_predicted_supplies);
  },

  _renderDashRainChart(hourly24) {
    const canvas = document.getElementById("dashRainChart");
    if (!canvas || typeof Chart === "undefined") return;
    if (FG.charts.dashRain) FG.charts.dashRain.destroy();

    const labels = hourly24.map((h) => h.time.slice(11, 16));
    const rainVals = hourly24.map((h) => h.precipitation_mm);
    const probVals = hourly24.map((h) => h.precip_probability);

    FG.charts.dashRain = new Chart(canvas, {
      data: {
        labels,
        datasets: [
          {
            type: "bar",
            label: "Rainfall (mm)",
            data: rainVals,
            backgroundColor: "rgba(34, 139, 84, 0.78)",
            borderRadius: 6,
            yAxisID: "y",
          },
          {
            type: "line",
            label: "Rain Probability (%)",
            data: probVals,
            borderColor: "#0f3d26",
            backgroundColor: "rgba(15, 61, 38, 0.1)",
            tension: 0.35,
            pointRadius: 2,
            yAxisID: "y1",
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: "index", intersect: false },
        scales: {
          y: { beginAtZero: true, title: { display: true, text: "mm" } },
          y1: {
            beginAtZero: true,
            max: 100,
            position: "right",
            grid: { drawOnChartArea: false },
            title: { display: true, text: "%" },
          },
        },
      },
    });
  },

  _renderDashNeedsChart(networkSupplies) {
    const canvas = document.getElementById("dashNeedsChart");
    if (!canvas || typeof Chart === "undefined") return;
    if (FG.charts.dashNeeds) FG.charts.dashNeeds.destroy();

    const labels = Object.keys(networkSupplies);
    const values = Object.values(networkSupplies);

    FG.charts.dashNeeds = new Chart(canvas, {
      type: "bar",
      data: {
        labels,
        datasets: [
          {
            label: "Predicted Quantity Across All Regions",
            data: values,
            backgroundColor: ["#1b6942", "#2da966", "#58c488", "#8cd9ad", "#0f3d26"],
            borderRadius: 8,
          },
        ],
      },
      options: {
        indexAxis: "y",
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: { x: { beginAtZero: true } },
      },
    });
  },

  renderWeatherView(overview) {
    const activeData = FG.state.customWeather || {
      location: overview.selected.location,
      weather: overview.selected.weather,
    };
    const weather = activeData.weather;
    const current = weather.current;

    document.getElementById("wTemp").textContent = `${current.temperature_c}°C`;
    document.getElementById("wCond").textContent = `${FG.weatherEmoji(current.icon)} ${current.condition}`;
    document.getElementById("wRain").textContent = `${current.precipitation_mm} mm/h • 24h: ${weather.summary.rain_24h_mm} mm`;
    document.getElementById("wRain72").textContent = `72h Forecast Total: ${weather.summary.rain_72h_mm} mm`;
    document.getElementById("wHumidity").textContent = `${current.humidity_pct}%`;
    document.getElementById("wWind").textContent = `Wind: ${current.wind_speed_kmh} km/h`;
    document.getElementById("wLocName").textContent = activeData.location.name;
    document.getElementById("wDataSource").textContent = weather.data_source_label;

    document.getElementById("resetCitySearchBtn").classList.toggle("hidden", !FG.state.customWeather);

    this._renderWeatherDetailChart(weather);
    this._renderComparisonTable(overview.locations, overview.selected.location.id);
  },

  _renderWeatherDetailChart(weather) {
    const canvas = document.getElementById("weatherDetailChart");
    if (!canvas || typeof Chart === "undefined") return;
    if (FG.charts.weatherDetail) FG.charts.weatherDetail.destroy();

    const series = FG.state.weatherHorizon === 72 ? weather.hourly_72h : weather.hourly_24h;
    const labels = series.map((h) =>
      FG.state.weatherHorizon === 72 ? `${h.time.slice(5, 10)} ${h.time.slice(11, 13)}h` : h.time.slice(11, 16)
    );

    FG.charts.weatherDetail = new Chart(canvas, {
      data: {
        labels,
        datasets: [
          {
            type: "bar",
            label: "Rainfall (mm)",
            data: series.map((h) => h.precipitation_mm),
            backgroundColor: "rgba(34, 139, 84, 0.72)",
            borderRadius: 4,
            yAxisID: "y",
          },
          {
            type: "line",
            label: "Temperature (°C)",
            data: series.map((h) => h.temperature_c),
            borderColor: "#ea580c",
            backgroundColor: "rgba(234, 88, 12, 0.12)",
            tension: 0.35,
            pointRadius: FG.state.weatherHorizon === 72 ? 0 : 2,
            yAxisID: "y1",
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        interaction: { mode: "index", intersect: false },
        scales: {
          y: { beginAtZero: true, title: { display: true, text: "Rain (mm)" } },
          y1: {
            position: "right",
            grid: { drawOnChartArea: false },
            title: { display: true, text: "Temp (°C)" },
          },
        },
      },
    });
  },

  _renderComparisonTable(locations, selectedId) {
    const tbody = document.getElementById("weatherComparisonBody");
    tbody.innerHTML = locations
      .map(
        (loc) => `
        <tr class="clickable-row ${loc.id === selectedId && !FG.state.customWeather ? "selected-row" : ""}" data-loc-id="${FG.escapeHtml(loc.id)}">
          <td><strong>${FG.escapeHtml(loc.name)}</strong><br><span class="muted">${FG.escapeHtml(loc.state)}</span></td>
          <td>${FG.weatherEmoji(loc.current.icon)} ${FG.escapeHtml(loc.current.condition)}</td>
          <td><strong>${loc.current.temperature_c}°C</strong></td>
          <td>${loc.current.humidity_pct}%</td>
          <td>${loc.current.precipitation_mm} mm/h</td>
          <td><strong>${loc.rain_24h_mm} mm</strong></td>
          <td><span class="risk-pill risk-${FG.escapeHtml(loc.risk.risk_level)}">${FG.escapeHtml(loc.risk.risk_level)} (${loc.risk.risk_score})</span></td>
        </tr>`
      )
      .join("");

    tbody.querySelectorAll("tr").forEach((row) => {
      row.addEventListener("click", () => {
        FG.state.customWeather = null;
        FGMain.selectLocation(row.dataset.locId);
      });
    });
  },

  bindWeatherEvents() {
    document.querySelectorAll("[data-horizon]").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll("[data-horizon]").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        FG.state.weatherHorizon = Number(btn.dataset.horizon);
        if (FG.state.overview) this.renderWeatherView(FG.state.overview);
      });
    });

    const searchForm = document.getElementById("citySearchForm");
    const resultsBox = document.getElementById("citySearchResults");
    const resetBtn = document.getElementById("resetCitySearchBtn");

    searchForm.addEventListener("submit", async (e) => {
      e.preventDefault();
      const q = document.getElementById("citySearchInput").value.trim();
      if (!q) return;
      resultsBox.classList.remove("hidden");
      resultsBox.innerHTML = `<span class="muted">Searching Open-Meteo cities...</span>`;

      try {
        const res = await FG.fetchJson(`/api/weather/search?q=${encodeURIComponent(q)}`);
        if (res.error) {
          resultsBox.innerHTML = `<span class="muted">${FG.escapeHtml(res.error)}</span>`;
          return;
        }
        if (!res.results.length) {
          resultsBox.innerHTML = `<span class="muted">No matching cities found. Try another spelling.</span>`;
          return;
        }
        resultsBox.innerHTML = res.results
          .map(
            (city, i) => `
            <button type="button" class="city-result-btn" data-idx="${i}">
              ${FG.escapeHtml(city.name)}${city.admin1 ? `, ${FG.escapeHtml(city.admin1)}` : ""} (${FG.escapeHtml(city.country)})
            </button>`
          )
          .join("");

        resultsBox.querySelectorAll(".city-result-btn").forEach((btn) => {
          btn.addEventListener("click", async () => {
            const c = res.results[Number(btn.dataset.idx)];
            FG.setLoading(true);
            try {
              const customData = await FG.fetchJson(
                `/api/weather/custom?lat=${c.lat}&lon=${c.lon}&elevation_m=${c.elevation_m}&name=${encodeURIComponent(
                  `${c.name}, ${c.country}`
                )}&scenario=${encodeURIComponent(FG.state.scenario)}`
              );
              FG.state.customWeather = customData;
              resultsBox.classList.add("hidden");
              this.renderWeatherView(FG.state.overview);
              FG.showToast(`Loaded weather for ${c.name}`);
            } catch (err) {
              FG.showError(err.message);
            } finally {
              FG.setLoading(false);
            }
          });
        });
      } catch (err) {
        resultsBox.innerHTML = `<span class="muted">${FG.escapeHtml(err.message)}</span>`;
      }
    });

    resetBtn.addEventListener("click", () => {
      FG.state.customWeather = null;
      this.renderWeatherView(FG.state.overview);
    });
  },
};
