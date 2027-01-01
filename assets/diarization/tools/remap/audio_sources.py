"""Audio access for the remap command: whole-show WAV, segment WAVs or slice WAVs.

No temporary audio files are written. The ONNX model is loaded lazily on the first embedding.
All times are show times in seconds.
"""
import json, re
from pathlib import Path

import numpy as np

from remap_lib import SR, RemapError, find_model, nz, diar_common


class AudioSource:
    def __init__(self, show, audio="auto", audio_dir=None):
        self.show = Path(show)
        self.pieces = []  # dict(name, path, offset, nsamples)
        self.kind = None
        self._cache = {}
        self._sess = None
        self.model = None
        self.loaded_model = False
        if audio_dir:
            self._load_dir(Path(audio_dir))
        elif audio and audio != "auto":
            self._add("original", Path(audio), 0.0)
            self.kind = "wav"
        else:
            root = self.show / "original.wav"
            if root.exists():
                self._add("original", root, 0.0)
                self.kind = "original.wav"
            else:
                self._load_segments()
                self.kind = "segments" if self.pieces else "none"

    def _info(self, p):
        import soundfile as sf
        i = sf.info(str(p))
        if i.samplerate != SR:
            raise RemapError(f"{p}: expected 16 kHz audio, got {i.samplerate}")
        return i.frames

    def _add(self, name, path, offset):
        self.pieces.append(dict(name=name, path=Path(path), offset=float(offset), frames=self._info(path)))

    def _load_segments(self):
        segdir = self.show / "segments"
        if not segdir.is_dir():
            return
        defs = {}
        sd = self.show / "segments_def.json"
        if sd.exists():
            for n, a, b in json.loads(sd.read_text()):
                defs[n] = float(a)
        for d in sorted(segdir.iterdir()):
            w = d / "original.wav"
            if not (d.is_dir() and w.exists()):
                continue
            meta = d / "meta.json"
            if meta.exists():
                off = float(json.loads(meta.read_text())["offset_sec"])
            elif d.name in defs:
                off = defs[d.name]
            else:
                continue
            self._add(d.name, w, off)

    def _load_dir(self, d):
        """Slice WAVs: offsets from manifest.json / slices.json (list of {file,start|offset_sec})
        or from file names containing the start time (seconds, or h-mm-ss / h_mm_ss)."""
        man = None
        for n in ("manifest.json", "slices.json", "audio_slices.json"):
            if (d / n).exists():
                man = json.loads((d / n).read_text())
                break
        if man is not None:
            items = man["slices"] if isinstance(man, dict) else man
            for it in items:
                off = it.get("offset_sec", it.get("start", it.get("start_s")))
                self._add(it["file"], d / it["file"], float(off))
        else:
            for w in sorted(list(d.glob("*.wav")) + list(d.glob("*.flac"))):
                m = re.search(r"(\d+)[-_](\d\d)[-_](\d\d(?:\.\d+)?)", w.stem)
                if m:
                    off = int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3])
                else:
                    m = re.search(r"(?:^|[^\d.])(\d+(?:\.\d+)?)s?(?:[^\d.]|$)", w.stem)
                    if not m:
                        raise RemapError(f"cannot read a start time from slice name {w.name}; add manifest.json")
                    off = float(m[1])
                self._add(w.name, w, off)
        self.kind = "audio-dir"

    # ---- coverage ----
    def piece_for(self, a, b):
        best = None
        for p in self.pieces:
            x0 = int(a * SR) - int(round(p["offset"] * SR))
            x1 = int(b * SR) - int(round(p["offset"] * SR))
            if x0 >= 0 and x1 <= p["frames"]:
                # prefer the piece where the window sits furthest from the edges
                margin = min(x0, p["frames"] - x1)
                if best is None or margin > best[0]:
                    best = (margin, p)
        return None if best is None else best[1]

    def missing(self, windows):
        return [(a, b) for a, b in windows if self.piece_for(a, b) is None]

    def read(self, a, b):
        import soundfile as sf
        p = self.piece_for(a, b)
        if p is None:
            raise RemapError(f"no audio covers {a:.2f}-{b:.2f}")
        off = int(round(p["offset"] * SR))
        w, sr = sf.read(str(p["path"]), start=int(a * SR) - off, stop=int(b * SR) - off, dtype="float32")
        if w.ndim > 1:
            w = w.mean(1)
        return w, p

    def embed(self, a, b):
        """Same as diar_common.AudioEmbedder: None when the chunk is < 0.1 s or < 9 fbank frames."""
        w, _ = self.read(a, b)
        if len(w) < 1600:
            return None
        if self._sess is None:
            self.model = find_model()
            self._sess = diar_common.load_embedder(str(self.model))
            self.loaded_model = True
        return diar_common.embed_chunk(*self._sess, w)

    def files(self):
        return [str(p["path"]) for p in self.pieces]

    def describe(self):
        return f"{self.kind} ({len(self.pieces)} file{'s' if len(self.pieces) != 1 else ''})"
