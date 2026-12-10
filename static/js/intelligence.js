/* AI-Powered Weather and Needs Intelligence (Features 1, 2, 4, 6, 7) */

window.FGIntelligence = {
  render(overview) {
    const { selected, future_impact } = overview;
    this._renderFloodRiskPrediction(selected.risk);
    this._renderWeatherToNeeds(selected.weather_to_needs);
    this._renderSmartNeeds(selected.smart_needs);
    this._renderFutureImpact(future_impact);
    this._renderRecommendations(selected.recommendations, selected.weather);
  },

  _renderFloodRiskPrediction(risk) {
    const pill = document.getElementById("aiRiskScorePill");
    pill.textContent = `${risk.risk_level} • ${risk.risk_score}/100`;
    pill.style.background = risk.color;
    pill.style.color = risk.risk_level === "Moderate" ? "#3a2d00" : "#ffffff";

    const factorsHtml = risk.contributing_factors
      .map((f) => {
        const pct = Math.min(100, Math.round((f.score / f.max_score) * 100));
        return `
          <div class="factor-row">
            <div class="factor-head">
              <span>${FG.escapeHtml(f.label)}</span>
              <span>${f.score} / ${f.max_score} pts</span>
            </div>
            <div class="progress-track">
              <div class="progress-fill" style="width:${pct}%"></div>
            </div>
            <p class="factor-detail">${FG.escapeHtml(f.detail)}</p>
          </div>`;
      })
      .join("");

    const actionsHtml = risk.preparedness_actions
      .map((a) => `<li>${FG.escapeHtml(a)}</li>`)
      .join("");

    document.getElementById("aiRiskContent").innerHTML = `
      ${factorsHtml}
      <div class="impact-box">
        <strong>Expected Weather Impact:</strong>
        <p style="margin-top:4px;">${FG.escapeHtml(risk.expected_weather_impact)}</p>
      </div>
      <div style="margin-top:0.85rem;">
        <strong style="font-size:0.84rem;">Recommended Preparedness Actions:</strong>
        <ul class="checklist">${actionsHtml}</ul>
      </div>
      <div class="official-box ${risk.official_warning.active ? "official-active" : "official-none"}" style="margin-top:0.85rem;">
        <strong>${FG.escapeHtml(risk.official_warning.source_label)}</strong>
        <p style="margin-top:3px;">${FG.escapeHtml(risk.official_warning.text)}</p>
      </div>
      <p class="muted" style="font-size:0.74rem;margin-top:0.7rem;">${FG.escapeHtml(risk.disclaimer)}</p>
    `;
  },

  _renderWeatherToNeeds(items) {
    const container = document.getElementById("aiWeatherToNeedsContent");
    container.innerHTML = items
      .map(
        (item) => `
        <div class="alert-item" style="border-left-color:${FG.escapeHtml(item.badge_color)}">
          <div class="alert-item-head">
            <strong>${FG.escapeHtml(item.trigger)}</strong>
            <span class="tag" style="background:${FG.escapeHtml(item.badge_color)}22;color:${FG.escapeHtml(item.badge_color)}">
              ${FG.escapeHtml(item.priority)} Priority
            </span>
          </div>
          <p style="font-weight:700;color:#0f3d26;margin-bottom:4px;">
            Supplies: ${FG.escapeHtml(item.supplies.join(" • "))}
          </p>
          <p>${FG.escapeHtml(item.reasoning)}</p>
        </div>`
      )
      .join("");
  },

  _renderSmartNeeds(smart) {
    document.getElementById("smartNeedsSubtitle").textContent =
      `Estimated affected people: ${FG.formatNumber(smart.estimated_people_affected)} (${smart.people_source}) • ` +
      `Active requests: ${smart.incoming_active_requests} • Weather severity multiplier: ${smart.weather_severity_multiplier}x`;

    const cardsEl = document.getElementById("smartNeedsCards");
    cardsEl.innerHTML = smart.predicted_supplies
      .map(
        (s) => `
        <div class="supply-card">
          <span class="supply-card-name">${FG.escapeHtml(s.name)}</span>
          <strong class="supply-card-qty">${FG.formatNumber(s.quantity)} <small style="font-size:0.76rem;font-weight:600;">${FG.escapeHtml(s.unit)}</small></strong>
          <span class="muted" style="font-size:0.74rem;">Reported requests: ${FG.formatNumber(s.reported_demand)}</span>
          <span class="supply-card-formula">${FG.escapeHtml(s.formula)}</span>
        </div>`
      )
      .join("");

    const a = smart.assumptions;
    document.getElementById("smartNeedsAssumptions").innerHTML = `
      <strong>Transparent Assumptions:</strong>
      Buffer: ${a.buffer_days} days • Water: ${a.water_per_person_day} L/person/day (heat factor ${a.heat_water_boost}x) •
      Food: ${a.food_per_person_day} pkts/person/day • Blankets: ${a.blanket_ratio}/person (cold/rain factor ${a.cold_blanket_boost}x)
      ${a.is_coordinator_adjusted ? ` • <span class="tag tag-green">Coordinator Adjusted</span>` : ` • <span class="tag tag-outline">AI Default Model</span>`}
      ${a.notes ? ` — Note: "${FG.escapeHtml(a.notes)}"` : ""}
    `;

    // Sync adjustment form values
    document.getElementById("adjPeople").value = smart.estimated_people_affected;
    document.getElementById("adjDays").value = a.buffer_days;
    document.getElementById("adjWater").value = a.water_per_person_day;
    document.getElementById("adjFood").value = a.food_per_person_day;
    document.getElementById("adjBlanket").value = a.blanket_ratio;
    document.getElementById("adjNotes").value = a.notes || "";
  },

  _renderFutureImpact(impact) {
    document.getElementById("futureImpactSummary").textContent = impact.trend_summary;

    const canvas = document.getElementById("futureImpactChart");
    if (canvas && typeof Chart !== "undefined") {
      if (FG.charts.futureImpact) FG.charts.futureImpact.destroy();

      const trajectories = impact.location_trajectories;
      FG.charts.futureImpact = new Chart(canvas, {
        type: "bar",
        data: {
          labels: trajectories.map((t) => t.location_name.split(" ")[0]),
          datasets: [
            {
              label: "0–24h Rain (mm)",
              data: trajectories.map((t) => t.rain_0_24h),
              backgroundColor: "#1b6942",
              borderRadius: 4,
            },
            {
              label: "24–48h Rain (mm)",
              data: trajectories.map((t) => t.rain_24_48h),
              backgroundColor: "#2da966",
              borderRadius: 4,
            },
            {
              label: "48–72h Rain (mm)",
              data: trajectories.map((t) => t.rain_48_72h),
              backgroundColor: "#94d9b2",
              borderRadius: 4,
            },
          ],
        },
        options: {
          responsive: true,
          maintainAspectRatio: false,
          scales: { y: { beginAtZero: true, title: { display: true, text: "Rainfall (mm)" } } },
        },
      });
    }

    const risingHtml = impact.rising_risk_locations.length
      ? impact.rising_risk_locations
          .map(
            (r) => `
            <div class="quick-need-item">
              <div>
                <strong>${FG.escapeHtml(r.location_name)}</strong>
                <p>${FG.escapeHtml(r.reason)}</p>
              </div>
              <span class="risk-pill risk-${FG.escapeHtml(r.projected_level)}">${FG.escapeHtml(r.current_level)} → ${FG.escapeHtml(r.projected_level)}</span>
            </div>`
          )
          .join("")
      : `<p class="muted">No locations show escalating flood risk over the next 72 hours.</p>`;

    document.getElementById("futureImpactDetails").innerHTML = `
      <div>
        <strong>Locations with Elevated 24–72h Risk:</strong>
        <div style="margin-top:0.45rem;display:flex;flex-direction:column;gap:0.45rem;">${risingHtml}</div>
      </div>
      <div>
        <strong>Possible Community Impact:</strong>
        <ul class="checklist">${impact.community_impacts.map((c) => `<li>${FG.escapeHtml(c)}</li>`).join("")}</ul>
      </div>
      <div>
        <strong>Essential Supplies to Pre-Position:</strong>
        <p class="muted" style="margin-top:3px;">${FG.escapeHtml(impact.supplies_to_prepare.join(" • "))}</p>
      </div>
    `;
  },

  _renderRecommendations(recs, weather) {
    const headerNote = `
      <div class="alert-item" style="margin-bottom:0.25rem;">
        <div class="alert-item-head">
          <strong>Current Weather: ${FG.weatherEmoji(weather.current.icon)} ${FG.escapeHtml(weather.current.condition)}</strong>
          <span class="tag tag-green">${weather.current.temperature_c}°C • 24h Rain: ${weather.summary.rain_24h_mm} mm</span>
        </div>
        <p>Recommendations generated directly from location weather, terrain, and flood risk score.</p>
      </div>`;

    document.getElementById("weatherRecsContent").innerHTML =
      headerNote +
      recs
        .map(
          (r) => `
          <div class="rec-card">
            <span class="rec-rank">${r.rank}</span>
            <div>
              <div style="display:flex;align-items:center;gap:0.5rem;flex-wrap:wrap;">
                <strong>${FG.escapeHtml(r.item)}</strong>
                <span class="tag tag-outline">${FG.escapeHtml(r.urgency)}</span>
              </div>
              <p class="muted" style="font-size:0.8rem;margin-top:3px;">${FG.escapeHtml(r.reason)}</p>
            </div>
          </div>`
        )
        .join("");
  },

  bindEvents() {
    const toggleBtn = document.getElementById("toggleAdjustPanelBtn");
    const form = document.getElementById("smartNeedsAdjustForm");
    const resetBtn = document.getElementById("resetAdjustBtn");

    toggleBtn.addEventListener("click", () => {
      form.classList.toggle("hidden");
    });

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      const locId = FG.state.selectedLocationId;
      const payload = {
        adjusted_affected_people: Number(document.getElementById("adjPeople").value),
        buffer_days: Number(document.getElementById("adjDays").value),
        water_per_person_day: Number(document.getElementById("adjWater").value),
        food_per_person_day: Number(document.getElementById("adjFood").value),
        blanket_ratio: Number(document.getElementById("adjBlanket").value),
        notes: document.getElementById("adjNotes").value,
      };
      FG.setLoading(true);
      try {
        await FG.fetchJson(`/api/smart-needs/${encodeURIComponent(locId)}/adjust`, {
          method: "POST",
          body: JSON.stringify(payload),
        });
        FG.showToast("Coordinator adjustments saved & recalculated.");
        await FGMain.loadOverview();
      } catch (err) {
        FG.showError(err.message);
      } finally {
        FG.setLoading(false);
      }
    });

    resetBtn.addEventListener("click", async () => {
      const locId = FG.state.selectedLocationId;
      FG.setLoading(true);
      try {
        await FG.fetchJson(`/api/smart-needs/${encodeURIComponent(locId)}/adjust`, {
          method: "DELETE",
        });
        FG.showToast("Reset to AI default calculation.");
        await FGMain.loadOverview();
      } catch (err) {
        FG.showError(err.message);
      } finally {
        FG.setLoading(false);
      }
    });
  },
};
