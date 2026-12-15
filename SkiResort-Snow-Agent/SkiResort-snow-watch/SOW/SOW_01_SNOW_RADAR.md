# SOW-01: Zurich & Graubünden Expert Snow Radar (`snow_radar.py`)

## 1. Objective & Scope
Build a standalone Python 3 tool (`snow_radar.py`) using **only the Python standard library** (`urllib.request`, `urllib.parse`, `json`, `datetime`, `math`, `html`, `sys`) that queries Open-Meteo (`https://api.open-meteo.com/v1/forecast`) for **6 ski/mountain stations** across Zurich and Graubünden, measuring **both Base (Village) and Summit (Top Lift)** over a **17-day window (`past_days=14` + `forecast_days=3`)**.

### Strict Anti-Stub & Integrity Rules (Zero Exceptions)
- **NO STUBS OR SIMPLIFICATIONS**: Never write `# Simplified for now`, placeholder constants (e.g., `F_age = 0.5`), or hardcoded example numbers (`1650 m`). Every score factor, `F_age`, `freezing_level_height`, `days_since_snow`, and forecast metric MUST be computed dynamically from the API JSON.
- **MODULARITY & FILE BUDGET**: Keep each Python file concise (`<= 400` lines) by using a reusable `analyze_point(data)` helper and compact CSS; split into local stdlib helper modules (e.g., `html_report.py`) if future SOWs expand the codebase, keeping `snow_radar.py` as the executable entrypoint.
- **NULL-SAFE `safe_get`**: Always treat `None` inside JSON dicts/lists as `default`:
  ```python
  def safe_get(d, k, default=0.0):
      v = d.get(k) if isinstance(d, dict) else None
      return default if v is None else v
  ```

Deliverables:
1. `snow_radar.py` (executable entrypoint printing sorted plain-text console table)
2. `snow_report.html` (self-contained, flat-design dark-mode Bento dashboard; **zero emojis, zero decorative icons, zero SVG**)

---

## 2. Target Stations (Base vs Summit Coordinates & Elevation)
1. **Uetliberg (ZH)** — Base (Triemli): `47.3653, 8.4947` (`500` m) | Summit (Uto Kulm): `47.3494, 8.4919` (`870` m)
2. **Hoch-Ybrig (SZ)** — Base (Weglosen): `47.0189, 8.7881` (`1035` m) | Summit (Spirstock / Sternen): `47.0036, 8.7844` (`1771` m)
3. **Flumserberg (SG)** — Base (Tannenboden): `47.0914, 9.2819` (`1400` m) | Summit (Leist): `47.0686, 9.2483` (`2222` m)
4. **Braunwald (GL)** — Base (Village): `46.9417, 8.9994` (`1256` m) | Summit (Gumen): `46.9539, 8.9917` (`1901` m)
5. **Engelberg-Titlis (OW)** — Base (Village): `46.8203, 8.4075` (`1050` m) | Summit (Kleintitlis): `46.7722, 8.4378` (`3028` m)
6. **Klosters / Davos (GR)** — Base (Klosters Platz): `46.8692, 9.8803` (`1191` m) | Summit (Weissfluhgipfel / Parsenn): `46.8347, 9.7942` (`2844` m)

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

### Temporal Indexing Rules
- `today_str = str(safe_get(current, "time", ""))[:10]`
- `today_idx`: index in `daily["time"]` matching `today_str` (fallback `14`).
- `now_idx`: last index in `hourly["time"]` where `hourly["time"][i] <= str(safe_get(current, "time", ""))[:13] + ":00"` (fallback `len(hourly["time"]) - 1`).
- `freezing_level_m`: read `hourly["freezing_level_height"][now_idx]` (if `None`, scan nearby hours `now_idx-3..now_idx+3` for first non-`None` float; if still `None`, store `None` and display `"N/A"` — **NEVER** hardcode `1650`).

---

## 4. Physics & Scoring Model (Exact Formulas)

### 4.1 SLR-Adjusted Hourly Snowfall (Compute for BOTH Base and Summit)
Open-Meteo converts SWE using a fixed `7:1` ratio (`0.7 cm/mm`). For every hour `i` in `hourly`:
- `snow_raw = safe_arr(hourly["snowfall"], i, 0.0)`
- `swe_mm = snow_raw / 0.7`
- `temp = safe_arr(hourly["temperature_2m"], i, 0.0)`
- `wind = safe_arr(hourly["wind_speed_10m"], i, 0.0)`
- `slr = max(6.0, min(20.0, 10.0 + 0.6 * (-temp) - 0.12 * max(0.0, wind - 15.0)))`
- `snow_adj_cm[i] = swe_mm * (slr / 10.0)`

Aggregate for BOTH Base and Summit:
- `fresh_24h_cm = sum(snow_adj_cm[max(0, now_idx - 23) : now_idx + 1])`
- `fresh_48h_cm = sum(snow_adj_cm[max(0, now_idx - 47) : now_idx + 1])`
- `fresh_72h_cm = sum(snow_adj_cm[max(0, now_idx - 71) : now_idx + 1])`
- `avg_slr_48h`: `swe_mm`-weighted average of `slr` over `[max(0, now_idx - 47) : now_idx + 1]` (or `slr_values[now_idx]` if `swe_total == 0`).
- `snow_type`: `"Dry Powder"` (`>= 14.0`), `"Balanced"` (`>= 10.0`), else `"Dense / Wet"`.
- **3-day Forecast (Summit, for `k in range(3)`)**:
  - `d_str = daily["time"][today_idx + k]`
  - `fc_snow_cm` = sum of hourly `snow_adj_cm[i]` where `hourly["time"][i][:10] == d_str` (do NOT use `daily["snowfall_sum"]` directly).
  - `fc_tmin = safe_arr(daily["temperature_2m_min"], today_idx + k)`
  - `fc_tmax = safe_arr(daily["temperature_2m_max"], today_idx + k)`
  - `fc_rain_mm = safe_arr(daily["rain_sum"], today_idx + k)`

### 4.2 Last Significant Snowfall & Aging Factor (`F_age`, Summit)
- Group **ONLY past/present hours (`i <= now_idx`, i.e. `date <= today_str`)** by date `d` summing `snow_adj_cm[i]` into `daily_adj_past[d]`.
- Iterate backwards over `daily["time"][:today_idx + 1]` (`idx = today_idx` down to `0`) so **future dates (`> today_str`) are NEVER checked**:
  - Find first `d_last` with `daily_adj_past.get(d_last, 0.0) >= 3.0`:
    - `days_since_snow = (today_date - datetime.date.fromisoformat(d_last)).days` (guaranteed `>= 0`, never negative!)
    - `last_snow_cm = daily_adj_past[d_last]`
    - `last_idx = idx`
  - Also find most recent past date (`<= today_str`) with `daily_adj_past >= 10.0` -> `days_since_major` (or `None`).
- **Exact `F_age` in `[0.25, 1.0]` (NO STUB)**:
  - If `days_since_snow is None`: `F_age = 0.25`
  - Elif `days_since_snow == 0`: `F_age = 1.0`
  - Else:
    - Slice `post_range = range(last_idx + 1, today_idx + 1)`
    - `post_tmax_mean = sum(safe_arr(daily["temperature_2m_max"], j) for j in post_range) / len(post_range)`
    - `post_wind_mean = sum(safe_arr(daily["wind_speed_10m_max"], j) for j in post_range) / len(post_range)`
    - `half_life = 1.0 if (post_tmax_mean > 1.0 or post_wind_mean > 35.0) else (2.0 if post_tmax_mean > -2.0 else 3.5)`
    - `F_age = max(0.25, 0.5 ** (days_since_snow / half_life))`

### 4.3 Rain-on-Snow (RoS), Crust & Freeze-Thaw (Summit)
Inspect past 7 days (`ros_start = max(0, now_idx - 167)` to `now_idx`):
- `rain_7d_mm` = sum of `rain[i]` over `[ros_start : now_idx + 1]`
- `ros_hours_7d` = count of hours where `rain[i] > 0.2` and `snow_depth[i] > 0.05`
- Find last hour `i_rain` in `[ros_start : now_idx + 1]` where `rain[i] > 0.5`. If found:
  - `post_rain_snow_cm` = sum of `snow_adj_cm[i_rain + 1 : now_idx + 1]`
  - `post_rain_tmin` = min of `temperature_2m[i_rain + 1 : now_idx + 1]` (or `current_temp` if empty)
- Flags:
  - `"RAIN ACTIVE"`: `current_rain > 0.2`
  - `"CRUST RISK"`: `rain_7d_mm >= 1.5 and post_rain_snow_cm < 5.0 and post_rain_tmin < -1.0`
  - `"WET / SLUSH"`: `rain_7d_mm >= 1.5 and post_rain_snow_cm < 5.0 and current_temp > 1.5`
  - `"FREEZE-THAW"`: `"RAIN ACTIVE" not in flags and (days_since_snow is None or days_since_snow >= 3) and today_tmin < -1.0 and today_tmax > 2.0`
  - `"WIND-HOLD RISK"`: `current_wind >= 45.0 or current_gusts >= 65.0`
- `rain_penalty`: `30.0` (`RAIN ACTIVE`), `22.0` (`CRUST RISK` / `WET / SLUSH`), `min(15.0, rain_7d_mm * 2.0)` if `rain_7d_mm > 0.5 and post_rain_snow_cm < 5.0`, else `0.0`.

### 4.4 Multiplicative Score (`0–100`) & 5-Tier Rating (Summit)
1. **Base & Fresh Potential (`P_base`, `0–100`)**:
   - `depth_cm = safe_get(summit_current, "snow_depth", 0.0) * 100.0`
   - `depth_score = min(45.0, depth_cm * 0.45)`
   - `fresh_score = min(55.0, 55.0 * (1.0 - math.exp(-fresh_48h_cm / 18.0)))`
   - `P_base = min(100.0, depth_score + fresh_score)`
   - If `depth_cm < 5.0 and fresh_48h_cm < 5.0`: `P_base = min(P_base, 15.0)`
2. **Thermal Multiplier (`Q_T`, `0.15–1.0`)** from `T = safe_get(summit_current, "temperature_2m", 0.0)`:
   - `T <= -6.0`: `1.0`
   - `-6.0 < T <= 0.0`: `1.0 - 0.35 * ((T + 6.0) / 6.0)`
   - `0.0 < T <= 2.0`: `0.65 - 0.35 * (T / 2.0)`
   - `T > 2.0`: `max(0.15, 0.30 - 0.05 * (T - 2.0))`
3. **Wind Rideability Multiplier (`Q_W`, `0.15–1.0`)** from `w_eff = max(wind_speed_10m, 0.55 * wind_gusts_10m)`:
   - `w_eff <= 25.0`: `1.0`
   - `25.0 < w_eff <= 50.0`: `1.0 - 0.50 * ((w_eff - 25.0) / 25.0)`
   - `w_eff > 50.0`: `max(0.15, 0.50 - 0.015 * (w_eff - 50.0))`
4. **Final Score**: `score = int(round(max(0.0, min(100.0, P_base * (0.45 + 0.55 * F_age) * Q_T * Q_W - rain_penalty))))`
5. **5-Tier Scale**:
   - `80–100`: `EPIC POWDER` (`#10b981`)
   - `60–79`: `GOOD` (`#22c55e`)
   - `40–59`: `FAIR / GROOMED` (`#f59e0b`)
   - `20–39`: `MARGINAL / CRUST` (`#f97316`)
   - `0–19`: `POOR / CLOSED` (`#64748b`)

---

## 5. Console & HTML Dashboard Deliverables

### Console Output
Sort stations by `score` descending and print a plain-text table (no HTML tags) containing:
`Rank | Station | Score | Rating | Base (T / Depth) | Summit (T / Depth / Wind) | Fresh 48h (SLR) | Last Snow | Rain 7d | 3d Fcst (cm) | Flags`

### `snow_report.html` (Flat Dark-Mode Bento Dashboard)
- **Visual design**: Dark background (`#0b0f17`), card surface (`#111827`), `1px` borders (`#1f2937`), flat design with color-coded rating badges, `tabular-nums`, **zero emojis, zero decorative SVG/icons**.
- **Top Summary Strip**: Timestamp (`Europe/Zurich`), Best Spot, Stations `>= 60` count, Avg Summit Depth, Freezing Level Range (`min–max m` computed from stations).
- **Bento Grid (sorted by Score desc)**: One card per station with:
  - Header: Rank, Station & Canton, Score (`XX/100`), Color-coded Rating Badge.
  - Condition Tags: `Last snow: Xd ago (Y cm)` (plus `Major 10cm+: Zd ago` if available), `Rain 7d: X mm`, `SLR X:1 (Type)`, `0°C Level: <real_flh> m`, plus active alert flags.
  - Base vs Summit 2-column comparison block: Elevation, Temp (`°C`), Snow Depth (`cm`), Wind/Gusts (`km/h`), **Fresh 24h / 48h (`cm`)** for BOTH Base and Summit.
  - Factor Breakdown pills: `P_base`, `F_age`, `Q_T`, `Q_W`, `RoS Penalty`.
  - 3-Day Forecast strip (`Today`, `+1d`, `+2d`): `T_min / T_max (°C)`, SLR-adjusted snowfall (`cm`), rain (`mm`).

---

## 6. Verification Gate
Run `chmod +x snow_radar.py && python3 snow_radar.py` and confirm:
1. `snow_radar.py` is `<= 430` lines and has NO stubs (`F_age = 0.5`) or hardcoded values (`1650`).
2. `Last Snow` is `>= 0d ago` or `None` (never negative).
3. `snow_report.html` is generated, non-empty, displays real `0°C Level`, `Fresh 24h/48h`, `T_min/T_max`, and `rain (mm)`.
