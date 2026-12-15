# SOW-02: Valais & Vaud Alps Extension, Live Piste Maps & Webcams (`snow_radar.py`)

## 1. Objective & Context
Extend `snow_radar.py` and `snow_report.html` (defined in `SOW/SOW_01_SNOW_RADAR.md`) while preserving all existing stations, physics, scoring, and flat dark-mode design (zero emojis, zero decorative icons):
1. Add **2 major Swiss ski resorts** (**Leysin** and **Verbier / 4 Vallées**) with both **Base (Village)** and **Summit (Top Lift)** telemetry points (8 resorts / 16 API points total).
2. Upgrade `snow_report.html` to display the **exact launch date & time** (`Europe/Zurich`) in the header, plus dedicated interactive **Live Piste Status Maps (Open/Closed slopes)** and **Live 360° Webcams** panels.
3. Use only the Python standard library (`urllib.request`, `json`, `datetime`).

## 2. New Stations Specification (Base vs Summit Coordinates & Elevation)
7. **Leysin (VD)**
   - **Base (Village / Feydey)**: `46.3422, 7.0119` (`1263 m`)
   - **Summit (Berneuse / Kuklos)**: `46.3575, 7.0014` (`2048 m`)
   - **Live Piste Map URL**: `https://www.tlml.ch/live-info/` (Section: *Leysin*)
   - **Live Webcam URL**: `https://tlml.roundshot.com/#/`

8. **Verbier / 4 Vallées (VS)**
   - **Base (Médran / Station)**: `46.0961, 7.2286` (`1531 m`)
   - **Summit (Mont-Fort / Col des Gentianes)**: `46.0778, 7.3189` (`3330 m`)
   - **Live Piste Map URL**: `https://verbier4vallees.ch/fr/informations-utiles/carte-interactive-hiver`
   - **Live Webcam URL**: `https://nendaz.roundshot.com/coldesgentianes/#/`

## 3. UI & Dashboard Upgrade (`snow_report.html`)
- **Launch Timestamp Banner**: Display exact execution date and time (`Europe/Zurich`, e.g. `Lancé le : YYYY-MM-DD à HH:MM:SS`) in the header alongside summary KPIs.
- **Live Slope Status (Open/Closed) & 360° Webcams Section**:
  - Add a 2-column responsive section for **Verbier / 4 Vallées** and **Leysin**.
  - Inside each resort card, provide interactive tabs (`Plan des Pistes (Ouvertes/Fermées)` and `Webcam Live 360°`) switching the embedded `<iframe>` (`height: 380px`), PLUS permanent direct external link buttons (`Ouvrir le plan des pistes` / `Ouvrir la Webcam HD`) as fallback in case the remote site sets `X-Frame-Options`.
  - Add quick-jump badges (`Pistes` | `Webcam`) on the Leysin and Verbier weather Bento cards.

## 4. Verification
- Execute `python3 snow_radar.py` at the end and verify all 8 stations (16 points) and `snow_report.html` generate cleanly.
