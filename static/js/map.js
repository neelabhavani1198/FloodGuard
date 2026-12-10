/* Interactive Leaflet + OpenStreetMap Flood Risk Map */

window.FGMap = {
  map: null,
  layerGroup: null,
  activeFilter: "All",

  init() {
    if (this.map || typeof L === "undefined") return;
    this.map = L.map("floodMap", { zoomControl: true }).setView([22.5, 82.8], 5);

    L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
      attribution: "&copy; OpenStreetMap contributors",
      maxZoom: 18,
    }).addTo(this.map);

    this.layerGroup = L.layerGroup().addTo(this.map);

    document.querySelectorAll("#mapRiskFilters .pill-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        document.querySelectorAll("#mapRiskFilters .pill-btn").forEach((b) => b.classList.remove("active"));
        btn.classList.add("active");
        this.activeFilter = btn.dataset.risk;
        if (FG.state.overview) this.render(FG.state.overview);
      });
    });
  },

  invalidate() {
    if (this.map) {
      setTimeout(() => this.map.invalidateSize(), 120);
    }
  },

  render(overview) {
    this.init();
    if (!this.map || !this.layerGroup) {
      document.getElementById("floodMap").innerHTML =
        "<div style='padding:2rem;text-align:center;'>Map library unavailable offline. Please check internet connection.</div>";
      return;
    }

    this.layerGroup.clearLayers();
    const locations = overview.locations;
    const filtered =
      this.activeFilter === "All"
        ? locations
        : locations.filter((l) => l.risk.risk_level === this.activeFilter);

    let selectedLoc = locations.find((l) => l.id === overview.selected.location.id) || locations[0];

    filtered.forEach((loc) => {
      const color = loc.risk.color;
      // Flood zone circle
      const zone = L.circle([loc.lat, loc.lon], {
        color: color,
        fillColor: color,
        fillOpacity: 0.28,
        weight: 2,
        radius: loc.zone_radius_m * 10, // scaled for country-wide visibility
      }).addTo(this.layerGroup);

      // Distinct dashed ring when sample official warning is active
      if (loc.risk.official_warning.active) {
        L.circle([loc.lat, loc.lon], {
          color: "#1e3a8a",
          fillOpacity: 0,
          weight: 2.5,
          dashArray: "6, 6",
          radius: loc.zone_radius_m * 13,
        }).addTo(this.layerGroup);
      }

      const marker = L.circleMarker([loc.lat, loc.lon], {
        radius: 9,
        color: "#092617",
        weight: 2,
        fillColor: color,
        fillOpacity: 0.95,
      }).addTo(this.layerGroup);

      const popupHtml = `
        <div style="min-width:190px;font-family:inherit;">
          <strong>${FG.escapeHtml(loc.name)}</strong><br/>
          <span style="color:${FG.escapeHtml(color)};font-weight:700;">AI-Estimated Risk: ${FG.escapeHtml(loc.risk.risk_level)} (${loc.risk.risk_score}/100)</span><br/>
          <span>Temp: ${loc.current.temperature_c}°C • 24h Rain: ${loc.rain_24h_mm} mm</span><br/>
          <span style="font-size:11px;color:#466353;">Official Warning: ${loc.risk.official_warning.active ? "Active (Sample Feed)" : "None (Sample Feed)"}</span>
        </div>`;

      marker.bindPopup(popupHtml);
      zone.bindPopup(popupHtml);

      const onSelect = () => {
        this._renderDetailPanel(loc);
        FGMain.selectLocation(loc.id, { skipMapRecenter: true });
      };
      marker.on("click", onSelect);
      zone.on("click", onSelect);
    });

    if (selectedLoc) {
      this._renderDetailPanel(selectedLoc);
    }
  },

  _renderDetailPanel(loc) {
    document.getElementById("mapDetailTitle").textContent = loc.name;
    document.getElementById("mapDetailBasin").textContent = `${loc.river_basin} • Elevation ${loc.elevation_m} m`;

    const badge = document.getElementById("mapDetailRiskBadge");
    badge.textContent = `${loc.risk.risk_level} (${loc.risk.risk_score}/100)`;
    badge.className = `risk-pill risk-${loc.risk.risk_level}`;

    const official = loc.risk.official_warning;
    const body = document.getElementById("mapDetailBody");
    body.innerHTML = `
      <div class="official-box ${official.active ? "official-active" : "official-none"}">
        <strong>${FG.escapeHtml(official.source_label)}</strong>
        <p style="margin-top:4px;">${FG.escapeHtml(official.text)}</p>
      </div>

      <div>
        <strong>AI-Estimated Weather &amp; Flood Signals</strong>
        <p class="muted" style="margin-top:3px;">
          Condition: ${FG.weatherEmoji(loc.current.icon)} ${FG.escapeHtml(loc.current.condition)} (${loc.current.temperature_c}°C)<br/>
          Current Rain: ${loc.current.precipitation_mm} mm/h • 24h Forecast: ${loc.rain_24h_mm} mm • 72h: ${loc.rain_72h_mm} mm
        </p>
      </div>

      <div>
        <strong>Geographical &amp; Historical Context (Sample)</strong>
        <p class="muted" style="margin-top:3px;">
          Drainage score: ${loc.drainage_score}/10 • Floods in 5 yrs: ${loc.historical_flood_events_5yr}<br/>
          ${FG.escapeHtml(loc.historical_flood_note)}
        </p>
      </div>

      <div>
        <strong>Citizen Requests in Zone</strong>
        <p class="muted" style="margin-top:3px;">
          Active requests: ${loc.requests.active_requests} • Active affected people reported: ${FG.formatNumber(loc.requests.active_people_affected)}
        </p>
      </div>

      <div class="impact-box">
        <strong>Expected Impact:</strong>
        <p style="margin-top:4px;">${FG.escapeHtml(loc.risk.expected_weather_impact)}</p>
      </div>

      <p class="muted" style="font-size:0.74rem;">${FG.escapeHtml(loc.risk.disclaimer)}</p>

      <div style="display:flex;gap:0.5rem;flex-wrap:wrap;">
        <button class="btn btn-primary btn-sm" onclick="FGMain.jumpTo('intelligence')">Open AI Needs &amp; Risk</button>
        <button class="btn btn-outline btn-sm" onclick="FGMain.jumpTo('report')">Report Need Here</button>
      </div>
    `;
  },
};
