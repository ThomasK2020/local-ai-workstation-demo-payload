#!/usr/bin/env python3
"""
Shared local/hybrid AI clients (stdlib only) for TokenWatcherWidget demos.
Connects to Lemonade Proxy (:13306), Lemonade Multimodal (:13305),
OpenCode CLI, Hermes CLI (--hybrid), and reads /tmp/tokenwatcher_widget_state.json.
"""

from __future__ import annotations

import base64
import html
import json
import os
import shutil
import subprocess
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional

BASE_DIR = Path(
    os.environ.get(
        "AI_SAMPLES_DIR",
        str(Path.home() / "Documents" / "AI-Samples-Payloads"),
    )
).expanduser()
PAYLOADS_DIR = BASE_DIR / "payloads"
OUTPUTS_DIR = BASE_DIR / "Outputs"

PROXY_BASE_URL = os.environ.get("TOKENWATCHER_PROXY_URL", "http://127.0.0.1:13306/v1")
LEMONADE_BASE_URL = os.environ.get("TOKENWATCHER_LEMONADE_URL", "http://127.0.0.1:13305")
WIDGET_STATE_PATH = Path(
    os.environ.get("TOKENWATCHER_WIDGET_STATE", "/tmp/tokenwatcher_widget_state.json")
)

DEFAULT_LLM_MODEL = os.environ.get(
    "TOKENWATCHER_LLM_MODEL", "Qwen3-Coder-30B-A3B-Instruct-GGUF"
)
DEFAULT_IMAGE_MODEL = os.environ.get(
    "TOKENWATCHER_IMAGE_MODEL", "Flux-2-Klein-9B-GGUF"
)


def ensure_output_dir(name: str) -> Path:
    out = OUTPUTS_DIR / name
    out.mkdir(parents=True, exist_ok=True)
    return out


def read_widget_snapshot() -> Dict[str, Any]:
    """Read live TokenWatcherWidget telemetry snapshot safely."""
    try:
        if not WIDGET_STATE_PATH.exists():
            return {}
        data = json.loads(WIDGET_STATE_PATH.read_text(encoding="utf-8"))
        hw = data.get("hardware_amd") or {}
        apu = data.get("apu_pool_128g") or {}
        hero = data.get("session_hero") or {}
        mm = data.get("multimodal_apis") or []
        cq = data.get("cloud_quotas") or {}
        return {
            "timestamp": data.get("timestamp"),
            "active_chains": [c.get("label") for c in (data.get("active_chains") or [])],
            "vram_used_gb": hw.get("vram_used_gb"),
            "vram_total_gb": hw.get("vram_total_gb"),
            "gtt_used_gb": hw.get("gtt_used_gb"),
            "gtt_total_gb": hw.get("gtt_total_gb"),
            "gfx_power_w": hw.get("gfx_power_w"),
            "gpu_busy_pct": hw.get("gpu_busy_pct"),
            "efficiency_tok_per_j": hw.get("efficiency_tok_per_j"),
            "battery_pct": hw.get("battery_pct"),
            "battery_status": hw.get("battery_status"),
            "ac_online": hw.get("ac_online"),
            "apu_total_ai_gb": apu.get("total_ai_gb"),
            "apu_total_gb": apu.get("total_gb"),
            "local_generated_tokens": apu.get("local_generated_tokens"),
            "local_served_tokens": apu.get("local_served_tokens"),
            "speed_tg_tps": hero.get("speed_tg_tps"),
            "speed_pp_tps": hero.get("speed_pp_tps"),
            "cloud_tpm_60s": cq.get("tpm_sliding_60s"),
            "multimodal": [
                {
                    "model": m.get("model"),
                    "status": m.get("status"),
                    "uma_alloc_gb": m.get("uma_alloc_gb"),
                    "requests_session": m.get("requests_session"),
                    "last_run_sec": m.get("last_run_sec"),
                    "last_run_wh": m.get("last_run_wh"),
                    "last_run_joules": m.get("last_run_joules"),
                    "session_joules": m.get("session_joules"),
                }
                for m in mm
            ],
        }
    except Exception:
        return {}


def llm_chat_stream(
    messages: List[Dict[str, str]],
    model: str = DEFAULT_LLM_MODEL,
    max_tokens: int = 650,
    temperature: float = 0.2,
    base_url: str = PROXY_BASE_URL,
) -> Dict[str, Any]:
    """
    Stream a chat completion through Lemonade Proxy (:13306) -> Vulkan (:8001).
    Returns content + real TTFT, elapsed_sec, prompt_tokens, completion_tokens, cached_tokens.
    """
    url = f"{base_url.rstrip('/')}/chat/completions"
    payload = {
        "model": model,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "stream": True,
        "stream_options": {"include_usage": True},
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer lemonade-local",
        },
        method="POST",
    )

    t0 = time.monotonic()
    first_tok_t: Optional[float] = None
    chunks: List[str] = []
    usage: Dict[str, Any] = {}

    with urllib.request.urlopen(req, timeout=180) as resp:
        for raw_line in resp:
            line = raw_line.decode("utf-8", errors="ignore").strip()
            if not line or not line.startswith("data:"):
                continue
            data_str = line[5:].strip()
            if data_str == "[DONE]":
                break
            try:
                evt = json.loads(data_str)
            except json.JSONDecodeError:
                continue
            if evt.get("usage"):
                usage = evt["usage"]
            choices = evt.get("choices") or []
            if choices:
                delta = choices[0].get("delta") or {}
                txt = delta.get("content") or ""
                if txt:
                    if first_tok_t is None:
                        first_tok_t = time.monotonic()
                    chunks.append(txt)

    elapsed = max(0.01, time.monotonic() - t0)
    ttft = round((first_tok_t - t0) if first_tok_t is not None else elapsed, 2)
    content = "".join(chunks).strip()
    prompt_toks = int(usage.get("prompt_tokens") or 0)
    comp_toks = int(usage.get("completion_tokens") or max(1, len(content) // 4))
    cached_toks = int(
        (usage.get("prompt_tokens_details") or {}).get("cached_tokens") or 0
    )
    gen_dur = max(0.05, elapsed - ttft)
    tps = round(comp_toks / gen_dur, 1) if comp_toks > 0 else 0.0

    return {
        "model": model,
        "content": content,
        "elapsed_sec": round(elapsed, 2),
        "ttft_sec": ttft,
        "prompt_tokens": prompt_toks,
        "completion_tokens": comp_toks,
        "cached_tokens": cached_toks,
        "total_tokens": prompt_toks + comp_toks,
        "tg_tps": tps,
    }


def generate_image(
    prompt: str,
    out_path: Path,
    mode: str = "fast",
    model: str = DEFAULT_IMAGE_MODEL,
) -> Dict[str, Any]:
    """
    Generate a local image via Lemonade /api/v1/images/generations (sd-cpp :8003).
    Fast mode: 512x512, 4 steps (~18-22s on Radeon 8060S).
    Quality mode: 1024x1024, 16 steps.
    """
    size = "512x512" if mode == "fast" else "1024x1024"
    steps = 4 if mode == "fast" else 16
    url = f"{LEMONADE_BASE_URL.rstrip('/')}/api/v1/images/generations"
    payload = {
        "model": model,
        "prompt": prompt,
        "n": 1,
        "size": size,
        "steps": steps,
        "response_format": "b64_json",
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    t0 = time.monotonic()
    with urllib.request.urlopen(req, timeout=240) as resp:
        raw = json.loads(resp.read().decode("utf-8"))
    elapsed = round(time.monotonic() - t0, 2)

    data0 = (raw.get("data") or [{}])[0]
    b64 = data0.get("b64_json") or ""
    if not b64:
        raise RuntimeError(f"No b64_json returned by Lemonade image endpoint: {raw}")

    img_bytes = base64.b64decode(b64)
    if not img_bytes.startswith(b"\x89PNG"):
        raise RuntimeError("Generated image is not a valid PNG binary")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(img_bytes)

    # Allow 1.0s daemon polling loop to flush last_run_wh / last_run_joules
    time.sleep(1.2)
    snap = read_widget_snapshot()
    mm_wh = None
    mm_j = None
    for m in snap.get("multimodal", []):
        if "flux" in str(m.get("model", "")).lower():
            mm_wh = m.get("last_run_wh")
            mm_j = m.get("last_run_joules")
            break

    return {
        "path": str(out_path),
        "filename": out_path.name,
        "size": size,
        "steps": steps,
        "elapsed_sec": elapsed,
        "bytes": len(img_bytes),
        "widget_last_run_wh": mm_wh,
        "widget_last_run_joules": mm_j,
    }


def run_hybrid_cloud_brief(
    prompt: str,
    profile: str = "perso-agent",
    timeout_s: int = 90,
) -> Dict[str, Any]:
    """
    Execute a lightweight Cloud Hermes synthesis call when --hybrid is enabled,
    so TokenWatcherWidget displays Cloud (Amber) + Local (Sky) + Multimodal (Lime) in parallel.
    """
    hermes_bin = shutil.which("hermes")
    if not hermes_bin:
        return {"ok": False, "error": "hermes CLI introuvable dans PATH", "content": ""}

    t0 = time.monotonic()
    cmd = [
        hermes_bin,
        "-p",
        profile,
        "chat",
        "-q",
        prompt,
        "--oneshot",
        "-Q",
        "--max-turns",
        "2",
    ]
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout_s,
            check=False,
        )
        elapsed = round(time.monotonic() - t0, 2)
        out = (proc.stdout or "").strip()
        return {
            "ok": proc.returncode == 0 and bool(out),
            "profile": profile,
            "elapsed_sec": elapsed,
            "content": out,
            "stderr": (proc.stderr or "").strip()[:300],
        }
    except Exception as exc:
        return {
            "ok": False,
            "profile": profile,
            "elapsed_sec": round(time.monotonic() - t0, 2),
            "content": "",
            "error": str(exc),
        }


def esc(text: Any) -> str:
    return html.escape(str(text if text is not None else ""))


ACCESSIBLE_CSS = """
:root {
  --bg: #0f172a;
  --surface: #1e293b;
  --surface-alt: #162032;
  --border: #334155;
  --text: #f8fafc;
  --text-muted: #cbd5e1;
  --sky: #38bdf8;
  --amber: #fbbf24;
  --lime: #84cc16;
  --red: #f87171;
  --indigo: #818cf8;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  padding: 24px;
  font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
  font-size: 16px;
  line-height: 1.55;
  background: var(--bg);
  color: var(--text);
}
main { max-width: 1180px; margin: 0 auto; }
header.hero {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 12px;
  padding: 24px;
  margin-bottom: 24px;
}
h1, h2, h3 { margin-top: 0; line-height: 1.25; }
h1 { font-size: 1.75rem; color: var(--text); }
h2 { font-size: 1.3rem; color: var(--sky); margin-bottom: 12px; }
h3 { font-size: 1.08rem; color: var(--text); }
p { color: var(--text-muted); margin: 0 0 12px 0; }
.badge-row { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; }
.badge {
  display: inline-block;
  padding: 4px 10px;
  border-radius: 6px;
  font-size: 0.85rem;
  font-weight: 600;
  border: 1px solid var(--border);
  background: var(--surface-alt);
  color: var(--text);
}
.badge-sky { border-color: var(--sky); color: var(--sky); }
.badge-lime { border-color: var(--lime); color: var(--lime); }
.badge-amber { border-color: var(--amber); color: var(--amber); }
.badge-red { border-color: var(--red); color: var(--red); }
.kpi-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
  gap: 14px;
  margin-bottom: 24px;
}
.kpi-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 16px;
}
.kpi-label { font-size: 0.85rem; color: var(--text-muted); display: block; }
.kpi-value { font-size: 1.5rem; font-weight: 700; color: var(--text); margin-top: 4px; display: block; }
.kpi-sub { font-size: 0.82rem; color: var(--sky); margin-top: 4px; display: block; }
.card-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
  gap: 18px;
  margin-bottom: 24px;
}
.card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 10px;
  padding: 18px;
}
.card img {
  width: 100%;
  height: auto;
  display: block;
  border-radius: 8px;
  border: 1px solid var(--border);
  margin-bottom: 12px;
}
table {
  width: 100%;
  border-collapse: collapse;
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 10px;
  overflow: hidden;
  margin-bottom: 24px;
}
th, td {
  text-align: left;
  padding: 12px 14px;
  border-bottom: 1px solid var(--border);
  vertical-align: top;
}
th { background: var(--surface-alt); color: var(--sky); font-size: 0.9rem; }
.callout {
  background: var(--surface-alt);
  border-left: 4px solid var(--amber);
  padding: 14px 16px;
  border-radius: 6px;
  margin-bottom: 20px;
}
footer {
  margin-top: 28px;
  padding-top: 14px;
  border-top: 1px solid var(--border);
  font-size: 0.85rem;
  color: var(--text-muted);
}
"""
