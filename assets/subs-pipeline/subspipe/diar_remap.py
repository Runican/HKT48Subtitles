"""diar-remap: thin wrapper around Diarizer's fixed remap tool (does not reimplement it).

  subs diar-remap --ver v02 [--from passd|v01] [--dry-run] [--force] [--audio-dir DIR]

Runs: /workspace/work/.venv_diar/bin/python /home/box/shared/diarizer/tools/remap/remap.py --show <workdir> --to <ver> ...
Prints the tool's output and repeats every NEEDS/STOP verdict line (else the last line) (NEEDS DIARIZER: no|yes / NEEDS AUDIO / STOP: ...).
Exit code = the tool's exit code (2 = outputs exist, 3 = audio missing).
"""
import argparse, os, subprocess, sys
from pathlib import Path

PY = "/workspace/work/.venv_diar/bin/python"
TOOL = "/home/box/shared/diarizer/tools/remap/remap.py"


def main(argv=None):
    ap = argparse.ArgumentParser(prog="subs diar-remap", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ver", required=True); ap.add_argument("--workdir", default=".")
    ap.add_argument("--from", dest="frm"); ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true"); ap.add_argument("--audio-dir")
    a = ap.parse_args(argv)
    if not Path(TOOL).exists() or not Path(PY).exists():
        raise SystemExit(f"remap tool or its python missing: {TOOL}, {PY}")
    cmd = [PY, TOOL, "--show", str(Path(a.workdir).resolve()), "--to", a.ver]
    if a.frm: cmd += ["--from", a.frm]
    if a.dry_run: cmd.append("--dry-run")
    if a.force: cmd.append("--force")
    if a.audio_dir: cmd += ["--audio-dir", a.audio_dir]
    r = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    sys.stdout.write(r.stdout)
    lines = [l for l in r.stdout.splitlines() if l.strip()]
    verdicts = [l for l in lines if l.startswith(("NEEDS ", "STOP:"))]
    print(f"diar-remap exit {r.returncode}; " + ("; ".join(verdicts) if verdicts else f"last line: {lines[-1] if lines else '(no output)'}"))
    sys.exit(r.returncode)
