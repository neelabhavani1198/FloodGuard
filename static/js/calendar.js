/* Part 3: Interactive 3-Day Emergency Need Forecast Calendar */

window.FGCalendar = {
  render(overview) {
    const days = overview.selected.three_day_calendar || [];
    const grid = document.getElementById("calendarDaysGrid");

    if (!days.length) {
      grid.innerHTML = `<p class="muted">No 3-day forecast data available.</p>`;
      return;
    }

    if (FG.state.selectedCalendarDay >= days.length) {
      FG.state.selectedCalendarDay = 0;
    }

    grid.innerHTML = days
      .map(
        (d, idx) => `
        <button type="button" class="cal-day-card ${idx === FG.state.selectedCalendarDay ? "active" : ""}" data-day-idx="${idx}">
          <div class="cal-color-strip" style="background:${FG.escapeHtml(d.color)}"></div>
          <div class="cal-day-top">
            <div>
              <strong style="font-size:1rem;color:#0f3d26;">${FG.escapeHtml(d.day_label)} • ${FG.escapeHtml(d.friendly_date)}</strong>
              <p class="muted" style="font-size:0.78rem;">${FG.escapeHtml(d.weather_condition)}</p>
            </div>
            <span class="cal-day-icon">${FG.weatherEmoji(d.icon)}</span>
          </div>
          <div style="display:flex;gap:0.45rem;flex-wrap:wrap;">
            <span class="tag tag-outline">${d.temp_min_c}°–${d.temp_max_c}°C</span>
            <span class="tag tag-green">Rain: ${d.precipitation_sum_mm} mm (${d.precip_probability_max}%)</span>
            <span class="risk-pill risk-${FG.escapeHtml(d.severity)}">${FG.escapeHtml(d.severity)}</span>
          </div>
          <div style="margin-top:0.25rem;">
            <span style="font-size:0.75rem;font-weight:700;color:#466353;display:block;">Preparation Focus:</span>
            <strong style="font-size:0.84rem;color:#12291c;">${FG.escapeHtml(d.preparation_headline)}</strong>
          </div>
        </button>`
      )
      .join("");

    grid.querySelectorAll(".cal-day-card").forEach((card) => {
      card.addEventListener("click", () => {
        FG.state.selectedCalendarDay = Number(card.dataset.dayIdx);
        this.render(overview);
      });
    });

    this._renderDayDetail(days[FG.state.selectedCalendarDay], overview.selected.location.name);
  },

  _renderDayDetail(day, locationName) {
    document.getElementById("calDetailTitle").textContent =
      `${day.day_label} (${day.friendly_date}) – ${locationName}`;
    document.getElementById("calDetailSubtitle").textContent =
      `${day.weather_condition} • Expected rainfall ${day.precipitation_sum_mm} mm • Rain probability ${day.precip_probability_max}%`;

    const sev = document.getElementById("calDetailSeverity");
    sev.textContent = `${day.severity} Preparedness Level`;
    sev.className = `risk-pill risk-${day.severity}`;

    document.getElementById("calDetailBody").innerHTML = `
      <div class="impact-box" style="margin-top:0;">
        <div style="display:flex;align-items:center;gap:0.7rem;margin-bottom:0.5rem;">
          <span style="font-size:2rem;">${FG.weatherEmoji(day.icon)}</span>
          <div>
            <strong>Weather Forecast Breakdown</strong>
            <p class="muted">Temp range ${day.temp_min_c}°C to ${day.temp_max_c}°C • Total precipitation ${day.precipitation_sum_mm} mm</p>
          </div>
        </div>
        <p><strong>Coordinator Guidance:</strong> ${FG.escapeHtml(day.guidance)}</p>
      </div>

      <div class="impact-box" style="margin-top:0;background:#ffffff;">
        <strong>Predicted Emergency Supply Preparation</strong>
        <ul class="checklist" style="margin-top:0.5rem;">
          ${day.recommended_supplies.map((s) => `<li><strong>${FG.escapeHtml(s)}</strong></li>`).join("")}
        </ul>
        <div style="margin-top:0.85rem;display:flex;gap:0.5rem;flex-wrap:wrap;">
          <button class="btn btn-primary btn-sm" onclick="FGMain.jumpTo('intelligence')">Review Smart Needs Quantities</button>
          <button class="btn btn-outline btn-sm" onclick="FGMain.jumpTo('report')">Log Supply Request</button>
        </div>
      </div>
    `;
  },
};
