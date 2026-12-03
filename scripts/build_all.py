#!/usr/bin/env python3
"""Run the whole data pipeline in order and refresh index.html.

    python3 scripts/build_all.py            # everything
    python3 scripts/build_all.py --from join   # restart at a step

Steps: pipeline (tiering/update_whole_team_map.py), extract (CSC doc), join, validate,
embed (writes the data blocks into index.html), pods (local_pods.html).
A failing validation does not stop the build; the page shows it in the Checks panel.
"""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STEPS = [
    ("pipeline", ["tiering/update_whole_team_map.py"]),
    ("salesforce", ["scripts/sync_salesforce.py"]),
    ("extract", ["scripts/extract_csc.py"]),
    ("join", ["scripts/join_csc_xp.py"]),
    ("validate", ["scripts/validate_territories.py"]),
    ("embed", ["scripts/embed_data.py"]),
    ("pods", ["tiering/build_local_pods.py"]),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="start", choices=[n for n, _ in STEPS], default=STEPS[0][0])
    args = ap.parse_args()
    names = [n for n, _ in STEPS]
    for name, cmd in STEPS[names.index(args.start):]:
        print(f"\n== {name}: {' '.join(cmd)}", flush=True)
        done = subprocess.run([sys.executable, *cmd], cwd=ROOT)
        if done.returncode != 0:
            sys.exit(f"{name} failed with exit code {done.returncode}")
    print("\nDone. Open index.html (python3 -m http.server 8765, then http://127.0.0.1:8765/).")


if __name__ == "__main__":
    main()
