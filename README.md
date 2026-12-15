# local-ai-workstation-demo-payload

Operational local AI demo suites and structured payloads for **AMD Ryzen AI Max+ (Strix Halo `gfx1151`, 64 GiB UMA)** workstations running `Lemonade` (`llama.cpp` Vulkan / `sd-cpp`), `OpenCode`, `vLLM-ROCm`, and `TokenWatcherWidget V5.0.1`.

## Repository Contents

1. **`AI-Samples-Payloads/`** (deployed at `~/Documents/AI-Samples-Payloads`)
   - **Case 1 (`demos/demo1_mail_triage.py`)**: Confidential Swiss LPD email triage + local status badge generation (`Flux-2-Klein-9B-GGUF`).
   - **Case 2 (`demos/demo2_amd_studio.py`)**: Offline AMD hardware architecture studio (`Flux-2-Klein-9B-GGUF` via `sd-cpp` Vulkan).
   - **Case 3 (`demos/demo3_opencode_dashboard.py`)**: Agentic coding benchmark (`OpenCode` + `Qwen3-Coder-30B-A3B-Instruct-GGUF` building and testing an offline HTML energy telemetry dashboard).
   - **Unified runner**: `python3 run_demo.py --case 1|2|3 [--hybrid] [--mode fast|quality]`.

2. **`SkiResort-Snow-Agent/`** (deployed at `~/data/AI-workspace/SkiResort-Snow-Agent`)
   - Live-coding agentic showcase for `OpenCode` + `lemonade/Qwen3-Coder-30B-A3B-Instruct-GGUF` via proxy `:13306`.
   - Includes clean reset templates (`.template-snow-watch/`, `.template-snow-watch-v2/`), `SOW_SNOW_RADAR_V2.md`, `reset_snow_demo.sh`, `reset_snow_demo_v2.sh`, and reference `SkiResort-snow-watch-v2/` implementation.

## Quick Restore & Sync

```bash
# Restore demos to ~/Documents/AI-Samples-Payloads and ~/data/AI-workspace/SkiResort-Snow-Agent
./restore-demos.sh

# Pull local edits back into this repository before committing
./sync-demos.sh
```

## Execution Quickstart

```bash
# Switch workstation to Vulkan scene (frees vLLM/ComfyUI GTT memory and opens TokenWatcherWidget)
~/.local/bin/demo-switch.sh vulkan

# Run Enterprise & Hybrid Demo Suite
cd ~/Documents/AI-Samples-Payloads
python3 run_demo.py --case 1
python3 run_demo.py --case 2
python3 run_demo.py --case 3

# Reset or launch OpenCode Live-Coding Snow Radar v2
~/data/AI-workspace/SkiResort-Snow-Agent/reset_snow_demo_v2.sh
cd ~/data/AI-workspace/SkiResort-Snow-Agent/SkiResort-snow-watch-v2 && opencode
```
