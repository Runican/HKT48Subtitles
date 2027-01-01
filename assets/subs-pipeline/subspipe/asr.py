"""asr (Pass B): faster-whisper large-v3 on each talk segment, word timestamps, language=ja.

Full-pass VAD on (min_silence 400 ms), beam 5, no previous-text conditioning, 120 s resumable chunks.
Writes segments/<seg>/asr.json with the engine pinned. Prints 'DONE <seg>' per segment and 'DONE ALL'.
Long job: start it as a background helper / Shell with block_until_ms 0 (no nohup/&), one segment or a
small batch per command. Runs `vmcheck` first and stops if the VM is busy (pause; never downgrade).
The model is fixed to large-v3 on purpose; there is no model flag.
"""
import argparse, json, subprocess, time
from .common import Show, MODEL
from . import vmcheck

CH = 120


def transcribe_items(m, wav, t0=0.0, vad=True):
    kw = dict(language="ja", word_timestamps=True, beam_size=5, condition_on_previous_text=False, vad_filter=vad)
    if vad: kw["vad_parameters"] = dict(min_silence_duration_ms=400)
    it, _ = m.transcribe(str(wav), **kw)
    return [{"start": round(s.start + t0, 3), "end": round(s.end + t0, 3), "speaker": "Generic",
             "text_ja": s.text.strip(), "text_ja_raw": s.text.strip(), "no_speech_prob": round(s.no_speech_prob, 3),
             "avg_logprob": round(s.avg_logprob, 3), "compression_ratio": round(s.compression_ratio, 3),
             "words": [{"start": round(w.start + t0, 3), "end": round(w.end + t0, 3), "word": w.word, "prob": round(w.probability, 3)}
                       for w in (s.words or [])]} for s in it]


def load_model():
    from faster_whisper import WhisperModel
    t = time.time(); m = WhisperModel(MODEL, device="cpu", compute_type="int16", cpu_threads=8)
    print(f"{MODEL} ready in {time.time() - t:.0f}s", flush=True); return m


def main(argv=None):
    ap = argparse.ArgumentParser(prog="subs asr", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workdir", default="."); ap.add_argument("seg", nargs="*", help="only these segments")
    ap.add_argument("--force", action="store_true", help="skip the VM-busy refusal (only if the load is your own)")
    a = ap.parse_args(argv)
    sh = Show(a.workdir); vmcheck.guard(a.force); m = load_model()
    for n, s, e in sh.segments:
        if a.seg and n not in a.seg: continue
        d = sh.w / "segments" / n; (d / "chunks").mkdir(parents=True, exist_ok=True)
        if (d / "asr.json").exists():
            print("skip", n, "(asr.json exists)", flush=True); continue
        wav = d / "original.wav"
        if not wav.exists():
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(s), "-t", str(e - s), "-i", str(sh.audio), str(wav)], check=True)
        json.dump({"offset_sec": s, "dur": e - s, "slug": n}, open(d / "meta.json", "w"))
        out, t, dur = [], 0.0, e - s
        while t < dur - 0.4:
            cj = d / "chunks" / f"{int(t):05d}.json"
            if not cj.exists():
                cw = d / "chunks" / "c.wav"
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-t", str(min(CH, dur - t)), "-i", str(wav), str(cw)], check=True)
                json.dump(transcribe_items(m, cw, t), open(cj, "w"), ensure_ascii=False)
            items = json.load(open(cj)); out.extend(items)
            print(f"  {n} t={t:.0f}/{dur:.0f} n={len(items)}", flush=True); t += CH
        for i, x in enumerate(out): x["id"] = i
        json.dump({"engine": {"name": "faster-whisper", "model": MODEL, "compute_type": "int16", "vad_filter": True,
                              "beam_size": 5, "chunk_sec": CH}, "segments": out},
                  open(d / "asr.json", "w"), ensure_ascii=False, indent=1)
        print(f"DONE {n} {len(out)} segs", flush=True)
    print("DONE ALL", flush=True)
