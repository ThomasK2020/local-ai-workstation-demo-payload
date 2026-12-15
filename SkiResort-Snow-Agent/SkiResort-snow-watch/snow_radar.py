#!/usr/bin/env python3
"""Zurich & Graubuenden Expert Snow Radar (v2) - Stdlib only."""

import datetime
import html
import json
import math
import os
import sys
import urllib.parse
import urllib.request

API_URL = "https://api.open-meteo.com/v1/forecast"
STATIONS = [
    {"name": "Uetliberg", "canton": "ZH", "base": (47.3653, 8.4947, 500, "Triemli"), "summit": (47.3494, 8.4919, 870, "Uto Kulm")},
    {"name": "Hoch-Ybrig", "canton": "SZ", "base": (47.0189, 8.7881, 1035, "Weglosen"), "summit": (47.0036, 8.7844, 1771, "Spirstock")},
    {"name": "Flumserberg", "canton": "SG", "base": (47.0914, 9.2819, 1400, "Tannenboden"), "summit": (47.0686, 9.2483, 2222, "Leist")},
    {"name": "Braunwald", "canton": "GL", "base": (46.9417, 8.9994, 1256, "Village"), "summit": (46.9539, 8.9917, 1901, "Gumen")},
    {"name": "Engelberg-Titlis", "canton": "OW", "base": (46.8203, 8.4075, 1050, "Village"), "summit": (46.7722, 8.4378, 3028, "Kleintitlis")},
    {"name": "Klosters / Davos", "canton": "GR", "base": (46.8692, 9.8803, 1191, "Klosters Platz"), "summit": (46.8347, 9.7942, 2844, "Weissfluhgipfel")},
]


def safe_get(d, k, default=0.0):
    v = d.get(k) if isinstance(d, dict) else None
    return default if v is None else v


def safe_arr(arr, i, default=0.0):
    if not isinstance(arr, list) or i < 0 or i >= len(arr) or arr[i] is None:
        return default
    return arr[i]


def fetch_point(lat, lon, elev):
    params = urllib.parse.urlencode({
        "latitude": lat,
        "longitude": lon,
        "elevation": elev,
        "past_days": 14,
        "forecast_days": 3,
        "timezone": "Europe/Zurich",
        "current": "temperature_2m,snow_depth,snowfall,rain,wind_speed_10m,wind_gusts_10m,weather_code",
        "hourly": "temperature_2m,wet_bulb_temperature_2m,snowfall,rain,snow_depth,wind_speed_10m,wind_gusts_10m,freezing_level_height",
        "daily": "snowfall_sum,rain_sum,temperature_2m_max,temperature_2m_min,wind_speed_10m_max,wind_gusts_10m_max",
    })
    with urllib.request.urlopen(f"{API_URL}?{params}", timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def analyze_point(data, elev_m):
    cur = safe_get(data, "current", {})
    hr = safe_get(data, "hourly", {})
    dy = safe_get(data, "daily", {})
    h_times = safe_get(hr, "time", [])
    d_times = safe_get(dy, "time", [])

    cur_time = str(safe_get(cur, "time", ""))
    today_str = cur_time[:10] or (d_times[14] if len(d_times) > 14 else d_times[-1])
    today_date = datetime.date.fromisoformat(today_str)
    today_idx = next((i for i, d in enumerate(d_times) if d == today_str), min(14, len(d_times) - 1))

    now_hour_str = cur_time[:13] + ":00" if len(cur_time) >= 13 else ""
    now_idx = len(h_times) - 1
    if now_hour_str:
        for i in range(len(h_times) - 1, -1, -1):
            if h_times[i] <= now_hour_str:
                now_idx = i
                break

    h_flh = safe_get(hr, "freezing_level_height", [])
    flh = safe_arr(h_flh, now_idx, None)
    if flh is None:
        for off in (-1, 1, -2, 2, -3, 3):
            cand = safe_arr(h_flh, now_idx + off, None)
            if cand is not None:
                flh = cand
                break

    h_snow = safe_get(hr, "snowfall", [])
    h_temp = safe_get(hr, "temperature_2m", [])
    h_wind = safe_get(hr, "wind_speed_10m", [])
    h_rain = safe_get(hr, "rain", [])
    h_depth = safe_get(hr, "snow_depth", [])

    snow_adj_cm, swe_arr, slr_arr = [], [], []
    for i in range(len(h_times)):
        s_raw = float(safe_arr(h_snow, i, 0.0))
        swe = s_raw / 0.7
        t_h = float(safe_arr(h_temp, i, 0.0))
        w_h = float(safe_arr(h_wind, i, 0.0))
        slr = max(6.0, min(20.0, 10.0 + 0.6 * (-t_h) - 0.12 * max(0.0, w_h - 15.0)))
        snow_adj_cm.append(swe * (slr / 10.0))
        swe_arr.append(swe)
        slr_arr.append(slr)

    s48 = max(0, now_idx - 47)
    fresh_24 = sum(snow_adj_cm[max(0, now_idx - 23):now_idx + 1])
    fresh_48 = sum(snow_adj_cm[s48:now_idx + 1])
    fresh_72 = sum(snow_adj_cm[max(0, now_idx - 71):now_idx + 1])

    swe_48 = sum(swe_arr[s48:now_idx + 1])
    if swe_48 > 0.0:
        avg_slr_48 = sum(slr_arr[i] * swe_arr[i] for i in range(s48, now_idx + 1)) / swe_48
    else:
        avg_slr_48 = slr_arr[now_idx] if slr_arr else 10.0
    snow_type = "Dry Powder" if avg_slr_48 >= 14.0 else ("Balanced" if avg_slr_48 >= 10.0 else "Dense / Wet")

    daily_adj_past = {}
    for i in range(now_idx + 1):
        d_str = h_times[i][:10]
        if d_str <= today_str:
            daily_adj_past[d_str] = daily_adj_past.get(d_str, 0.0) + snow_adj_cm[i]

    days_since_snow, last_snow_cm, last_idx = None, 0.0, None
    days_since_major = None
    for idx in range(today_idx, -1, -1):
        d_str = d_times[idx]
        if d_str > today_str:
            continue
        amt = daily_adj_past.get(d_str, 0.0)
        delta = (today_date - datetime.date.fromisoformat(d_str)).days
        if days_since_snow is None and amt >= 3.0:
            days_since_snow, last_snow_cm, last_idx = delta, amt, idx
        if days_since_major is None and amt >= 10.0:
            days_since_major = delta
        if days_since_snow is not None and days_since_major is not None:
            break

    d_tmax = safe_get(dy, "temperature_2m_max", [])
    d_tmin = safe_get(dy, "temperature_2m_min", [])
    d_wmax = safe_get(dy, "wind_speed_10m_max", [])
    d_rain = safe_get(dy, "rain_sum", [])

    if days_since_snow is None or last_idx is None:
        f_age = 0.25
    elif days_since_snow == 0:
        f_age = 1.0
    else:
        post_range = list(range(last_idx + 1, today_idx + 1)) or [today_idx]
        post_tmax_mean = sum(float(safe_arr(d_tmax, j, 0.0)) for j in post_range) / len(post_range)
        post_wind_mean = sum(float(safe_arr(d_wmax, j, 0.0)) for j in post_range) / len(post_range)
        half_life = 1.0 if (post_tmax_mean > 1.0 or post_wind_mean > 35.0) else (2.0 if post_tmax_mean > -2.0 else 3.5)
        f_age = max(0.25, 0.5 ** (days_since_snow / half_life))

    ros_start = max(0, now_idx - 167)
    rain_7d = sum(float(safe_arr(h_rain, i, 0.0)) for i in range(ros_start, now_idx + 1))
    ros_hours = sum(1 for i in range(ros_start, now_idx + 1)
                    if float(safe_arr(h_rain, i, 0.0)) > 0.2 and float(safe_arr(h_depth, i, 0.0)) > 0.05)

    cur_temp = float(safe_get(cur, "temperature_2m", 0.0))
    cur_rain = float(safe_get(cur, "rain", 0.0))
    cur_wind = float(safe_get(cur, "wind_speed_10m", 0.0))
    cur_gusts = float(safe_get(cur, "wind_gusts_10m", 0.0))
    depth_cm = float(safe_get(cur, "snow_depth", 0.0)) * 100.0

    post_rain_snow, post_rain_tmin = 0.0, None
    for i in range(now_idx, ros_start - 1, -1):
        if float(safe_arr(h_rain, i, 0.0)) > 0.5:
            post_rain_snow = sum(snow_adj_cm[i + 1:now_idx + 1])
            temps_after = [float(safe_arr(h_temp, j, cur_temp)) for j in range(i + 1, now_idx + 1)]
            post_rain_tmin = min(temps_after) if temps_after else cur_temp
            break

    today_tmin = float(safe_arr(d_tmin, today_idx, cur_temp))
    today_tmax = float(safe_arr(d_tmax, today_idx, cur_temp))

    flags = []
    if cur_rain > 0.2:
        flags.append("RAIN ACTIVE")
    if rain_7d >= 1.5 and post_rain_snow < 5.0 and post_rain_tmin is not None and post_rain_tmin < -1.0:
        flags.append("CRUST RISK")
    if rain_7d >= 1.5 and post_rain_snow < 5.0 and cur_temp > 1.5:
        flags.append("WET / SLUSH")
    if "RAIN ACTIVE" not in flags and (days_since_snow is None or days_since_snow >= 3) and today_tmin < -1.0 and today_tmax > 2.0:
        flags.append("FREEZE-THAW")
    if cur_wind >= 45.0 or cur_gusts >= 65.0:
        flags.append("WIND-HOLD RISK")

    if "RAIN ACTIVE" in flags:
        rain_penalty = 30.0
    elif "CRUST RISK" in flags or "WET / SLUSH" in flags:
        rain_penalty = 22.0
    elif rain_7d > 0.5 and post_rain_snow < 5.0:
        rain_penalty = min(15.0, rain_7d * 2.0)
    else:
        rain_penalty = 0.0

    p_base = min(100.0, min(45.0, depth_cm * 0.45) + min(55.0, 55.0 * (1.0 - math.exp(-fresh_48 / 18.0))))
    if depth_cm < 5.0 and fresh_48 < 5.0:
        p_base = min(p_base, 15.0)

    if cur_temp <= -6.0:
        q_t = 1.0
    elif cur_temp <= 0.0:
        q_t = 1.0 - 0.35 * ((cur_temp + 6.0) / 6.0)
    elif cur_temp <= 2.0:
        q_t = 0.65 - 0.35 * (cur_temp / 2.0)
    else:
        q_t = max(0.15, 0.30 - 0.05 * (cur_temp - 2.0))

    w_eff = max(cur_wind, 0.55 * cur_gusts)
    if w_eff <= 25.0:
        q_w = 1.0
    elif w_eff <= 50.0:
        q_w = 1.0 - 0.50 * ((w_eff - 25.0) / 25.0)
    else:
        q_w = max(0.15, 0.50 - 0.015 * (w_eff - 50.0))

    score = int(round(max(0.0, min(100.0, p_base * (0.45 + 0.55 * f_age) * q_t * q_w - rain_penalty))))
    if score >= 80:
        rating, color = "EPIC POWDER", "#10b981"
    elif score >= 60:
        rating, color = "GOOD", "#22c55e"
    elif score >= 40:
        rating, color = "FAIR / GROOMED", "#f59e0b"
    elif score >= 20:
        rating, color = "MARGINAL / CRUST", "#f97316"
    else:
        rating, color = "POOR / CLOSED", "#64748b"

    forecast = []
    for k in range(3):
        idx = today_idx + k
        if idx < len(d_times):
            d_str = d_times[idx]
            fc_snow = sum(snow_adj_cm[i] for i, ht in enumerate(h_times) if ht[:10] == d_str)
            forecast.append({
                "label": "Today" if k == 0 else f"+{k}d ({d_str[5:]})",
                "tmin": float(safe_arr(d_tmin, idx, 0.0)),
                "tmax": float(safe_arr(d_tmax, idx, 0.0)),
                "snow_cm": fc_snow,
                "rain_mm": float(safe_arr(d_rain, idx, 0.0)),
            })

    return {
        "elev_m": elev_m, "temp_c": cur_temp, "depth_cm": depth_cm, "wind_kmh": cur_wind, "gusts_kmh": cur_gusts,
        "fresh_24h": fresh_24, "fresh_48h": fresh_48, "fresh_72h": fresh_72,
        "avg_slr": avg_slr_48, "snow_type": snow_type,
        "days_since_snow": days_since_snow, "last_snow_cm": last_snow_cm, "days_since_major": days_since_major,
        "f_age": f_age, "p_base": p_base, "q_t": q_t, "q_w": q_w,
        "rain_7d_mm": rain_7d, "ros_hours": ros_hours, "rain_penalty": rain_penalty,
        "freezing_level_m": None if flh is None else float(flh),
        "flags": flags, "score": score, "rating": rating, "color": color,
        "forecast": forecast, "cur_time": cur_time,
    }


def render_html(rows):
    ts = rows[0]["summit"]["cur_time"].replace("T", " ") + " Europe/Zurich" if rows else ""
    best = rows[0] if rows else None
    good_cnt = sum(1 for r in rows if r["summit"]["score"] >= 60)
    avg_depth = sum(r["summit"]["depth_cm"] for r in rows) / len(rows) if rows else 0.0
    flhs = [r["summit"]["freezing_level_m"] for r in rows if r["summit"]["freezing_level_m"] is not None]
    flh_str = f"{min(flhs):.0f}-{max(flhs):.0f} m" if flhs else "N/A"

    cards_html = []
    for idx, r in enumerate(rows, 1):
        b, s = r["base"], r["summit"]
        last_str = f"{s['days_since_snow']}d ago ({s['last_snow_cm']:.1f} cm)" if s["days_since_snow"] is not None else "None"
        maj_tag = f"<span class='tag'>Major 10cm+: {s['days_since_major']}d ago</span>" if s["days_since_major"] is not None else ""
        flh_card = f"{s['freezing_level_m']:.0f} m" if s["freezing_level_m"] is not None else "N/A"
        alert_tags = "".join(f"<span class='tag alert'>{html.escape(f)}</span>" for f in s["flags"])
        fc_items = "".join(
            f"<div class='fc-day'><div class='fc-lbl'>{html.escape(fc['label'])}</div>"
            f"<div class='fc-val'>{fc['snow_cm']:.1f} cm</div>"
            f"<div class='fc-sub'>{fc['tmin']:.1f} / {fc['tmax']:.1f} C | {fc['rain_mm']:.1f} mm</div></div>"
            for fc in s["forecast"]
        )
        cards_html.append(f"""
        <article class="card" style="border-top:3px solid {s['color']}">
          <div class="card-head">
            <div><span class="rank">#{idx}</span> <span class="st-name">{html.escape(r['name'])}</span> <span class="canton">{html.escape(r['canton'])}</span></div>
            <div class="score-wrap"><span class="score">{s['score']}/100</span><span class="badge" style="background:{s['color']}22;color:{s['color']};border:1px solid {s['color']}66">{html.escape(s['rating'])}</span></div>
          </div>
          <div class="tags">
            <span class="tag">Last snow: {html.escape(last_str)}</span>{maj_tag}
            <span class="tag">Rain 7d: {s['rain_7d_mm']:.1f} mm</span>
            <span class="tag">SLR {s['avg_slr']:.1f}:1 ({html.escape(s['snow_type'])})</span>
            <span class="tag">0C Level: {flh_card}</span>{alert_tags}
          </div>
          <div class="cols">
            <div class="col">
              <div class="col-title">BASE ({b['elev_m']} m - {html.escape(r['base_label'])})</div>
              <div class="kv"><span>Temp</span><strong>{b['temp_c']:.1f} C</strong></div>
              <div class="kv"><span>Snow Depth</span><strong>{b['depth_cm']:.0f} cm</strong></div>
              <div class="kv"><span>Wind / Gusts</span><strong>{b['wind_kmh']:.0f} / {b['gusts_kmh']:.0f} km/h</strong></div>
              <div class="kv"><span>Fresh 24h / 48h</span><strong>{b['fresh_24h']:.1f} / {b['fresh_48h']:.1f} cm</strong></div>
            </div>
            <div class="col">
              <div class="col-title">SUMMIT ({s['elev_m']} m - {html.escape(r['summit_label'])})</div>
              <div class="kv"><span>Temp</span><strong>{s['temp_c']:.1f} C</strong></div>
              <div class="kv"><span>Snow Depth</span><strong>{s['depth_cm']:.0f} cm</strong></div>
              <div class="kv"><span>Wind / Gusts</span><strong>{s['wind_kmh']:.0f} / {s['gusts_kmh']:.0f} km/h</strong></div>
              <div class="kv"><span>Fresh 24h / 48h</span><strong>{s['fresh_24h']:.1f} / {s['fresh_48h']:.1f} cm</strong></div>
            </div>
          </div>
          <div class="pills">
            <span>P_base {s['p_base']:.0f}</span><span>F_age {s['f_age']:.2f}</span>
            <span>Q_T {s['q_t']:.2f}</span><span>Q_W {s['q_w']:.2f}</span>
            <span>RoS Pen -{s['rain_penalty']:.0f}</span>
          </div>
          <div class="fc-grid">{fc_items}</div>
        </article>""")

    best_txt = f"{best['name']} ({best['summit']['score']}/100)" if best else "N/A"
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Zurich &amp; Graubuenden Snow Radar v2</title>
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{background:#0b0f17;color:#e5e7eb;font-family:system-ui,-apple-system,sans-serif;padding:20px;font-variant-numeric:tabular-nums}}
.wrap{{max-width:1320px;margin:0 auto}}
.top{{display:flex;flex-wrap:wrap;gap:12px;justify-content:space-between;align-items:center;background:#111827;border:1px solid #1f2937;border-radius:8px;padding:14px 18px;margin-bottom:18px}}
.top h1{{font-size:16px;font-weight:700;letter-spacing:.02em}}
.ts{{font-size:12px;color:#9ca3af}}
.stats{{display:flex;flex-wrap:wrap;gap:16px;font-size:13px}}
.stat span{{color:#9ca3af;margin-right:4px}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(390px,1fr));gap:16px}}
.card{{background:#111827;border:1px solid #1f2937;border-radius:8px;padding:16px;display:flex;flex-direction:column;gap:12px}}
.card-head{{display:flex;justify-content:space-between;align-items:center;gap:8px}}
.rank{{color:#9ca3af;font-weight:700}}
.st-name{{font-size:16px;font-weight:700}}
.canton{{font-size:11px;color:#9ca3af;border:1px solid #374151;padding:1px 5px;border-radius:4px}}
.score-wrap{{display:flex;align-items:center;gap:8px}}
.score{{font-size:16px;font-weight:700}}
.badge{{font-size:11px;font-weight:700;padding:3px 7px;border-radius:4px;white-space:nowrap}}
.tags{{display:flex;flex-wrap:wrap;gap:6px}}
.tag{{font-size:11px;background:#0b0f17;border:1px solid #1f2937;color:#cbd5e1;padding:3px 7px;border-radius:4px}}
.tag.alert{{background:#7f1d1d33;border-color:#ef444466;color:#fca5a5;font-weight:600}}
.cols{{display:grid;grid-template-columns:1fr 1fr;gap:10px}}
.col{{background:#0b0f17;border:1px solid #1f2937;border-radius:6px;padding:10px;display:flex;flex-direction:column;gap:5px}}
.col-title{{font-size:11px;font-weight:700;color:#9ca3af;margin-bottom:2px}}
.kv{{display:flex;justify-content:space-between;font-size:12px}}
.kv span{{color:#9ca3af}}
.pills{{display:flex;flex-wrap:wrap;gap:6px;font-size:11px}}
.pills span{{background:#1f2937;color:#d1d5db;padding:2px 7px;border-radius:4px}}
.fc-grid{{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}}
.fc-day{{background:#0b0f17;border:1px solid #1f2937;border-radius:6px;padding:8px;text-align:center}}
.fc-lbl{{font-size:11px;color:#9ca3af}}
.fc-val{{font-size:14px;font-weight:700;margin:2px 0;color:#f3f4f6}}
.fc-sub{{font-size:11px;color:#9ca3af}}
</style></head><body><div class="wrap">
<header class="top">
  <div><h1>ZURICH &amp; GRAUBUENDEN EXPERT SNOW RADAR</h1><div class="ts">Updated: {html.escape(ts)}</div></div>
  <div class="stats">
    <div class="stat"><span>Best:</span><strong>{html.escape(best_txt)}</strong></div>
    <div class="stat"><span>Stations &gt;= 60:</span><strong>{good_cnt}/{len(rows)}</strong></div>
    <div class="stat"><span>Avg Summit Depth:</span><strong>{avg_depth:.0f} cm</strong></div>
    <div class="stat"><span>Freezing Level:</span><strong>{flh_str}</strong></div>
  </div>
</header>
<main class="grid">{''.join(cards_html)}</main>
</div></body></html>"""


def main():
    rows: list[dict] = []
    for st in STATIONS:
        b_lat, b_lon, b_el, b_lbl = st["base"]
        s_lat, s_lon, s_el, s_lbl = st["summit"]
        try:
            b_res = analyze_point(fetch_point(b_lat, b_lon, b_el), b_el)
            s_res = analyze_point(fetch_point(s_lat, s_lon, s_el), s_el)
            rows.append({"name": st["name"], "canton": st["canton"], "base_label": b_lbl, "summit_label": s_lbl, "base": b_res, "summit": s_res})
        except Exception as exc:
            print(f"Error fetching {st['name']}: {exc}", file=sys.stderr)

    rows.sort(key=lambda x: x["summit"]["score"], reverse=True)
    hdr = f"{'Rank':<4} | {'Station':<17} | {'Score':<6} | {'Rating':<16} | {'Base (T / Depth)':<16} | {'Summit (T / Depth / Wind)':<25} | {'Fresh 48h (SLR)':<18} | {'Last Snow':<17} | {'Rain 7d':<7} | {'3d Fcst (cm)':<17} | Flags"
    print(hdr)
    print("-" * len(hdr))
    for i, r in enumerate(rows, 1):
        b, s = r["base"], r["summit"]
        ls = f"{s['days_since_snow']}d ({s['last_snow_cm']:.1f}cm)" if s["days_since_snow"] is not None else "None"
        fc = "/".join(f"{x['snow_cm']:.1f}" for x in s["forecast"])
        fl = ",".join(s["flags"]) if s["flags"] else "None"
        print(f"{i:<4} | {r['name']:<17} | {s['score']:>3}/100 | {s['rating']:<16} | "
              f"{b['temp_c']:>5.1f}C / {b['depth_cm']:>3.0f}cm  | "
              f"{s['temp_c']:>5.1f}C / {s['depth_cm']:>3.0f}cm / {s['wind_kmh']:>2.0f}km/h  | "
              f"{s['fresh_48h']:>4.1f} ({s['avg_slr']:>4.1f}:1)     | "
              f"{ls:<17} | {s['rain_7d_mm']:>5.1f}mm | {fc:<17} | {fl}")

    out_html = os.path.join(os.path.dirname(os.path.abspath(__file__)), "snow_report.html")
    with open(out_html, "w", encoding="utf-8") as fh:
        fh.write(render_html(rows))
    print(f"\nGenerated {out_html}")


if __name__ == "__main__":
    main()
