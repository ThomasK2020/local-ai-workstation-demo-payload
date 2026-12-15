# Strict Demo Execution Rules (Zero Deviation)
- Operate strictly within the current working directory.
- Use ONLY Python 3 standard library (`urllib.request`, `urllib.parse`, `json`, `datetime`, `math`, `html`, `sys`). Never import external packages.
- Implement every formula, threshold, null-safety rule, CLI column, and flat dark-mode Bento requirement in `SOW_SNOW_RADAR_V2.md` without skipping or simplifying anything.
- Keep `snow_radar.py` concise (< 450 lines) so file writes never exceed output token limits, and avoid verbose commentary between tool calls.
- After writing `snow_radar.py`, run `chmod +x snow_radar.py && python3 snow_radar.py` and verify `snow_report.html` exists and is non-empty before finishing.
