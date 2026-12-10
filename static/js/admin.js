/* Admin Coordinator Portal */

window.FGAdmin = {
  statuses: ["Pending", "Under Review", "Approved", "Completed"],

  renderOverviewStrips(overview) {
    const sel = overview.selected;
    const weather = sel.weather;
    const risk = sel.risk;
    const smart = sel.smart_needs;
    const cal = sel.three_day_calendar;

    document.getElementById("adminWeatherRiskSummary").innerHTML = `
      <p><strong>${FG.weatherEmoji(weather.current.icon)} ${FG.escapeHtml(weather.current.condition)}</strong> (${weather.current.temperature_c}°C, ${weather.current.humidity_pct}% RH)</p>
      <p>24h Forecast Rain: <strong>${weather.summary.rain_24h_mm} mm</strong></p>
      <p>AI-Estimated Risk: <span class="risk-pill risk-${FG.escapeHtml(risk.risk_level)}">${FG.escapeHtml(risk.risk_level)} (${risk.risk_score}/100)</span></p>
      <p class="muted">${FG.escapeHtml(risk.official_warning.text)}</p>
    `;

    const suppliesList = smart.predicted_supplies
      .slice(0, 3)
      .map((s) => `<li><strong>${FG.escapeHtml(s.name)}:</strong> ${FG.formatNumber(s.quantity)} ${FG.escapeHtml(s.unit)}</li>`)
      .join("");
    const topRec = sel.recommendations[0];
    document.getElementById("adminNeedsRecsSummary").innerHTML = `
      <p>Est. Affected: <strong>${FG.formatNumber(smart.estimated_people_affected)} people</strong></p>
      <ul class="checklist" style="margin-top:2px;">${suppliesList}</ul>
      ${topRec ? `<p class="muted">Top AI Rec: ${FG.escapeHtml(topRec.item)}</p>` : ""}
    `;

    document.getElementById("adminCalendarSummary").innerHTML = cal
      .map(
        (d) => `
        <div style="display:flex;justify-content:space-between;align-items:center;gap:6px;padding:3px 0;border-bottom:1px solid #eef6f1;">
          <span>${FG.weatherEmoji(d.icon)} <strong>${FG.escapeHtml(d.day_label)}</strong> (${d.precipitation_sum_mm} mm)</span>
          <span class="risk-pill risk-${FG.escapeHtml(d.severity)}">${FG.escapeHtml(d.severity)}</span>
        </div>`
      )
      .join("");
  },

  renderRequestsTable(requests, totals) {
    if (totals) {
      document.getElementById("adminPendingCount").textContent = FG.formatNumber(totals.pending_count);
      document.getElementById("adminReviewCount").textContent = FG.formatNumber(totals.under_review_count);
      document.getElementById("adminApprovedCount").textContent = FG.formatNumber(totals.approved_count);
      document.getElementById("adminCompletedCount").textContent = FG.formatNumber(totals.completed_count);
    }

    const statusFilter = document.getElementById("adminStatusFilter").value;
    const locFilter = document.getElementById("adminLocationFilter").value;
    const catFilter = document.getElementById("adminCategoryFilter").value;
    const q = document.getElementById("adminSearchInput").value.trim().toLowerCase();

    const filtered = requests.filter((r) => {
      if (statusFilter !== "All" && r.status !== statusFilter) return false;
      if (locFilter !== "All" && r.location_id !== locFilter) return false;
      if (catFilter !== "All" && r.need_category !== catFilter) return false;
      if (q) {
        const hay = `${r.requester_name} ${r.location_name} ${r.need_category} ${r.quantity_required} ${r.additional_info}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    const tbody = document.getElementById("adminRequestsBody");
    if (!filtered.length) {
      tbody.innerHTML = `<tr><td colspan="7" style="text-align:center;padding:1.5rem;" class="muted">No emergency requests match the selected filters.</td></tr>`;
      return;
    }

    tbody.innerHTML = filtered
      .map((r) => {
        const options = this.statuses
          .map((st) => `<option value="${st}" ${r.status === st ? "selected" : ""}>${st}</option>`)
          .join("");
        return `
          <tr data-req-id="${r.id}">
            <td>
              <strong>#${r.id}</strong><br/>
              <span class="tag ${r.is_sample ? "tag-sample" : "tag-citizen"}">${r.is_sample ? "Sample Data" : "Submitted"}</span>
            </td>
            <td>
              <strong>${FG.escapeHtml(r.requester_name)}</strong><br/>
              <span class="muted">${FG.escapeHtml(r.location_name)}</span>
            </td>
            <td>
              <strong>${FG.escapeHtml(r.need_category)}</strong><br/>
              <span class="tag tag-green">${FG.escapeHtml(r.quantity_required)}</span>
            </td>
            <td><strong>${FG.formatNumber(r.people_affected)}</strong></td>
            <td style="max-width:220px;">
              <span>${FG.escapeHtml(r.additional_info || "—")}</span><br/>
              <span class="muted" style="font-size:0.72rem;">Logged: ${FG.escapeHtml(r.created_at.replace("T", " "))}</span>
            </td>
            <td>
              <div class="admin-status-controls">
                <select class="select-input select-sm req-status-select">${options}</select>
                <input type="text" class="text-input input-sm req-notes-input" value="${FG.escapeHtml(r.coordinator_notes || "")}" placeholder="Coordinator notes..." />
              </div>
            </td>
            <td>
              <button type="button" class="btn btn-primary btn-sm req-save-btn">Update</button>
            </td>
          </tr>`;
      })
      .join("");

    tbody.querySelectorAll(".req-save-btn").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const row = btn.closest("tr");
        const reqId = Number(row.dataset.reqId);
        const status = row.querySelector(".req-status-select").value;
        const notes = row.querySelector(".req-notes-input").value.trim();

        btn.disabled = true;
        btn.textContent = "Saving...";
        try {
          await FG.fetchJson(`/api/requests/${reqId}`, {
            method: "PATCH",
            body: JSON.stringify({ status, coordinator_notes: notes }),
          });
          FG.showToast(`Request #${reqId} updated to "${status}".`);
          await Promise.all([FGMain.loadRequests(), FGMain.loadOverview()]);
        } catch (err) {
          FG.showError(err.message);
        } finally {
          btn.disabled = false;
          btn.textContent = "Update";
        }
      });
    });
  },

  bindEvents() {
    ["adminStatusFilter", "adminLocationFilter", "adminCategoryFilter"].forEach((id) => {
      document.getElementById(id).addEventListener("change", () => {
        this.renderRequestsTable(
          FG.state.requests,
          FG.state.overview ? FG.state.overview.request_totals : null
        );
      });
    });

    document.getElementById("adminSearchInput").addEventListener("input", () => {
      this.renderRequestsTable(
        FG.state.requests,
        FG.state.overview ? FG.state.overview.request_totals : null
      );
    });
  },
};
