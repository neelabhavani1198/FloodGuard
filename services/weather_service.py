"""Open-Meteo weather client with in-memory caching and transparent simulated fallback."""

from datetime import datetime, timedelta
import json
import math
import time
import urllib.error
import urllib.parse
import urllib.request

from config import OPEN_METEO_TIMEOUT_SECONDS, WEATHER_CACHE_TTL_SECONDS

# In-memory cache: {(lat_rounded, lon_rounded): {"fetched_at": ts, "data": dict}}
_WEATHER_CACHE = {}

WMO_WEATHER_MAP = {
    0: ("Clear sky", "sun", "clear"),
    1: ("Mainly clear", "sun-cloud", "clear"),
    2: ("Partly cloudy", "cloud-sun", "cloudy"),
    3: ("Overcast", "cloud", "cloudy"),
    45: ("Fog", "fog", "cloudy"),
    48: ("Depositing rime fog", "fog", "cloudy"),
    51: ("Light drizzle", "drizzle", "rain"),
    53: ("Moderate drizzle", "drizzle", "rain"),
    55: ("Dense drizzle", "rain", "rain"),
    56: ("Light freezing drizzle", "drizzle", "cold"),
    57: ("Dense freezing drizzle", "rain", "cold"),
    61: ("Slight rain", "rain", "rain"),
    63: ("Moderate rain", "rain", "heavy_rain"),
    65: ("Heavy rain", "heavy-rain", "heavy_rain"),
    66: ("Light freezing rain", "rain", "cold"),
    67: ("Heavy freezing rain", "heavy-rain", "cold"),
    71: ("Slight snowfall", "snow", "cold"),
    73: ("Moderate snowfall", "snow", "cold"),
    75: ("Heavy snowfall", "snow", "cold"),
    77: ("Snow grains", "snow", "cold"),
    80: ("Slight rain showers", "rain", "rain"),
    81: ("Moderate rain showers", "rain", "heavy_rain"),
    82: ("Violent rain showers", "storm", "heavy_rain"),
    85: ("Slight snow showers", "snow", "cold"),
    86: ("Heavy snow showers", "snow", "cold"),
    95: ("Thunderstorm", "storm", "storm"),
    96: ("Thunderstorm with slight hail", "storm", "storm"),
    99: ("Thunderstorm with heavy hail", "storm", "storm"),
}


def decode_weather_code(code):
    """Map WMO weather code to (label, icon_key, condition_group)."""
    if code is None:
        return ("Unknown", "cloud", "cloudy")
    return WMO_WEATHER_MAP.get(int(code), ("Variable weather", "cloud", "cloudy"))


def _fetch_json(url):
    """Fetch JSON over HTTPS with a friendly User-Agent and timeout."""
    req = urllib.request.Request(
        url,
        headers={"User-Agent": "FloodGuardAI/1.0 (Emergency Preparedness App)"},
    )
    with urllib.request.urlopen(req, timeout=OPEN_METEO_TIMEOUT_SECONDS) as resp:
        raw = resp.read().decode("utf-8")
    return json.loads(raw)


def fetch_weather_for_coordinates(lat, lon, location_id="custom", scenario="live"):
    """Return normalized weather data for (lat, lon).

    Uses live Open-Meteo data when scenario == 'live'. If Open-Meteo cannot be reached,
    falls back cleanly to clearly labeled simulated data.
    """
    if scenario and scenario != "live":
        return _build_scenario_weather(lat, lon, location_id, scenario)

    cache_key = (round(float(lat), 3), round(float(lon), 3))
    now_ts = time.time()
    cached = _WEATHER_CACHE.get(cache_key)
    if cached and (now_ts - cached["fetched_at"] < WEATHER_CACHE_TTL_SECONDS):
        return cached["data"]

    params = urllib.parse.urlencode(
        {
            "latitude": lat,
            "longitude": lon,
            "current": "temperature_2m,relative_humidity_2m,precipitation,rain,weather_code,wind_speed_10m",
            "hourly": "temperature_2m,precipitation_probability,precipitation,weather_code",
            "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum,precipitation_probability_max",
            "forecast_days": 4,
            "timezone": "auto",
        }
    )
    url = f"https://api.open-meteo.com/v1/forecast?{params}"

    try:
        raw = _fetch_json(url)
        normalized = _normalize_open_meteo(raw)
        _WEATHER_CACHE[cache_key] = {"fetched_at": now_ts, "data": normalized}
        return normalized
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, ValueError, OSError) as exc:
        return _build_simulated_fallback(lat, lon, location_id, str(exc))


def search_city_geocoding(query):
    """Search global cities via Open-Meteo Geocoding API."""
    clean_q = (query or "").strip()
    if len(clean_q) < 2:
        return {"results": [], "source": "none", "error": "Enter at least 2 characters."}

    params = urllib.parse.urlencode(
        {"name": clean_q, "count": 6, "language": "en", "format": "json"}
    )
    url = f"https://geocoding-api.open-meteo.com/v1/search?{params}"
    try:
        raw = _fetch_json(url)
        items = []
        for entry in raw.get("results", []):
            items.append(
                {
                    "name": entry.get("name"),
                    "admin1": entry.get("admin1") or "",
                    "country": entry.get("country") or "",
                    "lat": entry.get("latitude"),
                    "lon": entry.get("longitude"),
                    "elevation_m": int(entry.get("elevation") or 20),
                }
            )
        return {"results": items, "source": "live_open_meteo_geocoding", "error": None}
    except Exception as exc:
        return {
            "results": [],
            "source": "unavailable",
            "error": f"City search unavailable right now ({exc}). Select a monitored region instead.",
        }


def _normalize_open_meteo(raw):
    """Convert raw Open-Meteo JSON into FloodGuard AI's clean schema."""
    current = raw.get("current", {})
    hourly = raw.get("hourly", {})
    daily = raw.get("daily", {})

    code = current.get("weather_code", 0)
    cond_label, cond_icon, cond_group = decode_weather_code(code)

    hourly_times = hourly.get("time", [])
    hourly_temp = hourly.get("temperature_2m", [])
    hourly_precip = hourly.get("precipitation", [])
    hourly_prob = hourly.get("precipitation_probability", [])

    # Align hourly series starting from the current hour index
    current_time_str = current.get("time", "")
    start_idx = 0
    if current_time_str and hourly_times:
        prefix = current_time_str[:13]
        for idx, t in enumerate(hourly_times):
            if t.startswith(prefix):
                start_idx = idx
                break

    hourly_72 = []
    for i in range(start_idx, min(start_idx + 72, len(hourly_times))):
        hourly_72.append(
            {
                "time": hourly_times[i],
                "temperature_c": round(float(hourly_temp[i] or 0), 1),
                "precipitation_mm": round(float(hourly_precip[i] or 0), 2),
                "precip_probability": int(hourly_prob[i] or 0) if i < len(hourly_prob) and hourly_prob[i] is not None else 0,
            }
        )

    rain_24h_mm = round(sum(h["precipitation_mm"] for h in hourly_72[:24]), 1)
    rain_48h_mm = round(sum(h["precipitation_mm"] for h in hourly_72[:48]), 1)
    rain_72h_mm = round(sum(h["precipitation_mm"] for h in hourly_72[:72]), 1)

    daily_dates = daily.get("time", [])
    daily_codes = daily.get("weather_code", [])
    daily_tmax = daily.get("temperature_2m_max", [])
    daily_tmin = daily.get("temperature_2m_min", [])
    daily_psum = daily.get("precipitation_sum", [])
    daily_pprob = daily.get("precipitation_probability_max", [])

    daily_forecast = []
    for i in range(min(4, len(daily_dates))):
        d_code = daily_codes[i] if i < len(daily_codes) else 0
        d_label, d_icon, d_group = decode_weather_code(d_code)
        daily_forecast.append(
            {
                "date": daily_dates[i],
                "weather_code": d_code,
                "condition": d_label,
                "icon": d_icon,
                "condition_group": d_group,
                "temp_max_c": round(float(daily_tmax[i] or 0), 1) if i < len(daily_tmax) else 28.0,
                "temp_min_c": round(float(daily_tmin[i] or 0), 1) if i < len(daily_tmin) else 20.0,
                "precipitation_sum_mm": round(float(daily_psum[i] or 0), 1) if i < len(daily_psum) else 0.0,
                "precip_probability_max": int(daily_pprob[i] or 0) if i < len(daily_pprob) and daily_pprob[i] is not None else 0,
            }
        )

    return {
        "data_source": "live_open_meteo",
        "data_source_label": "Live: Open-Meteo API",
        "is_simulated": False,
        "fallback_reason": None,
        "fetched_at": datetime.now().isoformat(timespec="seconds"),
        "timezone": raw.get("timezone", "auto"),
        "current": {
            "time": current.get("time"),
            "temperature_c": round(float(current.get("temperature_2m") or 0), 1),
            "humidity_pct": int(current.get("relative_humidity_2m") or 0),
            "precipitation_mm": round(float(current.get("precipitation") or 0), 2),
            "rain_mm": round(float(current.get("rain") or 0), 2),
            "wind_speed_kmh": round(float(current.get("wind_speed_10m") or 0), 1),
            "weather_code": code,
            "condition": cond_label,
            "icon": cond_icon,
            "condition_group": cond_group,
        },
        "summary": {
            "rain_24h_mm": rain_24h_mm,
            "rain_48h_mm": rain_48h_mm,
            "rain_72h_mm": rain_72h_mm,
        },
        "hourly_24h": hourly_72[:24],
        "hourly_72h": hourly_72,
        "daily_forecast": daily_forecast,
    }


def _build_simulated_fallback(lat, lon, location_id, error_reason):
    """Generate deterministic fallback weather when Open-Meteo is unreachable."""
    profiles = {
        "guwahati": (25.4, 88, 6.2, 65, 21.0),
        "kochi": (28.1, 84, 3.4, 63, 18.0),
        "patna": (26.8, 79, 2.5, 63, 14.0),
        "mumbai": (29.2, 81, 1.8, 61, 16.0),
        "bhubaneswar": (30.4, 76, 0.8, 80, 12.0),
        "rishikesh": (13.2, 74, 1.2, 61, 15.0),
        "chennai": (31.5, 78, 2.1, 80, 14.0),
        "jaipur": (35.8, 34, 0.0, 0, 8.0),
    }
    base_temp, base_hum, base_rain_h, w_code, wind = profiles.get(
        location_id,
        (27.0 + (abs(float(lat)) % 6), 70, 1.0, 2, 12.0),
    )
    return _synthesize_weather(
        base_temp=base_temp,
        base_hum=base_hum,
        base_rain_h=base_rain_h,
        w_code=w_code,
        wind=wind,
        data_source="simulated_fallback",
        data_source_label="Simulated Fallback (Open-Meteo Offline)",
        fallback_reason=error_reason,
    )


def _build_scenario_weather(lat, lon, location_id, scenario):
    """Generate clearly labeled demo scenario weather for testing AI responses."""
    # Vary slightly by location so map markers remain differentiated
    offset = (abs(hash(location_id)) % 5) * 0.4
    if scenario == "heavy_rain":
        return _synthesize_weather(
            base_temp=24.5 - offset * 0.3,
            base_hum=92,
            base_rain_h=7.5 + offset,
            w_code=65,
            wind=28.0,
            data_source="simulated_scenario",
            data_source_label="Simulated Demo: Heavy Monsoon Rain",
            fallback_reason="User selected Heavy Monsoon Rain demo mode.",
        )
    if scenario == "extreme_heat":
        return _synthesize_weather(
            base_temp=41.5 + offset * 0.5,
            base_hum=26,
            base_rain_h=0.0,
            w_code=0,
            wind=14.0,
            data_source="simulated_scenario",
            data_source_label="Simulated Demo: Extreme Heatwave",
            fallback_reason="User selected Extreme Heatwave demo mode.",
        )
    if scenario == "cold_wave":
        return _synthesize_weather(
            base_temp=8.5 - offset * 0.4,
            base_hum=78,
            base_rain_h=1.4 + offset * 0.2,
            w_code=61,
            wind=22.0,
            data_source="simulated_scenario",
            data_source_label="Simulated Demo: Cold & Wet Surge",
            fallback_reason="User selected Cold & Wet Surge demo mode.",
        )
    return _build_simulated_fallback(lat, lon, location_id, "Unknown scenario")


def _synthesize_weather(
    base_temp,
    base_hum,
    base_rain_h,
    w_code,
    wind,
    data_source,
    data_source_label,
    fallback_reason,
):
    """Build full 72h hourly and 4-day daily synthetic weather structure."""
    now = datetime.now().replace(minute=0, second=0, microsecond=0)
    cond_label, cond_icon, cond_group = decode_weather_code(w_code)

    hourly_72 = []
    for h in range(72):
        ts = now + timedelta(hours=h)
        diurnal = math.sin(((ts.hour - 9) / 24.0) * 2 * math.pi) * 3.2
        rain_wave = max(0.0, base_rain_h * (0.65 + 0.55 * math.sin(h / 7.0)))
        # Gradually taper rain by day 3 for realistic progression
        if h >= 48:
            rain_wave *= 0.45
        hourly_72.append(
            {
                "time": ts.strftime("%Y-%m-%dT%H:00"),
                "temperature_c": round(base_temp + diurnal, 1),
                "precipitation_mm": round(rain_wave, 2),
                "precip_probability": min(95, int(20 + base_rain_h * 10)) if base_rain_h > 0 else 10,
            }
        )

    rain_24h = round(sum(x["precipitation_mm"] for x in hourly_72[:24]), 1)
    rain_48h = round(sum(x["precipitation_mm"] for x in hourly_72[:48]), 1)
    rain_72h = round(sum(x["precipitation_mm"] for x in hourly_72[:72]), 1)

    daily_forecast = []
    for d in range(4):
        day_dt = now + timedelta(days=d)
        day_slice = hourly_72[d * 24 : min(72, (d + 1) * 24)]
        d_sum = round(sum(x["precipitation_mm"] for x in day_slice), 1) if day_slice else round(base_rain_h * 4, 1)
        d_temps = [x["temperature_c"] for x in day_slice] if day_slice else [base_temp]
        d_code = w_code if d < 2 else (61 if d_sum >= 8 else 2)
        d_label, d_icon, d_group = decode_weather_code(d_code)
        daily_forecast.append(
            {
                "date": day_dt.strftime("%Y-%m-%d"),
                "weather_code": d_code,
                "condition": d_label,
                "icon": d_icon,
                "condition_group": d_group,
                "temp_max_c": round(max(d_temps), 1),
                "temp_min_c": round(min(d_temps), 1),
                "precipitation_sum_mm": d_sum,
                "precip_probability_max": min(95, int(25 + d_sum * 1.1)) if d_sum > 0 else 12,
            }
        )

    return {
        "data_source": data_source,
        "data_source_label": data_source_label,
        "is_simulated": True,
        "fallback_reason": fallback_reason,
        "fetched_at": datetime.now().isoformat(timespec="seconds"),
        "timezone": "Asia/Kolkata",
        "current": {
            "time": now.strftime("%Y-%m-%dT%H:00"),
            "temperature_c": round(base_temp, 1),
            "humidity_pct": int(base_hum),
            "precipitation_mm": round(base_rain_h, 2),
            "rain_mm": round(base_rain_h, 2),
            "wind_speed_kmh": round(wind, 1),
            "weather_code": w_code,
            "condition": cond_label,
            "icon": cond_icon,
            "condition_group": cond_group,
        },
        "summary": {
            "rain_24h_mm": rain_24h,
            "rain_48h_mm": rain_48h,
            "rain_72h_mm": rain_72h,
        },
        "hourly_24h": hourly_72[:24],
        "hourly_72h": hourly_72,
        "daily_forecast": daily_forecast,
    }
