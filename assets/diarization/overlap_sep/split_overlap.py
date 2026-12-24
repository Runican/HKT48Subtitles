#!/usr/bin/env python3
"""On-demand overlap splitter: MossFormer2_SS_16K separation + ResNet293-LM speaker ID
(+ optional faster-whisper large-v3 JA) for human-confirmed overlap lines.

One file, three stages. Run via run_split.sh (picks the right venv per stage):
  orchestrator (system python3, stdlib only) -> stage 'sep' (.venv_sep) -> stage 'score' (.venv_fbank)
Inputs are only read; nothing outside --out-dir is written.
"""
import argparse, csv, json, os, subprocess, sys

VENV_SEP = os.environ.get("OVS_VENV_SEP", "/workspace/work/_research/overlap_sep/.venv_sep/bin/python")
VENV_SCORE = os.environ.get("OVS_VENV_SCORE", "/workspace/work/diarization_lab/.venv_fbank/bin/python")
CLEARVOICE_DIR = "/workspace/work/_research/overlap_sep/models/clearvoice"
MODELS = "/workspace/work/_research/overlap_sep/models"
ONNX = "/workspace/work/diarization_lab/.cache_models/wespeaker/voxceleb_resnet293_LM.onnx"
DEF_BANK = "/home/box/shared/repos/HKT48Subtitles/assets/diarization/bank/index.json"  # committed bank
BANK_DIRS = ["/home/box/shared/repos/HKT48Subtitles/assets/diarization/bank",  # committed bank first
             "/workspace/work/hkt48_20250304_kiv4_tenshi/diarization/bank_candidate",
             "/workspace/work/hkt48_20250304_kiv4_tenshi/diarization"]
THREADS = os.environ.get("OVS_THREADS", "4")

def ts2s(t):
    t = t.strip()
    if ":" not in t: return float(t)
    p = [float(x) for x in t.split(":")]
    while len(p) < 3: p.insert(0, 0.0)
    return p[0]*3600 + p[1]*60 + p[2]

# ---------------- orchestrator ----------------
def load_roster(arg):
    if not arg: return None
    if os.path.exists(arg):
        d = json.load(open(arg))
        if isinstance(d, dict): d = d.get("roster") or d.get("members") or d.get("cast") or list(d.keys())
        return [x["name"] if isinstance(x, dict) else x for x in d]
    return [x.strip() for x in arg.split(",") if x.strip()]

def orchestrate(a):
    out = os.path.abspath(a.out_dir); os.makedirs(f"{out}/clips", exist_ok=True)
    items = []
    if a.tsv:
        rows = list(csv.DictReader(open(a.tsv, encoding="utf-8"), delimiter="\t"))
        for i, r in enumerate(rows, 1):
            items.append({"id": f"r{i:02d}", "row": i, "start": ts2s(r["cue_start"]), "end": ts2s(r["cue_end"]), "meta": r})
    else:
        items.append({"id": "r01", "row": 1, "start": ts2s(a.start), "end": ts2s(a.end), "meta": {}})
    for it in items:
        s = max(0.0, it["start"] - a.pad); e = it["end"] + a.pad
        it["clip_start"], it["clip_end"] = round(s, 3), round(e, 3)
        it["wav"] = f"{out}/clips/{it['id']}.wav"
        subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-ss", f"{s:.3f}", "-to", f"{e:.3f}",
                        "-i", a.wav, "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", it["wav"]], check=True)
    job = {"items": items, "roster": load_roster(a.roster), "bank_index": a.bank_index, "exclude": a.exclude.split(",") if a.exclude else [],
           "out": out, "whisper": a.whisper, "cos": a.cos, "margin": a.margin}
    jp = f"{out}/job.json"; json.dump(job, open(jp, "w"), ensure_ascii=False, indent=1)
    me = os.path.abspath(__file__)
    subprocess.run([VENV_SEP, me, "--stage", "sep", "--job", jp], check=True)
    subprocess.run([VENV_SCORE, me, "--stage", "score", "--job", jp], check=True)
    if a.make_mp3:
        os.makedirs(f"{out}/mp3", exist_ok=True)
        for it in items: make_mp3(it["wav"], f"{out}/streams/{it['id']}_s1.wav", f"{out}/streams/{it['id']}_s2.wav", f"{out}/mp3/{it['id']}.mp3")
    print(f"done -> {out}/results.tsv")

def make_mp3(raw, s1, s2, dst):
    fc = ("[0:a]loudnorm=I=-16:TP=-1.5:LRA=11[a0];[1:a]loudnorm=I=-16:TP=-1.5:LRA=11[a1];[2:a]loudnorm=I=-16:TP=-1.5:LRA=11[a2];"
          "[3:a]asplit=2[s1][s2];[a0][s1][a1][s2][a2]concat=n=5:v=0:a=1[out]")
    subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", raw, "-i", s1, "-i", s2, "-f", "lavfi", "-t", "0.6",
                    "-i", "anullsrc=r=16000:cl=mono", "-filter_complex", fc, "-map", "[out]", "-ar", "16000", "-ac", "1", "-b:a", "128k", dst], check=True)

# ---------------- stage: separation (.venv_sep) ----------------
def stage_sep(job):
    for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"): os.environ[k] = THREADS
    os.environ["HF_HOME"] = f"{MODELS}/hf"; os.environ["MODELSCOPE_CACHE"] = f"{MODELS}/modelscope"
    import numpy as np, soundfile as sf, torch, time
    torch.set_num_threads(int(THREADS))
    os.chdir(CLEARVOICE_DIR); sys.path.insert(0, CLEARVOICE_DIR)
    from clearvoice import ClearVoice
    cv = ClearVoice(task="speech_separation", model_names=["MossFormer2_SS_16K"])
    od = f"{job['out']}/streams"; os.makedirs(od, exist_ok=True)
    for it in job["items"]:
        wav, _ = sf.read(it["wav"], dtype="float32"); t = time.time()
        out = cv(input_path=it["wav"], online_write=False)
        if isinstance(out, dict): out = list(out.values())[0]
        if isinstance(out, (list, tuple)): st = [np.asarray(s, dtype=np.float32).squeeze() for s in out]
        else:
            arr = np.asarray(out, dtype=np.float32)
            st = [arr[0], arr[1]] if arr.shape[0] == 2 else [arr[:, 0], arr[:, 1]]
        for k in range(2):
            s = st[k][:len(wav)]
            if len(s) < len(wav): s = np.pad(s, (0, len(wav) - len(s)))
            pk = float(np.max(np.abs(s)) + 1e-9)
            if pk > 0.95: s = s / pk * 0.95
            sf.write(f"{od}/{it['id']}_s{k+1}.wav", s, 16000, subtype="PCM_16")
        print(f"sep {it['id']} {time.time()-t:.1f}s", flush=True)

# ---------------- stage: scoring + whisper (.venv_fbank) ----------------
def stage_score(job):
    import numpy as np, soundfile as sf, kaldi_native_fbank as knf, onnxruntime as ort
    so = ort.SessionOptions(); so.intra_op_num_threads = int(THREADS)
    sess = ort.InferenceSession(ONNX, so, providers=["CPUExecutionProvider"])
    def embed(path):
        x, sr = sf.read(path, dtype="float32")
        if x.ndim > 1: x = x.mean(axis=1)
        rms = float(np.sqrt(np.mean(x**2)) + 1e-12)
        o = knf.FbankOptions(); f = o.frame_opts
        f.samp_freq = 16000.0; f.frame_length_ms = 25.0; f.frame_shift_ms = 10.0; f.dither = 0.0
        f.window_type = "hamming"; f.snip_edges = True
        o.mel_opts.num_bins = 80; o.mel_opts.low_freq = 20.0; o.mel_opts.high_freq = 0.0; o.use_energy = False
        fb = knf.OnlineFbank(o); fb.accept_waveform(16000.0, (x*32768.0).tolist()); fb.input_finished()
        n = fb.num_frames_ready
        if n < 5: return None, rms
        F = np.stack([np.array(fb.get_frame(i), np.float32) for i in range(n)]); F -= F.mean(0, keepdims=True)
        e = sess.run(None, {"feats": F[None]})[0][0]
        return e/(np.linalg.norm(e)+1e-9), rms
    idx = json.load(open(job["bank_index"])); roster = set(job["roster"] or []); excl = set(job["exclude"])
    per = {}
    for fi in idx["files"]:
        if fi["id"] in excl: continue
        npz = next((os.path.join(d, fi["npz"]) for d in BANK_DIRS if os.path.exists(os.path.join(d, fi["npz"]))), None)
        meta = next((os.path.join(d, fi["json"]) for d in BANK_DIRS if os.path.exists(os.path.join(d, fi["json"]))), None)
        if not npz or not meta: continue
        z = np.load(npz, allow_pickle=True); key = "embeddings" if "embeddings" in z else list(z.keys())[0]
        E = np.asarray(z[key], dtype=np.float32); m = json.load(open(meta))
        rows = m["rows"] if isinstance(m, dict) and "rows" in m else m
        for i, r in enumerate(rows):
            sp = r.get("member", r.get("speaker"))
            if roster and sp not in roster: continue
            per.setdefault(sp, []).append(E[i])
    cents = {}
    for sp, v in per.items():
        c = np.mean(np.stack(v), 0); cents[sp] = c/(np.linalg.norm(c)+1e-9)
    missing = sorted(roster - set(cents))
    if missing: print("WARNING roster names not in bank:", missing, flush=True)
    def score(e):
        if e is None: return {"spk": "", "cos": 0.0, "spk2": "", "margin": 0.0}
        sc = sorted(((float(np.dot(e, c)), m) for m, c in cents.items()), reverse=True)
        return {"spk": sc[0][1], "cos": round(sc[0][0], 4), "spk2": sc[1][1] if len(sc) > 1 else "", "margin": round(sc[0][0]-(sc[1][0] if len(sc) > 1 else 0), 4)}
    W = None
    if job["whisper"]:
        from faster_whisper import WhisperModel
        W = WhisperModel("large-v3", device="cpu", compute_type="int8", cpu_threads=int(THREADS))
    def asr(p):
        if W is None: return ""
        seg, _ = W.transcribe(p, language="ja", beam_size=1, vad_filter=False, condition_on_previous_text=False)
        return "".join(s.text for s in seg).strip()
    res = []
    for it in job["items"]:
        od = f"{job['out']}/streams"; r = {"id": it["id"], "row": it["row"], "clip_start": it["clip_start"], "clip_end": it["clip_end"]}
        for k, p in [("raw", it["wav"]), ("s1", f"{od}/{it['id']}_s1.wav"), ("s2", f"{od}/{it['id']}_s2.wav")]:
            e, rms = embed(p); s = score(e)
            r.update({f"{k}_spk": s["spk"], f"{k}_cos": s["cos"], f"{k}_runner": s["spk2"], f"{k}_margin": s["margin"], f"{k}_rms": round(rms, 5), f"{k}_ja": asr(p)})
        ok = lambda k: r[f"{k}_cos"] >= job["cos"] and r[f"{k}_margin"] >= job["margin"]
        r["two_speakers_confident"] = bool(ok("s1") and ok("s2") and r["s1_spk"] != r["s2_spk"])
        res.append(r); print("score", it["id"], r["s1_spk"], r["s1_cos"], "|", r["s2_spk"], r["s2_cos"], flush=True)
    json.dump({"centroids": sorted(cents), "missing_roster": missing, "results": res}, open(f"{job['out']}/results.json", "w"), ensure_ascii=False, indent=1)
    with open(f"{job['out']}/results.tsv", "w", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(res[0].keys()), delimiter="\t"); w.writeheader(); w.writerows(res)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--stage", choices=["all", "sep", "score"], default="all")
    ap.add_argument("--job")
    ap.add_argument("--wav", help="show audio (any ffmpeg-readable; resampled to 16k mono)")
    ap.add_argument("--start"); ap.add_argument("--end")
    ap.add_argument("--tsv", help="possible_overlaps*.tsv (uses cue_start/cue_end of every row)")
    ap.add_argument("--roster", help="comma list or roster.json path (restricts candidate members)")
    ap.add_argument("--bank-index", default=DEF_BANK)
    ap.add_argument("--exclude", default="", help="comma list of bank file ids to leave out (blind tests)")
    ap.add_argument("--out-dir", required=False)
    ap.add_argument("--pad", type=float, default=0.0, help="seconds added each side of the cue")
    ap.add_argument("--cos", type=float, default=0.40); ap.add_argument("--margin", type=float, default=0.05)
    ap.add_argument("--whisper", action="store_true"); ap.add_argument("--make-mp3", action="store_true")
    a = ap.parse_args()
    if a.stage == "sep": stage_sep(json.load(open(a.job)))
    elif a.stage == "score": stage_score(json.load(open(a.job)))
    else:
        if not a.wav or not a.out_dir or not (a.tsv or (a.start and a.end)): ap.error("need --wav, --out-dir and --tsv or --start/--end")
        orchestrate(a)
