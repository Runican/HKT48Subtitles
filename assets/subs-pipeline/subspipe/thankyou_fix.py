"""thankyou-fix: Method C (dns64 speech denoiser + Silero VAD + C_gated_0.5).

Fixes applause-pinned "Thank you" / ありがとう onset_gate STUBs on pre-review builds,
and flags zero-speech applause hallucinations for ear-check/deletion.

Verified blind-tested rule (C_gated_0.5):
  - Candidate window: [max(0, start - 0.5 s), min(next_cue_start, end + 6.5 s)] from show wav (16 kHz mono)
  - Denoise with Facebook dns64 (loaded once per run), then run Silero VAD
    (threshold=0.5, min_speech_duration_ms=150, min_silence_duration_ms=200).
  - If n_vad_den == 0: do NOT move; log as FLAG_ZERO_SPEECH.
  - If orig_vad_overlap < 0.20 AND first denoised speech island starts >= start + 0.50 s
    (and < next_cue_start - 0.10 s): move cue forward to the denoised speech island.
"""
from __future__ import annotations
import argparse, json, os, re, sys, tempfile, time
from pathlib import Path
from .common import Show, script, run, tm, fmt

THANKYOU_EN_RE = re.compile(r"\bthank\s+you\b|\bthanks\b", re.I)
ARIGATO_RE = re.compile(r"ありがと|有難")


def is_thankyou_cue(text: str, word: str = "") -> bool:
    return bool(THANKYOU_EN_RE.search(text or "") or ARIGATO_RE.search(text or "") or ARIGATO_RE.search(word or ""))


def _interval_overlap(a0: float, a1: float, b0: float, b1: float) -> float:
    return max(0.0, min(a1, b1) - max(a0, b0))


def _load_slice_16k(sf_obj, start_s: float, end_s: float):
    import numpy as np
    sr = sf_obj.samplerate
    i0 = max(0, int(round(start_s * sr)))
    i1 = min(len(sf_obj), int(round(end_s * sr)))
    if i1 <= i0:
        return np.zeros(0, dtype=np.float32)
    sf_obj.seek(i0)
    data = sf_obj.read(i1 - i0, dtype="float32", always_2d=False)
    if data.ndim > 1:
        data = data.mean(axis=1).astype(np.float32)
    if sr != 16000 and len(data) > 0:
        from scipy.signal import resample_poly
        from math import gcd
        g = gcd(16000, sr)
        data = resample_poly(data, 16000 // g, sr // g).astype(np.float32)
    return data


def _parse_dialogues(lines: list[str]) -> list[dict]:
    cues = []
    for idx, ln in enumerate(lines):
        if not ln.startswith("Dialogue:"):
            continue
        p = ln.split(",", 9)
        if len(p) < 10:
            continue
        layer = int(p[0].split(":", 1)[1].strip())
        cues.append({
            "line_idx": idx,
            "line_no": idx + 1,
            "layer": layer,
            "start": tm(p[1]),
            "end": tm(p[2]),
            "speaker": p[4],
            "text": p[9],
            "parts": p,
        })
    return cues


def _attach_next_starts(cues: list[dict], audio_dur: float) -> None:
    by_layer: dict[int, list[dict]] = {}
    for c in cues:
        by_layer.setdefault(c["layer"], []).append(c)
    for grp in by_layer.values():
        grp.sort(key=lambda x: (x["start"], x["end"], x["line_idx"]))
        for i, c in enumerate(grp):
            c["next_start"] = grp[i + 1]["start"] if i + 1 < len(grp) else audio_dur


def _get_stub_flags(sh: Show, ass_path: Path, onset_json: Path | None) -> list[dict]:
    if onset_json and onset_json.exists():
        return json.loads(onset_json.read_text(encoding="utf-8"))
    og = script("onset_gate.py")
    fd, tmp = tempfile.mkstemp(prefix="onset_tyfix_", suffix=".json")
    os.close(fd)
    try:
        run([sys.executable, og, ass_path, *sh.asr_args(), "--json", tmp],
            cwd=sh.w, out=None, check=False)
        return json.loads(Path(tmp).read_text(encoding="utf-8"))
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def _select_candidates(
    sh: Show,
    ass_path: Path,
    cues: list[dict],
    onset_json: Path | None,
    all_thankyou: bool,
) -> list[dict]:
    if all_thankyou:
        return [
            c for c in cues
            if c["layer"] == 0
            and is_thankyou_cue(c["text"])
            and 0.05 <= (c["end"] - c["start"]) <= 4.5
        ]
    flags = _get_stub_flags(sh, ass_path, onset_json)
    by_line = {c["line_no"]: c for c in cues}
    selected = []
    seen_idx = set()
    for f in flags:
        if f.get("why") != "STUB":
            continue
        if not is_thankyou_cue(f.get("text", ""), f.get("word", "")):
            continue
        c = by_line.get(f.get("line"))
        if c is None or abs(c["start"] - tm(f["start"])) > 0.06 or c["text"] != f.get("text", ""):
            # fallback match by start + text
            fs = tm(f["start"])
            ft = f.get("text", "")
            matches = [x for x in cues if abs(x["start"] - fs) <= 0.06 and x["text"] == ft]
            c = matches[0] if matches else None
        if c is not None and c["line_idx"] not in seen_idx:
            seen_idx.add(c["line_idx"])
            selected.append(c)
    selected.sort(key=lambda x: x["start"])
    return selected


def run_thankyou_fix(
    sh: Show,
    ver: str,
    ass_path: Path,
    *,
    onset_json: Path | None = None,
    out_ass: Path | None = None,
    out_log: Path | None = None,
    all_thankyou: bool = False,
    dry_run: bool = False,
    min_shift: float = 0.50,
    max_orig_overlap: float = 0.20,
    lookahead: float = 6.5,
    lookback: float = 0.5,
) -> dict:
    t0 = time.time()
    log_path = out_log or (sh.out / "logs" / f"thankyou_fix_{ver}.tsv")
    log_path.parent.mkdir(parents=True, exist_ok=True)

    raw_text = ass_path.read_text(encoding="utf-8-sig")
    lines = raw_text.split("\n")
    cues = _parse_dialogues(lines)

    if not sh.audio.exists():
        raise SystemExit(f"thankyou-fix: audio not found: {sh.audio}")

    import soundfile as sf
    with sf.SoundFile(str(sh.audio)) as sf_obj:
        audio_dur = len(sf_obj) / float(sf_obj.samplerate)
        _attach_next_starts(cues, audio_dur)
        cands = _select_candidates(sh, ass_path, cues, onset_json, all_thankyou)

        header = "status\tline\told_start\tnew_start\tdelta\told_end\tnew_end\torig_vad_overlap\tn_vad_den\tspeaker\ttext\n"
        rows: list[str] = []
        n_moved = 0
        n_zero = 0

        if cands:
            import numpy as np
            import torch
            from denoiser import pretrained
            from faster_whisper.vad import get_speech_timestamps, VadOptions

            torch.set_num_threads(min(8, os.cpu_count() or 4))
            den_model = pretrained.dns64()
            den_model.eval()
            vad_opts = VadOptions(threshold=0.5, min_speech_duration_ms=150, min_silence_duration_ms=200)

            for c in cands:
                orig_s = c["start"]
                orig_e = c["end"]
                orig_dur = max(0.01, orig_e - orig_s)
                next_start = c["next_start"]

                win_start = max(0.0, orig_s - lookback)
                win_end = min(next_start, orig_e + lookahead, audio_dur)
                if win_end <= win_start + 0.10:
                    continue

                raw = _load_slice_16k(sf_obj, win_start, win_end)
                if len(raw) < 1600:
                    continue

                with torch.no_grad():
                    den = den_model(torch.from_numpy(raw)[None, None])[0, 0].numpy()[:len(raw)].astype(np.float32)

                vad_den = get_speech_timestamps(den, vad_opts, sampling_rate=16000)
                islands = [
                    (round(win_start + v["start"] / 16000.0, 3), round(win_start + v["end"] / 16000.0, 3))
                    for v in vad_den
                ]

                ov = sum(_interval_overlap(orig_s, orig_e, a, b) for a, b in islands)
                orig_vad_overlap = round(ov / orig_dur, 3)

                c_found, c_start, c_end = False, None, None
                for a, b in islands:
                    if b > orig_s and a >= orig_s - 0.35:
                        c_found, c_start, c_end = True, a, b
                        break
                if not c_found and islands:
                    for a, b in islands:
                        if b > orig_s:
                            c_found, c_start, c_end = True, a, b
                            break

                clean_text = c["text"].replace("\t", " ").replace("\r", "")
                if len(islands) == 0:
                    n_zero += 1
                    rows.append(
                        f"FLAG_ZERO_SPEECH\t{c['line_no']}\t{fmt(orig_s)}\t{fmt(orig_s)}\t0.00\t"
                        f"{fmt(orig_e)}\t{fmt(orig_e)}\t{orig_vad_overlap:.3f}\t0\t{c['speaker']}\t{clean_text}\n"
                    )
                    continue

                if (
                    orig_vad_overlap < max_orig_overlap
                    and c_found
                    and c_start is not None
                    and c_end is not None
                    and (c_start - orig_s) >= min_shift
                    and c_start < next_start - 0.10
                ):
                    new_start = round(c_start, 2)
                    min_dur = max(orig_dur, len(c["text"].strip()) / 17.0, 0.50)
                    target_end = max(c_end, new_start + min_dur)
                    lim = (next_start - 0.08) if (next_start - 0.08 > new_start + 0.15) else (next_start - 0.01)
                    new_end = round(min(target_end, new_start + 6.5, lim, audio_dur), 2)
                    if new_end > new_start + 0.10 and (new_start - orig_s) >= min_shift:
                        delta = new_start - orig_s
                        p = list(c["parts"])
                        p[1] = fmt(new_start)
                        p[2] = fmt(new_end)
                        lines[c["line_idx"]] = ",".join(p)
                        n_moved += 1
                        rows.append(
                            f"MOVED\t{c['line_no']}\t{fmt(orig_s)}\t{fmt(new_start)}\t+{delta:.2f}\t"
                            f"{fmt(orig_e)}\t{fmt(new_end)}\t{orig_vad_overlap:.3f}\t{len(islands)}\t"
                            f"{c['speaker']}\t{clean_text}\n"
                        )

    log_path.write_text(header + "".join(rows), encoding="utf-8")
    target_ass = out_ass or ass_path
    if not dry_run and (n_moved > 0 or target_ass != ass_path):
        target_ass.write_text("\n".join(lines), encoding="utf-8-sig")

    elapsed = time.time() - t0
    kind = "thank-you cues" if all_thankyou else "STUBs"
    suffix = " (dry-run)" if dry_run else ""
    print(f"thankyou-fix{suffix}: {n_moved} moved, {n_zero} zero-speech flagged (of {len(cands)} {kind}) in {elapsed:.1f}s -> {log_path}")
    return {
        "n_cands": len(cands),
        "n_moved": n_moved,
        "n_zero": n_zero,
        "elapsed": round(elapsed, 2),
        "log_path": str(log_path),
    }


def main(argv=None):
    ap = argparse.ArgumentParser(prog="subs thankyou-fix", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ver", help="version, e.g. v01")
    ap.add_argument("--workdir", default=".")
    ap.add_argument("--out", help="write outputs here instead of the workdir (smoke tests)")
    ap.add_argument("--ass", help="ASS file to fix (default: versions/<ver>.ass)")
    ap.add_argument("--onset-json", help="onset_gate --json report (default: run onset_gate on the ASS)")
    ap.add_argument("--all-thankyou", action="store_true",
                    help="run on all short Thank-you/ありがとう cues instead of onset_gate STUBs only")
    ap.add_argument("--dry-run", action="store_true", help="log candidates/moves without modifying the ASS")
    a = ap.parse_args(argv)
    sh = Show(a.workdir, a.out)
    ass_path = Path(a.ass) if a.ass else sh.ver_in(a.ver)
    if not ass_path.exists():
        raise SystemExit(f"ASS not found: {ass_path}")
    out_ass = (sh.out / "versions" / f"{a.ver}.ass") if (a.out and not a.ass) else ass_path
    onset_json = Path(a.onset_json) if a.onset_json else None
    run_thankyou_fix(
        sh,
        a.ver,
        ass_path,
        onset_json=onset_json,
        out_ass=out_ass,
        all_thankyou=a.all_thankyou,
        dry_run=a.dry_run,
    )


if __name__ == "__main__":
    main()
