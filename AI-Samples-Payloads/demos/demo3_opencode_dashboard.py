#!/usr/bin/env python3
"""
Demo 3 — Usine Logicielle Agentique (OpenCode + Qwen3-Coder + FLUX.2-Klein + --hybrid).
Demontre :
  - Lancement reel de `opencode run` sur Proxy :13306 -> Vulkan :8001 (opencode.db ACTIVE, tool_calls)
  - Generation d'une banniere locale FLUX.2-Klein (:8003) integree au dashboard
  - Option --hybrid : Hermes Cloud (Amber) en parallele d'OpenCode Local (Sky) -> Topologie 5
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.ai_clients import (
    PAYLOADS_DIR,
    ensure_output_dir,
    esc,
    generate_image,
    read_widget_snapshot,
    run_hybrid_cloud_brief,
)


def run(mode: str = "fast", hybrid: bool = False) -> Path:
    t_start = time.monotonic()
    out_dir = ensure_output_dir("demo3_amd_dashboard")

    csv_src = PAYLOADS_DIR / "demo3_amd_energy_telemetry.csv"
    brief_src = PAYLOADS_DIR / "demo3_mission_brief.md"
    shutil.copy2(csv_src, out_dir / "demo3_amd_energy_telemetry.csv")
    shutil.copy2(brief_src, out_dir / "demo3_mission_brief.md")

    print("[Demo 3] 1/3 Generation de la banniere visuelle via FLUX.2-Klein (:8003)...")
    banner_res = generate_image(
        prompt=(
            "Clean flat modern wide editorial tech banner of an AMD Ryzen AI workstation "
            "and portable laptop connected to glowing energy efficiency bars in sky blue, "
            "amber, and lime green on deep dark slate background, minimalist vector aesthetic, "
            "crisp geometry, high contrast, no text, no letters, no watermark"
        ),
        out_path=out_dir / "hero_banner.png",
        mode=mode,
    )
    print(
        f"  Banniere prete ({banner_res['size']}, {banner_res['steps']} steps) -> {banner_res['elapsed_sec']}s"
    )

    hybrid_future = None
    executor = None
    if hybrid:
        executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)
        hybrid_future = executor.submit(
            run_hybrid_cloud_brief,
            (
                "Tu es le planificateur Cloud dans une architecture hybride. "
                "Donne 3 recommandations courtes en français pour présenter un benchmark "
                "énergétique IA (Mobile NPU 14W vs Workstation UMA 46W vs GPU Discret 300W vs Cloud) "
                "à un comité de direction. Sans appel d'outil."
            ),
        )

    opencode_bin = shutil.which("opencode")
    if not opencode_bin:
        raise RuntimeError("Binaire `opencode` introuvable dans PATH.")

    oc_prompt = (
        "Lis `demo3_mission_brief.md` et `demo3_amd_energy_telemetry.csv` dans ce dossier. "
        "Important : n'importe ni pandas ni numpy (utilise uniquement la stdlib Python: csv, json, html, pathlib). "
        "1) Écris `build_dashboard.py` qui lit `demo3_amd_energy_telemetry.csv` et génère `index.html` "
        "(thème sombre accessible contraste élevé, zéro CDN, filtres catégorie, simulateur Wh/€/recharges 75Wh, "
        "barres comparatives CSS, et affichage de `hero_banner.png` avec alt). "
        "2) Exécute `python3 build_dashboard.py`. "
        "3) Écris et exécute `test_dashboard.py` pour valider `index.html` (7 plateformes, zéro http/https, <main>, alt)."
    )

    print("[Demo 3] 2/3 Lancement agent autonome OpenCode (Qwen3-Coder :13306 -> :8001)...")
    t_oc = time.monotonic()
    oc_proc = subprocess.run(
        [
            opencode_bin,
            "run",
            "--auto",
            "--model",
            "lemonade/Qwen3-Coder-30B-A3B-Instruct-GGUF",
            "--dir",
            str(out_dir),
            "--title",
            "Demo 3 AMD Energy Dashboard (OpenCode)",
            oc_prompt,
        ],
        capture_output=True,
        text=True,
        timeout=240 if mode == "fast" else 420,
        check=False,
    )
    oc_elapsed = round(time.monotonic() - t_oc, 2)
    print(f"  OpenCode termine (rc={oc_proc.returncode}) en {oc_elapsed}s")

    hybrid_res = hybrid_future.result() if hybrid_future is not None else None
    if executor is not None:
        executor.shutdown(wait=False)

    index_path = out_dir / "index.html"
    if hybrid_res and hybrid_res.get("content") and index_path.exists():
        # Inject Cloud Executive Brief cleanly at top of <main> if not already present
        html_txt = index_path.read_text(encoding="utf-8")
        if "Synthèse Cloud Hybride" not in html_txt and "<main>" in html_txt:
            callout = (
                "<main>\n"
                '<section aria-label="Synthèse Cloud Hybride" '
                'style="background:#162032;border-left:4px solid #fbbf24;padding:14px 16px;'
                'border-radius:6px;margin:16px 0;color:#f8fafc;">'
                f'<h2 style="margin:0 0 6px 0;font-size:1.05rem;color:#fbbf24;">'
                f'Synthèse Cloud Hybride (Hermes {esc(hybrid_res.get("profile"))} · '
                f'{esc(hybrid_res.get("elapsed_sec"))}s)</h2>'
                f'<p style="margin:0;color:#e2e8f0;">{esc(hybrid_res["content"])}</p>'
                "</section>\n"
            )
            index_path.write_text(html_txt.replace("<main>", callout, 1), encoding="utf-8")

    snap = read_widget_snapshot()
    total_elapsed = round(time.monotonic() - t_start, 2)
    (out_dir / "demo3_run_summary.json").write_text(
        json.dumps(
            {
                "mode": mode,
                "hybrid": hybrid,
                "total_elapsed_sec": total_elapsed,
                "opencode_returncode": oc_proc.returncode,
                "opencode_elapsed_sec": oc_elapsed,
                "index_exists": index_path.exists(),
                "banner": banner_res,
                "hybrid_brief": hybrid_res,
                "widget_snapshot": snap,
                "opencode_stdout_tail": (oc_proc.stdout or "")[-1200:],
                "opencode_stderr_tail": (oc_proc.stderr or "")[-600:],
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    if not index_path.exists():
        raise RuntimeError(
            f"OpenCode n'a pas cree {index_path}. Voir demo3_run_summary.json."
        )
    print(f"[Demo 3] Dashboard pret : {index_path}")
    return index_path


def main() -> None:
    p = argparse.ArgumentParser(description="Demo 3 - OpenCode Autonomous AMD Dashboard")
    p.add_argument("--mode", choices=["fast", "quality"], default="fast")
    p.add_argument("--hybrid", action="store_true")
    args = p.parse_args()
    run(mode=args.mode, hybrid=args.hybrid)


if __name__ == "__main__":
    main()
