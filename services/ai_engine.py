"""Transparent, rule-assisted AI intelligence engine for FloodGuard AI."""

from datetime import datetime
import math

RISK_COLOR_MAP = {
    "Low": "#22c55e",       # Green
    "Moderate": "#eab308",  # Yellow
    "High": "#f97316",      # Orange
    "Critical": "#ef4444",  # Red
}


def risk_level_from_score(score):
    """Map numeric 0-100 risk score to Low / Moderate / High / Critical."""
    if score >= 75:
        return "Critical"
    if score >= 50:
        return "High"
    if score >= 25:
        return "Moderate"
    return "Low"


def assess_flood_risk(location, weather):
    """Feature 2: AI Flood Risk Prediction using weather, history, and geography."""
    current = weather["current"]
    summary = weather["summary"]

    rain_now = float(current.get("precipitation_mm", 0))
    rain_24h = float(summary.get("rain_24h_mm", 0))
    rain_72h = float(summary.get("rain_72h_mm", 0))

    hist_events = int(location.get("historical_flood_events_5yr", 2))
    elevation_m = float(location.get("elevation_m", 50))
    drainage_score = int(location.get("drainage_score", 5))

    # 1. Current rainfall factor (0-25 pts)
    current_rain_pts = min(25.0, rain_now * 2.5)

    # 2. Forecasted rainfall factor (0-35 pts): combines 24h peak + 72h accumulation
    forecast_rain_pts = min(35.0, (rain_24h * 0.42) + (rain_72h * 0.14))

    # 3. Historical flood exposure (0-20 pts)
    historical_pts = min(20.0, hist_events * 2.0)

    # 4. Geographical & drainage vulnerability (0-20 pts)
    elev_pts = 10.0 if elevation_m <= 20 else (6.5 if elevation_m <= 75 else (3.5 if elevation_m <= 200 else 1.5))
    drain_pts = max(0.0, (10 - drainage_score) * 1.1)
    geo_pts = min(20.0, round(elev_pts + drain_pts, 1))

    total_score = int(min(100, round(current_rain_pts + forecast_rain_pts + historical_pts + geo_pts)))
    risk_level = risk_level_from_score(total_score)

    contributing_factors = [
        {
            "label": "Current Rainfall Intensity",
            "score": round(current_rain_pts, 1),
            "max_score": 25,
            "detail": f"{rain_now:.1f} mm/h observed ({current.get('condition', 'N/A')}).",
        },
        {
            "label": "24-72h Forecasted Rainfall",
            "score": round(forecast_rain_pts, 1),
            "max_score": 35,
            "detail": f"{rain_24h:.1f} mm in 24h; {rain_72h:.1f} mm cumulative over 72h.",
        },
        {
            "label": "Historical Flood Exposure (Sample)",
            "score": round(historical_pts, 1),
            "max_score": 20,
            "detail": f"{hist_events} recorded flood events in 5 years ({location.get('river_basin', 'Local basin')}).",
        },
        {
            "label": "Terrain & Drainage Vulnerability",
            "score": round(geo_pts, 1),
            "max_score": 20,
            "detail": f"Elevation {int(elevation_m)} m, drainage score {drainage_score}/10.",
        },
    ]

    if risk_level == "Critical":
        impact = (
            "Severe waterlogging and riverbank overflow likely in low-lying wards within 24 hours. "
            "Road access and clean water supply lines face high disruption risk."
        )
        actions = [
            "Activate temporary relief shelters and pre-position safe drinking water tankers.",
            "Issue community advisories for low-elevation households to safeguard documents and medicines.",
            "Stage dry food packets, tarpaulins, and emergency medical kits at ward collection points.",
        ]
    elif risk_level == "High":
        impact = (
            "Significant surface runoff and localized inundation expected in poorly drained pockets. "
            "Ground-floor storage and local transport may be disrupted."
        )
        actions = [
            "Verify drainage pump readiness and inspect nearby shelter facilities.",
            "Stock 48-hour buffers of bottled water, dry rations, and basic first-aid supplies.",
            "Monitor hourly rainfall updates and prioritize pending citizen requests in this zone.",
        ]
    elif risk_level == "Moderate":
        impact = (
            "Manageable water accumulation possible during peak showers; vulnerable households near "
            "drains or riverbanks should stay alert."
        )
        actions = [
            "Keep emergency supply inventories updated and coordinate with local ward volunteers.",
            "Clear local stormwater inlets and review response routes.",
        ]
    else:
        impact = (
            "Low flood likelihood based on current and forecasted rainfall. Monitor secondary weather "
            "hazards such as heat or cold stress if temperatures are extreme."
        )
        actions = [
            "Maintain routine preparedness stocks and monitor 72-hour forecast updates.",
        ]

    return {
        "risk_score": total_score,
        "risk_level": risk_level,
        "color": RISK_COLOR_MAP[risk_level],
        "contributing_factors": contributing_factors,
        "expected_weather_impact": impact,
        "preparedness_actions": actions,
        "official_warning": {
            "active": bool(location.get("official_warning_active", False)),
            "text": location.get(
                "official_warning_text",
                "Sample Authority Feed: No official flood warning active.",
            ),
            "source_label": "Sample Authority Feed (Distinct from AI Estimate)",
        },
        "disclaimer": (
            "AI-Estimated Risk: Decision-support assessment derived from Open-Meteo forecasts "
            "and baseline geography. It is not a guaranteed prediction or official government alert."
        ),
    }


def generate_weather_to_needs(weather):
    """Feature 1: Connect current & upcoming weather conditions with emergency supply requirements."""
    current = weather["current"]
    summary = weather["summary"]
    daily = weather.get("daily_forecast", [])

    temp = float(current.get("temperature_c", 25))
    humidity = int(current.get("humidity_pct", 60))
    rain_now = float(current.get("precipitation_mm", 0))
    rain_24h = float(summary.get("rain_24h_mm", 0))
    cond_group = current.get("condition_group", "clear")

    min_temp_48h = min([d.get("temp_min_c", temp) for d in daily[:2]], default=temp)
    max_temp_48h = max([d.get("temp_max_c", temp) for d in daily[:2]], default=temp)

    insights = []

    if rain_24h >= 25 or rain_now >= 4 or cond_group in ("heavy_rain", "storm"):
        insights.append(
            {
                "trigger": "Heavy Rainfall & Storm Risk",
                "priority": "High",
                "badge_color": "#ef4444" if rain_24h >= 50 else "#f97316",
                "supplies": [
                    "Safe Drinking Water",
                    "Dry Food Packets",
                    "Temporary Shelter Tarpaulins",
                    "Water Purification Tablets",
                ],
                "reasoning": (
                    f"Forecasted {rain_24h:.1f} mm rain in 24h ({rain_now:.1f} mm/h current) increases "
                    "water-source contamination and household displacement risk."
                ),
            }
        )
    elif rain_24h >= 8 or rain_now >= 0.8 or cond_group in ("rain", "drizzle"):
        insights.append(
            {
                "trigger": "Moderate / Persistent Rainfall",
                "priority": "Medium",
                "badge_color": "#eab308",
                "supplies": [
                    "Drinking Water Reserves",
                    "Waterproof Tarpaulins",
                    "Basic Medicines",
                ],
                "reasoning": (
                    f"Steady rain ({rain_24h:.1f} mm / 24h) can cause localized waterlogging and disrupt "
                    "daily food/water access in low-lying lanes."
                ),
            }
        )

    if temp >= 35 or max_temp_48h >= 37:
        insights.append(
            {
                "trigger": "Extreme Heat Exposure",
                "priority": "High" if temp >= 39 or max_temp_48h >= 40 else "Medium",
                "badge_color": "#f97316",
                "supplies": [
                    "Drinking Water",
                    "ORS & Cooling Supplies",
                    "Shade / Temporary Cooling Shelters",
                ],
                "reasoning": (
                    f"High temperature ({temp:.1f}°C now, peak {max_temp_48h:.1f}°C) elevates dehydration "
                    "and heatstroke risk, especially for outdoor workers and elderly residents."
                ),
            }
        )

    if temp <= 14 or min_temp_48h <= 12:
        insights.append(
            {
                "trigger": "Cold Weather / Night Chill",
                "priority": "High" if min_temp_48h <= 8 else "Medium",
                "badge_color": "#2563eb",
                "supplies": [
                    "Thermal Blankets",
                    "Warm Clothing",
                    "Hot Meal / Dry Ration Kits",
                ],
                "reasoning": (
                    f"Low temperatures ({temp:.1f}°C current, night low {min_temp_48h:.1f}°C) increase "
                    "hypothermia and respiratory illness risks in temporary shelters."
                ),
            }
        )

    if humidity >= 80 and (rain_24h >= 5 or rain_now > 0):
        insights.append(
            {
                "trigger": "High Humidity & Standing Water",
                "priority": "Medium",
                "badge_color": "#0d9488",
                "supplies": [
                    "Antiseptic & Hygiene Kits",
                    "Mosquito Nets",
                    "Fever / Diarrhea Medicines",
                ],
                "reasoning": (
                    f"Humidity at {humidity}% combined with surface moisture accelerates vector-borne "
                    "and waterborne illness risks after rainfall."
                ),
            }
        )

    if not insights:
        insights.append(
            {
                "trigger": "Stable Weather Conditions",
                "priority": "Routine",
                "badge_color": "#22c55e",
                "supplies": [
                    "Baseline Drinking Water Buffer",
                    "Standard First-Aid Kits",
                    "Emergency Flashlights",
                ],
                "reasoning": (
                    f"Mild weather ({temp:.1f}°C, {rain_24h:.1f} mm rain/24h) supports routine "
                    "preparedness stocking without acute weather escalation."
                ),
            }
        )

    return insights


def generate_location_recommendations(location, weather, risk_assessment):
    """Feature 7: Ranked weather-based supply recommendations with clear explanations."""
    current = weather["current"]
    summary = weather["summary"]
    temp = float(current.get("temperature_c", 25))
    humidity = int(current.get("humidity_pct", 60))
    rain_24h = float(summary.get("rain_24h_mm", 0))
    risk_level = risk_assessment["risk_level"]

    recommendations = []

    # 1. Drinking water (always critical in flood, rain, or heat)
    if rain_24h >= 15 or risk_level in ("High", "Critical"):
        water_reason = (
            f"Heavy rainfall ({rain_24h:.1f} mm / 24h) and {risk_level.lower()} flood risk can "
            "contaminate local wells and tap pipelines."
        )
    elif temp >= 35:
        water_reason = f"High heat ({temp:.1f}°C) sharply increases daily hydration demand per person."
    else:
        water_reason = "Essential baseline reserve to ensure uninterrupted safe hydration during advisories."

    recommendations.append(
        {
            "rank": 1,
            "item": "Safe Drinking Water & Purification Tablets",
            "category": "Drinking water",
            "urgency": "Immediate" if risk_level in ("High", "Critical") or temp >= 37 else "Standard",
            "reason": water_reason,
        }
    )

    # 2. Food
    if rain_24h >= 15 or risk_level in ("High", "Critical"):
        food_reason = (
            "Waterlogging and power interruptions prevent normal cooking; ready-to-eat dry food "
            "packets sustain households safely."
        )
    else:
        food_reason = "Supports vulnerable households and relief camps with non-perishable nutrition."
    recommendations.append(
        {
            "rank": 2,
            "item": "Dry Food Packets & Ready-to-Eat Rations",
            "category": "Food",
            "urgency": "Immediate" if risk_level in ("High", "Critical") else "Recommended",
            "reason": food_reason,
        }
    )

    # 3. Shelter or Cooling depending on weather
    if rain_24h >= 12 or risk_level in ("Moderate", "High", "Critical"):
        recommendations.append(
            {
                "rank": 3,
                "item": "Temporary Shelter Materials & Waterproof Tarpaulins",
                "category": "Temporary shelter",
                "urgency": "Immediate" if risk_level in ("High", "Critical") else "Preparedness",
                "reason": (
                    f"Low elevation ({location.get('elevation_m', 20)} m) and {rain_24h:.1f} mm rain forecast "
                    "pose inundation risks for ground-level homes."
                ),
            }
        )
    elif temp >= 35:
        recommendations.append(
            {
                "rank": 3,
                "item": "ORS Packets & Cooling Relief Kits",
                "category": "Other essential supplies",
                "urgency": "Immediate",
                "reason": f"Temperature of {temp:.1f}°C requires electrolyte replacement and heat-relief supplies.",
            }
        )

    # 4. Medicines & Hygiene
    med_reason = (
        f"High humidity ({humidity}%) and potential floodwater exposure increase fever, skin infection, "
        "and waterborne illness risks."
        if humidity >= 75 or rain_24h >= 10
        else "Standard medical readiness for fever, dehydration, and minor injuries."
    )
    recommendations.append(
        {
            "rank": len(recommendations) + 1,
            "item": "Basic Medicines, ORS & Hygiene Kits",
            "category": "Medicines",
            "urgency": "Recommended",
            "reason": med_reason,
        }
    )

    # 5. Blankets & warm clothing when cool or sheltering
    if temp <= 18 or risk_level in ("High", "Critical"):
        blanket_reason = (
            f"Cool temperatures ({temp:.1f}°C) require thermal protection for exposed households."
            if temp <= 18
            else "Displaced families in temporary relief camps need dry bedding and warm clothing overnight."
        )
        recommendations.append(
            {
                "rank": len(recommendations) + 1,
                "item": "Blankets & Dry Warm Clothing",
                "category": "Blankets and clothing",
                "urgency": "Immediate" if temp <= 14 else "Preparedness",
                "reason": blanket_reason,
            }
        )

    return recommendations


def predict_smart_needs(
    location,
    weather,
    risk_assessment,
    loc_request_stats=None,
    loc_category_stats=None,
    adjustment=None,
):
    """Feature 6: Estimate essential supply quantities with transparent assumptions & coordinator overrides."""
    loc_request_stats = loc_request_stats or {}
    loc_category_stats = loc_category_stats or []
    adjustment = adjustment or {}

    reported_active_people = int(loc_request_stats.get("active_people_affected", 0))
    incoming_requests = int(loc_request_stats.get("active_request_count", 0))
    sample_baseline = int(location.get("population_baseline", 200))

    risk_level = risk_assessment["risk_level"]
    temp = float(weather["current"].get("temperature_c", 25))
    rain_24h = float(weather["summary"].get("rain_24h_mm", 0))

    # Determine estimated affected population cleanly
    if adjustment.get("adjusted_affected_people") is not None:
        estimated_people = int(adjustment["adjusted_affected_people"])
        people_source = "Coordinator Adjusted Estimate"
    elif reported_active_people > 0:
        # Combine reported active people with weather-scaled baseline community exposure
        weather_exposure_ratio = {"Low": 0.15, "Moderate": 0.4, "High": 0.75, "Critical": 1.0}[risk_level]
        projected_exposure = int(round(sample_baseline * weather_exposure_ratio))
        estimated_people = max(reported_active_people, projected_exposure)
        people_source = "Reported Active Requests + Risk Exposure Model"
    else:
        weather_exposure_ratio = {"Low": 0.2, "Moderate": 0.45, "High": 0.8, "Critical": 1.0}[risk_level]
        estimated_people = max(50, int(round(sample_baseline * weather_exposure_ratio)))
        people_source = "Sample Baseline Exposure (No active requests yet)"

    buffer_days = int(adjustment.get("buffer_days", 2))
    water_ppd = float(adjustment.get("water_per_person_day", 3.0))
    food_ppd = float(adjustment.get("food_per_person_day", 2.0))
    blanket_ratio = float(adjustment.get("blanket_ratio", 0.25))

    # Weather severity multiplier
    severity_mult_map = {"Low": 1.0, "Moderate": 1.2, "High": 1.45, "Critical": 1.75}
    severity_multiplier = severity_mult_map[risk_level]
    heat_water_boost = 1.25 if temp >= 36 else 1.0
    cold_blanket_boost = 2.0 if temp <= 14 else (1.35 if rain_24h >= 25 else 1.0)
    shelter_ratio = {"Low": 0.05, "Moderate": 0.12, "High": 0.25, "Critical": 0.40}[risk_level]

    # Factor in previously reported category quantities so incoming requests influence totals
    reported_by_cat = {row["need_category"]: int(row.get("total_quantity_numeric", 0)) for row in loc_category_stats}

    water_litres = int(
        round(estimated_people * water_ppd * buffer_days * severity_multiplier * heat_water_boost)
    )
    water_litres = max(water_litres, reported_by_cat.get("Drinking water", 0))

    food_packets = int(round(estimated_people * food_ppd * buffer_days * severity_multiplier))
    food_packets = max(food_packets, reported_by_cat.get("Food", 0))

    blankets = int(math.ceil(estimated_people * blanket_ratio * cold_blanket_boost))
    blankets = max(blankets, reported_by_cat.get("Blankets and clothing", 0))

    medicine_kits = int(math.ceil((estimated_people / 20.0) * severity_multiplier))
    medicine_kits = max(medicine_kits, reported_by_cat.get("Medicines", 0))

    shelter_kits = int(math.ceil((estimated_people * shelter_ratio) / 5.0))  # 1 family shelter kit per 5 people
    shelter_kits = max(shelter_kits, reported_by_cat.get("Temporary shelter", 0))

    return {
        "location_id": location["id"],
        "location_name": location["name"],
        "estimated_people_affected": estimated_people,
        "people_source": people_source,
        "reported_active_people": reported_active_people,
        "incoming_active_requests": incoming_requests,
        "weather_severity_multiplier": severity_multiplier,
        "assumptions": {
            "buffer_days": buffer_days,
            "water_per_person_day": water_ppd,
            "food_per_person_day": food_ppd,
            "blanket_ratio": blanket_ratio,
            "heat_water_boost": heat_water_boost,
            "cold_blanket_boost": cold_blanket_boost,
            "is_coordinator_adjusted": bool(adjustment),
            "notes": adjustment.get("notes", ""),
        },
        "predicted_supplies": [
            {
                "key": "water",
                "name": "Drinking Water",
                "quantity": water_litres,
                "unit": "litres",
                "reported_demand": reported_by_cat.get("Drinking water", 0),
                "formula": f"{estimated_people} people × {water_ppd} L/day × {buffer_days}d × {severity_multiplier}x severity",
            },
            {
                "key": "food",
                "name": "Food Packets",
                "quantity": food_packets,
                "unit": "packets",
                "reported_demand": reported_by_cat.get("Food", 0),
                "formula": f"{estimated_people} people × {food_ppd} pkts/day × {buffer_days}d × {severity_multiplier}x severity",
            },
            {
                "key": "blankets",
                "name": "Blankets",
                "quantity": blankets,
                "unit": "units",
                "reported_demand": reported_by_cat.get("Blankets and clothing", 0),
                "formula": f"{estimated_people} people × {blanket_ratio} ratio × {cold_blanket_boost}x weather factor",
            },
            {
                "key": "medicines",
                "name": "Medical & Hygiene Kits",
                "quantity": medicine_kits,
                "unit": "kits",
                "reported_demand": reported_by_cat.get("Medicines", 0),
                "formula": f"1 kit per 20 people × {severity_multiplier}x severity",
            },
            {
                "key": "shelter",
                "name": "Temporary Shelter Kits",
                "quantity": shelter_kits,
                "unit": "family kits",
                "reported_demand": reported_by_cat.get("Temporary shelter", 0),
                "formula": f"({int(shelter_ratio * 100)}% shelter need ÷ 5 people/family)",
            },
        ],
    }


def analyze_future_impact(location_entries):
    """Feature 4: Analyze 24-72 hour forecast across monitored locations."""
    rising_risk_locations = []
    total_rain_24h = 0.0
    total_rain_48h = 0.0
    total_rain_72h = 0.0
    location_trajectories = []

    for entry in location_entries:
        loc = entry["location"]
        weather = entry["weather"]
        risk = entry["risk"]
        hourly_72 = weather.get("hourly_72h", [])

        r24 = round(sum(h["precipitation_mm"] for h in hourly_72[:24]), 1)
        r24_48 = round(sum(h["precipitation_mm"] for h in hourly_72[24:48]), 1)
        r48_72 = round(sum(h["precipitation_mm"] for h in hourly_72[48:72]), 1)
        total_rain_24h += r24
        total_rain_48h += r24_48
        total_rain_72h += r48_72

        # Estimate future peak score in next 48-72h
        peak_day_rain = max(r24, r24_48, r48_72)
        projected_score = min(100, int(round(risk["risk_score"] + max(0.0, (peak_day_rain - r24) * 0.65))))
        projected_level = risk_level_from_score(projected_score)
        delta = projected_score - risk["risk_score"]

        if delta >= 6 or (r24_48 > r24 + 5) or projected_level in ("High", "Critical"):
            rising_risk_locations.append(
                {
                    "location_id": loc["id"],
                    "location_name": loc["name"],
                    "current_level": risk["risk_level"],
                    "projected_level": projected_level,
                    "current_score": risk["risk_score"],
                    "projected_score": projected_score,
                    "rain_24h_mm": r24,
                    "rain_24_48h_mm": r24_48,
                    "rain_48_72h_mm": r48_72,
                    "reason": (
                        f"Rainfall projected to shift from {r24:.1f} mm (0-24h) to "
                        f"{max(r24_48, r48_72):.1f} mm in 24-72h window."
                    ),
                }
            )

        location_trajectories.append(
            {
                "location_id": loc["id"],
                "location_name": loc["name"],
                "rain_0_24h": r24,
                "rain_24_48h": r24_48,
                "rain_48_72h": r48_72,
                "risk_level": risk["risk_level"],
                "projected_level": projected_level,
            }
        )

    rising_risk_locations.sort(key=lambda x: x["projected_score"], reverse=True)
    count = max(1, len(location_entries))
    avg_24 = round(total_rain_24h / count, 1)
    avg_48 = round(total_rain_48h / count, 1)
    avg_72 = round(total_rain_72h / count, 1)

    if avg_48 > avg_24 * 1.15:
        trend_summary = "Intensifying rainfall expected in the 24–48 hour window across monitored basins."
    elif avg_72 < avg_24 * 0.7 and avg_24 > 5:
        trend_summary = "Peak rainfall occurs in the first 24 hours, tapering off toward Day 3."
    elif avg_24 + avg_48 + avg_72 < 10:
        trend_summary = "Generally dry 72-hour window; monitor temperature extremes and water reserves."
    else:
        trend_summary = "Steady intermittent rainfall expected over the next 72 hours."

    community_impacts = [
        "Potential transport slowdowns and localized waterlogging in low-drainage wards.",
        "Elevated contamination risk for shallow drinking-water sources during heavy rain windows.",
        "Increased demand for pre-positioned dry rations, tarpaulins, and basic medical kits.",
    ] if (avg_24 + avg_48) >= 15 else [
        "Minimal flood disruption expected; focus on heat/cold resilience and routine stock readiness.",
    ]

    supplies_to_prepare = [
        "Safe Drinking Water & Purification Tablets",
        "Dry Food Packets",
        "Waterproof Shelter Tarpaulins",
        "Medical & Hygiene Kits",
    ] if (avg_24 + avg_48) >= 15 else [
        "Drinking Water Reserves",
        "First-Aid & ORS Kits",
        "Weather-appropriate Bedding",
    ]

    return {
        "trend_summary": trend_summary,
        "window_averages_mm": {
            "0_24h": avg_24,
            "24_48h": avg_48,
            "48_72h": avg_72,
        },
        "rising_risk_locations": rising_risk_locations[:5],
        "location_trajectories": location_trajectories,
        "community_impacts": community_impacts,
        "supplies_to_prepare": supplies_to_prepare,
    }


def generate_three_day_calendar(location, weather, risk_assessment, affected_people=200):
    """Part 3: Interactive 3-Day Emergency Need Forecast Calendar."""
    daily_list = weather.get("daily_forecast", [])
    # Skip index 0 if 4 days present or use first 3 upcoming days starting today/tomorrow
    # Using days 0, 1, 2 gives immediate actionable 3-day operational calendar (Today + Next 2 Days)
    three_days = daily_list[:3]
    calendar_days = []

    for idx, day in enumerate(three_days):
        rain_mm = float(day.get("precipitation_sum_mm", 0))
        tmax = float(day.get("temp_max_c", 28))
        tmin = float(day.get("temp_min_c", 20))
        prob = int(day.get("precip_probability_max", 0))
        cond = day.get("condition", "Variable")
        icon = day.get("icon", "cloud")

        # Day-specific severity score combining location vulnerability + day's rain
        base_geo_score = (10 - int(location.get("drainage_score", 5))) * 2 + int(
            location.get("historical_flood_events_5yr", 3)
        ) * 1.8
        day_score = int(min(100, round(base_geo_score + rain_mm * 0.95)))
        severity = risk_level_from_score(day_score)
        color = RISK_COLOR_MAP[severity]

        # Determine focused preparation supplies for this day
        if rain_mm >= 25:
            prep_headline = "Drinking water, dry food & temporary shelter supplies"
            supplies = [
                f"Drinking Water: {affected_people * 4} litres",
                f"Dry Food Packets: {affected_people * 2}",
                f"Temporary Shelter Tarpaulins: {max(5, affected_people // 15)} kits",
                "Water Purification Tablets & First-Aid Kits",
            ]
            guidance = "High runoff expected. Pre-stage shelter kits and protect drinking water storage."
        elif rain_mm >= 8:
            prep_headline = "Drinking water, dry rations & rainproof covers"
            supplies = [
                f"Drinking Water: {affected_people * 3} litres",
                f"Food Packets: {affected_people * 2}",
                "Hygiene & Sanitation Kits",
                "Rainproof Tarpaulins for vulnerable homes",
            ]
            guidance = "Continued rainfall may slow road deliveries; keep local ward buffer stocked."
        elif tmax >= 36:
            prep_headline = "Clean drinking water, ORS & cooling supplies"
            supplies = [
                f"Drinking Water: {affected_people * 4} litres",
                f"ORS & Cooling Packs: {affected_people}",
                "Mobile Shade / Health Check Points",
            ]
            guidance = "High daytime heat expected. Prioritize hydration stations for vulnerable groups."
        elif tmin <= 13:
            prep_headline = "Blankets, warm clothing & hot meal rations"
            supplies = [
                f"Thermal Blankets: {max(20, int(affected_people * 0.5))}",
                f"Warm Clothing Sets: {max(15, int(affected_people * 0.35))}",
                f"Dry Food Rations: {affected_people * 2} packets",
            ]
            guidance = "Cold night temperatures expected. Distribute dry bedding and warm clothing."
        else:
            prep_headline = "Clean drinking water & hygiene/recovery supplies"
            supplies = [
                f"Drinking Water: {affected_people * 2} litres",
                "Hygiene & Mosquito Protection Kits",
                "Standard Emergency Medical Kits",
            ]
            guidance = "Lower rainfall pressure allows safe distribution, clean-up, and hygiene support."

        try:
            dt = datetime.strptime(day["date"], "%Y-%m-%d")
            friendly_date = dt.strftime("%a, %d %b")
        except Exception:
            friendly_date = day.get("date", f"Day {idx + 1}")

        calendar_days.append(
            {
                "day_number": idx + 1,
                "day_label": f"Day {idx + 1}",
                "date": day.get("date"),
                "friendly_date": friendly_date,
                "weather_condition": cond,
                "icon": icon,
                "temp_min_c": tmin,
                "temp_max_c": tmax,
                "precipitation_sum_mm": rain_mm,
                "precip_probability_max": prob,
                "severity": severity,
                "color": color,
                "preparation_headline": prep_headline,
                "recommended_supplies": supplies,
                "guidance": guidance,
            }
        )

    return calendar_days
