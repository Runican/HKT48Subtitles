"""subs find-segments: blind talk/MC segment finder (stage template + energy + short VAD + sparse base probes).

Spec: skill idol-show-talk-segment-finder (v3). Writes segment_finder/candidates_vN.json and
segment_finder/song_landmarks.json; --write also writes segments_def.json. --grade scores afterwards.
"""
from __future__ import annotations
import argparse, json, re, sys
from pathlib import Path
import numpy as np

from .common import fmt
from .finder_features import HOP, load_features, music_score, contrast, talk_runs, vad_at, smooth
from . import finder_remote

TEMPLATE_DIR = Path("/home/box/shared/repos/HKT48Subtitles/assets/hkt48/stage_templates")
NEG = -1e18
PROBE_BUDGET_S = 1200.0          # ~20 min of crops for sparse probes
SKIP_TYPES = {"encore_call", "end_greetings", "song_block", "kage_ana"}


def hms(t):
    t = int(round(t))
    return f"{t // 3600}:{t % 3600 // 60:02d}:{t % 60:02d}"


# ---------------------------------------------------------------- template
def load_template(path: Path | None):
    if path is None:
        return None
    return json.loads(Path(path).read_text(encoding="utf-8"))


def template_slots(tpl):
    """Top-level timeline slots with duration priors filled in for song blocks that lack them."""
    songs = {s.get("slot"): s for s in tpl.get("songs", [])}
    out = []
    for t in tpl.get("timeline", []):
        if t.get("within"):
            continue
        t = dict(t)
        if t["type"] == "song_block" and not t.get("dur_s"):
            ns = max(1, len(t.get("songs") or [1]))
            t["dur_s"] = {"min": 150 * ns, "typical": 250 * ns, "max": 420 * ns}
            if t.get("optional"):
                t["dur_s"]["min"] = 120
        t["_songs"] = [songs[s] for s in (t.get("songs") or []) if s in songs]
        out.append(t)
    return out


def is_optional(t):
    return bool(t.get("optional")) or not t.get("required", True)


def align(m, slots, cell=2.0):
    """Viterbi-style walk: split the timeline into the template slots in order."""
    k = int(round(cell / HOP))
    n = len(m) // k
    mm = m[:n * k].reshape(n, k).mean(1)
    S = len(slots)
    pm = np.concatenate([[0], np.cumsum(mm)])
    idx = np.arange(n + 1)

    def row(si, b):
        t = slots[si]
        dur = t.get("dur_s") or {}
        opt = is_optional(t)
        a = idx[:b + 1]
        L = (b - a) * cell
        frac = (pm[b] - pm[a]) / np.maximum(b - a, 1)
        song = t["type"] == "song_block"
        c = (frac if not song else (1 - frac)) * L
        if dur:
            c = c + 0.6 * np.maximum(dur.get("min", 0) - L, 0) + 0.6 * np.maximum(L - dur.get("max", 1e9), 0)
        c = np.where(L == 0, 0.0 if opt else NEG, -c)
        if opt:
            c = np.where((L > 0) & (L < 8), c - 5, c)
        return c

    D = np.full((S + 1, n + 1), NEG)
    B = np.zeros((S + 1, n + 1), int)
    D[0][0] = 0
    for si in range(S):
        for b in range(n + 1):
            v = D[si][:b + 1] + row(si, b)
            a = int(np.argmax(v))
            D[si + 1][b] = v[a]
            B[si + 1][b] = a
    b = n
    bounds = []
    for si in range(S, 0, -1):
        a = int(B[si][b])
        bounds.append((a * cell, b * cell))
        b = a
    return list(reversed(bounds)), float(D[S][n])


# ---------------------------------------------------------------- helpers
def span_music(m, a, b):
    i, j = int(a / HOP), int(b / HOP)
    return float(np.mean(m[i:j])) if j > i else 0.5


def next_version(sfdir: Path):
    ns = [int(x.group(1)) for p in sfdir.glob("candidates_v*.json") if (x := re.match(r"candidates_v(\d+)\.json$", p.name))]
    return max(ns, default=0) + 1


def overlaps(a, b, c, d):
    return max(0.0, min(b, d) - max(a, c))


# ---------------------------------------------------------------- probes
class Prober:
    def __init__(self, wav: Path, cache: Path, model_name="base", budget=PROBE_BUDGET_S, log=print, remote=None):
        self.wav, self.cache, self.model_name, self.budget, self.log = wav, cache, model_name, budget, log
        self.done = json.loads(cache.read_text()) if cache.exists() else {}
        self.used = 0.0
        self.model = None
        self.remote = remote
        self.local = wav is not None and wav.exists() and wav.stat().st_size > 1000
        self.available = self.local or remote is not None
        self.calls = 0
        self.errors = []

    def read(self, a, b):
        if self.local:
            import soundfile as sf
            with sf.SoundFile(str(self.wav)) as f:
                sr = f.samplerate
                f.seek(int(a * sr))
                x = f.read(int((b - a) * sr), dtype="float32")
            if x.ndim > 1:
                x = x.mean(1)
            return x, sr
        return self.remote.read(a, b)

    def probe(self, a, b, vad=True):
        key = f"{a:.1f}-{b:.1f}" + ("" if vad else "!")
        if key in self.done:
            return self.done[key]
        if not self.available or self.used + (b - a) > self.budget:
            return None
        if self.model is None:
            from faster_whisper import WhisperModel
            self.model = WhisperModel(self.model_name, device="cpu", compute_type="int8", cpu_threads=6)
        try:
            x, sr = self.read(a, b)
        except Exception as e:          # remote fetch failure: report, do not pretend the probe ran
            self.errors.append(f"{key}: {e}")
            return None
        self.calls += 1
        segs, _ = self.model.transcribe(x, language="ja", beam_size=1, vad_filter=vad,
                                        vad_parameters={"min_silence_duration_ms": 300},
                                        condition_on_previous_text=False)
        items = [{"s": round(a + s.start, 2), "e": round(a + s.end, 2), "t": s.text.strip(),
                  "lp": round(s.avg_logprob, 2)} for s in segs if s.text.strip()]
        self.used += b - a
        self.done[key] = items
        self.cache.write_text(json.dumps(self.done, ensure_ascii=False, indent=1))
        return items


def norm(s):
    return re.sub(r"[\s　、。，．,.!！?？…・~〜ー\-]", "", s or "")


def match_song(text, songs):
    """Best fingerprint/title match of a probe text against template songs (ratio 0..1)."""
    import difflib
    t = norm(text)
    best = (0.0, None, "")
    if len(t) < 3:
        return best
    for s in songs:
        for fp in list(s.get("fingerprints") or []) + [s.get("ja") or ""]:
            f = norm(fp)
            if len(f) < 3:
                continue
            if f in t:
                r = 1.0
            else:
                sm_ = difflib.SequenceMatcher(None, t, f)
                r = sm_.find_longest_match(0, len(t), 0, len(f)).size / len(f)
            if r > best[0]:
                best = (r, s, fp)
    return best


HALLU = re.compile(r"^(.)\1+$|ご視聴ありがとう|チャンネル登録")


CONV = re.compile(r"です|ます|でした|ください|皆さん|ありがとう|おめでとう|今日|続いて|聞いて|どうぞ|けど|じゃん|よね|ちゃん|さん|何して")


def conversational(items):
    """Count conversational markers in probe text; sung lyrics rarely carry them."""
    n = 0
    for it in items or []:
        t = norm(it["t"])
        if HALLU.search(t) or it.get("lp", 0) < -1.2:
            continue
        n += len(CONV.findall(t))
    return n


def speech_chars(items):
    n = 0
    for it in items or []:
        t = norm(it["t"])
        if HALLU.search(t) or it.get("lp", 0) < -1.2:
            continue
        n += len(re.findall(r"[\u3040-\u30ff\u4e00-\u9fff]", t))
    return n


# ---------------------------------------------------------------- main finder
def find(w: Path, tpl, audio: Path, probes=True, quiet="auto", log=print, remote=None, cues_mode="auto"):
    sfdir = w / "segment_finder"
    global LOW
    local = audio is not None and audio.exists() and audio.stat().st_size > 1000
    tmp_full = None
    if not local and remote is not None and not (sfdir / "rms_0p5.json").exists():
        tmp_full = Path("/workspace/tmp") / f"finder_remote_{w.name}.flac"
        tmp_full.parent.mkdir(parents=True, exist_ok=True)
        remote.full(tmp_full)
        audio = tmp_full
        local = True
    try:
        r, low, v, dur, src = load_features(sfdir, audio if local else None, log=log)
    finally:
        if tmp_full is not None:
            tmp_full.unlink(missing_ok=True)
            audio = None
            local = False
    LOW = low
    dur = max(dur, len(r) * HOP)
    m = music_score(r, low)
    con = contrast(r, low)
    limitations = []
    quiet_show = con["iqr"] < 0.22
    use_quiet = quiet == "on" or (quiet == "auto" and quiet_show)
    method = []
    scan = None
    if use_quiet:
        scan = base_scan(sfdir, audio, log)
        if scan is None:
            limitations.append("quiet-acoustic fallback wanted but no audio/basescan available; energy map used")
            use_quiet = False
    if use_quiet:
        m = scan_music_score(scan, len(r), m)
        method.append("quiet-acoustic fallback: whole-show faster-whisper base scan")
    islands, music = talk_runs(m)
    rc = remote if (remote is not None and not local) else None
    pr = Prober(audio, sfdir / "finder_probes.json", log=log, remote=rc) if probes else None
    crop_vad = {}
    if rc is not None and pr is not None:
        pr.crop_vad = crop_vad
    vad_src = "full-show webrtcvad" if local else ("cached " + ("vad_1s.json" if (sfdir / "vad_1s.json").exists() else
              "vad_10s.json (10 s resolution)") if v is not None else "none")
    if rc is not None:
        vad_src += " + webrtcvad on remote crops"
    landmarks = []
    segs = []

    if tpl is None:
        method.append("no template: energy/silence discovery only")
        limitations.append("no stage template: talk islands from energy only; expect false islands, review before cutting")
        for a, b in islands:
            segs.append(dict(name=f"talk_{hms(a).replace(':', '')}", type="unknown", start=a, end=b,
                             confidence="low", translate=True, note="energy talk island (no template)"))
        slots, bounds = [], []
    else:
        slots = template_slots(tpl)
        bounds, score = align(m, slots)
        method.append(f"template walk ({tpl.get('id')}) + 0.5 s RMS/low-band energy"
                      + (" + webrtcvad" if v is not None else "") + (" + sparse faster-whisper base probes" if pr and pr.available else ""))
        segs = emit_template(slots, bounds, m, r, v, islands, dur, tpl, pr, landmarks, limitations)

    cue_changes = []
    if cues_mode == "on" or (cues_mode == "auto" and use_quiet):
        from . import finder_cues
        scans = []
        for n in ("finder_basescan.json", "scan_base.json", "basescan.json"):
            if (sfdir / n).exists():
                scans += json.loads((sfdir / n).read_text())
        probes_cached = json.loads((sfdir / "finder_probes.json").read_text()) if (sfdir / "finder_probes.json").exists() else {}
        if use_quiet:
            items = finder_cues.transcript_items(scans or scan, probes_cached)
        else:
            items = finder_cues.transcript_items(None, probes_cached)
        if items:
            segs, cue_changes = finder_cues.refine(segs, items, tpl, match_song=match_song, log=log)
            method.append("transcript-cue refinement (" + ("whole-show base scan" if use_quiet else "sparse probes") + f", {len(cue_changes)} changes)")
        else:
            limitations.append("transcript-cue refinement skipped: no base-scan or probe text available")
    segs.sort(key=lambda s: (s["start"], s["end"]))
    probe_s = round(pr.used, 1) if pr else 0.0
    audio_status = dict(local=local, remote=remote.rel if remote is not None else None, vad=vad_src,
                        probes=("off (--no-probes)" if pr is None else
                                ("ran" if pr.available and not pr.errors else "skipped")),
                        probe_calls=pr.calls if pr else 0, probe_errors=(pr.errors[:5] if pr else []),
                        remote_slices=(remote.fetched if remote is not None else 0))
    if pr is not None and pr.errors:
        limitations.append(f"{len(pr.errors)} probe crops could not be read: " + "; ".join(pr.errors[:3]))
    if pr is None or not pr.available:
        limitations.append("PROBES SKIPPED" + (" (--no-probes)" if pr is None else ": no audio on disk and no --remote source"))
    if v is None:
        limitations.append("VAD SKIPPED: no audio and no cached VAD")
    return dict(segments=segs, method="blind: " + "; ".join(method), template_id=(tpl or {}).get("id"),
                limitations=limitations), landmarks, dict(features=src, contrast=con, quiet=use_quiet,
                                                          probe_seconds=probe_s, dur=dur, islands=islands, cue_changes=cue_changes,
                                                          audio=audio_status)


def emit_template(slots, bounds, m, r, v, islands, dur, tpl, pr, landmarks, limitations):
    segs = []
    skip_types = set(tpl.get("skip_types") or []) | {"song_block"}
    n = len(slots)

    def add(name, typ, a, b, conf, tr, note):
        if b - a < 3:
            return
        segs.append(dict(name=name, type=typ, start=round(float(a), 1), end=round(float(b), 1),
                         confidence=conf, translate=bool(tr), note=note))

    # opening talk before the first song (zenza girls' self-introduction / opening sketch)
    first = slots[0]
    if first["type"] == "song_block" or (first["type"] == "sketch" and False):
        lab_talk = smooth(LOW, 4) < 0.22
        t = 0.0
        # skip up to 3 s of leading silence
        i = 0
        while i < len(m) and r[i] < -50 and i < 6:
            i += 1
        j = i
        while j < len(m) and lab_talk[j] and j * HOP < 120:
            j += 1
        if (j - i) * HOP >= 12:
            nm = "zenza_intro" if first.get("optional") and "zenza" in first["id"] else "opening_talk"
            add(nm, "talk", i * HOP, j * HOP, "med", True, "talk before the first song (opening-act introduction)")

    idx = {t["id"]: k for k, t in enumerate(slots)}
    k = 0
    while k < n:
        t = slots[k]
        a, b = bounds[k]
        typ = t["type"]
        if typ == "song_block":
            block_extras(t, a, b, m, r, v, pr, segs, landmarks, limitations)
            k += 1
            continue
        if typ == "photo" and k + 1 < n and slots[k + 1]["type"] == "intro":
            b2 = bounds[k + 1][1]
            sp = photo_split(r, a, b2)
            if sp is not None:
                add("photo", "photo", a, sp, "med", True, "earliest photo hush after song block A, until the self-intro handoff")
                add("intro", "intro", sp, b2, conf_talk(m, sp, b2, b2 - sp), True, "member introductions after the photo")
            else:
                add("intro", "intro", a, b2, conf_talk(m, a, b2, b2 - a), True,
                    "photo hush + member introductions (template photo + intro, merged)")
            probe_bounds(pr, a, b2, landmarks, tpl, "intro")
            k += 2
            continue
        if typ in ("encore_call",):
            add(t["id"], typ, a, b, "med", False, "encore break: skip crowd-only chants")
            if b - a > 60:
                ta = max(a, b - 40)
                segs.append(dict(name="encore_tail", type="talk", start=round(ta, 1), end=round(b, 1), confidence="low",
                                 translate=True,
                                 note="tail of the encore break, to catch spoken encore hype before the encore starts (low)"))
            # tail of the encore break: spoken encore hype just before the encore songs
            if False and b - a > 60:
                add("encore_tail", "talk", max(a, b - 40), b, "low", True,
                    "tail of the encore break, to catch spoken encore hype before the encore starts")
            k += 1
            continue
        if typ == "end_greetings":
            add(t["id"], typ, a, b, "med", False, "skip repetitive greetings; endscan checks deviant speech")
            k += 1
            continue
        if b - a < 3:
            if not is_optional(t):
                limitations.append(f"required slot {t['id']} not found")
            k += 1
            continue
        name = {"mc_after_units": "mc2", "mc_mid": "mc3", "mc_pre_close": "mc4"}.get(t["id"], t["id"])
        tr = bool(t.get("translate", typ not in skip_types))
        add(name, typ, a, b, conf_talk(m, a, b, b - a) if tr else "med", tr, (t.get("finder") or "")[:120])
        if tr:
            probe_bounds(pr, a, b, landmarks, tpl, name)
        k += 1
    tail_rebuild(slots, bounds, segs, m, r, dur)
    tail_probe(slots, bounds, segs, pr, dur)
    return segs


def conf_talk(m, a, b, L):
    fm = span_music(m, a, b)
    if L >= 90 and fm < 0.25:
        return "high"
    if fm < 0.45:
        return "med"
    return "low"


def block_extras(t, a, b, m, r, v, pr, segs, landmarks, limitations):
    """Short talk islands inside a song block: zenza outro / kage-ana in the opening, post-song sketches, encore MC."""
    if b - a < 30:
        return
    inside = []
    lab = smooth((m < 0.5).astype(float), 5) > 0.5
    i = int((a + 5) / HOP)
    end = int((b - 5) / HOP)
    while i < end:
        if lab[i]:
            j = i
            while j < end and lab[j]:
                j += 1
            L = (j - i) * HOP
            if 8 <= L <= 50:
                inside.append((i * HOP, j * HOP))
            i = j
        else:
            i += 1
    bid = t["id"]
    for x, y in short_bass_dips(a, b):
        if not any(x < y2 and y > x2 for x2, y2 in inside):
            inside.append((x, y))
    inside.sort()
    for x, y in inside:
        vv = crop_vad_at(pr, v, x, y)
        rr = float(np.median(r[int(x / HOP):int(y / HOP)]))
        if rr < -50:
            continue
        if (bid == "zenza" or bid == "song_block_A") and x < 60:
            if any(s["start"] < 60 and s["translate"] for s in segs):
                continue
            name = "zenza_intro" if bid == "zenza" else "opening_talk"
            note = "short non-music dip at the very start (opening-act introduction)"
        elif bid == "zenza" or (bid == "song_block_A" and x < 420):
            name = "kage_ana"
            note = "short non-music dip in the opening song block (opening-act outro / kage-ana)"
        elif "encore" in bid:
            name = "encore_mc"
            note = "short non-music dip between encore songs"
        else:
            name = f"{bid.replace('song_block_', '')}_mc"
            note = f"short non-music dip inside {bid}"
        speech = None
        if pr is not None and pr.available:
            items = pr.probe(max(0, x - 3), y + 3, vad=False)
            speech = speech_chars(items)
        opening = name in ("zenza_intro", "opening_talk")
        conv = conversational(items) if speech is not None else 0
        spoken = conv >= 3
        ev = (f"; VAD {vv:.2f}" if vv is not None else "; VAD n/a") + (f"; probe JA chars {speech}" if speech is not None else "; probe n/a") \
             + (f"; conversational markers {conv}" if speech is not None else "")
        # drop only on clear evidence of no speech or of music (lyrics); otherwise keep as a low-confidence
        # translate candidate, as the per-show workers did: the later large-v3 pass confirms or drops it cheaply
        if vv is not None and vv < 0.15 and (speech is None or speech < 4):
            limitations.append(f"dip {hms(x)}-{hms(y)} dropped: no speech (VAD {vv:.2f})")
            continue
        if speech is not None and speech >= 12 and conv == 0 and not opening:
            segs.append(dict(name=name, type="post_song_sketch" if name.endswith("_mc") and name != "encore_mc" else "talk",
                             start=round(x, 1), end=round(y, 1), confidence="low", translate=False,
                             note=note + ev + "; dropped from translate: probe text reads as sung lyrics"))
            continue
        conf = "med" if (opening or spoken) else "low"
        segs.append(dict(name=name, type="post_song_sketch" if name.endswith("_mc") and name != "encore_mc" else "talk",
                         start=round(x, 1), end=round(y, 1), confidence=conf, translate=True,
                         note=note + ev + ("; spoken" if spoken else "" if opening else
                                           "; inconclusive VAD/probe: kept low-confidence for the large-v3 pass")))


def short_bass_dips(a, b):
    """Brief bass dropouts (2-45 s) inside a song block, where the 8 s smoothing hides short talk dips.
    A frame counts when the 1.5 s smoothed low-band share is < 0.25 while the 8 s smoothed share
    within 12 s before and after reaches > 0.45 (music on both sides)."""
    s3 = smooth(LOW, 3)
    s16 = smooth(LOW, 16)
    n = len(LOW)
    i0, i1 = int((a + 5) / HOP), int((b - 5) / HOP)
    hits = []
    for i in range(max(i0, 0), min(i1, n)):
        if s3[i] >= 0.25:
            continue
        L = s16[max(0, i - 24):max(0, i - 4)]
        R = s16[min(n, i + 4):min(n, i + 24)]
        if len(L) and len(R) and np.percentile(L, 75) > 0.45 and np.percentile(R, 75) > 0.45:
            hits.append(i)
    runs = []
    for i in hits:
        if runs and (i - runs[-1][1]) * HOP <= 5:
            runs[-1][1] = i + 1
        else:
            runs.append([i, i + 1])
    out = []
    for i, j in runs:
        if not 3 <= (j - i) * HOP <= 45:      # core at least 3 s; widened below
            continue
        # widen to the shoulders where the short-smoothed bass share stays below 0.35
        while i > i0 and s3[i - 1] < 0.35 and (j - i) * HOP < 45:
            i -= 1
        while j < i1 and s3[j] < 0.35 and (j - i) * HOP < 45:
            j += 1
        if (j - i) * HOP >= 6:
            out.append((round(i * HOP, 1), round(j * HOP, 1)))
    return out


def crop_vad_at(pr, v, x, y):
    """VAD speech fraction: from a remote crop when the audio is remote, else from the full-show VAD."""
    rc = getattr(pr, "remote", None) if pr is not None else None
    if rc is not None and not getattr(pr, "local", False):
        try:
            cx, sr = rc.read(x, y)
            return finder_remote.vad_fraction(cx, sr)
        except Exception:
            pass
    return vad_at(v, x, y)


def probe_bounds(pr, a, b, landmarks, tpl, name):
    if pr is None or not pr.available:
        return
    songs = tpl.get("songs", [])
    for (x, y) in ((max(0, a - 20), a + 10), (max(0, b - 10), b + 20)):
        items = pr.probe(x, y, vad=False)
        for it in items or []:
            ratio, s, fp = match_song(it["t"], songs)
            if s is not None and ratio >= 0.7:
                landmarks.append(dict(song=s.get("romaji") or s.get("ja"), time=it["s"], evidence=it["t"],
                                      match=round(ratio, 2), near=name))


def tail_fix(slots, bounds, segs, m, r, dur):
    """Outro: keep an optional outro only when it is talk-like; otherwise extend end_greetings to the end."""
    outro = [s for s in segs if s["type"] == "outro"]
    eg = [s for s in segs if s["type"] == "end_greetings"]
    for o in outro:
        if span_music(m, o["start"], o["end"]) > 0.5:
            segs.remove(o)


def base_scan(sfdir: Path, audio: Path, log=print):
    p = sfdir / "finder_basescan.json"
    if p.exists():
        return json.loads(p.read_text())
    if audio is None or not audio.exists() or audio.stat().st_size < 1000:
        for alt in ("basescan.json", "scan_base.json"):
            if (sfdir / alt).exists():
                return json.loads((sfdir / alt).read_text())
        return None
    from faster_whisper import WhisperModel
    log("quiet fallback: whole-show faster-whisper base scan (CPU int8)")
    mdl = WhisperModel("base", device="cpu", compute_type="int8", cpu_threads=6)
    it, _ = mdl.transcribe(str(audio), language="ja", beam_size=1, vad_filter=True,
                           vad_parameters={"min_silence_duration_ms": 500}, condition_on_previous_text=False)
    out = [{"s": round(s.start, 2), "e": round(s.end, 2), "t": s.text.strip()} for s in it]
    p.write_text(json.dumps(out, ensure_ascii=False))
    return out


def scan_music_score(scan, n, m_energy):
    """Songs = long / collapsed / repetitive base segments; talk = dense short segments."""
    song = np.zeros(n)
    for s in scan:
        L = s["e"] - s["s"]
        t = norm(s.get("t"))
        rep = len(t) >= 6 and len(set(t)) <= max(2, len(t) // 4)
        if L >= 12 or rep:
            song[int(s["s"] / HOP):int(s["e"] / HOP) + 1] = 1
    sc = smooth(song, 60)
    return 0.5 * m_energy + 0.5 * np.clip(sc * 2, 0, 1)


# ---------------------------------------------------------------- grading
def load_grade(p: Path):
    d = json.loads(Path(p).read_text(encoding="utf-8"))
    if isinstance(d, dict):
        if "segments_user_labels" in d:
            d = [[k, a, b] for k, (a, b) in d["segments_user_labels"].items()]
        elif "grade_anchor_show" in d and isinstance(d["grade_anchor_show"], dict):
            d = [[k, a, b] for k, (a, b) in d["grade_anchor_show"]["segments_user_labels"].items()]
        elif "translate" in d:
            d = d["translate"]
        elif "segments" in d:
            d = [[s.get("name") or s["type"], s["start"], s["end"]] for s in d["segments"] if s.get("translate", True)]
    if d and isinstance(d[0], dict):   # e.g. otonoha candidates_blind.json: [{id,start,end,kind}]
        d = [[x.get("name") or x.get("id") or x.get("type"), x["start"], x["end"]] for x in d
             if x.get("translate", x.get("kind", "talk") == "talk")]
    return [(str(x[0]), float(x[1]), float(x[2])) for x in d]


def iou(a, b, c, d):
    i = overlaps(a, b, c, d)
    u = max(b, d) - min(a, c)
    return i / u if u > 0 else 0.0


def grade(cands, grade_segs, skip_segs=()):
    ct = [(s.get("name") or s["type"], s["start"], s["end"]) for s in cands if s.get("translate", True)]
    # unions of consecutive translate candidates (paired MCs / photo+intro may be split or merged)
    unions = list(ct)
    for i in range(len(ct)):
        for j in range(i + 1, min(i + 3, len(ct))):
            unions.append(("+".join(c[0] for c in ct[i:j + 1]), ct[i][1], ct[j][2]))
    rows = []
    for n, a, b in grade_segs:
        best = max(((iou(a, b, c, d), m, c, d) for m, c, d in unions), default=(0.0, None, 0, 0))
        rows.append(dict(grade=n, start=a, end=b, best=best[1], cand_start=best[2], cand_end=best[3],
                         iou=round(best[0], 3), d_start=round(best[2] - a, 1), d_end=round(best[3] - b, 1),
                         matched=best[0] >= 0.3))
    fps = []
    for m, c, d in ct:
        best = max((iou(c, d, a, b) for _, a, b in grade_segs), default=0.0)
        cover = sum(overlaps(c, d, a, b) for _, a, b in grade_segs) / max(d - c, 1e-6)
        if best < 0.3 and cover < 0.5:
            fps.append(dict(cand=m, start=c, end=d, best_iou=round(best, 3)))
    skip_bad = []
    for s in cands:
        if s.get("translate", True):
            continue
    for m, c, d in ct:
        for sn, sa, sb in skip_segs:
            if overlaps(c, d, sa, sb) > 30:
                skip_bad.append(dict(cand=m, skip=sn, overlap=round(overlaps(c, d, sa, sb), 1)))
    matched = [x for x in rows if x["matched"]]
    return dict(n_grade=len(rows), n_cand=len(ct), mean_iou=round(float(np.mean([x["iou"] for x in rows])), 3) if rows else 0.0,
                mean_iou_matched=round(float(np.mean([x["iou"] for x in matched])), 3) if matched else 0.0,
                misses=[x["grade"] for x in rows if not x["matched"]],
                short_misses=[x["grade"] for x in rows if not x["matched"] and x["end"] - x["start"] < 30],
                false_positives=fps, skip_overlaps=skip_bad, rows=rows,
                cand_minutes=round(sum(d - c for _, c, d in ct) / 60, 1),
                grade_minutes=round(sum(b - a for _, a, b in grade_segs) / 60, 1))


def write_report(path_json: Path, path_md: Path, res, cand_file, grade_file):
    path_json.write_text(json.dumps(res, ensure_ascii=False, indent=1))
    L = [f"# Grade: {cand_file.name} vs {grade_file}", "",
         f"- grade segments: {res['n_grade']}, candidate translate segments: {res['n_cand']}",
         f"- mean IoU: {res['mean_iou']} (matched only: {res['mean_iou_matched']})",
         f"- misses: {', '.join(res['misses']) or 'none'} (short < 30 s: {', '.join(res['short_misses']) or 'none'})",
         f"- false positives: {', '.join(f['cand'] for f in res['false_positives']) or 'none'}",
         f"- skip overlaps > 30 s: {len(res['skip_overlaps'])}",
         f"- minutes: candidates {res['cand_minutes']} vs grade {res['grade_minutes']}", "",
         "| grade | grade span | best candidate | cand span | IoU | Δstart | Δend |", "|---|---|---|---|---|---|---|"]
    for x in res["rows"]:
        L.append(f"| {x['grade']} | {hms(x['start'])}-{hms(x['end'])} | {x['best']} | {hms(x['cand_start'])}-{hms(x['cand_end'])} | {x['iou']} | {x['d_start']} | {x['d_end']} |")
    path_md.write_text("\n".join(L) + "\n")


# ---------------------------------------------------------------- CLI
def summary(cands, info):
    au = info.get("audio") or {}
    if au:
        print(f"audio: {'local' if au['local'] else ('remote ' + au['remote']) if au['remote'] else 'none (cached features)'}; "
              f"VAD: {au['vad']}; probes: {au['probes']} ({au['probe_calls']} new crops)"
              + (f"; remote slices fetched {au['remote_slices']}" if au["remote"] else ""))
    print(f"features: {info['features']}; low-band contrast IQR {info['contrast']['iqr']}"
          + ("; quiet-acoustic fallback used" if info["quiet"] else "") + f"; probe audio {info['probe_seconds']} s")
    print(f"{'slot':16s} {'type':16s} {'start':>8s} {'end':>8s} {'dur':>6s} conf transl")
    tot = 0.0
    cnt = 0
    for s in cands["segments"]:
        d = s["end"] - s["start"]
        if s["translate"]:
            tot += d
            cnt += 1
        print(f"{(s.get('name') or '')[:16]:16s} {s['type'][:16]:16s} {hms(s['start']):>8s} {hms(s['end']):>8s} {d:6.0f} {s['confidence']:4s} {'yes' if s['translate'] else 'skip'}")
    print(f"translate segments: {cnt}, {tot:.0f} s ({tot / 60:.1f} min)")
    for x in cands["limitations"]:
        print("limitation:", x)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="subs find-segments", description="Blind talk-segment finder: stage template + energy + short VAD + sparse base probes.")
    ap.add_argument("--workdir", default=".")
    ap.add_argument("--template", help="stage template JSON (default: subs.json stage_template)")
    ap.add_argument("--audio", help="audio file (default: subs.json audio, else original.wav)")
    ap.add_argument("--quiet-fallback", choices=["auto", "on", "off"], default="auto")
    ap.add_argument("--no-probes", action="store_true", help="skip sparse base lyric/boundary probes")
    ap.add_argument("--write", action="store_true", help="also write segments_def.json (translate segments) ")
    ap.add_argument("--force", action="store_true", help="with --write, overwrite an existing segments_def.json")
    ap.add_argument("--grade", help="human grade key (segments_def list, candidates JSON, or template grade_anchor_show); scored after the blind write")
    ap.add_argument("--candidates", help="score this candidates file instead of running the finder")
    ap.add_argument("--remote", help="relative media path on the user's PC (restricted SSH); crops are fetched with audio-flac-slice when the workdir has no audio (default: subs.json remote_media)")
    ap.add_argument("--cue-refine", choices=["auto", "on", "off"], default="auto",
                    help="transcript-cue refinement: auto = only on the quiet-acoustic fallback (default), on = also on sparse-probe shows, off = never")
    ap.add_argument("--allow-missing-audio", action="store_true", help="run from cached features even if VAD/probes cannot run (prints a loud LIMITATION)")
    a = ap.parse_args(argv)
    w = Path(a.workdir).resolve()
    sfdir = w / "segment_finder"
    cfg = json.loads((w / "subs.json").read_text()) if (w / "subs.json").exists() else {}
    if a.candidates:
        cp = Path(a.candidates)
    else:
        tp = a.template or cfg.get("stage_template")
        if tp and not Path(tp).exists():
            for c in (TEMPLATE_DIR / Path(tp).name, TEMPLATE_DIR / (Path(tp).name + ".json")):
                if c.exists():
                    tp = c
                    break
        tpl = load_template(Path(tp)) if tp else None
        if tp is None:
            print("note: no stage template (subs.json stage_template / --template); energy discovery only")
        audio = Path(a.audio) if a.audio else w / cfg.get("audio", "original.wav")
        if not audio.is_absolute():
            audio = w / audio
        local = audio.exists() and audio.stat().st_size > 1000
        remote = None
        rel = a.remote or cfg.get("remote_media")
        if not local and rel:
            try:
                remote = finder_remote.RemoteCrops(rel, sfdir / "remote_crops")
            except finder_remote.RemoteError as e:
                print(f"LIMITATION: {e}")
                raise SystemExit(2)
        missing = []
        if not local and remote is None:
            if a.no_probes or not (sfdir / "finder_probes.json").exists():
                missing.append("probes")
            if not any((sfdir / f).exists() for f in ("vad_1s.json", "vad_10s.json")):
                missing.append("VAD")
        if not local and remote is None and not a.no_probes and (sfdir / "finder_probes.json").exists():
            print("LIMITATION: no audio on disk; probes can only reuse cached finder_probes.json, new probe crops are skipped")
        if missing and not a.allow_missing_audio:
            print(f"LIMITATION: no audio ({audio}) and no --remote source: {' and '.join(missing)} cannot run. "
                  "Refusing to write a map without them; pass --remote <relative-path> or --allow-missing-audio.")
            raise SystemExit(3)
        if missing:
            print(f"LIMITATION: running WITHOUT {' and '.join(missing)} (--allow-missing-audio): cached features only")
        if remote is not None:
            print(f"remote audio: {remote.rel} (crops via audio-flac-slice, cached in segment_finder/remote_crops/)")
        sfdir.mkdir(parents=True, exist_ok=True)
        try:
            cands, landmarks, info = find(w, tpl, audio, probes=not a.no_probes, quiet=a.quiet_fallback, remote=remote, cues_mode=a.cue_refine)
        except finder_remote.RemoteError as e:
            print(f"LIMITATION: remote audio failed: {e}")
            raise SystemExit(2)
        au = info["audio"]
        cands["audio"] = au
        if au["probes"] != "ran" or au["vad"] == "none":
            print(f"LIMITATION: VAD {au['vad']}; probes {au['probes']}")
        ver = next_version(sfdir)
        cp = sfdir / f"candidates_v{ver}.json"
        cp.write_text(json.dumps(cands, ensure_ascii=False, indent=1))
        if landmarks:
            (sfdir / "song_landmarks.json").write_text(json.dumps(landmarks, ensure_ascii=False, indent=1))
        print(f"wrote {cp}")
        summary(cands, info)
        for c in info.get("cue_changes", []):
            print("  cue:", c)
        prop = [[s.get("name") or s["type"], s["start"], s["end"]] for s in cands["segments"] if s["translate"]]
        if a.write:
            sd = w / "segments_def.json"
            if sd.exists() and not a.force:
                print(f"not writing {sd}: exists (use --force)")
            else:
                sd.write_text(json.dumps(prop, ensure_ascii=False, indent=1))
                print(f"wrote {sd}")
        else:
            print("proposed segments_def:", json.dumps(prop, ensure_ascii=False))
    if a.grade:
        cands = json.loads(cp.read_text())
        if isinstance(cands, list):
            cands = {"segments": [dict(x, name=x.get("name") or x.get("id"), type=x.get("type", "talk"),
                                       translate=x.get("translate", x.get("kind", "talk") == "talk")) for x in cands]}
        g = load_grade(Path(a.grade))
        skips = []
        res = grade(cands["segments"], g, skips)
        tag = cp.stem.replace("candidates_", "")
        write_report(sfdir / f"score_vs_grade_{tag}.json", sfdir / f"REPORT_{tag}.md", res, cp, a.grade)
        print(f"grade: mean IoU {res['mean_iou']} over {res['n_grade']} grade segments; misses {res['misses']}; "
              f"false positives {[f['cand'] for f in res['false_positives']]}; wrote score_vs_grade_{tag}.json + REPORT_{tag}.md")


def photo_split(r, a, b):
    """Split photo/intro at the end of the last sustained quiet stretch (>= 8 s below -45 dB, <= 90 s)
    in the first 4 minutes of the opening talk, if a stretch starts within 150 s of the talk start."""
    i0, i1 = int(a / HOP), int(min(b, a + 240) / HOP)
    q = smooth(r[i0:i1], 5) < -45
    i, found, seen = 0, None, False
    while i < len(q):
        if q[i]:
            j = i
            while j < len(q) and q[j]:
                j += 1
            if (j - i) * HOP >= 8 and (j - i) * HOP <= 90:
                if i * HOP <= 150:
                    seen = True
                if seen:
                    found = round(a + j * HOP, 1)
            i = j
        else:
            i += 1
    return found


def tail_rebuild(slots, bounds, segs, m, r, dur):
    """After the finale: split the tail into talk islands. The last island is the outro when it is
    separated from the earlier tail talk (or short); a single long island running to the end is
    end_greetings (skip). Earlier islands are kept as translate 'close' (low confidence)."""
    fi = None
    for k, t in enumerate(slots):
        if t["type"] == "song_block":
            fi = k
    if fi is None or fi + 1 >= len(slots):
        return
    start = bounds[fi][1]
    segs[:] = [s for s in segs if not (s["start"] >= start - 1 and s["type"] in ("end_greetings", "outro"))]
    lab = smooth((m < 0.5).astype(float), 9) > 0.5
    isl = []
    i = int(start / HOP)
    n = len(lab)
    while i < n:
        if lab[i]:
            j = i
            while j < n and lab[j]:
                j += 1
            if (j - i) * HOP >= 15:
                isl.append([i * HOP, min(j * HOP, dur)])
            i = j
        else:
            i += 1
    # merge islands separated by < 45 s (short BGM stings inside the closing talk)
    merged = []
    for x in isl:
        if merged and x[0] - merged[-1][1] < 20:
            merged[-1][1] = x[1]
        else:
            merged.append(x)
    isl = merged
    if not isl:
        return
    last = isl[-1]
    reaches_end = dur - last[1] < 25
    for x in isl[:-1]:
        segs.append(dict(name="close", type="talk", start=round(x[0], 1), end=round(x[1], 1), confidence="low",
                         translate=True, note="talk after the finale, before the end greetings/outro; check if it is greeting-only"))
    L = last[1] - last[0]
    if len(isl) == 1 and reaches_end and L > 150:
        segs.append(dict(name="end_greetings", type="end_greetings", start=round(last[0], 1), end=round(dur, 1),
                         confidence="med", translate=False, note="tail talk runs to the end: end greetings; endscan checks deviant speech"))
    else:
        if len(isl) == 1 and not reaches_end:
            pass
        segs.append(dict(name="outro", type="outro", start=round(last[0], 1), end=round(last[1] if not reaches_end else dur, 1),
                         confidence="med", translate=True, note="closing talk at the end of the show"))
        if not reaches_end and dur - last[1] > 20:
            pass


GREET = re.compile(r"ありがとう|お見送り|ご来場|案内があるまで")
SENDOFF = re.compile(r"お見送り|ご来場")
OUTRO_CUE = re.compile(r"終わりました|次回|次の公演|次の子|またお会い")


def tail_probe(slots, bounds, segs, pr, dur):
    """Probe the talk after the finale in ~30 s windows. Greeting-round islands become
    end_greetings (skip); an outro cue (show-over / next-show announcement) marks the outro."""
    if pr is None or not pr.available:
        return
    fi = max((k for k, t in enumerate(slots) if t["type"] == "song_block"), default=None)
    if fi is None:
        return
    start = bounds[fi][1]
    tail = [s for s in segs if s["start"] >= start - 1 and (s["name"] in ("close", "outro") or s["type"] in ("outro", "end_greetings"))]
    if not tail:
        return
    wins = []
    t = start
    while t < dur - 5 and len(wins) < 16:
        e = min(dur, t + 30)
        items = pr.probe(t, e, vad=False) or []
        txt = "".join(norm(i["t"]) for i in items)
        wins.append(dict(a=t, b=e, greet=len(GREET.findall(txt)), outro=len(OUTRO_CUE.findall(txt)),
                         conv=conversational(items), chars=speech_chars(items), text=txt[:80]))
        t = e
    for s in tail:
        ws = [w for w in wins if w["b"] > s["start"] and w["a"] < s["end"]]
        g = sum(w["greet"] for w in ws)
        o = sum(w["outro"] for w in ws)
        s["note"] += f"; tail probe: greeting hits {g}, outro cues {o}"
        lyr = sum(w["chars"] for w in ws) >= 20 and sum(w["conv"] for w in ws) == 0
        if s["name"] == "close" and ((g >= 2 and g > o) or lyr):
            if lyr:
                s["note"] += "; tail probe reads as song (finale lyrics)"
            s.update(name="end_greetings", type="end_greetings", translate=False, confidence="med")
    cue = next((w for w in wins if w["outro"] > 0), None)
    sendoff = next((w for w in wins if SENDOFF.search(w["text"])), None)
    if cue is None and sendoff is not None:
        # send-off announcement heard, but no outro cue anywhere after the finale (e.g. 261229):
        # the whole tail is the end-greeting span, skipped; endscan checks deviant speech
        tail_now = [s for s in segs if s["start"] >= start - 1 and (s["name"] in ("close", "outro") or s["type"] in ("outro", "end_greetings"))]
        if tail_now:
            a0 = min(s["start"] for s in tail_now)
            segs[:] = [s for s in segs if s not in tail_now]
            segs.append(dict(name="end_greetings", type="end_greetings", start=round(a0, 1), end=round(dur, 1),
                             confidence="med", translate=False,
                             note=f"send-off announcement at {hms(sendoff['a'])} and no outro cue after the finale: end greetings (skip)"))
        return
    if cue is None:
        return
    outro = [s for s in tail if s["type"] == "outro"]
    if not outro or cue["a"] >= outro[0]["start"] - 5:
        return
    o = outro[0]
    new_start = cue["a"]
    for s in list(segs):
        if s is o or s["start"] < start - 1 or s["end"] <= new_start or s["start"] >= o["start"]:
            continue
        if s["start"] >= new_start - 5:
            segs.remove(s)
        else:
            s["end"] = round(new_start, 1)
    o["start"] = round(new_start, 1)
    o["note"] += f"; outro cue heard at {hms(cue['a'])}"
