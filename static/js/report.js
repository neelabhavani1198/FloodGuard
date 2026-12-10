/* People's Emergency Needs Reporting Form */

window.FGReport = {
  categoryHints: {
    "Drinking water": "e.g., 500 litres or 40 water cans",
    Food: "e.g., 150 dry food packets",
    Medicines: "e.g., 25 basic first-aid & ORS kits",
    "Temporary shelter": "e.g., 12 family tarpaulin kits",
    "Blankets and clothing": "e.g., 60 thermal blankets",
    "Other essential supplies": "e.g., 30 solar torches & hygiene kits",
  },

  bindEvents() {
    const locSelect = document.getElementById("reqLocation");
    const customGroup = document.getElementById("customLocationGroup");
    const customInput = document.getElementById("reqCustomLocation");
    const catSelect = document.getElementById("reqCategory");
    const qtyInput = document.getElementById("reqQuantity");
    const form = document.getElementById("emergencyReportForm");
    const feedback = document.getElementById("reportFeedback");

    locSelect.addEventListener("change", () => {
      const isCustom = locSelect.value === "custom";
      customGroup.classList.toggle("hidden", !isCustom);
      customInput.required = isCustom;
    });

    catSelect.addEventListener("change", () => {
      qtyInput.placeholder = this.categoryHints[catSelect.value] || "Enter quantity and unit";
    });

    form.addEventListener("submit", async (e) => {
      e.preventDefault();
      feedback.classList.add("hidden");
      const btn = document.getElementById("submitReportBtn");
      btn.disabled = true;
      btn.textContent = "Submitting...";

      const payload = {
        requester_name: document.getElementById("reqName").value.trim(),
        location_id: locSelect.value,
        custom_location: customInput.value.trim(),
        people_affected: Number(document.getElementById("reqPeople").value),
        need_category: catSelect.value,
        quantity_required: qtyInput.value.trim(),
        additional_info: document.getElementById("reqInfo").value.trim(),
      };

      try {
        const res = await FG.fetchJson("/api/requests", {
          method: "POST",
          body: JSON.stringify(payload),
        });
        feedback.className = "feedback-box feedback-success";
        feedback.textContent =
          `Request #${res.request.id} submitted for ${res.request.location_name}. Coordinators can now review it in the Admin Portal.`;
        feedback.classList.remove("hidden");

        form.reset();
        customGroup.classList.add("hidden");
        customInput.required = false;
        FG.showToast("Emergency request saved to SQLite.");

        await Promise.all([FGMain.loadRequests(), FGMain.loadOverview()]);
      } catch (err) {
        feedback.className = "feedback-box feedback-error";
        feedback.textContent = err.message;
        feedback.classList.remove("hidden");
      } finally {
        btn.disabled = false;
        btn.textContent = "Submit Emergency Request";
      }
    });
  },

  renderRecentRequests(requests) {
    const container = document.getElementById("recentRequestsList");
    if (!requests.length) {
      container.innerHTML = `<p class="muted">No emergency requests recorded yet.</p>`;
      return;
    }

    container.innerHTML = requests
      .slice(0, 6)
      .map(
        (r) => `
        <div class="quick-need-item">
          <div>
            <strong>#${r.id} • ${FG.escapeHtml(r.need_category)} (${FG.escapeHtml(r.quantity_required)})</strong>
            <p>${FG.escapeHtml(r.location_name)} • ${FG.formatNumber(r.people_affected)} people • By ${FG.escapeHtml(r.requester_name)}</p>
            ${r.additional_info ? `<p class="muted">${FG.escapeHtml(r.additional_info)}</p>` : ""}
          </div>
          <div style="display:flex;flex-direction:column;align-items:flex-end;gap:4px;">
            <span class="tag tag-green">${FG.escapeHtml(r.status)}</span>
            <span class="tag ${r.is_sample ? "tag-sample" : "tag-citizen"}">${r.is_sample ? "Sample" : "Citizen"}</span>
          </div>
        </div>`
      )
      .join("");
  },
};
