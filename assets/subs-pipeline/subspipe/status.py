"""status: one-screen, read-only summary of where a show workdir is (phases done, latest version, next step)."""
from __future__ import annotations
import argparse, csv, json, re
from pathlib import Path
from .handoff import cfg_of, gate_summary, remap_files, remap_verdict


def versions(W):
    vs = set()
    for p in (W / "versions").glob("v[0-9][0-9]*.ass") if (W / "versions").is_dir() else []:
        m = re.match(r"(v\d+)(?:_pre_onset)?\.ass$", p.name)
        if m:
            vs.add(m.group(1))
    for p in (W / "versions").glob("v[0-9][0-9]_cues.json") if (W / "versions").is_dir() else []:
        vs.add(p.name[:3])
    return sorted(vs)


def mark(ok):
    return "yes" if ok else "no"


def review_batches(W):
    R = W / "review"
    packs = sorted(p for p in R.glob("pack_v*_raw_[0-9][0-9].tsv")) if R.is_dir() else []
    if not packs:
        packs = sorted(R.glob("pack_*_[0-9][0-9].tsv")) if R.is_dir() else []
    filled = 0
    for p in packs:
        d = p.with_name(p.name.replace("pack_", "decisions_", 1))
        if not d.exists():
            continue
        rows = [r for r in csv.reader(open(d, encoding="utf-8-sig"), delimiter="\t") if r and not r[0].startswith("#")]
        body = rows[1:] if rows and not rows[0][0][:1].isdigit() and rows[0][0] not in "nc" else rows
        # a batch counts as filled when every row has a decision in some column
        if body and all(any(x.strip() in ("keep", "drop", "replace-text", "retime") for x in r) for r in body):
            filled += 1
    return len(packs), filled


def main(argv=None):
    ap = argparse.ArgumentParser(prog="subs status", description=__doc__)
    ap.add_argument("--workdir", default=".")
    a = ap.parse_args(argv)
    W = Path(a.workdir).resolve()
    cfg = cfg_of(W)
    V = W / "versions"
    L = [f"{cfg.get('title', W.name)}  ({W})"]
    ab = []
    segs = sorted(p.parent.name for p in W.glob("segments/*/asr.json"))
    nseg = len([p for p in W.glob("segments/*") if p.is_dir()])
    post = len(list(W.glob("segments/*/cues_ja.json")))
    rec = sorted((W / "logs").glob("recover_*.json")) if (W / "logs").is_dir() else []
    nb, nf = review_batches(W)
    pre = sorted(V.glob("v*_pre_diar_cues.json")) if V.is_dir() else []
    L.append(f"D recover: {mark(bool(rec))} | review-pack batches {nb}, filled {nf} | pre_diar cues: "
             + (", ".join(p.name for p in pre) or "no"))
    dh = W / "diarization" / "speaker_hints.tsv"
    hinted = sorted(list(W.glob("phase2/*_hinted_cues.json")) + list(W.glob("tl/*_hinted_cues.json")))
    L.append(f"Diarizer Pass D hints: {mark(dh.exists())} | hinted cues: {', '.join(p.name for p in hinted) or 'no'}")
    tl = sorted((W / "tl").glob("*/manifest.json")) if (W / "tl").is_dir() else []
    tr = sorted(V.glob("v*_translated_cues.json")) if V.is_dir() else []
    tlinfo = []
    for m in tl:
        d = json.loads(m.read_text()); D = m.parent
        done = 0
        for b in d["batches"]:
            p = D / b["file"]
            if p.exists():
                rows = [l.split("\t") for l in p.read_text(encoding="utf-8").splitlines()[1:] if l.strip()]
                if rows and all(len(r) > 5 and r[5].strip() for r in rows):
                    done += 1
        tlinfo.append(f"{m.parent.name} {done}/{len(d['batches'])} batches filled")
    L.append(f"E tl batches: {'; '.join(tlinfo) or 'none'} | translated: {', '.join(p.name for p in tr) or 'no'}")
    vs = versions(W)
    L.insert(1, f"A/B prep+ASR: segments {nseg}, asr.json {len(segs)} | C post-asr cues_ja {post}"
             + (" (segment folders absent; later outputs exist)" if not nseg and (pre or vs) else ""))
    for v in vs[-3:]:
        built = (V / f"{v}_pre_onset.ass").exists() or (V / f"{v}.ass").exists()
        g = gate_summary(W, v) if (V / f"{v}.ass").exists() else "not gated"
        rf = remap_files(W, v); have = [p.name for p in rf if p.exists()]
        _, verdict = remap_verdict(W, v)
        rm = ("remap outputs " + ("complete" if len(have) == 3 else f"partial ({len(have)}/3)")) if have else "no remap outputs"
        L.append(f"{v}: built {mark(built)} | {g.split(' (')[0] if g != 'not gated' else g} | {rm}" + (f" | {verdict}" if verdict else ""))
    latest = vs[-1] if vs else None
    root = W / f"{cfg.get('title', '')}.ass"
    if latest:
        same = root.exists() and (V / f"{latest}.ass").exists() and root.read_bytes() == (V / f"{latest}.ass").read_bytes()
        L.append(f"latest: {latest} | root ASS {'= ' + latest if same else ('differs from ' + latest if root.exists() else 'missing')}")
    # next step
    nxt = None
    if not segs and not pre and not vs:
        nxt = "subs prep / subs asr"
    elif segs and post < len(segs) and not pre and not vs:
        nxt = "subs post-asr, then subs init-allow-gaps"
    elif not pre:
        nxt = ("fill review batches, then subs review-apply" if nb and nf < nb else
               "subs review-pack --ver v01_raw" if rec and not nb else "subs recover --ver v01_raw")
    elif not dh.exists():
        nxt = "send pre_diar cues to Diarizer (subs handoff passd --ver v01)"
    elif not tr and not vs:
        nxt = "subs hints, then subs tl-pack --ver v01 and translate"
    elif latest:
        g = gate_summary(W, latest)
        if not (V / f"{latest}.ass").exists():
            nxt = f"subs build/assemble {latest}, subs pregate, subs gate {latest} --earlystart --promote"
        elif "GATE PASS" not in g:
            nxt = f"fix and rerun subs gate {latest} --earlystart --promote"
        elif not all(p.exists() for p in remap_files(W, latest)):
            frm = " --from passd" if latest == "v01" else ""
            nxt = f"subs diar-remap --ver {latest}{frm}"
        else:
            _, verdict = remap_verdict(W, latest)
            nxt = ("send remap to Diarizer (subs handoff remap-diarizer)" if verdict and "yes" in verdict
                   else f"handoff-ready: subs handoff publish --ver {latest}")
    L.append(f"next: {nxt}")
    print("\n".join(L[:25]))
