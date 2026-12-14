# SOW v2: Zurich & Graubünden Expert Snow Radar (`snow_radar.py`)

## 1. Objective & Scope
Build a standalone Python 3 tool (`snow_radar.py`) using **only the Python standard library** (`urllib.request`, `urllib.parse`, `json`, `datetime`, `math`, `html`, `sys`) that queries the Open-Meteo Forecast API (`https://api.open-meteo.com/v1/forecast`) for **6 ski/mountain stations** across Zurich and Graubünden, measuring **both Base (Village) and Summit (Top Lift)** over a **17-day window (`past_days=14` + `forecast_days=3`)**.

The script must compute a physics-based **Alpine Snow & Rideability Score (`0–100`)** incorporating:
- **SLR-adjusted fresh snowfall** (correcting Open-Meteo's fixed `7:1` ratio using temperature & wind)
- **Snow age / days since last significant snowfall** (`>= 3 cm` and `>= 10 cm`) with thermal/wind decay
- **Rain-on-Snow (RoS) & crust/slush detection** over the past 7 days
- **Freeze-Thaw (corn snow) detection**
- **Thermal & wind rideability multipliers** (including wind-hold risk)
- **3-day SLR-adjusted snow forecast**

Deliverables:
1. `snow_radar.py` (executable, prints full structured console comparison table sorted by Score descending)
2. `snow_report.html` (self-contained, flat-design dark-mode Bento dashboard; **no emojis, no decorative icons, no SVG illustrations** — pure typography, structured metrics, and color-coded badges)

---

## 2. Target Stations (Base vs Summit Coordinates & Elevation)
1. **Uetliberg (ZH)**
   - Base (Triemli): `47.3653, 8.4947` (`500` m)
   - Summit (Uto Kulm): `47.3494, 8.4919` (`870` m)
2. **Hoch-Ybrig (SZ)**
   - Base (Weglosen): `47.0189, 8.7881` (`1035` m)
   - Summit (Spirstock / Sternen): `47.0036, 8.7844` (`1771` m)
3. **Flumserberg (SG)**
   - Base (Tannenboden): `47.0914, 9.2819` (`1400` m)
   - Summit (Leist): `47.0686, 9.2483` (`2222` m)
4. **Braunwald (GL)**
   - Base (Village): `46.9417, 8.9994` (`1256` m)
   - Summit (Gumen): `46.9539, 8.9917` (`1901` m)
5. **Engelberg-Titlis (OW)**
   - Base (Village): `46.8203, 8.4075` (`1050` m)
   - Summit (Kleintitlis): `46.7722, 8.4378` (`3028` m)
6. **Klosters / Davos (GR)**
   - Base (Klosters Platz): `46.8692, 9.8803` (`1191` m)
   - Summit (Weissfluhgipfel / Parsenn): `46.8347, 9.7942` (`2844` m)

---

## 3. Open-Meteo API Specification (12 Point Queries)
Query `https://api.open-meteo.com/v1/forecast` for each Base and Summit point with `timeout=15`:
```text
latitude=<lat>&longitude=<lon>&elevation=<elev>
&past_days=14&forecast_days=3&timezone=Europe/Zurich
&current=temperature_2m,snow_depth,snowfall,rain,wind_speed_10m,wind_gusts_10m,weather_code
&hourly=temperature_2m,wet_bulb_temperature_2m,snowfall,rain,snow_depth,wind_speed_10m,wind_gusts_10m,freezing_level_height
&daily=snowfall_sum,rain_sum,temperature_2m_max,temperature_2m_min,wind_speed_10m_max,wind_gusts_10m_max
```

### Defensive Data Rules
- Always sanitize every numeric array/field with `val if val is not None else 0.0` (Open-Meteo can emit `null` at boundary hours).
- Determine `today_str = current["time"][:10]`.
- Locate `today_idx` in `daily["time"]` by matching `today_str` (fallback `14`).
- Locate `now_idx` in `hourly["time"]` as the last index where `hourly["time"][i] <= current["time"][:13] + ":00"` (fallback `len(hourly["time"]) - 1`).

---

## 4. Physics & Scoring Model (Exact Formulas)

### 4.1 SLR-Adjusted Fresh Snowfall (Hourly)
Open-Meteo converts Snow Water Equivalent (SWE) using a fixed `7:1` ratio (`0.7 cm/mm`), which underestimates cold dry powder. For each hour `i`:
- `snow_raw = snowfall[i] or 0.0` (cm)
- `swe_mm = snow_raw / 0.7`
- `temp = temperature_2m[i] or 0.0` (°C)
- `wind = wind_speed_10m[i] or 0.0` (km/h)
- `slr = max(6.0, min(20.0, 10.0 + 0.6 * (-temp) - 0.12 * max(0.0, wind - 15.0)))`
- `snow_adj_cm[i] = swe_mm * (slr / 10.0)`

Aggregate for both Base and Summit:
- `fresh_24h_cm`: sum of `snow_adj_cm` over `[max(0, now_idx - 23) : now_idx + 1]`
- `fresh_48h_cm`: sum of `snow_adj_cm` over `[max(0, now_idx - 47) : now_idx + 1]`
- `fresh_72h_cm`: sum of `snow_adj_cm` over `[max(0, now_idx - 71) : now_idx + 1]`
- `avg_slr_48h`: `swe_mm`-weighted average of `slr` over `[max(0, now_idx - 47) : now_idx + 1]` (or current hour's `slr` if `swe_mm == 0`)
- `snow_type`: `"Dry Powder"` if `avg_slr_48h >= 14.0` else (`"Balanced"` if `avg_slr_48h >= 10.0` else `"Dense / Wet"`)
- **3-day Forecast (`fc_adj_cm`)**: sum hourly `snow_adj_cm` grouped by date for `daily["time"][today_idx : today_idx + 3]`.

### 4.2 Last Significant Snowfall & Aging Factor (`F_age`)
Group past hours (`<= now_idx`) by date `d`:
- `daily_adj_past[d]` = sum of `snow_adj_cm` on date `d`.
- Find most recent date `d_last` (from `today_str` backwards up to 14 days) with `daily_adj_past[d] >= 3.0` cm:
  - `days_since_snow = (today_date - d_last).days` (or `None` if no day >= 3 cm in past 14 days)
  - `last_snow_cm = daily_adj_past[d_last]` (or `0.0`)
- Also track `days_since_major` for `daily_adj_past[d] >= 10.0` cm.
- Aging decay `F_age` in `[0.25, 1.0]` (evaluated on **Summit**):
  - If `days_since_snow is None`: `F_age = 0.25`
  - Elif `days_since_snow == 0`: `F_age = 1.0`
  - Else: compute `post_tmax_mean` and `post_wind_mean` over days strictly after `d_last` up to `today_idx`:
    - `half_life = 1.0` if `(post_tmax_mean > 1.0 or post_wind_mean > 35.0)` else (`2.0` if `post_tmax_mean > -2.0` else `3.5`)
    - `F_age = max(0.25, 0.5 ** (days_since_snow / half_life))`

### 4.3 Rain-on-Snow (RoS), Crust & Freeze-Thaw (Summit)
Inspect past 7 days (`ros_start = max(0, now_idx - 167)` to `now_idx`):
- `rain_7d_mm` = sum of `rain[i]` over `[ros_start : now_idx + 1]`
- `ros_hours_7d` = count of hours `i` in `[ros_start : now_idx + 1]` where `rain[i] > 0.2` and `snow_depth[i] > 0.05`
- Find last hour `i_rain` in `[ros_start : now_idx + 1]` where `rain[i] > 0.5`:
  - If found, compute on `[i_rain + 1 : now_idx + 1]`:
    - `post_rain_snow_cm` = sum of `snow_adj_cm`
    - `post_rain_tmin` = min of `temperature_2m` (default `current.temperature_2m` if empty slice)
  - Else: `post_rain_snow_cm = 0.0`, `post_rain_tmin = 0.0`
- Condition flags (list of strings, evaluated on Summit):
  - `"RAIN ACTIVE"`: `current_rain > 0.2`
  - `"CRUST RISK"`: `rain_7d_mm >= 1.5` and `post_rain_snow_cm < 5.0` and `post_rain_tmin < -1.0`
  - `"WET / SLUSH"`: `rain_7d_mm >= 1.5` and `post_rain_snow_cm < 5.0` and `current_temp > 1.5`
  - `"FREEZE-THAW"`: `"RAIN ACTIVE"` not in flags and (`days_since_snow is None` or `days_since_snow >= 3`) and `today_tmin < -1.0` and `today_tmax > 2.0`
  - `"WIND-HOLD RISK"`: `current_wind >= 45.0` or `current_gusts >= 65.0`
- `rain_penalty`:
  - `30.0` if `"RAIN ACTIVE"` in flags
  - `22.0` if `"CRUST RISK"` in flags or `"WET / SLUSH"` in flags
  - `min(15.0, rain_7d_mm * 2.0)` if `rain_7d_mm > 0.5` and `post_rain_snow_cm < 5.0`
  - `0.0` otherwise

### 4.4 Multiplicative Score (`0–100`) & 5-Tier Rating (Summit)
1. **Base & Fresh Potential (`P_base`, `0–100`)**:
   - `depth_cm = (summit_current["snow_depth"] or 0.0) * 100.0`
   - `depth_score = min(45.0, depth_cm * 0.45)`
   - `fresh_score = min(55.0, 55.0 * (1.0 - math.exp(-fresh_48h_cm / 18.0)))`
   - `P_base = min(100.0, depth_score + fresh_score)`
   - If `depth_cm < 5.0` and `fresh_48h_cm < 5.0`: `P_base = min(P_base, 15.0)`
2. **Thermal Multiplier (`Q_T`, `0.15–1.0`)** from `T = summit_current["temperature_2m"]`:
   - `T <= -6.0`: `1.0`
   - `-6.0 < T <= 0.0`: `1.0 - 0.35 * ((T + 6.0) / 6.0)`
   - `0.0 < T <= 2.0`: `0.65 - 0.35 * (T / 2.0)`
   - `T > 2.0`: `max(0.15, 0.30 - 0.05 * (T - 2.0))`
3. **Wind Rideability Multiplier (`Q_W`, `0.15–1.0`)** from `w_eff = max(wind_speed_10m, 0.7 * wind_gusts_10m)`:
   - `w_eff <= 20.0`: `1.0`
   - `20.0 < w_eff <= 45.0`: `1.0 - 0.55 * ((w_eff - 20.0) / 25.0)`
   - `w_eff > 45.0`: `max(0.15, 0.45 - 0.015 * (w_eff - 45.0))`
4. **Final Score**:
   - `raw = P_base * (0.45 + 0.55 * F_age) * Q_T * Q_W - rain_penalty`
   - `score = int(round(max(0.0, min(100.0, raw))))`
5. **5-Tier Rating Scale**:
   - `80–100`: `EPIC POWDER` (Color `#10b981`)
   - `60–79`: `GOOD` (Color `#22c55e`)
   - `40–59`: `FAIR / GROOMED` (Color `#f59e0b`)
   - `20–39`: `MARGINAL / CRUST` (Color `#f97316`)
   - `0–19`: `POOR / CLOSED` (Color `#64748b`)

---

## 5. Console & HTML Dashboard Deliverables

### Console Output
Sort stations by `score` descending and print a clean plain-text table (no HTML tags in terminal output) containing:
`Rank | Station | Score | Rating | Base (T / Depth) | Summit (T / Depth / Wind) | Fresh 48h (SLR) | Last Snow | Rain 7d | 3d Fcst (cm) | Flags`

### `snow_report.html` (Flat Dark-Mode Bento Dashboard)
- **Visual design**: Dark background (`#0b0f17`), card surface (`#111827`), crisp `1px` borders (`#1f2937`), flat design with distinct color-coded rating badges, monospace numbers (`font-variant-numeric: tabular-nums`), **zero emojis and zero decorative SVG/icons**.
- **Top Summary Strip**: Timestamp (`Europe/Zurich`), Best Spot right now, Stations `>= 60` count, Average Summit Snow Depth, Freezing Level range.
- **Bento Grid (sorted by Score desc)**: One card per station with:
  - Header: Rank, Station & Canton, Score (`XX/100`), Color-coded Rating Badge.
  - Condition Tags: e.g. `Last snow: 2d ago (14.2 cm)` · `Rain 7d: 0.0 mm` · `SLR 14.5:1 (Dry Powder)` · `0°C Level: 1650 m` · plus active alert flags.
  - Base vs Summit 2-column comparison block: Elevation, Temp (`°C`), Snow Depth (`cm`), Wind/Gusts (`km/h`), Fresh 24h/48h (`cm`).
  - Factor Breakdown bar/pills: `Base/Fresh P_base`, `Age F_age`, `Temp Q_T`, `Wind Q_W`, `RoS Penalty`.
  - 3-Day Forecast strip (`Today`, `+1d`, `+2d`): `T_min / T_max`, SLR-adjusted snowfall (`cm`), rain (`mm`).
- Keep HTML/CSS concise (~10–15 KB generated) so `snow_radar.py` remains clean, readable, and well under `450` lines.

---

## 6. Verification Gate
Run `chmod +x snow_radar.py && python3 snow_radar.py` in the working directory and confirm:
1. All 12 Open-Meteo endpoints succeed without `NoneType` or HTTP errors.
2. Console table prints all 6 stations with valid Scores (`0–100`), SLR values, `Last Snow`, `Rain 7d`, and 3-day forecasts.
3. `snow_report.html` is generated, non-empty, and valid HTML.
