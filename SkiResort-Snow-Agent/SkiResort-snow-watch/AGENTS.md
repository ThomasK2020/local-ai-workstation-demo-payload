# Strict Demo Execution Rules (Zero Deviation)
- Operate strictly within the current working directory.
- Use ONLY Python 3 standard library (`urllib.request`, `urllib.parse`, `json`, `datetime`, `math`, `html`, `sys`). Never import external packages.
- Read ALL `SOW/*.md` files in sorted filename order (`SOW_01_*`, `SOW_02_*`, ...) and preserve all existing features from earlier SOWs when implementing later ones.
- Zero stubs, zero shortcuts, zero hardcoded values: implement every formula, threshold, null-safety rule, CLI column, and flat dark-mode Bento requirement completely.
- Keep each Python file concise (`<= 400` lines) by splitting helpers or HTML rendering into local stdlib modules if needed, keeping `snow_radar.py` as the executable entrypoint.
- After modifying Python code, run `chmod +x snow_radar.py && python3 snow_radar.py` and verify `snow_report.html` exists and is non-empty before finishing.
