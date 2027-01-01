#!/usr/bin/env python3
"""Localized E17 rescoring of overlap flags whose cue window changed in a remap.

Run with /workspace/work/.venv_osd/bin/python (pyannote segmentation-3.0). Same method as the
261228/261229 remap_v01_work/check_overlaps_v01.py scripts:
- rebuild the show timeline in memory from original.wav or segments/*/original.wav at their offsets;
- run the OSD model only on the windows that touch the target cues, their old windows (controls)
  and added cues;
- controls: the old windows must reproduce the saved Pass D overlap_flags.tsv scores;
- rank = fused percentile of overlap integral + voice instability over all cues; cues whose window
  did not change keep their saved Pass D scores; a flag is weak if it is no longer in the top 25.
Writes overlap_check_<to>.json in the work dir. No temporary audio files.
"""
import csv, json, os, sys
from pathlib import Path

sys.dont_write_bytecode = True
os.environ.setdefault("HF_HUB_OFFLINE", "1")
import numpy as np
import soundfile as sf

sys.path.insert(0, "/workspace/work/diarization_lab/E17_overlap_detect")
import overlap_flag as E  # noqa: E402

SR = E.SR


def rd(p):
    return list(csv.DictReader(open(p, encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE))


def align_base_to_pre(base_rows, pre):
    """Map base cue index -> pre-diar cue index by nearest start among overlapping cues."""
    out = {}
    starts = np.array([c["start"] for c in pre])
    for i, (s, e) in enumerate(base_rows):
        k = int(np.argmin(np.abs(starts - s)))
        best, bd = None, 1e9
        for kk in range(max(0, k - 5), min(len(pre), k + 6)):
            c = pre[kk]
            if min(e, c["end"]) - max(s, c["start"]) > 0 or abs(c["start"] - s) < 0.05:
                d = abs(c["start"] - s)
                if d < bd:
                    best, bd = kk, d
        if best is not None:
            out[i] = best
    return out


def main(job_path):
    J = json.loads(Path(job_path).read_text())
    work = Path(J["work"])
    to = J["to"]
    pieces = J["pieces"]
    # timeline
    ends = []
    infos = []
    for p in pieces:
        i = sf.info(p["path"])
        infos.append(i)
        ends.append(int(round(p["offset"] * SR)) + i.frames)
    total = max(ends)
    if len(pieces) == 1 and pieces[0]["whole"]:
        wav, sr = sf.read(pieces[0]["path"], dtype="float32")
        assert sr == SR
    else:
        wav = np.zeros(total, np.float32)
        for p in pieces:
            w, sr = sf.read(p["path"], dtype="float32")
            assert sr == SR
            if w.ndim > 1:
                w = w.mean(1)
            o = int(round(p["offset"] * SR))
            wav[o:o + len(w)] = w
    dur = len(wav) / SR

    def covered(s, e):
        for p, i in zip(pieces, infos):
            if p["whole"]:
                return True
            a = p["offset"]
            if s >= a - 1e-6 and e <= a + i.frames / SR + 1e-6:
                return True
        return False

    pre = E.load_cues(Path(J["pre_cues"]))
    saved = rd(J["flags"])
    assert len(saved) == len(pre), (len(saved), len(pre))
    base_rows = [tuple(x) for x in J["base_rows"]]
    if J["base"] == "passd" and len(base_rows) == len(pre):
        b2p = {i: i for i in range(len(pre))}
    else:
        b2p = align_base_to_pre(base_rows, pre)

    details = J["details"]
    targets = J["targets"]
    allc = []
    tgt_pos = {}
    for t in targets:
        d = details[t["j"]]
        tgt_pos[t["key"]] = len(allc)
        allc.append(dict(start=d["start"], end=d["end"], cue_idx=len(allc)))
    ctrl_pos = {}
    for t in targets:
        pi = b2p.get(t["old_idx"])
        if pi is None:
            continue
        ctrl_pos[t["key"]] = (len(allc), pi)
        allc.append(dict(start=pre[pi]["start"], end=pre[pi]["end"], cue_idx=len(allc)))
    added_pos = {}
    for d in details:
        if not d["old_idx"]:
            added_pos[d["j"]] = len(allc)
            allc.append(dict(start=d["start"], end=d["end"], cue_idx=len(allc)))

    import torch
    from pyannote.audio import Model
    torch.set_num_threads(4)
    tok = os.environ.get("HF_TOKEN") or open(E.DEFAULT_TOKEN).read().strip()
    model = Model.from_pretrained("pyannote/segmentation-3.0", token=tok)
    del tok
    model.eval()
    n = int(E.OSD_WIN * SR)
    with torch.no_grad():
        nfr = model(torch.zeros(1, 1, n)).shape[1]
    fstep = E.OSD_WIN / nfr
    starts = list(np.arange(0, max(dur - E.OSD_WIN, 0) + 1e-6, E.OSD_STEP))
    if dur - E.OSD_WIN > 0 and starts[-1] < dur - E.OSD_WIN - 1e-3:
        starts.append(dur - E.OSD_WIN)
    T = int(np.ceil(dur / fstep)) + nfr
    acc = np.zeros((T, 2), np.float32)
    cnt = np.zeros(T, np.float32)
    need = []
    for s in starts:
        f0 = int(round(s / fstep))
        for c in allc:
            a = max(0, int(c["start"] / fstep))
            b = int(c["end"] / fstep) + 1
            if f0 < b and f0 + nfr > a:
                need.append(s)
                break
    with torch.no_grad():
        for i in range(0, len(need), 16):
            batch = need[i:i + 16]
            xs = []
            for s in batch:
                x = wav[int(s * SR):int(s * SR) + n]
                if len(x) < n:
                    x = np.pad(x, (0, n - len(x)))
                xs.append(x)
            pp = torch.softmax(model(torch.from_numpy(np.stack(xs))[:, None]), -1).numpy()
            for s, p in zip(batch, pp):
                f0 = int(round(s / fstep))
                acc[f0:f0 + nfr] += np.stack([1 - p[:, 0], p[:, 4:7].sum(1)], 1)
                cnt[f0:f0 + nfr] += 1
    ok = cnt > 0
    acc[ok] /= cnt[ok, None]
    ov = acc[:int(np.ceil(dur / fstep)), 1]
    fp, _ = E.instability(wav, allc, E.DEFAULT_MODEL, 4)
    res = []
    for c in allc:
        sl = E.slice_frames(ov, fstep, c["start"], c["end"])
        sp = [x for x in (E.spans_from(sl, fstep, t0=c["start"]) if len(sl) else []) if x[1] - x[0] >= .15]
        res.append(dict(start=E.fmt(c["start"]), end=E.fmt(c["end"]), ov_int=round(float(sl.sum() * fstep), 4),
                        inst=None if fp.get(c["cue_idx"]) is None else round(float(fp[c["cue_idx"]]), 6),
                        spans=";".join(f"{E.fmt(a)}-{E.fmt(b)}" for a, b, _ in sp)))

    controls = []
    for key, (pos, pi) in ctrl_pos.items():
        r = res[pos]
        sv = saved[pi]
        good = (abs(float(sv["overlap_integral"]) - r["ov_int"]) < .002
                and ((sv["instability"] == "") == (r["inst"] is None))
                and (sv["instability"] == "" or abs(float(sv["instability"]) - r["inst"]) < .002))
        controls.append(dict(key=key, saved_ov=sv["overlap_integral"], saved_inst=sv["instability"], local=r,
                             ok=bool(good), audio_covered=covered(pre[pi]["start"] - E.OSD_WIN, pre[pi]["end"] + E.OSD_WIN)))

    pop = []
    for d in details:
        if d["old_idx"] and d["old_idx"][0] in b2p:
            o = saved[b2p[d["old_idx"][0]]]
            pop.append([float(o["overlap_integral"]), float(o["instability"]) if o["instability"] else 0.0])
        elif d["j"] in added_pos:
            r = res[added_pos[d["j"]]]
            pop.append([r["ov_int"], r["inst"] or 0.0])
        else:
            pop.append([0.0, 0.0])
    for t in targets:
        r = res[tgt_pos[t["key"]]]
        pop[t["j"]] = [r["ov_int"], r["inst"] or 0.0]
    fused = E.percentiles(np.array([x[0] for x in pop])) + E.percentiles(np.array([x[1] for x in pop]))
    order = np.argsort(-fused, kind="mergesort")
    N = len(pop)
    ranks = np.empty(N)
    for rk, i in enumerate(order):
        ranks[i] = 100 * (N - 1 - rk) / max(1, N - 1)
    flags = {}
    for t in targets:
        r = dict(res[tgt_pos[t["key"]]])
        j = t["j"]
        pos = int(np.where(order == j)[0][0])
        r["fused_rank_pct"] = float(f"{ranks[j]:.1f}")
        r["weak"] = bool(pos >= 25)
        r["position"] = pos + 1
        r["n"] = N
        flags[t["key"]] = r
    bad = [c for c in controls if not c["ok"] and c["audio_covered"]]
    out = dict(method="Localized E17 on changed flagged cues; other cues use saved Pass D scores for ranking only.",
               flags=flags, controls=controls, control_mismatch=len(bad), osd_windows=len(need))
    if bad:
        out["skipped"] = "controls did not reproduce saved E17 scores"
        out["flags"] = {}
    (work / f"overlap_check_{to}.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(dict(flags=flags, controls=len(controls), control_mismatch=len(bad)), indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
