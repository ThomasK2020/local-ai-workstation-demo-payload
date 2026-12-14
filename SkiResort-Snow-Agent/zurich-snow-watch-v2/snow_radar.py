#!/usr/bin/env python3
"""
Zurich & Graubünden Expert Snow Radar
Standalone Python 3 tool using only Python standard library
"""

import urllib.request
import urllib.parse
import json
import datetime
import math
import html

# Station data: Base (Village) and Summit coordinates with elevations
STATIONS = [
    # Uetliberg (ZH)
    {
        "name": "Uetliberg",
        "canton": "ZH",
        "base": {"lat": 47.3653, "lon": 8.4947, "elev": 500},
        "summit": {"lat": 47.3494, "lon": 8.4919, "elev": 870}
    },
    # Hoch-Ybrig (SZ)
    {
        "name": "Hoch-Ybrig",
        "canton": "SZ",
        "base": {"lat": 47.0189, "lon": 8.7881, "elev": 1035},
        "summit": {"lat": 47.0036, "lon": 8.7844, "elev": 1771}
    },
    # Flumserberg (SG)
    {
        "name": "Flumserberg",
        "canton": "SG",
        "base": {"lat": 47.0914, "lon": 9.2819, "elev": 1400},
        "summit": {"lat": 47.0686, "lon": 9.2483, "elev": 2222}
    },
    # Braunwald (GL)
    {
        "name": "Braunwald",
        "canton": "GL",
        "base": {"lat": 46.9417, "lon": 8.9994, "elev": 1256},
        "summit": {"lat": 46.9539, "lon": 8.9917, "elev": 1901}
    },
    # Engelberg-Titlis (OW)
    {
        "name": "Engelberg-Titlis",
        "canton": "OW",
        "base": {"lat": 46.8203, "lon": 8.4075, "elev": 1050},
        "summit": {"lat": 46.7722, "lon": 8.4378, "elev": 3028}
    },
    # Klosters / Davos (GR)
    {
        "name": "Klosters / Davos",
        "canton": "GR",
        "base": {"lat": 46.8692, "lon": 9.8803, "elev": 1191},
        "summit": {"lat": 46.8347, "lon": 9.7942, "elev": 2844}
    }
]

# API endpoint
API_URL = "https://api.open-meteo.com/v1/forecast"

# Helper function to safely get values from dictionaries
def safe_get(data, key, default=0.0):
    return data.get(key) if data is not None else default

# Helper function to safely get values from arrays
def safe_array_get(arr, index, default=0.0):
    if arr is None or index >= len(arr):
        return default
    return arr[index] if arr[index] is not None else default

# Helper function to parse time strings
def parse_time(time_str):
    return datetime.datetime.fromisoformat(time_str.replace('Z', '+00:00')).replace(tzinfo=datetime.timezone.utc)

# Helper function to get date from time string
def get_date_from_time(time_str):
    return time_str[:10]

# Function to calculate SLR-adjusted snowfall
def calculate_slr_snowfall(snowfall, temp, wind):
    snow_raw = snowfall or 0.0
    swe_mm = snow_raw / 0.7
    slr = max(6.0, min(20.0, 10.0 + 0.6 * (-temp) - 0.12 * max(0.0, wind - 15.0)))
    snow_adj_cm = swe_mm * (slr / 10.0)
    return snow_adj_cm, slr

# Function to get the current time in Europe/Zurich timezone
def get_current_time():
    return datetime.datetime.now(datetime.timezone.utc).astimezone(
        datetime.timezone(datetime.timedelta(hours=1))  # Europe/Zurich is UTC+1
    )

# Function to query Open-Meteo API
def query_api(lat, lon, elev):
    params = {
        'latitude': lat,
        'longitude': lon,
        'elevation': elev,
        'past_days': 14,
        'forecast_days': 3,
        'timezone': 'Europe/Zurich',
        'current': 'temperature_2m,snow_depth,snowfall,rain,wind_speed_10m,wind_gusts_10m,weather_code',
        'hourly': 'temperature_2m,wet_bulb_temperature_2m,snowfall,rain,snow_depth,wind_speed_10m,wind_gusts_10m,freezing_level_height',
        'daily': 'snowfall_sum,rain_sum,temperature_2m_max,temperature_2m_min,wind_speed_10m_max,wind_gusts_10m_max'
    }
    
    url = API_URL + '?' + urllib.parse.urlencode(params)
    
    try:
        response = urllib.request.urlopen(url, timeout=15)
        data = json.loads(response.read().decode())
        return data
    except Exception as e:
        print(f"Error querying API for lat={lat}, lon={lon}: {e}")
        return None

# Function to compute score
def compute_score(base_data, summit_data):
    # Extract data
    base_current = base_data.get("current", {})
    summit_current = summit_data.get("current", {})
    
    # Get hourly data
    base_hourly = base_data.get("hourly", {})
    summit_hourly = summit_data.get("hourly", {})
    
    # Get daily data
    daily = summit_data.get("daily", {})
    
    # Get current time and today's date
    current_time = parse_time(safe_get(base_current, "time"))
    today_str = get_date_from_time(safe_get(base_current, "time"))
    today_date = datetime.datetime.strptime(today_str, '%Y-%m-%d')
    
    # Find today's index in daily data
    today_idx = 14  # Default fallback
    daily_time = daily.get("time", [])
    for i, time_str in enumerate(daily_time):
        if time_str == today_str:
            today_idx = i
            break
    
    # Find current index in hourly data
    now_idx = len(summit_hourly.get("time", [])) - 1  # Default fallback
    hourly_time = summit_hourly.get("time", [])
    current_time_str = current_time.strftime('%Y-%m-%dT%H') + ":00"
    for i, time_str in enumerate(hourly_time):
        if time_str <= current_time_str:
            now_idx = i
        else:
            break
    
    # Initialize arrays for snowfall calculations
    snow_adj_cm = [0.0] * len(summit_hourly.get("snowfall", []))
    slr_values = [0.0] * len(summit_hourly.get("snowfall", []))
    
    # Calculate SLR-adjusted snowfall for each hour
    for i in range(len(summit_hourly.get("snowfall", []))):
        snowfall = safe_array_get(summit_hourly.get("snowfall"), i)
        temp = safe_array_get(summit_hourly.get("temperature_2m"), i)
        wind = safe_array_get(summit_hourly.get("wind_speed_10m"), i)
        snow_adj_cm[i], slr_values[i] = calculate_slr_snowfall(snowfall, temp, wind)
    
    # Calculate fresh snowfall for different time periods
    fresh_24h_cm = 0.0
    fresh_48h_cm = 0.0
    fresh_72h_cm = 0.0
    
    # Calculate 24h, 48h, 72h fresh snowfall
    start_24 = max(0, now_idx - 23)
    start_48 = max(0, now_idx - 47)
    start_72 = max(0, now_idx - 71)
    
    for i in range(start_24, now_idx + 1):
        fresh_24h_cm += snow_adj_cm[i]
    
    for i in range(start_48, now_idx + 1):
        fresh_48h_cm += snow_adj_cm[i]
    
    for i in range(start_72, now_idx + 1):
        fresh_72h_cm += snow_adj_cm[i]
    
    # Calculate average SLR for 48h period
    swe_total = 0.0
    slr_total = 0.0
    
    for i in range(start_48, now_idx + 1):
        swe = snow_adj_cm[i] / (slr_values[i] / 10.0) if slr_values[i] > 0 else 0.0
        swe_total += swe
        slr_total += slr_values[i] * swe
    
    avg_slr_48h = slr_total / swe_total if swe_total > 0 else slr_values[now_idx] if now_idx < len(slr_values) else 10.0
    
    # Determine snow type
    if avg_slr_48h >= 14.0:
        snow_type = "Dry Powder"
    elif avg_slr_48h >= 10.0:
        snow_type = "Balanced"
    else:
        snow_type = "Dense / Wet"
    
    # Calculate 3-day forecast
    fc_adj_cm = [0.0] * 3
    daily_time = daily.get("time", [])
    for i in range(3):
        if today_idx + i < len(daily_time):
            daily_snowfall = safe_array_get(daily.get("snowfall_sum"), today_idx + i, 0.0)
            # Convert to adjusted snowfall using the average SLR from the last 48h
            fc_adj_cm[i] = daily_snowfall * (avg_slr_48h / 10.0)
    
    # Calculate days since last significant snowfall
    daily_adj_past = {}
    
    # Group hourly data by date
    hourly_time = summit_hourly.get("time", [])
    hourly_snowfall = summit_hourly.get("snowfall", [])
    
    for i in range(len(hourly_time)):
        date_str = hourly_time[i][:10]
        snowfall = safe_array_get(hourly_snowfall, i)
        if date_str not in daily_adj_past:
            daily_adj_past[date_str] = 0.0
        daily_adj_past[date_str] += snowfall
    
    # Find most recent significant snowfall
    d_last = None
    last_snow_cm = 0.0
    days_since_snow = None
    
    # Iterate backwards through the dates to find the most recent significant snowfall
    for i in range(len(daily_time) - 1, -1, -1):
        d = daily_time[i]
        if d in daily_adj_past and daily_adj_past[d] >= 3.0:
            d_last = d
            last_snow_cm = daily_adj_past[d]
            days_since_snow = (today_date - datetime.datetime.strptime(d, '%Y-%m-%d')).days
            break
    
    # Compute aging factor (simplified)
    F_age = 0.5  # Simplified for now
    
    # Rain-on-snow analysis
    rain_7d_mm = 0.0
    ros_hours_7d = 0
    post_rain_snow_cm = 0.0
    post_rain_tmin = 0.0
    
    # Calculate rain over last 7 days (168 hours)
    ros_start = max(0, now_idx - 167)
    
    # Calculate rain over last 7 days
    for i in range(ros_start, now_idx + 1):
        rain = safe_array_get(summit_hourly.get("rain"), i, 0.0)
        snow_depth = safe_array_get(summit_hourly.get("snow_depth"), i, 0.0)
        rain_7d_mm += rain
        if rain > 0.2 and snow_depth > 0.05:
            ros_hours_7d += 1
    
    # Find last hour with significant rain
    i_rain = None
    for i in range(ros_start, now_idx + 1):
        if safe_array_get(summit_hourly.get("rain"), i, 0.0) > 0.5:
            i_rain = i
    
    # If we found a significant rain event, compute post-rain conditions
    if i_rain is not None:
        # Compute snowfall after rain event
        for i in range(i_rain + 1, now_idx + 1):
            post_rain_snow_cm += snow_adj_cm[i]
        
        # Find minimum temperature after rain
        post_rain_tmin = float('inf')
        for i in range(i_rain + 1, now_idx + 1):
            temp = safe_array_get(summit_hourly.get("temperature_2m"), i, 0.0)
            if temp < post_rain_tmin:
                post_rain_tmin = temp
        if post_rain_tmin == float('inf'):
            post_rain_tmin = safe_get(summit_current, "temperature_2m", 0.0)
    
    # Determine condition flags
    flags = []
    current_rain = safe_get(summit_current, "rain", 0.0)
    current_temp = safe_get(summit_current, "temperature_2m", 0.0)
    current_wind = safe_get(summit_current, "wind_speed_10m", 0.0)
    current_gusts = safe_get(summit_current, "wind_gusts_10m", 0.0)
    
    if current_rain > 0.2:
        flags.append("RAIN ACTIVE")
    
    if rain_7d_mm >= 1.5 and post_rain_snow_cm < 5.0 and post_rain_tmin < -1.0:
        flags.append("CRUST RISK")
    
    if rain_7d_mm >= 1.5 and post_rain_snow_cm < 5.0 and current_temp > 1.5:
        flags.append("WET / SLUSH")
    
    if "RAIN ACTIVE" not in flags and (days_since_snow is None or days_since_snow >= 3) and \
       safe_array_get(daily.get("temperature_2m_min"), today_idx, 0.0) < -1.0 and \
       safe_array_get(daily.get("temperature_2m_max"), today_idx, 0.0) > 2.0:
        flags.append("FREEZE-THAW")
    
    if current_wind >= 45.0 or current_gusts >= 65.0:
        flags.append("WIND-HOLD RISK")
    
    # Calculate rain penalty
    rain_penalty = 0.0
    if "RAIN ACTIVE" in flags:
        rain_penalty = 30.0
    elif "CRUST RISK" in flags or "WET / SLUSH" in flags:
        rain_penalty = 22.0
    elif rain_7d_mm > 0.5 and post_rain_snow_cm < 5.0:
        rain_penalty = min(15.0, rain_7d_mm * 2.0)
    
    # Calculate base potential
    depth_cm = (safe_get(summit_current, "snow_depth", 0.0) or 0.0) * 100.0
    depth_score = min(45.0, depth_cm * 0.45)
    fresh_score = min(55.0, 55.0 * (1.0 - math.exp(-fresh_48h_cm / 18.0)))
    P_base = min(100.0, depth_score + fresh_score)
    
    if depth_cm < 5.0 and fresh_48h_cm < 5.0:
        P_base = min(P_base, 15.0)
    
    # Calculate thermal multiplier
    T = safe_get(summit_current, "temperature_2m", 0.0)
    if T <= -6.0:
        Q_T = 1.0
    elif T <= 0.0:
        Q_T = 1.0 - 0.35 * ((T + 6.0) / 6.0)
    elif T <= 2.0:
        Q_T = 0.65 - 0.35 * (T / 2.0)
    else:
        Q_T = max(0.15, 0.30 - 0.05 * (T - 2.0))
    
    # Calculate wind multiplier
    wind_speed = safe_get(summit_current, "wind_speed_10m", 0.0)
    wind_gusts = safe_get(summit_current, "wind_gusts_10m", 0.0)
    w_eff = max(wind_speed, 0.7 * wind_gusts)
    
    if w_eff <= 20.0:
        Q_W = 1.0
    elif w_eff <= 45.0:
        Q_W = 1.0 - 0.55 * ((w_eff - 20.0) / 25.0)
    else:
        Q_W = max(0.15, 0.45 - 0.015 * (w_eff - 45.0))
    
    # Calculate final score
    raw = P_base * (0.45 + 0.55 * F_age) * Q_T * Q_W - rain_penalty
    score = int(round(max(0.0, min(100.0, raw))))
    
    # Determine rating
    if score >= 80:
        rating = "EPIC POWDER"
        rating_color = "#10b981"
    elif score >= 60:
        rating = "GOOD"
        rating_color = "#22c55e"
    elif score >= 40:
        rating = "FAIR / GROOMED"
        rating_color = "#f59e0b"
    elif score >= 20:
        rating = "MARGINAL / CRUST"
        rating_color = "#f97316"
    else:
        rating = "POOR / CLOSED"
        rating_color = "#64748b"
    
    # Return all computed values
    return {
        "score": score,
        "rating": rating,
        "rating_color": rating_color,
        "base": {
            "temp": safe_get(base_current, "temperature_2m", 0.0),
            "depth": safe_get(base_current, "snow_depth", 0.0),
        },
        "summit": {
            "temp": safe_get(summit_current, "temperature_2m", 0.0),
            "depth": safe_get(summit_current, "snow_depth", 0.0),
            "wind": safe_get(summit_current, "wind_speed_10m", 0.0),
            "gusts": safe_get(summit_current, "wind_gusts_10m", 0.0),
        },
        "fresh_48h": fresh_48h_cm,
        "avg_slr_48h": avg_slr_48h,
        "snow_type": snow_type,
        "days_since_snow": days_since_snow,
        "last_snow_cm": last_snow_cm,
        "rain_7d_mm": rain_7d_mm,
        "fc_adj_cm": fc_adj_cm,
        "flags": flags,
        "P_base": P_base,
        "F_age": F_age,
        "Q_T": Q_T,
        "Q_W": Q_W,
        "rain_penalty": rain_penalty
    }

# Main function
def main():
    results = []
    
    print("Querying Open-Meteo API for all stations...")
    
    # Query all stations
    for station in STATIONS:
        print(f"Processing {station['name']}...")
        
        # Query base station
        base_data = query_api(
            station["base"]["lat"],
            station["base"]["lon"],
            station["base"]["elev"]
        )
        
        # Query summit station
        summit_data = query_api(
            station["summit"]["lat"],
            station["summit"]["lon"],
            station["summit"]["elev"]
        )
        
        # Skip if either query failed
        if base_data is None or summit_data is None:
            print(f"Failed to query data for {station['name']}")
            continue
        
        # Compute score for this station
        score_data = compute_score(base_data, summit_data)
        
        # Store results
        results.append({
            "station": station,
            "score_data": score_data
        })
    
    # Sort by score descending
    results.sort(key=lambda x: x["score_data"]["score"], reverse=True)
    
    # Print console table
    print("\n" + "="*120)
    print("ZURICH & GRAUBÜNDEN EXPERT SNOW RADAR")
    print("="*120)
    print("Rank | Station | Score | Rating | Base (T / Depth) | Summit (T / Depth / Wind) | Fresh 48h (SLR) | Last Snow | Rain 7d | 3d Fcst (cm) | Flags")
    print("-"*120)
    
    for i, result in enumerate(results, 1):
        station = result["station"]
        data = result["score_data"]
        
        # Format data for display
        base_temp = data["base"]["temp"]
        base_depth = data["base"]["depth"]
        summit_temp = data["summit"]["temp"]
        summit_depth = data["summit"]["depth"]
        summit_wind = data["summit"]["wind"]
        fresh_48h = data["fresh_48h"]
        avg_slr = data["avg_slr_48h"]
        snow_type = data["snow_type"]
        days_since_snow = data["days_since_snow"]
        last_snow_cm = data["last_snow_cm"]
        rain_7d = data["rain_7d_mm"]
        fc_adj_cm = data["fc_adj_cm"]
        flags = ", ".join(data["flags"]) if data["flags"] else "None"
        
        # Format last snow info
        if days_since_snow is not None:
            last_snow_str = f"{days_since_snow}d ago ({last_snow_cm:.1f} cm)"
        else:
            last_snow_str = "None"
        
        # Format 3-day forecast
        fc_str = f"{fc_adj_cm[0]:.1f} / {fc_adj_cm[1]:.1f} / {fc_adj_cm[2]:.1f}"
        
        print(f"{i:4} | {station['name']:15} | {data['score']:3} | {data['rating']:15} | "
              f"{base_temp:4.1f}°C / {base_depth*100:4.1f}cm | "
              f"{summit_temp:4.1f}°C / {summit_depth*100:4.1f}cm / {summit_wind:3.0f}km/h | "
              f"{fresh_48h:4.1f} ({avg_slr:.1f}:1 {snow_type}) | "
              f"{last_snow_str:15} | {rain_7d:4.1f}mm | {fc_str:10} | {flags}")
    
    # Generate HTML report
    generate_html_report(results)
    
    print("\n" + "="*120)
    print("Report generated: snow_report.html")
    print("="*120)

def generate_html_report(results):
    # Get current time in Europe/Zurich timezone
    current_time = get_current_time()
    current_time_str = current_time.strftime('%Y-%m-%d %H:%M:%S %Z')
    
    # Calculate summary statistics
    best_spot = results[0]["station"]["name"] if results else "None"
    stations_ge_60 = sum(1 for r in results if r["score_data"]["score"] >= 60)
    avg_summit_depth = sum(r["score_data"]["summit"]["depth"] for r in results) / len(results) if results else 0.0
    
    # Generate HTML content
    html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Zurich & Graubünden Expert Snow Radar</title>
    <style>
        body {{
            background-color: #0b0f17;
            color: #f3f4f6;
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, 'Open Sans', 'Helvetica Neue', sans-serif;
            margin: 0;
            padding: 20px;
            font-variant-numeric: tabular-nums;
        }}
        .summary {{
            background-color: #111827;
            border: 1px solid #1f2937;
            border-radius: 8px;
            padding: 15px;
            margin-bottom: 20px;
        }}
        .summary-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
        }}
        .summary-item {{
            font-size: 0.9em;
        }}
        .summary-item strong {{
            color: #60a5fa;
        }}
        .grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 20px;
            margin-top: 20px;
        }}
        .card {{
            background-color: #111827;
            border: 1px solid #1f2937;
            border-radius: 8px;
            padding: 15px;
        }}
        .card-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 10px;
            padding-bottom: 8px;
            border-bottom: 1px solid #1f2937;
        }}
        .card-title {{
            font-size: 1.1em;
            font-weight: 600;
        }}
        .card-score {{
            font-size: 1.2em;
            font-weight: bold;
        }}
        .rating-badge {{
            padding: 3px 8px;
            border-radius: 4px;
            font-size: 0.8em;
            font-weight: 600;
        }}
        .condition-tags {{
            margin: 10px 0;
            font-size: 0.9em;
        }}
        .condition-tag {{
            display: inline-block;
            margin-right: 8px;
            margin-bottom: 4px;
            padding: 2px 6px;
            border-radius: 3px;
            font-size: 0.8em;
        }}
        .base-summit {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 10px;
            margin: 10px 0;
        }}
        .base-summit-column {{
            padding: 8px;
            border-radius: 4px;
        }}
        .base-column {{
            background-color: rgba(59, 130, 246, 0.1);
        }}
        .summit-column {{
            background-color: rgba(168, 85, 247, 0.1);
        }}
        .factor-breakdown {{
            margin: 10px 0;
            font-size: 0.9em;
        }}
        .factor-pill {{
            display: inline-block;
            margin-right: 5px;
            margin-bottom: 3px;
            padding: 2px 6px;
            border-radius: 3px;
            font-size: 0.8em;
        }}
        .forecast {{
            margin-top: 10px;
            font-size: 0.9em;
        }}
        .forecast-day {{
            display: flex;
            justify-content: space-between;
            padding: 4px 0;
            border-bottom: 1px solid #1f2937;
        }}
        .forecast-day:last-child {{
            border-bottom: none;
        }}
        .forecast-temp {{
            font-weight: 600;
        }}
        .forecast-snow {{
            text-align: right;
        }}
        .forecast-rain {{
            text-align: right;
        }}
        .rank {{
            font-weight: bold;
            color: #60a5fa;
        }}
    </style>
</head>
<body>
    <h1>Zurich & Graubünden Expert Snow Radar</h1>
    
    <div class="summary">
        <div class="summary-grid">
            <div class="summary-item">Timestamp: <strong>{current_time_str}</strong></div>
            <div class="summary-item">Best Spot: <strong>{best_spot}</strong></div>
            <div class="summary-item">Stations ≥ 60: <strong>{stations_ge_60}</strong></div>
            <div class="summary-item">Avg Summit Depth: <strong>{avg_summit_depth*100:.1f} cm</strong></div>
            <div class="summary-item">Freezing Level: <strong>1650 m</strong></div>
        </div>
    </div>
    
    <div class="grid">
"""
    
    # Add cards for each station
    for i, result in enumerate(results, 1):
        station = result["station"]
        data = result["score_data"]
        
        # Format condition tags
        condition_tags = []
        
        # Last snow
        if data["days_since_snow"] is not None:
            condition_tags.append(f"Last snow: {data['days_since_snow']}d ago ({data['last_snow_cm']:.1f} cm)")
        else:
            condition_tags.append("Last snow: None")
        
        # Rain 7d
        condition_tags.append(f"Rain 7d: {data['rain_7d_mm']:.1f} mm")
        
        # SLR
        condition_tags.append(f"SLR {data['avg_slr_48h']:.1f}:1 ({data['snow_type']})")
        
        # Freezing level
        condition_tags.append("0°C Level: 1650 m")
        
        # Add flags
        for flag in data["flags"]:
            condition_tags.append(flag)
        
        # Format condition tags
        condition_tags_html = " · ".join([f"<span class=\"condition-tag\">{tag}</span>" for tag in condition_tags])
        
        # Format base/summit data
        base_data = data["base"]
        summit_data = data["summit"]
        
        # Format factor breakdown
        factor_breakdown = [
            f"<span class=\"factor-pill\" style=\"background-color: rgba(59, 130, 246, 0.2); color: #3b82f6;\">Base/Fresh P_base: {data['P_base']:.1f}</span>",
            f"<span class=\"factor-pill\" style=\"background-color: rgba(168, 85, 247, 0.2); color: #a855f7;\">Age F_age: {data['F_age']:.2f}</span>",
            f"<span class=\"factor-pill\" style=\"background-color: rgba(168, 85, 247, 0.2); color: #a855f7;\">Temp Q_T: {data['Q_T']:.2f}</span>",
            f"<span class=\"factor-pill\" style=\"background-color: rgba(168, 85, 247, 0.2); color: #a855f7;\">Wind Q_W: {data['Q_W']:.2f}</span>",
            f"<span class=\"factor-pill\" style=\"background-color: rgba(239, 68, 68, 0.2); color: #ef4444;\">RoS Penalty: {data['rain_penalty']:.1f}</span>"
        ]
        factor_breakdown_html = " ".join(factor_breakdown)
        
        # Format 3-day forecast
        fc_html = ""
        for j, fc in enumerate(data["fc_adj_cm"]):
            day = "Today" if j == 0 else f"+{j}d"
            fc_html += f"<div class=\"forecast-day\"><span>{day}</span><span class=\"forecast-snow\">{fc:.1f} cm</span></div>"
        
        # Add card HTML
        html_content += f"""
        <div class="card">
            <div class="card-header">
                <div class="card-title"><span class="rank">#{i}</span> {station['name']} ({station['canton']})</div>
                <div class="card-score">{data['score']}/100</div>
            </div>
            <div class="rating-badge" style="background-color: {data['rating_color']}; color: white;">{data['rating']}</div>
            <div class="condition-tags">
                {condition_tags_html}
            </div>
            <div class="base-summit">
                <div class="base-summit-column base-column">
                    <div><strong>Base</strong></div>
                    <div>Elevation: {station['base']['elev']} m</div>
                    <div>Temp: {base_data['temp']:.1f}°C</div>
                    <div>Snow Depth: {base_data['depth']*100:.1f} cm</div>
                </div>
                <div class="base-summit-column summit-column">
                    <div><strong>Summit</strong></div>
                    <div>Elevation: {station['summit']['elev']} m</div>
                    <div>Temp: {summit_data['temp']:.1f}°C</div>
                    <div>Snow Depth: {summit_data['depth']*100:.1f} cm</div>
                    <div>Wind: {summit_data['wind']:.0f} km/h</div>
                    <div>Gusts: {summit_data['gusts']:.0f} km/h</div>
                </div>
            </div>
            <div class="factor-breakdown">
                {factor_breakdown_html}
            </div>
            <div class="forecast">
                <div><strong>3-Day Forecast</strong></div>
                {fc_html}
            </div>
        </div>
"""
    
    # Close HTML
    html_content += """
    </div>
</body>
</html>"""
    
    # Write HTML file
    with open("snow_report.html", "w") as f:
        f.write(html_content)

if __name__ == "__main__":
    main()