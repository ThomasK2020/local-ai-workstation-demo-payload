#!/usr/bin/env python3
"""
Demo 2 — Studio Visuel & Vulgarisation AMD (Mobile NPU vs Desktop Workstation UMA).
Demontre :
  - Qwen3-Coder redige des legendes pedagogiques et affine la sequence visuelle
  - FLUX.2-Klein-9B (:8003) genere une sequence de 4 illustrations techniques coherentes
  - TokenWatcherWidget montre la cohabitation VRAM+GTT (~30 Go) et les compteurs multimodaux (J/req, Wh)
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.ai_clients import (
    ACCESSIBLE_CSS,
    PAYLOADS_DIR,
    ensure_output_dir,
    esc,
    generate_image,
    llm_chat_stream,
    read_widget_snapshot,
    run_hybrid_cloud_brief,
)


def run(mode: str = "fast", hybrid: bool = False) -> Path:
    t_start = time.monotonic()
    out_dir = ensure_output_dir("demo2_amd_studio")
    briefs = json.loads(
        (PAYLOADS_DIR / "demo2_amd_hardware_briefs.json").read_text(encoding="utf-8")
    )

    hybrid_future = None
    executor = None
    if hybrid:
        executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)
        hybrid_future = executor.submit(
            run_hybrid_cloud_brief,
            (
                "Propose un pitch exécutif en 3 points courts (français) pour expliquer la "
                "complémentarité entre un PC portable AMD Ryzen AI NPU (Wh batterie) et une "
                "station de travail AMD Strix Halo UMA (LLM + FLUX.2 en parallèle)."
            ),
        )

    print("[Demo 2] Redaction des fiches vulgarisation via Qwen3-Coder (:13306)...")
    llm_res = llm_chat_stream(
        [
            {
                "role": "system",
                "content": (
                    "Tu es vulgarisateur senior IA locale AMD. À partir des piliers matériels fournis, "
                    "rédige une synthèse pédagogique très claire en JSON valide avec les clés : "
                    '{"accroche": "...", "quand_choisir_npu_mobile": "...", '
                    '"quand_choisir_workstation_uma": "...", "pourquoi_energie_wh_compte": "..."}. '
                    "Phrases courtes, concrètes, accessibles à un non-technicien."
                ),
            },
            {
                "role": "user",
                "content": json.dumps(briefs["hardware_pillars"], ensure_ascii=False),
            },
        ],
        max_tokens=450,
        temperature=0.25,
    )

    # Parse synthesis safely
    raw_txt = llm_res["content"]
    synth = {
        "accroche": briefs["campaign_title"],
        "quand_choisir_npu_mobile": "Sur PC portable, le NPU (8-18W) préserve les Watt-heures (Wh) de la batterie.",
        "quand_choisir_workstation_uma": "En bureau, l'APU UMA (64-128 Go) fait cohabiter Qwen3 30B et FLUX.2-Klein.",
        "pourquoi_energie_wh_compte": "Comparer les Wh/1M tokens et tok/J révèle le vrai coût matériel face à un GPU 300W.",
    }
    s_i, e_i = raw_txt.find("{"), raw_txt.rfind("}")
    if s_i != -1 and e_i > s_i:
        try:
            synth.update(json.loads(raw_txt[s_i : e_i + 1]))
        except json.JSONDecodeError:
            pass

    plan = briefs["visual_sequence_plan"]
    if mode == "fast":
        # Fast mode generates 3 sequential visuals (~60s); quality generates all 4
        plan = plan[:3]

    print(f"[Demo 2] Generation d'une sequence de {len(plan)} images FLUX.2-Klein (:8003)...")
    sequence_results = []
    total_img_wh = 0.0
    for idx, step in enumerate(plan, 1):
        fname = f"{step['slot']}.png"
        img_res = generate_image(
            prompt=step["prompt_base"],
            out_path=out_dir / fname,
            mode=mode,
        )
        wh = float(img_res.get("widget_last_run_wh") or 0.0)
        total_img_wh += wh
        sequence_results.append({**step, **img_res})
        print(
            f"  [{idx}/{len(plan)}] {fname} ({img_res['size']}, {img_res['steps']} steps) -> "
            f"{img_res['elapsed_sec']}s | Wh={img_res.get('widget_last_run_wh')}"
        )

    hybrid_res = hybrid_future.result() if hybrid_future is not None else None
    if executor is not None:
        executor.shutdown(wait=False)

    snap = read_widget_snapshot()
    total_elapsed = round(time.monotonic() - t_start, 2)

    (out_dir / "studio_manifest.json").write_text(
        json.dumps(
            {
                "mode": mode,
                "hybrid": hybrid,
                "total_elapsed_sec": total_elapsed,
                "llm_summary": synth,
                "llm_telemetry": llm_res,
                "sequence": sequence_results,
                "hybrid_brief": hybrid_res,
                "widget_snapshot": snap,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    pillar_cards = "\n".join(
        f"""
        <article class="card">
          <span class="badge badge-sky">{esc(p['typical_power_w'])}</span>
          <h3 style="margin-top:8px;">{esc(p['title'])}</h3>
          <p><strong>Rôle :</strong> {esc(p['role'])}</p>
          <p><strong>Atout :</strong> {esc(p['strength'])}</p>
          <p><strong>Limite :</strong> {esc(p['limit'])}</p>
        </article>
        """
        for p in briefs["hardware_pillars"]
    )

    seq_cards = "\n".join(
        f"""
        <article class="card">
          <img src="{esc(s['filename'])}" alt="{esc(s['title'])} — {esc(s['caption_fr'])}">
          <span class="badge badge-lime">{esc(s['size'])} · {s['steps']} steps · {s['elapsed_sec']}s</span>
          <h3 style="margin-top:8px;">{esc(s['title'])}</h3>
          <p>{esc(s['caption_fr'])}</p>
          <small>Énergie mesurée : {esc(s.get('widget_last_run_wh') or '—')} Wh ({esc(s.get('widget_last_run_joules') or '—')} J)</small>
        </article>
        """
        for s in sequence_results
    )

    hybrid_html = ""
    if hybrid_res and hybrid_res.get("content"):
        hybrid_html = f"""
        <section class="callout">
          <h3>Pitch Exécutif Cloud (Hermes {esc(hybrid_res.get('profile'))})</h3>
          <p>{esc(hybrid_res['content'])}</p>
        </section>
        """

    html_out = f"""<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Démo 2 — Studio Visuel & Vulgarisation AMD Local AI</title>
  <style>{ACCESSIBLE_CSS}</style>
</head>
<body>
<main>
  <header class="hero">
    <h1>Démo 2 — {esc(briefs['campaign_title'])}</h1>
    <p>{esc(synth.get('accroche'))}</p>
    <div class="badge-row">
      <span class="badge badge-sky">LLM : Qwen3-Coder ({llm_res['tg_tps']} tok/s)</span>
      <span class="badge badge-lime">Diffusion : {len(sequence_results)} images FLUX.2-Klein</span>
      <span class="badge badge-amber">Énergie séquence : {total_img_wh:.3f} Wh</span>
      <span class="badge">Durée : {total_elapsed}s</span>
    </div>
  </header>

  <section class="kpi-grid">
    <div class="kpi-card">
      <span class="kpi-label">Cohabitation APU Pool</span>
      <span class="kpi-value">{esc(snap.get('apu_total_ai_gb') or '—')} / {esc(snap.get('apu_total_gb') or '—')} Go</span>
      <span class="kpi-sub">LLM + FLUX.2 résidents ensemble</span>
    </div>
    <div class="kpi-card">
      <span class="kpi-label">Mobile NPU vs Workstation</span>
      <span class="kpi-value">14 W vs 46 W</span>
      <span class="kpi-sub">Autonomie 75 Wh vs Polyvalence UMA</span>
    </div>
    <div class="kpi-card">
      <span class="kpi-label">Puissance & Efficacité Widget</span>
      <span class="kpi-value">{esc(snap.get('gfx_power_w') or '—')} W</span>
      <span class="kpi-sub">{esc(snap.get('efficiency_tok_per_j') or '—')} tok/J</span>
    </div>
  </section>

  {hybrid_html}

  <section aria-labelledby="sec-vulgarisation">
    <h2 id="sec-vulgarisation">Synthèse Vulgarisée (Générée Localement par Qwen3-Coder)</h2>
    <div class="card-grid">
      <article class="card">
        <h3>Quand choisir le NPU Mobile ?</h3>
        <p>{esc(synth.get('quand_choisir_npu_mobile'))}</p>
      </article>
      <article class="card">
        <h3>Quand choisir la Workstation UMA ?</h3>
        <p>{esc(synth.get('quand_choisir_workstation_uma'))}</p>
      </article>
      <article class="card">
        <h3>Pourquoi parler en Watt-heures (Wh) ?</h3>
        <p>{esc(synth.get('pourquoi_energie_wh_compte'))}</p>
      </article>
    </div>
  </section>

  <section aria-labelledby="sec-seq">
    <h2 id="sec-seq">Séquence Visuelle Cohérente (FLUX.2-Klein-9B · sd-cpp :8003)</h2>
    <div class="card-grid">
      {seq_cards}
    </div>
  </section>

  <section aria-labelledby="sec-pillars">
    <h2 id="sec-pillars">Les 4 Piliers Matériels Expliqués</h2>
    <div class="card-grid">
      {pillar_cards}
    </div>
  </section>

  <footer>
    Généré localement dans <code>{esc(out_dir)}</code> · Prêt pour démonstration offline.
  </footer>
</main>
</body>
</html>
"""
    gallery_path = out_dir / "amd_studio_gallery.html"
    gallery_path.write_text(html_out, encoding="utf-8")
    print(f"[Demo 2] Galerie prete : {gallery_path}")
    return gallery_path


def main() -> None:
    p = argparse.ArgumentParser(description="Demo 2 - AMD Hardware Studio & Sequence")
    p.add_argument("--mode", choices=["fast", "quality"], default="fast")
    p.add_argument("--hybrid", action="store_true")
    args = p.parse_args()
    run(mode=args.mode, hybrid=args.hybrid)


if __name__ == "__main__":
    main()
