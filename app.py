"""Flask backend and REST API for FloodGuard AI."""

from concurrent.futures import ThreadPoolExecutor
from flask import Flask, jsonify, render_template, request

from config import (
    EMERGENCY_CATEGORIES,
    LOCATIONS_BY_ID,
    MONITORED_LOCATIONS,
    REQUEST_STATUSES,
    SIMULATION_SCENARIOS,
)
import database as db
from services.ai_engine import (
    analyze_future_impact,
    assess_flood_risk,
    generate_location_recommendations,
    generate_three_day_calendar,
    generate_weather_to_needs,
    predict_smart_needs,
)
from services.weather_service import (
    fetch_weather_for_coordinates,
    search_city_geocoding,
)

app = Flask(__name__)
db.init_db()


def _fetch_location_weather_and_risk(loc, scenario="live"):
    """Helper to fetch weather and compute flood risk for a monitored location."""
    weather = fetch_weather_for_coordinates(
        loc["lat"], loc["lon"], location_id=loc["id"], scenario=scenario
    )
    risk = assess_flood_risk(loc, weather)
    return {"location": loc, "weather": weather, "risk": risk}


@app.route("/")
@app.route("/dashboard")
@app.route("/weather")
@app.route("/map")
@app.route("/report")
@app.route("/intelligence")
@app.route("/calendar")
@app.route("/admin")
def index():
    """Render the main FloodGuard AI application shell."""
    path = request.path.strip("/") or "dashboard"
    return render_template(
        "index.html",
        initial_view=path,
        locations=MONITORED_LOCATIONS,
        categories=EMERGENCY_CATEGORIES,
        statuses=REQUEST_STATUSES,
        scenarios=list(SIMULATION_SCENARIOS.values()),
    )


@app.route("/api/overview", methods=["GET"])
def api_overview():
    """Return full synchronized state for Dashboard, Map, Intelligence, Calendar, and Admin."""
    selected_id = request.args.get("location_id", MONITORED_LOCATIONS[0]["id"])
    scenario = request.args.get("scenario", "live")
    if scenario not in SIMULATION_SCENARIOS:
        scenario = "live"

    if selected_id not in LOCATIONS_BY_ID:
        selected_id = MONITORED_LOCATIONS[0]["id"]

    # Fetch weather for all monitored regions in parallel
    with ThreadPoolExecutor(max_workers=len(MONITORED_LOCATIONS)) as executor:
        location_entries = list(
            executor.map(
                lambda loc: _fetch_location_weather_and_risk(loc, scenario),
                MONITORED_LOCATIONS,
            )
        )

    aggregates = db.get_request_aggregates()
    by_location_req = aggregates["by_location"]
    by_loc_cat = aggregates["by_location_category"]

    # Group category stats per location
    cat_by_loc = {}
    for row in by_loc_cat:
        cat_by_loc.setdefault(row["location_id"], []).append(row)

    # Enrich each location summary
    locations_summary = []
    selected_entry = None
    high_risk_count = 0
    weather_alerts = []
    any_simulated = False
    data_source_labels = set()

    for entry in location_entries:
        loc = entry["location"]
        weather = entry["weather"]
        risk = entry["risk"]
        req_stats = by_location_req.get(loc["id"], {})

        if weather.get("is_simulated"):
            any_simulated = True
        data_source_labels.add(weather.get("data_source_label", "Unknown"))

        if risk["risk_level"] in ("High", "Critical"):
            high_risk_count += 1
            weather_alerts.append(
                {
                    "location_id": loc["id"],
                    "location_name": loc["name"],
                    "severity": risk["risk_level"],
                    "color": risk["color"],
                    "type": "AI-Estimated Flood Risk",
                    "message": (
                        f"{risk['risk_level']} risk (Score {risk['risk_score']}/100): "
                        f"{weather['summary']['rain_24h_mm']} mm rain expected in 24h."
                    ),
                    "official_active": risk["official_warning"]["active"],
                }
            )
        elif weather["current"]["temperature_c"] >= 37:
            weather_alerts.append(
                {
                    "location_id": loc["id"],
                    "location_name": loc["name"],
                    "severity": "Moderate",
                    "color": "#f97316",
                    "type": "Heat Advisory",
                    "message": f"High heat ({weather['current']['temperature_c']}°C) — hydration & ORS supplies advised.",
                    "official_active": risk["official_warning"]["active"],
                }
            )
        elif weather["current"]["temperature_c"] <= 12:
            weather_alerts.append(
                {
                    "location_id": loc["id"],
                    "location_name": loc["name"],
                    "severity": "Moderate",
                    "color": "#2563eb",
                    "type": "Cold Weather Advisory",
                    "message": f"Low temperature ({weather['current']['temperature_c']}°C) — blankets & warm clothing advised.",
                    "official_active": risk["official_warning"]["active"],
                }
            )

        if loc["id"] == selected_id:
            selected_entry = entry

        locations_summary.append(
            {
                "id": loc["id"],
                "name": loc["name"],
                "state": loc["state"],
                "lat": loc["lat"],
                "lon": loc["lon"],
                "elevation_m": loc["elevation_m"],
                "river_basin": loc["river_basin"],
                "drainage_score": loc["drainage_score"],
                "historical_flood_events_5yr": loc["historical_flood_events_5yr"],
                "historical_flood_note": loc["historical_flood_note"],
                "population_baseline": loc["population_baseline"],
                "zone_radius_m": loc["zone_radius_m"],
                "current": weather["current"],
                "rain_24h_mm": weather["summary"]["rain_24h_mm"],
                "rain_72h_mm": weather["summary"]["rain_72h_mm"],
                "data_source": weather["data_source"],
                "data_source_label": weather["data_source_label"],
                "is_simulated": weather["is_simulated"],
                "risk": risk,
                "requests": {
                    "total_requests": req_stats.get("request_count", 0),
                    "active_requests": req_stats.get("active_request_count", 0),
                    "active_people_affected": req_stats.get("active_people_affected", 0),
                },
            }
        )

    sel_loc = selected_entry["location"]
    sel_weather = selected_entry["weather"]
    sel_risk = selected_entry["risk"]
    sel_req_stats = by_location_req.get(sel_loc["id"], {})
    sel_cat_stats = cat_by_loc.get(sel_loc["id"], [])
    adjustment = db.get_coordinator_adjustment(sel_loc["id"])

    weather_to_needs = generate_weather_to_needs(sel_weather)
    recommendations = generate_location_recommendations(sel_loc, sel_weather, sel_risk)
    smart_needs = predict_smart_needs(
        sel_loc, sel_weather, sel_risk, sel_req_stats, sel_cat_stats, adjustment
    )
    future_impact = analyze_future_impact(location_entries)
    three_day_calendar = generate_three_day_calendar(
        sel_loc,
        sel_weather,
        sel_risk,
        affected_people=smart_needs["estimated_people_affected"],
    )

    # Calculate aggregate predicted needs across all monitored regions for dashboard overview
    network_supplies = {
        "Drinking Water (L)": 0,
        "Food Packets": 0,
        "Blankets": 0,
        "Medical Kits": 0,
        "Shelter Kits": 0,
    }
    for entry in location_entries:
        l_id = entry["location"]["id"]
        l_adj = db.get_coordinator_adjustment(l_id)
        l_needs = predict_smart_needs(
            entry["location"],
            entry["weather"],
            entry["risk"],
            by_location_req.get(l_id, {}),
            cat_by_loc.get(l_id, []),
            l_adj,
        )
        supplies_map = {s["key"]: s["quantity"] for s in l_needs["predicted_supplies"]}
        network_supplies["Drinking Water (L)"] += supplies_map.get("water", 0)
        network_supplies["Food Packets"] += supplies_map.get("food", 0)
        network_supplies["Blankets"] += supplies_map.get("blankets", 0)
        network_supplies["Medical Kits"] += supplies_map.get("medicines", 0)
        network_supplies["Shelter Kits"] += supplies_map.get("shelter", 0)

    return jsonify(
        {
            "scenario": scenario,
            "any_simulated_weather": any_simulated,
            "data_sources_summary": sorted(data_source_labels),
            "kpis": {
                "high_risk_areas": high_risk_count,
                "total_monitored_areas": len(MONITORED_LOCATIONS),
                "reported_affected_people": aggregates["totals"]["active_people_affected"],
                "total_people_all_requests": aggregates["totals"]["total_people_reported"],
                "total_requests": aggregates["totals"]["total_requests"],
                "pending_requests": aggregates["totals"]["pending_count"],
                "active_alerts_count": len(weather_alerts),
            },
            "request_totals": aggregates["totals"],
            "requests_by_category": aggregates["by_category"],
            "network_predicted_supplies": network_supplies,
            "weather_alerts": weather_alerts,
            "locations": locations_summary,
            "selected": {
                "location": sel_loc,
                "weather": sel_weather,
                "risk": sel_risk,
                "weather_to_needs": weather_to_needs,
                "recommendations": recommendations,
                "smart_needs": smart_needs,
                "three_day_calendar": three_day_calendar,
            },
            "future_impact": future_impact,
        }
    )


@app.route("/api/weather/search", methods=["GET"])
def api_weather_search():
    """Search global cities using Open-Meteo Geocoding API."""
    q = request.args.get("q", "")
    return jsonify(search_city_geocoding(q))


@app.route("/api/weather/custom", methods=["GET"])
def api_weather_custom():
    """Fetch weather and AI assessment for any custom latitude/longitude."""
    try:
        lat = float(request.args.get("lat"))
        lon = float(request.args.get("lon"))
    except (TypeError, ValueError):
        return jsonify({"error": "Valid lat and lon parameters are required."}), 400

    name = (request.args.get("name") or f"Custom ({lat:.2f}, {lon:.2f})").strip()
    elevation_m = float(request.args.get("elevation_m") or 25)
    scenario = request.args.get("scenario", "live")

    custom_loc = {
        "id": "custom_search",
        "name": name,
        "state": "Custom Searched Location",
        "lat": lat,
        "lon": lon,
        "elevation_m": elevation_m,
        "river_basin": "Custom Coordinates (No local historical baseline)",
        "drainage_score": 5,
        "historical_flood_events_5yr": 2,
        "population_baseline": 200,
        "official_warning_active": False,
        "official_warning_text": "No local authority feed linked for custom searched city.",
    }
    weather = fetch_weather_for_coordinates(lat, lon, location_id="custom_search", scenario=scenario)
    risk = assess_flood_risk(custom_loc, weather)
    w2n = generate_weather_to_needs(weather)
    recs = generate_location_recommendations(custom_loc, weather, risk)
    cal = generate_three_day_calendar(custom_loc, weather, risk, affected_people=200)

    return jsonify(
        {
            "location": custom_loc,
            "weather": weather,
            "risk": risk,
            "weather_to_needs": w2n,
            "recommendations": recs,
            "three_day_calendar": cal,
        }
    )


@app.route("/api/requests", methods=["GET"])
def api_list_requests():
    """List emergency requests with optional status, location, and category filters."""
    status_filter = request.args.get("status")
    location_id = request.args.get("location_id")
    category_filter = request.args.get("category")
    items = db.list_requests(status_filter, location_id, category_filter)
    return jsonify({"requests": items, "aggregates": db.get_request_aggregates()})


@app.route("/api/requests", methods=["POST"])
def api_create_request():
    """Validate and save a new citizen emergency need request in SQLite."""
    payload = request.get_json(silent=True) or {}
    location_id = (payload.get("location_id") or "").strip()
    custom_location = (payload.get("custom_location") or "").strip()
    need_category = (payload.get("need_category") or "").strip()
    quantity_required = (payload.get("quantity_required") or "").strip()

    if location_id in LOCATIONS_BY_ID:
        location_name = LOCATIONS_BY_ID[location_id]["name"]
    elif custom_location:
        location_id = "custom"
        location_name = custom_location
    else:
        return jsonify({"error": "Please select or enter a valid location."}), 400

    try:
        people_affected = int(payload.get("people_affected", 0))
        if people_affected <= 0:
            raise ValueError()
    except (TypeError, ValueError):
        return jsonify({"error": "Number of people affected must be at least 1."}), 400

    if need_category not in EMERGENCY_CATEGORIES:
        return jsonify({"error": "Please select a valid emergency need category."}), 400

    if not quantity_required:
        return jsonify({"error": "Please specify the quantity required."}), 400

    created = db.create_request(
        {
            "requester_name": payload.get("requester_name"),
            "location_id": location_id,
            "location_name": location_name,
            "people_affected": people_affected,
            "need_category": need_category,
            "quantity_required": quantity_required,
            "additional_info": payload.get("additional_info"),
        }
    )
    return jsonify({"message": "Emergency request submitted successfully.", "request": created}), 201


@app.route("/api/requests/<int:req_id>", methods=["PATCH"])
def api_update_request(req_id):
    """Update request status and optional coordinator notes."""
    payload = request.get_json(silent=True) or {}
    status = payload.get("status")
    notes = payload.get("coordinator_notes")

    if status not in REQUEST_STATUSES:
        return jsonify({"error": f"Status must be one of: {', '.join(REQUEST_STATUSES)}"}), 400

    updated = db.update_request_status(req_id, status, notes)
    if not updated:
        return jsonify({"error": "Request not found."}), 404

    return jsonify({"message": "Request status updated.", "request": updated})


@app.route("/api/smart-needs/<location_id>/adjust", methods=["POST"])
def api_save_smart_needs_adjustment(location_id):
    """Save coordinator adjustments for a location's smart needs prediction."""
    if location_id not in LOCATIONS_BY_ID:
        return jsonify({"error": "Unknown location ID."}), 404

    payload = request.get_json(silent=True) or {}
    try:
        saved = db.save_coordinator_adjustment(location_id, payload)
    except (TypeError, ValueError) as exc:
        return jsonify({"error": f"Invalid adjustment values: {exc}"}), 400
    return jsonify({"message": "Coordinator adjustments saved.", "adjustment": saved})


@app.route("/api/smart-needs/<location_id>/adjust", methods=["DELETE"])
def api_reset_smart_needs_adjustment(location_id):
    """Reset coordinator overrides back to AI defaults."""
    if location_id not in LOCATIONS_BY_ID:
        return jsonify({"error": "Unknown location ID."}), 404
    db.reset_coordinator_adjustment(location_id)
    return jsonify({"message": "Reset to AI default parameters."})


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
