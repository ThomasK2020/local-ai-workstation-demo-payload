#!/usr/bin/env python3
"""
Zurich & Graubünden Snow Radar - Fetches snow conditions from Open-Meteo API
and generates a web dashboard.
"""

import urllib.request
import json
from datetime import datetime

# Station data with base and summit coordinates and elevations
STATIONS = [
    # Uetliberg (ZH)
    {
        "name": "Uetliberg",
        "base": {"lat": 47.3653, "lon": 8.4947, "elev": 500},
        "summit": {"lat": 47.3494, "lon": 8.4919, "elev": 870}
    },
    # Hoch-Ybrig (SZ)
    {
        "name": "Hoch-Ybrig",
        "base": {"lat": 47.0189, "lon": 8.7881, "elev": 1035},
        "summit": {"lat": 47.0036, "lon": 8.7844, "elev": 1771}
    },
    # Flumserberg (SG)
    {
        "name": "Flumserberg",
        "base": {"lat": 47.0914, "lon": 9.2819, "elev": 1400},
        "summit": {"lat": 47.0686, "lon": 9.2483, "elev": 2222}
    },
    # Braunwald (GL)
    {
        "name": "Braunwald",
        "base": {"lat": 46.9417, "lon": 8.9994, "elev": 1256},
        "summit": {"lat": 46.9539, "lon": 8.9917, "elev": 1901}
    },
    # Engelberg-Titlis (OW)
    {
        "name": "Engelberg-Titlis",
        "base": {"lat": 46.8203, "lon": 8.4075, "elev": 1050},
        "summit": {"lat": 46.7722, "lon": 8.4378, "elev": 3028}
    },
    # Klosters / Davos (GR)
    {
        "name": "Klosters / Davos",
        "base": {"lat": 46.8692, "lon": 9.8803, "elev": 1191},
        "summit": {"lat": 46.8347, "lon": 9.7942, "elev": 2844}
    }
]

# Open-Meteo API endpoint
API_URL = "https://api.open-meteo.com/v1/forecast"

def fetch_weather_data(lat, lon, elev):
    """Fetch weather data for a given location."""
    params = {
        'latitude': lat,
        'longitude': lon,
        'current': 'temperature_2m,snow_depth,snowfall,wind_speed_10m,weather_code',
        'daily': 'snowfall_sum,temperature_2m_max',
        'timezone': 'Europe/Zurich',
        'forecast_days': 3,
        'elevation': elev
    }
    
    # Build query string
    query_string = '&'.join([f'{k}={v}' for k, v in params.items()])
    url = f"{API_URL}?{query_string}"
    
    try:
        with urllib.request.urlopen(url) as response:
            data = json.loads(response.read().decode())
            return data
    except Exception as e:
        print(f"Error fetching data for {lat},{lon}: {e}")
        return None

def get_condition_index(snow_depth, snowfall_sum, temp_2m):
    """Calculate ski condition index."""
    if snow_depth > 0.30 or snowfall_sum[0] > 5:
        return "EXCELLENT"
    elif snow_depth > 0.05 or temp_2m < 0:
        return "FAIR"
    else:
        return "LOW"

def format_condition(condition):
    """Format condition for display."""
    colors = {
        "EXCELLENT": "#4ade80",   # Green
        "FAIR": "#fbbf24",       # Amber
        "LOW": "#9ca3af"         # Gray
    }
    
    return f'<span style="color: {colors.get(condition, "#9ca3af")}; font-weight: bold;">{condition}</span>'

def main():
    """Main function to fetch data and generate report."""
    print("Fetching snow conditions from Open-Meteo API...")
    print("=" * 80)
    
    # Store all station data
    stations_data = []
    
    for station in STATIONS:
        base_data = fetch_weather_data(
            station["base"]["lat"],
            station["base"]["lon"],
            station["base"]["elev"]
        )
        
        summit_data = fetch_weather_data(
            station["summit"]["lat"],
            station["summit"]["lon"],
            station["summit"]["elev"]
        )
        
        if base_data and summit_data:
            stations_data.append({
                "name": station["name"],
                "base": base_data,
                "summit": summit_data
            })
    
    # Print table to console
    print("SNOW CONDITIONS REPORT")
    print("=" * 80)
    print(f"{'Station':<20} {'Base Temp':<10} {'Summit Temp':<12} {'Base Snow':<10} {'Summit Snow':<12} {'Condition':<15}")
    print("-" * 80)
    
    for station in stations_data:
        base = station["base"]["current"]
        summit = station["summit"]["current"]
        
        # Get current values
        base_temp = round(base.get("temperature_2m", 0), 1)
        summit_temp = round(summit.get("temperature_2m", 0), 1)
        base_snow_depth = round(base.get("snow_depth", 0), 2)
        summit_snow_depth = round(summit.get("snow_depth", 0), 2)
        
        # Get forecast values for tomorrow
        daily_base = station["base"]["daily"]
        daily_summit = station["summit"]["daily"]
        
        base_forecast = daily_base.get("snowfall_sum", [0])[0] if daily_base else 0
        summit_forecast = daily_summit.get("snowfall_sum", [0])[0] if daily_summit else 0
        
        # Calculate condition index for summit
        condition = get_condition_index(
            summit_snow_depth,
            [summit_forecast],  # Using forecast as proxy for current conditions
            summit_temp
        )
        
        print(f"{station['name']:<20} {base_temp:<10} {summit_temp:<12} "
              f"{base_snow_depth:<10} {summit_snow_depth:<12} {format_condition(condition):<15}")
    
    # Generate HTML report
    html_content = generate_html_report(stations_data)
    
    with open("snow_report.html", "w") as f:
        f.write(html_content)
        
    print("\n" + "=" * 80)
    print("Report generated: snow_report.html")
    print("=" * 80)

def generate_html_report(stations_data):
    """Generate HTML dashboard."""
    
    # Header and CSS
    html = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Zurich & Graubünden Snow Radar</title>
    <style>
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background-color: #121212;
            color: #f5f5f5;
            margin: 0;
            padding: 20px;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
        }
        h1 {
            text-align: center;
            color: #4ade80;
            border-bottom: 2px solid #374151;
            padding-bottom: 10px;
        }
        .dashboard {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
            gap: 20px;
            margin-top: 20px;
        }
        .card {
            background-color: #1f2937;
            border-radius: 8px;
            padding: 20px;
            box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        }
        .station-name {
            font-size: 1.5em;
            color: #4ade80;
            margin-bottom: 15px;
            text-align: center;
        }
        .condition {
            text-align: center;
            padding: 10px;
            border-radius: 5px;
            margin: 10px 0;
            font-weight: bold;
        }
        .excellent { background-color: #166534; color: #d1fae5; }
        .fair { background-color: #92400e; color: #fde68a; }
        .low { background-color: #374151; color: #d1d5db; }
        table {
            width: 100%;
            border-collapse: collapse;
            margin-top: 10px;
        }
        th, td {
            padding: 8px;
            text-align: left;
            border-bottom: 1px solid #374151;
        }
        th {
            color: #4ade80;
        }
        .footer {
            margin-top: 30px;
            text-align: center;
            color: #9ca3af;
            font-size: 0.9em;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>Zurich & Graubünden Snow Radar</h1>
        
        <div class="dashboard">
"""
    
    for station in stations_data:
        base = station["base"]["current"]
        summit = station["summit"]["current"]
        daily_base = station["base"]["daily"]
        daily_summit = station["summit"]["daily"]
        
        # Get current values
        base_temp = round(base.get("temperature_2m", 0), 1)
        summit_temp = round(summit.get("temperature_2m", 0), 1)
        base_snow_depth = round(base.get("snow_depth", 0), 2)
        summit_snow_depth = round(summit.get("snow_depth", 0), 2)
        
        # Get forecast values for tomorrow
        base_forecast = daily_base.get("snowfall_sum", [0])[0] if daily_base else 0
        summit_forecast = daily_summit.get("snowfall_sum", [0])[0] if daily_summit else 0
        
        # Calculate condition index for summit
        condition = get_condition_index(
            summit_snow_depth,
            [summit_forecast],  # Using forecast as proxy for current conditions
            summit_temp
        )
        
        html += f"""
            <div class="card">
                <div class="station-name">{station['name']}</div>
                
                <div class="condition {condition.lower()}">{condition}</div>
                
                <table>
                    <tr><th>Base</th><th>Summit</th></tr>
                    <tr><td>Temp: {base_temp}°C<br>Snow Depth: {base_snow_depth}m</td>
                        <td>Temp: {summit_temp}°C<br>Snow Depth: {summit_snow_depth}m</td></tr>
                </table>
                
                <div style="margin-top: 10px;">
                    <strong>3-Day Forecast:</strong><br>
                    Base: {base_forecast:.1f}cm<br>
                    Summit: {summit_forecast:.1f}cm
                </div>
            </div>
"""
    
    html += """
        </div>
        
        <div class="footer">
            Data provided by Open-Meteo API | Updated: """ + datetime.now().strftime("%Y-%m-%d %H:%M") + """
        </div>
    </div>
</body>
</html>"""
    
    return html

if __name__ == "__main__":
    main()