"""Talk-segment finder features: 0.5 s RMS + low-band ratio, webrtcvad density, music/talk runs.

Cache files in <workdir>/segment_finder/ (same formats the per-show scripts used):
  rms_0p5.json  {"hop": 0.5, "rms_db": [...], "low": [...]}
  vad_1s.json   {"hop": 1, "vad": [...]}        speech fraction per second (webrtcvad mode 2, 30 ms frames)
"""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np

HOP = 0.5


def smooth(a, k):
    if k <= 1:
        return np.asarray(a, float)
    p = k // 2
    x = np.pad(np.asarray(a, float), (p, k - 1 - p), mode="edge")
    return np.convolve(x, np.ones(k) / k, mode="valid")


def compute_energy(wav: Path):
    import soundfile as sf
    x, sr = sf.read(str(wav), dtype="float32")
    if x.ndim > 1:
        x = x.mean(1)
    h = sr // 2
    n = len(x) // h
    rms, low = [], []
    fq = np.fft.rfftfreq(h, 1 / sr)
    lb = (fq > 40) & (fq < 250)
    mb = (fq > 40) & (fq < 4000)
    for i in range(0, n, 200):
        fr = x[i * h:min(n, i + 200) * h].reshape(-1, h)
        rms.extend((20 * np.log10(np.sqrt((fr ** 2).mean(1)) + 1e-6)).tolist())
        F = np.abs(np.fft.rfft(fr, axis=1)) ** 2
        low.extend((F[:, lb].sum(1) / (F[:, mb].sum(1) + 1e-9)).tolist())
    return {"hop": HOP, "rms_db": np.round(rms, 2).tolist(), "low": np.round(low, 3).tolist(),
            "dur": round(len(x) / sr, 2), "sr": sr}


def compute_vad(wav: Path):
    import soundfile as sf
    import webrtcvad
    x, sr = sf.read(str(wav), dtype="float32")
    if x.ndim > 1:
        x = x.mean(1)
    if sr not in (8000, 16000, 32000, 48000):
        raise SystemExit(f"webrtcvad needs 8/16/32/48 kHz audio, got {sr}")
    vad = webrtcvad.Vad(2)
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2")
    step = int(sr * 0.03)
    per = int(round(1 / 0.03))          # 33 frames ~ 1 s
    flags = [vad.is_speech(pcm[j:j + step].tobytes(), sr) for j in range(0, len(pcm) - step + 1, step)]
    out = [round(float(np.mean(flags[i:i + per])), 3) for i in range(0, len(flags), per)]
    return {"hop": 1, "vad": out}


def load_features(sfdir: Path, wav: Path | None, want_vad=True, log=print):
    """Return (rms_db, low, vad_1s or None, dur, source). Uses caches; computes what is missing when audio exists."""
    sfdir.mkdir(parents=True, exist_ok=True)
    rp = sfdir / "rms_0p5.json"
    have_audio = wav is not None and wav.exists() and wav.stat().st_size > 1000
    if rp.exists():
        d = json.loads(rp.read_text())
        src = "cache rms_0p5.json"
    elif have_audio:
        d = compute_energy(wav)
        rp.write_text(json.dumps(d))
        src = "computed rms_0p5.json"
    else:
        np_ = sfdir / "rms_0p5.npy"
        raise SystemExit(f"no audio ({wav}) and no cached {rp}" + (f" (only {np_.name}, which has no low-band)" if np_.exists() else ""))
    r = np.array(d["rms_db"], float)
    low = np.array(d["low"], float)
    dur = float(d.get("dur") or len(r) * HOP)
    v = None
    if want_vad:
        vp = sfdir / "vad_1s.json"
        if vp.exists():
            v = np.array(json.loads(vp.read_text())["vad"], float)
        elif have_audio:
            try:
                vd = compute_vad(wav)
                vp.write_text(json.dumps(vd))
                v = np.array(vd["vad"], float)
            except ImportError:
                log("note: webrtcvad not installed; continuing without VAD")
        elif (sfdir / "vad_10s.json").exists():
            v10 = json.loads((sfdir / "vad_10s.json").read_text())["vad"]
            v = np.repeat(np.array(v10, float), 10)
    return r, low, v, dur, src


def music_score(rms, low):
    """0 = talk-like, 1 = music-like, from the 8 s smoothed low-band (40-250 Hz) energy ratio."""
    s = smooth(low, 16)
    m = 1 / (1 + np.exp(-(s - 0.22) / 0.05))
    return np.where(rms < -55, 0.5, m)       # digital silence / mute is neutral


def contrast(rms, low):
    """Song/talk contrast of the low-band map: gap between the upper and lower quartiles."""
    s = smooth(low, 16)
    q = np.percentile(s, [25, 50, 75])
    return {"low_p25": round(float(q[0]), 3), "low_p50": round(float(q[1]), 3), "low_p75": round(float(q[2]), 3),
            "iqr": round(float(q[2] - q[0]), 3)}


def runs(labels, hop=HOP):
    out = []
    i = 0
    n = len(labels)
    while i < n:
        j = i
        while j < n and labels[j] == labels[i]:
            j += 1
        out.append([int(labels[i]), i * hop, j * hop])
        i = j
    return out


def talk_runs(m, min_talk=20.0, merge_gap=25.0):
    """Long non-music runs (talk islands), merging music gaps shorter than merge_gap."""
    lab = (smooth((m > 0.5).astype(float), 41) > 0.5).astype(int)
    rs = runs(lab)
    merged = []
    for x in rs:
        if merged and x[0] == 0 and x[2] - x[1] < merge_gap and merged[-1][0] == 1:
            merged[-1][2] = x[2]
            continue
        if merged and merged[-1][0] == x[0]:
            merged[-1][2] = x[2]
            continue
        merged.append(list(x))
    return [(a, b) for l, a, b in merged if l == 0 and b - a >= min_talk], [(a, b) for l, a, b in merged if l == 1]


def vad_at(v, a, b):
    if v is None or len(v) == 0:
        return None
    i, j = int(max(0, a)), int(min(len(v), max(b, a + 1)))
    return float(np.mean(v[i:j])) if j > i else None
