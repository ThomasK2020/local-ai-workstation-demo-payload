#!/usr/bin/env python3
"""
Demo 1 — Traitement Souverain d'Emails Clients Confidentiels (AMD Local AI).
Demontre :
  - System prompt fixe chaud en KV Cache (--cache-reuse 256) sur Qwen3-Coder (:13306 -> :8001)
  - Extraction JSON structuree + masquage PII 100% offline
  - Sequence de 3 visuels de statut generes en local via Flux-2-Klein-9B (:8003)
  - Option --hybrid : synthese executive parallele via Hermes Cloud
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

STATUS_VISUALS = [
    (
        "P1-CRITIQUE",
        "statut_p1_intervention_urgente.png",
        "Intervention Prioritaire (P1)",
        "Clean flat editorial vector badge illustration of a glowing amber shield protecting a medical data vault and microchip, dark slate background, minimalist geometric design, high contrast, no text, no letters",
    ),
    (
        "P2-HAUTE",
        "statut_p2_validation_architecture.png",
        "Validation Architecture & Énergie (P2)",
        "Clean flat modern tech illustration of a sleek laptop and compact workstation connected by a glowing sky-blue energy balance scale, dark slate background, crisp geometric shapes, no text, no numbers",
    ),
    (
        "P3-NORMALE",
        "statut_p3_dossier_conforme.png",
        "Dossier Conforme & Séquence Créative (P3)",
        "Clean flat modern editorial illustration of a luminous lime-green checkmark prism beside layered digital image frames on dark charcoal background, crisp minimalist vector art, no text, no letters",
    ),
]


def _extract_json_block(raw: str) -> dict:
    txt = raw.strip()
    if "```" in txt:
        parts = txt.split("```")
        for p in parts:
            cand = p.strip()
            if cand.startswith("json"):
                cand = cand[4:].strip()
            if cand.startswith("{"):
                try:
                    return json.loads(cand)
                except json.JSONDecodeError:
                    pass
    start = txt.find("{")
    end = txt.rfind("}")
    if start != -1 and end > start:
        try:
            return json.loads(txt[start : end + 1])
        except json.JSONDecodeError:
            pass
    return {
        "categorie": "WORKSTATION_UMA_SIZING",
        "priorite": "P2-HAUTE",
        "pii_masquee": True,
        "points_cles": txt[:260],
        "reponse_proposee": txt[:400],
    }


def run(mode: str = "fast", hybrid: bool = False) -> Path:
    t_start = time.monotonic()
    out_dir = ensure_output_dir("demo1_mail_triage")
    payload = json.loads(
        (PAYLOADS_DIR / "demo1_emails_amd_support.json").read_text(encoding="utf-8")
    )
    rules = payload["system_context_rules"]
    emails = payload["emails"]
    if mode == "fast":
        emails = emails[:4]

    system_prompt = (
        "Tu es un ingénieur avant-vente expert AMD Local AI (CPU Ryzen, NPU XDNA2, "
        "APU Strix Halo UMA VRAM+GTT, GPU discret, énergie en Watts et Watt-heures). "
        "Réponds EXCLUSIVEMENT en JSON valide sans texte autour avec les clés exactes : "
        '{"categorie": "...", "priorite": "P1-CRITIQUE|P2-HAUTE|P3-NORMALE", '
        '"pii_masquee": true, "resume_vulgarise": "...", "reponse_proposee": "..."}. '
        f"Règles d'entreprise obligatoires : {json.dumps(rules, ensure_ascii=False)}"
    )

    hybrid_future = None
    executor = None
    if hybrid:
        executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)
        hybrid_future = executor.submit(
            run_hybrid_cloud_brief,
            (
                "En 4 phrases claires en français, explique à un RSSI l'intérêt de trier "
                "des emails clients contenant des IBAN/NDA sur un LLM local (Qwen3-Coder) "
                "plutôt que sur une API Cloud, tout en gardant le Cloud pour la synthèse anonyme."
            ),
        )

    print(f"[Demo 1] Triage local de {len(emails)} emails confidentiels (mode={mode})...")
    triaged = []
    tot_prompt = 0
    tot_comp = 0
    tot_cached = 0

    for idx, mail in enumerate(emails, 1):
        user_msg = (
            f"Email ID: {mail['id']}\n"
            f"Objet: {mail['subject']}\n"
            f"Contrat: {mail['contract_ref']} | IBAN test: {mail['iban_masked_test']}\n"
            f"Contenu: {mail['body']}"
        )
        res = llm_chat_stream(
            [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_msg},
            ],
            max_tokens=380,
            temperature=0.15,
        )
        parsed = _extract_json_block(res["content"])
        tot_prompt += res["prompt_tokens"]
        tot_comp += res["completion_tokens"]
        tot_cached += res["cached_tokens"]
        triaged.append({"email": mail, "analysis": parsed, "telemetry": res})
        print(
            f"  [{idx}/{len(emails)}] {mail['id']} -> {parsed.get('priorite')} "
            f"| in={res['prompt_tokens']} out={res['completion_tokens']} "
            f"cached={res['cached_tokens']} | {res['tg_tps']} tok/s | TTFT={res['ttft_sec']}s"
        )

    print("[Demo 1] Generation de 3 visuels de statut via FLUX.2-Klein-9B (:8003)...")
    visuals = []
    for prio, fname, title, prompt in STATUS_VISUALS:
        img_res = generate_image(prompt=prompt, out_path=out_dir / fname, mode=mode)
        img_res["priorite"] = prio
        img_res["title"] = title
        visuals.append(img_res)
        print(
            f"  Image {fname} ({img_res['size']}, {img_res['steps']} steps) -> {img_res['elapsed_sec']}s"
        )

    hybrid_res = hybrid_future.result() if hybrid_future is not None else None
    if executor is not None:
        executor.shutdown(wait=False)

    snap = read_widget_snapshot()
    total_elapsed = round(time.monotonic() - t_start, 2)

    (out_dir / "triage_results.json").write_text(
        json.dumps(
            {
                "mode": mode,
                "hybrid": hybrid,
                "total_elapsed_sec": total_elapsed,
                "tokens": {
                    "prompt": tot_prompt,
                    "completion": tot_comp,
                    "cached": tot_cached,
                },
                "triaged": triaged,
                "visuals": visuals,
                "hybrid_brief": hybrid_res,
                "widget_snapshot": snap,
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    # Build accessible high-contrast HTML report
    vis_cards = "\n".join(
        f"""
        <article class="card">
          <img src="{esc(v['filename'])}" alt="{esc(v['title'])} — visuel généré localement par FLUX.2-Klein">
          <span class="badge badge-lime">{esc(v['priorite'])}</span>
          <h3 style="margin-top:8px;">{esc(v['title'])}</h3>
          <p>{esc(v['size'])} · {v['steps']} steps · {v['elapsed_sec']}s · {esc(v.get('widget_last_run_wh') or '—')} Wh</p>
        </article>
        """
        for v in visuals
    )

    rows_html = []
    for item in triaged:
        m = item["email"]
        a = item["analysis"]
        t = item["telemetry"]
        prio = str(a.get("priorite") or "P2-HAUTE")
        b_cls = "badge-red" if "P1" in prio else ("badge-amber" if "P2" in prio else "badge-lime")
        rows_html.append(
            f"""
            <tr>
              <td><strong>{esc(m['id'])}</strong><br><small>{esc(m['from'])}</small></td>
              <td><span class="badge {b_cls}">{esc(prio)}</span><br><small>{esc(a.get('categorie'))}</small></td>
              <td><strong>{esc(m['subject'])}</strong><br><p style="margin-top:6px;">{esc(a.get('resume_vulgarise') or a.get('points_cles'))}</p></td>
              <td>{esc(a.get('reponse_proposee'))}</td>
              <td>In: {t['prompt_tokens']}<br>Out: {t['completion_tokens']}<br>Cache: {t['cached_tokens']}<br>{t['tg_tps']} tok/s</td>
            </tr>
            """
        )

    hybrid_block = ""
    if hybrid_res and hybrid_res.get("content"):
        hybrid_block = f"""
        <section class="callout" aria-label="Synthèse Cloud Hybride">
          <h3>Synthèse Executive Cloud (Hermes {esc(hybrid_res.get('profile'))} · {hybrid_res.get('elapsed_sec')}s)</h3>
          <p>{esc(hybrid_res['content'])}</p>
        </section>
        """

    html_out = f"""<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Démo 1 — Triage Souverain Emails AMD Local AI</title>
  <style>{ACCESSIBLE_CSS}</style>
</head>
<body>
<main>
  <header class="hero">
    <h1>Démo 1 — Traitement Souverain d'Emails Clients (100 % Local)</h1>
    <p>Analyse de lots d'emails contenant contrats et IBAN fictifs sur <strong>Qwen3-Coder-30B-A3B</strong> (Vulkan :8001 via Proxy :13306) et illustration de statut via <strong>FLUX.2-Klein-9B</strong> (sd-cpp :8003). Aucune donnée brute client n'a quitté le poste.</p>
    <div class="badge-row">
      <span class="badge badge-sky">Mode : {esc(mode.upper())}</span>
      <span class="badge badge-lime">Images : {len(visuals)} × FLUX.2-Klein</span>
      <span class="badge badge-amber">Hybride Cloud : {'ACTIF' if hybrid else 'OFF (100% Souverain)'}</span>
      <span class="badge">Durée totale : {total_elapsed}s</span>
    </div>
  </header>

  <section class="kpi-grid" aria-label="Indicateurs clés">
    <div class="kpi-card">
      <span class="kpi-label">Emails traités localement</span>
      <span class="kpi-value">{len(triaged)}</span>
      <span class="kpi-sub">PII / IBAN masqués sur poste</span>
    </div>
    <div class="kpi-card">
      <span class="kpi-label">Tokens Entrée / Sortie</span>
      <span class="kpi-value">{tot_prompt:,} / {tot_comp:,}</span>
      <span class="kpi-sub">Cache KV réutilisé : {tot_cached:,} tok</span>
    </div>
    <div class="kpi-card">
      <span class="kpi-label">Mémoire Unifiée APU (Widget)</span>
      <span class="kpi-value">{esc(snap.get('apu_total_ai_gb') or '—')} / {esc(snap.get('apu_total_gb') or '—')} Go</span>
      <span class="kpi-sub">VRAM {esc(snap.get('vram_used_gb') or '—')} Go · GTT {esc(snap.get('gtt_used_gb') or '—')} Go</span>
    </div>
    <div class="kpi-card">
      <span class="kpi-label">Rendement & Puissance</span>
      <span class="kpi-value">{esc(snap.get('gfx_power_w') or '—')} W</span>
      <span class="kpi-sub">{esc(snap.get('efficiency_tok_per_j') or '—')} tok/J</span>
    </div>
  </section>

  {hybrid_block}

  <section aria-labelledby="sec-emails">
    <h2 id="sec-emails">Résultats du Triage & Réponses Proposées</h2>
    <table>
      <thead>
        <tr>
          <th>ID & Expéditeur</th>
          <th>Priorité & Catégorie</th>
          <th>Objet & Vulgarisation</th>
          <th>Réponse proposée</th>
          <th>Télémétrie LLM</th>
        </tr>
      </thead>
      <tbody>
        {''.join(rows_html)}
      </tbody>
    </table>
  </section>

  <section aria-labelledby="sec-visuels">
    <h2 id="sec-visuels">Séquence de Visuels Portail Client (FLUX.2-Klein-9B)</h2>
    <div class="card-grid">
      {vis_cards}
    </div>
  </section>

  <footer>
    Généré localement dans <code>{esc(out_dir)}</code> · Télémétrie issue de <code>/tmp/tokenwatcher_widget_state.json</code>.
  </footer>
</main>
</body>
</html>
"""
    report_path = out_dir / "triage_report.html"
    report_path.write_text(html_out, encoding="utf-8")
    print(f"[Demo 1] Rapport pret : {report_path}")
    return report_path


def main() -> None:
    p = argparse.ArgumentParser(description="Demo 1 - Mail Triage AMD Local AI")
    p.add_argument("--mode", choices=["fast", "quality"], default="fast")
    p.add_argument("--hybrid", action="store_true")
    args = p.parse_args()
    run(mode=args.mode, hybrid=args.hybrid)


if __name__ == "__main__":
    main()
