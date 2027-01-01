"""Shared helpers: show config, time formats, script locations."""
from __future__ import annotations
import json, os, re, subprocess, sys
from pathlib import Path

REPO = Path("/home/box/shared/repos/HKT48Subtitles")
GLOSSARY = REPO / "assets/hkt48/glossary.json"
# Canonical QC/ASS scripts. /workspace/scripts is the live copy; the repo copy is the published mirror.
SCRIPT_DIRS = [Path(os.environ["SUBS_SCRIPTS"])] if os.environ.get("SUBS_SCRIPTS") else []
SCRIPT_DIRS += [Path("/workspace/scripts"), REPO / "assets/scripts"]
MODEL = "large-v3"          # hard rule: never downgrade; pause instead (see vmcheck)
STACK = dict(layer=1, margin_v=105, overlap_ok=True)   # layered overlap convention
DEFAULT_STOCK = (r"^(thank you( very much| so much)?(, everyone)?|thanks|amazing|yes|that's right|true|cute|"
                 r"good work|congratulations|really|wow|right|okay|ok|yay|please|see you|nice|me too|same here|"
                 r"yeah, that's true|go for it|it was fun, right)[.!?]*$")


def script(name: str) -> Path:
    for d in SCRIPT_DIRS:
        p = d / name
        if p.exists():
            return p
    raise SystemExit(f"cannot find {name} in {', '.join(map(str, SCRIPT_DIRS))}")


def import_write_ass():
    sys.path.insert(0, str(script("write_ass.py").parent))
    import write_ass  # noqa
    return write_ass


def tm(t) -> float:
    """'H:MM:SS.cc' -> seconds (also accepts numbers)."""
    if isinstance(t, (int, float)):
        return float(t)
    h, m, s = str(t).split(":")
    return int(h) * 3600 + int(m) * 60 + float(s)


def fmt(x: float) -> str:
    cs = int(round(float(x) * 100)); sign = "-" if cs < 0 else ""; cs = abs(cs)
    return f"{sign}{cs // 360000}:{cs % 360000 // 6000:02d}:{cs % 6000 // 100:02d}.{cs % 100:02d}"


class Show:
    """Show config = <workdir>/subs.json (see templates/subs.json)."""

    def __init__(self, workdir: str | Path, out: str | Path | None = None):
        self.w = Path(workdir).resolve()
        p = self.w / "subs.json"
        if not p.exists():
            raise SystemExit(f"no {p}; create one with: subs init {self.w}")
        self.cfg = json.loads(p.read_text(encoding="utf-8"))
        self.out = Path(out).resolve() if out else self.w
        (self.out / "versions").mkdir(parents=True, exist_ok=True)
        (self.out / "logs").mkdir(parents=True, exist_ok=True)

    def get(self, k, d=None):
        return self.cfg.get(k, d)

    @property
    def title(self):
        return self.cfg["title"]

    @property
    def dur(self):
        return float(self.cfg["dur"])

    @property
    def audio(self):
        return self.w / self.cfg.get("audio", "original.wav")

    @property
    def glossary(self):
        return Path(self.cfg.get("glossary", str(GLOSSARY)))

    @property
    def silence(self):
        return self.w / self.cfg.get("silence", "silence_full.json")

    @property
    def segments(self):
        s = self.cfg.get("segments", "segments_def.json")
        if isinstance(s, str):
            s = json.loads((self.w / s).read_text())
        return [(n, float(a), float(b)) for n, a, b in s]

    def allow_gaps(self, ver: str | None = None):
        """Per-version allow-gaps file if present (allow_gaps_<ver>.json), else the config/default one."""
        if ver and (self.w / f"allow_gaps_{ver}.json").exists():
            return self.w / f"allow_gaps_{ver}.json"
        p = self.w / self.cfg.get("allow_gaps", "allow_gaps.json")
        return p if p.exists() else None

    def stock_re(self):
        return re.compile(self.cfg.get("stock_ok_regex", DEFAULT_STOCK), re.I)

    def ver(self, v: str):
        return self.out / "versions" / f"{v}.ass"

    def ver_in(self, v: str, suffix=".ass"):
        """Read side: prefer the out dir, fall back to the workdir."""
        for root in (self.out, self.w):
            p = root / "versions" / f"{v}{suffix}"
            if p.exists():
                return p
        return self.w / "versions" / f"{v}{suffix}"

    def asr_args(self):
        out = []
        for n, a, _ in self.segments:
            out += ["--asr", f"segments/{n}/asr.json:{a}"]
        return out

    def words(self):
        """Absolute-time ASR words from every talk segment's asr.json."""
        W = []
        for n, off, _ in self.segments:
            p = self.w / "segments" / n / "asr.json"
            if not p.exists():
                continue
            for si, s in enumerate(json.loads(p.read_text())["segments"]):
                for w in s.get("words") or []:
                    W.append(dict(s=w["start"] + off, e=w["end"] + off, t=(w.get("word") or "").strip(),
                                  p=w.get("prob"), seg=n, sid=si))
        W.sort(key=lambda w: (w["s"], w["e"]))
        return W


def run(cmd, cwd=None, out=None, check=True):
    cmd = [str(c) for c in cmd]
    if out:
        with open(out, "w") as f:
            r = subprocess.run(cmd, cwd=cwd, stdout=f, stderr=subprocess.STDOUT)
    else:
        r = subprocess.run(cmd, cwd=cwd)
    if check and r.returncode != 0:
        raise SystemExit(f"FAILED ({r.returncode}): {' '.join(cmd)}")
    return r.returncode


def ja_chars(s: str) -> int:
    return len(re.findall(r"[\u3040-\u30ff\u4e00-\u9fff]", s or ""))


def ass_dialogues(path: Path):
    return [l for l in open(path, encoding="utf-8-sig").read().splitlines() if l.startswith("Dialogue:")]
