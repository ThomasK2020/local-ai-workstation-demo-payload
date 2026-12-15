# SkiResort Snow Agent

Automated Swiss Ski Resort Snow Radar driven by modular `SOW/*.md` specifications, **Hermes Agent**, and **OpenCode** (`lemonade/Qwen3-Coder-30B-A3B-Instruct-GGUF`).

## Directory Layout

```text
~/data/AI-workspace/SkiResort-Snow-Agent/
├── reset_snow_demo.sh             # Resets SkiResort-snow-watch/ from .template-snow-watch/
├── .template-snow-watch/          # Clean baseline template (AGENTS.md, opencode.json, SOW/)
└── SkiResort-snow-watch/          # Active OpenCode workspace & runtime directory
    ├── AGENTS.md                  # Execution rules (stdlib only, read SOW/*.md in order)
    ├── opencode.json              # OpenCode model + instructions ("AGENTS.md", "SOW/*.md")
    ├── SOW/                       # Drop SOW_XX_*.md feature specs here (authorable by another AI)
    │   ├── SOW_01_SNOW_RADAR.md
    │   └── SOW_02_VALAIS_ALPS_LIVE_WEBCAMS.md
    ├── snow_radar.py              # Executable Python 3 stdlib entrypoint
    └── snow_report.html           # Generated flat dark-mode Bento dashboard
```

## Workflow: Drop SOW -> Hermes -> OpenCode -> Recalculate

1. **Author a new SOW**: Place a sorted spec file in `SkiResort-snow-watch/SOW/` (e.g., `SOW_03_...md`).
2. **Implement via Hermes + OpenCode**:
   ```bash
   amd-tk chat -q "use skiresort_snow_watch to implement SOW in SkiResort-snow-watch with opencode and verify snow_report"
   ```
3. **Recalculate report only (no coding)**:
   ```bash
   amd-tk chat -q "use skiresort_snow_watch to recalculate snow_report"
   ```
   Or directly:
   ```bash
   python3 ~/data/AI-workspace/SkiResort-Snow-Agent/SkiResort-snow-watch/snow_radar.py
   ```
4. **Reset workspace**:
   ```bash
   ./reset_snow_demo.sh            # Resets config/code while preserving extra SOW/*.md files
   ./reset_snow_demo.sh --purge-sow # Full clean reset from .template-snow-watch/
   ```
