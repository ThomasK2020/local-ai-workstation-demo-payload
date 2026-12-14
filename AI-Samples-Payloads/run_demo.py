#!/usr/bin/env python3
"""
Lanceur unifie des 3 demonstrations TokenWatcherWidget + AMD Local AI.
Exemples :
  python3 run_demo.py --case 1
  python3 run_demo.py --case 2 --mode fast
  python3 run_demo.py --case 3 --hybrid
  python3 run_demo.py --case all --hybrid --no-open
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from demos import demo1_mail_triage, demo2_amd_studio, demo3_opencode_dashboard


def open_in_browser(path: Path) -> None:
    uri = path.resolve().as_uri()
    for candidate in ("google-chrome", "chromium", "xdg-open"):
        exe = shutil.which(candidate)
        if exe:
            try:
                subprocess.Popen(
                    [exe, uri],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    start_new_session=True,
                )
                print(f"[Browser] Ouvert dans {candidate} : {uri}")
                return
            except Exception:
                continue
    print(f"[Browser] Ouvrez manuellement : {uri}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Lanceur unifie des demos locales/hybrides TokenWatcherWidget"
    )
    parser.add_argument(
        "--case",
        choices=["1", "2", "3", "all"],
        required=True,
        help="1: Tri Emails | 2: Studio Visuel AMD | 3: Dashboard OpenCode | all: les 3",
    )
    parser.add_argument(
        "--mode",
        choices=["fast", "quality"],
        default="fast",
        help="fast = 512x512 4 steps (~60-90s), quality = 1024x1024 16 steps",
    )
    parser.add_argument(
        "--hybrid",
        action="store_true",
        help="Active Hermes Cloud en parallele des moteurs locaux (Topologie 5)",
    )
    parser.add_argument(
        "--no-open",
        action="store_true",
        help="Ne pas ouvrir automatiquement les pages HTML generees dans le navigateur",
    )
    args = parser.parse_args()

    outputs: list[Path] = []
    if args.case in ("1", "all"):
        outputs.append(demo1_mail_triage.run(mode=args.mode, hybrid=args.hybrid))
    if args.case in ("2", "all"):
        outputs.append(demo2_amd_studio.run(mode=args.mode, hybrid=args.hybrid))
    if args.case in ("3", "all"):
        outputs.append(demo3_opencode_dashboard.run(mode=args.mode, hybrid=args.hybrid))

    print("\n=== Livrables generes ===")
    for p in outputs:
        print(f" - {p}")

    if not args.no_open and (os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY")):
        for p in outputs:
            open_in_browser(p)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
