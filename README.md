# FloodGuard AI – Smart Flood Monitoring & Emergency Needs Prediction Platform

FloodGuard AI is a beginner-friendly, full-stack web application built with **HTML, CSS, JavaScript, Python (Flask), SQLite, Open-Meteo, Leaflet + OpenStreetMap, and Chart.js**. It connects real-time weather monitoring with community emergency reporting and AI-assisted supply estimation so relief coordinators can prepare before severe flooding strikes.

## Key Capabilities

1. **Core Flood Monitoring**
   - **Main Dashboard**: Live weather conditions, rainfall KPIs, high-risk zone count, reported affected people, total emergency requests, alerts, and predicted supply overview.
   - **Rainfall & Weather Monitoring**: Current temperature, rainfall, humidity, wind, 24h/72h hourly charts, monitored region comparison table, and live global city search via Open-Meteo Geocoding.
   - **Interactive Flood Risk Map**: Leaflet + OpenStreetMap with Green (Low), Yellow (Moderate), Orange (High), and Red (Critical) zones, clearly distinguishing AI-estimated risk from sample official authority warnings.
   - **Emergency Needs Reporting**: Citizen request form stored in SQLite (`Drinking water`, `Food`, `Medicines`, `Temporary shelter`, `Blankets and clothing`, `Other essential supplies`).

2. **AI-Powered Weather & Needs Intelligence**
   - **Weather-to-Needs Intelligence**: Connects heavy rain, extreme heat, cold weather, and high humidity to recommended relief supplies.
   - **AI Flood Risk Prediction**: Transparent 0–100 risk score combining current rainfall, 24–72h forecasted rainfall, historical flood exposure, and terrain/drainage vulnerability.
   - **24–72h Future Weather Impact Analysis**: Multi-location rainfall escalation chart and rising-risk alerts.
   - **Smart Emergency Needs Prediction**: Transparent supply quantity formulas factoring affected people, active requests, weather severity, and interactive **Coordinator Adjustment Controls**.
   - **Weather-Based Needs Recommendations**: Ranked supply recommendations with plain-English explanations.

3. **3-Day Emergency Need Forecast Calendar**
   - Interactive Day 1 / Day 2 / Day 3 calendar showing forecasted weather, severity indicators, and preparation supply lists.

4. **Admin Coordinator Portal**
   - Filterable emergency request table, coordinator notes, status updates (`Pending`, `Under Review`, `Approved`, `Completed`) persisted in SQLite, and integrated weather/risk/needs/calendar snapshots.

## Running Locally

```bash
pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000` in your browser.
