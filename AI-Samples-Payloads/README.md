# AI-Samples-Payloads — Démos Entreprise Local & Hybride (TokenWatcherWidget)

Répertoire de démonstrations prêtes à l'emploi pour vulgariser l'**IA Agentique Locale AMD** (CPU Ryzen, NPU XDNA2, APU Strix Halo UMA `VRAM + GTT`, GPU discret `300W`, Watt-heures `Wh`, rendement `tok/J`) tout en alimentant en direct toutes les sections de **TokenWatcherWidget V4.3.0**.

## Arborescence

* `payloads/` — Jeux de données métier AMD, Local AI, énergie & vulgarisation :
  * `demo1_emails_amd_support.json` : 5 emails clients confidentiels (IBAN/contrats factices, LPD suisse, autonomie Wh NPU, explosion tokens OpenCode).
  * `demo2_amd_hardware_briefs.json` : 4 piliers matériels (CPU, NPU Mobile, APU UMA, GPU 300W/Cloud) + plan de séquence visuelle de 4 images.
  * `demo3_amd_energy_telemetry.csv` & `demo3_mission_brief.md` : Données comparatives réelles (W, Wh/1M tokens, tok/J, €/1M tokens) et cahier des charges pour `opencode`.
* `demos/` — Les 3 scripts de démonstration (`demo1_mail_triage.py`, `demo2_amd_studio.py`, `demo3_opencode_dashboard.py`).
* `common/ai_clients.py` — Client Python stdlib (Proxy `:13306`, Lemonade `sd-cpp :13305/:8003`, Hermes `--hybrid`, lecture `/tmp/tokenwatcher_widget_state.json`).
* `Outputs/` — Dossiers de sorties HTML + images PNG + JSON de télémétrie générés par chaque démo.

## Commandes rapides

```bash
cd ~/Documents/AI-Samples-Payloads

# Mode Rapide (défaut : images 512x512 en 4 steps, ~60-90s par démo)
python3 run_demo.py --case 1
python3 run_demo.py --case 2
python3 run_demo.py --case 3

# Mode Hybride Parallèle (allume Cloud Amber + Local Sky + Multimodal Lime dans TokenWatcherWidget)
python3 run_demo.py --case 3 --hybrid

# Mode Qualité (1024x1024, 16 steps) ou sans ouverture navigateur
python3 run_demo.py --case 2 --mode quality --no-open
```

## Ce qu'il faut montrer dans TokenWatcherWidget pendant les démos

1. **Démo 1 (Tri Emails)** : `PROXY :13306 ──► VULKAN :8001` en `LIVE`, `KV Cache` réutilisé entre emails (`--cache-reuse 256`), jauge 10 carrés montant principalement en tokens servis.
2. **Démo 2 (Studio Visuel)** : **APU Pool (`VRAM + GTT`)** montrant `Qwen3-Coder` + `Flux-2-Klein-9B` résidents ensemble sans éviction, et `#section-multimodal` (Lime) affichant `J/req` et `Wh` image par image.
3. **Démo 3 (Dashboard OpenCode)** : Session `opencode.db` passant `ACTIVE` dans `#section-hero`, incrément des `tool_calls`, et avec `--hybrid`, la **Topologie 5 Parallèle** (`Hermes Cloud` + `OpenCode Local` + `FLUX.2`).
