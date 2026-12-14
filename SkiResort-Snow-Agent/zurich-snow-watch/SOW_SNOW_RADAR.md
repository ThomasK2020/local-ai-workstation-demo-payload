# SOW: Zurich & Graubünden Snow Radar (`snow_radar.py`)

## Objective
Build a standalone Python tool using only the standard library (`urllib.request`, `json`, `datetime`) that queries the free Open-Meteo API (`https://api.open-meteo.com/v1/forecast`) for **6 mountain/ski stations** near Zurich and Graubünden, measuring **both Base (Village) and Summit (Top Lift) conditions** for every station.
The tool must print a clear summary table in the console and generate a modern dark-mode web dashboard `snow_report.html`.

## Target Stations (Base vs Summit Coordinates & Elevation)
1. **Uetliberg (ZH)**
   - **Base (Triemli)**: `47.3653, 8.4947` (`500 m`)
   - **Summit (Uto Kulm)**: `47.3494, 8.4919` (`870 m`)
2. **Hoch-Ybrig (SZ)**
   - **Base (Weglosen)**: `47.0189, 8.7881` (`1035 m`)
   - **Summit (Spirstock / Sternen)**: `47.0036, 8.7844` (`1771 m`)
3. **Flumserberg (SG)**
   - **Base (Tannenboden)**: `47.0914, 9.2819` (`1400 m`)
   - **Summit (Leist)**: `47.0686, 9.2483` (`2222 m`)
4. **Braunwald (GL)**
   - **Base (Village)**: `46.9417, 8.9994` (`1256 m`)
   - **Summit (Gumen)**: `46.9539, 8.9917` (`1901 m`)
5. **Engelberg-Titlis (OW)**
   - **Base (Village)**: `46.8203, 8.4075` (`1050 m`)
   - **Summit (Kleintitlis)**: `46.7722, 8.4378` (`3028 m`)
6. **Klosters / Davos (GR)**
   - **Base (Klosters Platz)**: `46.8692, 9.8803` (`1191 m`)
   - **Summit (Weissfluhgipfel / Parsenn)**: `46.8347, 9.7942` (`2844 m`)

## Technical Specifications
1. **Open-Meteo Query Parameters**:
   `&current=temperature_2m,snow_depth,snowfall,wind_speed_10m,weather_code&daily=snowfall_sum,temperature_2m_max&timezone=Europe/Zurich&forecast_days=3&elevation=<elev>`
2. **Ski / Powder Condition Index**:
   - `EXCELLENT` (Green): Summit `snow_depth > 0.30` (30 cm) or `snowfall_sum[0] > 5` cm.
   - `FAIR` (Amber): Summit `snow_depth > 0.05` or Summit `temperature_2m < 0`.
   - `LOW` (Gray): Otherwise.
3. **Deliverables**:
   - `snow_radar.py`: Executable script that fetches all 12 data points (6 stations x Base & Summit), prints a structured comparison table in the terminal (Base vs Summit + 3-day snow forecast), and generates a self-contained dark-mode Bento card dashboard `snow_report.html`.
   - Execute `python3 snow_radar.py` upon completion to verify live API data retrieval and HTML generation.
