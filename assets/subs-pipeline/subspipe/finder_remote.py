"""Remote audio for subs find-segments: crops from the user's PC over the restricted SSH wrapper.

Only the crops the VAD and probes need are fetched, with `audio-flac-slice <start_s> <duration_s> <relative-path>`,
and cached as 16 kHz mono FLAC in <workdir>/segment_finder/remote_crops/. The whole show is streamed
(`audio-flac`) only when no cached full-show RMS features exist, and the temporary file is deleted afterwards.
"""
from __future__ import annotations
import re, subprocess
from pathlib import Path

import os as _os
# Host/key come from env or a local, unpublished config; never hardcode a private tailnet address.
_CONF = _os.path.expanduser(_os.environ.get("SUBS_REMOTE_CONF", "/home/box/shared/ssh/subs_remote.env"))
def _conf(name):
    if _os.environ.get(name):
        return _os.environ[name]
    try:
        for line in open(_CONF):
            k, _, v = line.strip().partition("=")
            if k == name:
                return v.strip().strip('"')
    except OSError:
        pass
    return None
SSH_KEY = _conf("SUBS_REMOTE_KEY")
SSH_HOST = _conf("SUBS_REMOTE_HOST")
SAFE_PATH = re.compile(r"^[^;&|`$<>\n\r'\"\\]+$")


class RemoteError(RuntimeError):
    pass


def check_rel(rel: str) -> str:
    rel = rel.strip()
    if not rel or rel.startswith(("/", "-")) or ".." in Path(rel).parts or not SAFE_PATH.match(rel):
        raise RemoteError(f"unsafe remote path: {rel!r}")
    return rel


def ssh(cmd: str, out_path: Path | None = None, timeout=900):
    if not (SSH_KEY and SSH_HOST):
        raise SystemExit("LIMITATION: remote audio needs SUBS_REMOTE_HOST and SUBS_REMOTE_KEY (env or %s)" % _CONF)
    args = ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=20", "-i", SSH_KEY, SSH_HOST, cmd]
    if out_path is None:
        p = subprocess.run(args, capture_output=True, timeout=timeout)
        if p.returncode != 0:
            raise RemoteError(f"ssh {cmd!r} failed: {p.stderr.decode(errors='replace')[:300]}")
        return p.stdout.decode(errors="replace")
    with open(out_path, "wb") as f:
        p = subprocess.run(args, stdout=f, stderr=subprocess.PIPE, timeout=timeout)
    if p.returncode != 0 or out_path.stat().st_size < 100:
        out_path.unlink(missing_ok=True)
        raise RemoteError(f"ssh {cmd!r} failed: {p.stderr.decode(errors='replace')[:300]}")
    return out_path


class RemoteCrops:
    def __init__(self, rel: str, cache_dir: Path, log=print):
        self.rel = check_rel(rel)
        self.dir = cache_dir
        self.dir.mkdir(parents=True, exist_ok=True)
        self.log = log
        self.fetched = 0
        self.fetched_s = 0.0

    def slice(self, a: float, b: float) -> Path:
        a = max(0.0, float(a))
        d = max(1.0, float(b) - a)
        p = self.dir / f"{a:.1f}_{d:.1f}.flac"
        if not p.exists() or p.stat().st_size < 100:
            ssh(f"audio-flac-slice {a:.2f} {d:.2f} {self.rel}", p)
            self.fetched += 1
            self.fetched_s += d
        return p

    def read(self, a: float, b: float):
        """Samples of [a, b) as float32 mono 16 kHz."""
        import io, subprocess
        import soundfile as sf
        # streamed FLAC carries no total-sample count; decode through ffmpeg to a wav in memory
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(self.slice(a, b)), "-f", "wav", "-"],
                             capture_output=True, check=True).stdout
        x, sr = sf.read(io.BytesIO(raw), dtype="float32")
        if x.ndim > 1:
            x = x.mean(1)
        return x, sr

    def full(self, dest: Path) -> Path:
        self.log(f"remote: streaming whole show audio-flac {self.rel} -> {dest}")
        return ssh(f"audio-flac {self.rel}", dest, timeout=7200)


def vad_fraction(x, sr):
    """Speech fraction of a crop, webrtcvad mode 2, 30 ms frames (same as the full-show VAD)."""
    import numpy as np
    import webrtcvad
    if sr not in (8000, 16000, 32000, 48000) or len(x) == 0:
        return None
    vad = webrtcvad.Vad(2)
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2")
    step = int(sr * 0.03)
    flags = [vad.is_speech(pcm[j:j + step].tobytes(), sr) for j in range(0, len(pcm) - step + 1, step)]
    return float(np.mean(flags)) if flags else None
