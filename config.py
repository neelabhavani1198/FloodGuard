"""Configuration, monitored flood-risk locations, and sample baseline data for FloodGuard AI."""

import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "floodguard.db")

WEATHER_CACHE_TTL_SECONDS = 600  # 10 minutes
OPEN_METEO_TIMEOUT_SECONDS = 6

EMERGENCY_CATEGORIES = [
    "Drinking water",
    "Food",
    "Medicines",
    "Temporary shelter",
    "Blankets and clothing",
    "Other essential supplies",
]

REQUEST_STATUSES = [
    "Pending",
    "Under Review",
    "Approved",
    "Completed",
]

# Sample baseline geographical, historical, and authority-feed metadata.
# Weather data is fetched live from Open-Meteo whenever available.
MONITORED_LOCATIONS = [
    {
        "id": "guwahati",
        "name": "Guwahati (Kamrup Metro)",
        "state": "Assam",
        "lat": 26.1445,
        "lon": 91.7362,
        "elevation_m": 55,
        "river_basin": "Brahmaputra Floodplain",
        "drainage_score": 3,  # 1 (very poor) to 10 (excellent)
        "historical_flood_events_5yr": 9,
        "historical_flood_note": "Frequent monsoon river-level surges and urban drainage overflow in low-lying wards.",
        "population_baseline": 480,
        "zone_radius_m": 6500,
        "official_warning_active": True,
        "official_warning_text": "Sample Authority Feed: River watch advisory active for low-lying Brahmaputra wards.",
    },
    {
        "id": "kochi",
        "name": "Kochi (Ernakulam)",
        "state": "Kerala",
        "lat": 9.9312,
        "lon": 76.2673,
        "elevation_m": 7,
        "river_basin": "Periyar & Coastal Backwaters",
        "drainage_score": 4,
        "historical_flood_events_5yr": 7,
        "historical_flood_note": "Coastal tidal lock combined with intense monsoon rainfall causes rapid inundation.",
        "population_baseline": 350,
        "zone_radius_m": 5500,
        "official_warning_active": False,
        "official_warning_text": "Sample Authority Feed: No official red warning issued; routine coastal tide watch.",
    },
    {
        "id": "patna",
        "name": "Patna (Danapur)",
        "state": "Bihar",
        "lat": 25.5941,
        "lon": 85.1376,
        "elevation_m": 53,
        "river_basin": "Ganga-Sone Confluence",
        "drainage_score": 3,
        "historical_flood_events_5yr": 8,
        "historical_flood_note": "Embankment pressure during upstream discharge increases riverine flood exposure.",
        "population_baseline": 520,
        "zone_radius_m": 7000,
        "official_warning_active": True,
        "official_warning_text": "Sample Authority Feed: Moderate embankment alert in riverside settlements.",
    },
    {
        "id": "mumbai",
        "name": "Mumbai (Kurla-Mithi)",
        "state": "Maharashtra",
        "lat": 19.0760,
        "lon": 72.8777,
        "elevation_m": 14,
        "river_basin": "Mithi River & Urban Coast",
        "drainage_score": 4,
        "historical_flood_events_5yr": 7,
        "historical_flood_note": "High-tide coincidences with heavy showers cause rapid urban waterlogging.",
        "population_baseline": 600,
        "zone_radius_m": 5000,
        "official_warning_active": False,
        "official_warning_text": "Sample Authority Feed: No active flood emergency warning.",
    },
    {
        "id": "bhubaneswar",
        "name": "Bhubaneswar (Mahanadi Belt)",
        "state": "Odisha",
        "lat": 20.2961,
        "lon": 85.8245,
        "elevation_m": 45,
        "river_basin": "Mahanadi Delta",
        "drainage_score": 5,
        "historical_flood_events_5yr": 6,
        "historical_flood_note": "Bay of Bengal depressions frequently drive intense 48-hour rainfall surges.",
        "population_baseline": 310,
        "zone_radius_m": 6000,
        "official_warning_active": False,
        "official_warning_text": "Sample Authority Feed: Normal seasonal monitoring active.",
    },
    {
        "id": "rishikesh",
        "name": "Rishikesh (Tehri Foothills)",
        "state": "Uttarakhand",
        "lat": 30.0869,
        "lon": 78.2676,
        "elevation_m": 372,
        "river_basin": "Upper Ganga Foothills",
        "drainage_score": 6,
        "historical_flood_events_5yr": 5,
        "historical_flood_note": "Steep catchment runoff creates flash-flood risks and cold night exposure.",
        "population_baseline": 220,
        "zone_radius_m": 5000,
        "official_warning_active": False,
        "official_warning_text": "Sample Authority Feed: Routine hillside runoff monitoring.",
    },
    {
        "id": "chennai",
        "name": "Chennai (Velachery)",
        "state": "Tamil Nadu",
        "lat": 13.0827,
        "lon": 80.2707,
        "elevation_m": 6,
        "river_basin": "Adyar-Cooum Basin",
        "drainage_score": 3,
        "historical_flood_events_5yr": 6,
        "historical_flood_note": "Low elevation marshland wards experience sustained waterlogging in heavy rain.",
        "population_baseline": 430,
        "zone_radius_m": 5500,
        "official_warning_active": False,
        "official_warning_text": "Sample Authority Feed: Standard northeast monsoon watch.",
    },
    {
        "id": "jaipur",
        "name": "Jaipur (Sanganer)",
        "state": "Rajasthan",
        "lat": 26.9124,
        "lon": 75.7873,
        "elevation_m": 431,
        "river_basin": "Semi-Arid Urban Basin",
        "drainage_score": 7,
        "historical_flood_events_5yr": 1,
        "historical_flood_note": "Low flood frequency; primary seasonal hazards are heatwaves or dry-spell water demand.",
        "population_baseline": 180,
        "zone_radius_m": 4500,
        "official_warning_active": False,
        "official_warning_text": "Sample Authority Feed: No flood warnings.",
    },
]

LOCATIONS_BY_ID = {loc["id"]: loc for loc in MONITORED_LOCATIONS}

# Optional clearly-labeled simulation profiles for hackathon demonstration
SIMULATION_SCENARIOS = {
    "live": {
        "id": "live",
        "label": "Live Weather (Open-Meteo)",
        "description": "Real-time weather and 72-hour forecasts fetched from Open-Meteo.",
    },
    "heavy_rain": {
        "id": "heavy_rain",
        "label": "Simulated Demo: Heavy Monsoon Rain",
        "description": "Clearly labeled simulation demonstrating high/critical flood risk and shelter/water demand.",
    },
    "extreme_heat": {
        "id": "extreme_heat",
        "label": "Simulated Demo: Extreme Heatwave",
        "description": "Clearly labeled simulation demonstrating high temperature, drinking water, and cooling supply needs.",
    },
    "cold_wave": {
        "id": "cold_wave",
        "label": "Simulated Demo: Cold & Wet Surge",
        "description": "Clearly labeled simulation demonstrating low temperatures, blanket, and warm clothing needs.",
    },
}
