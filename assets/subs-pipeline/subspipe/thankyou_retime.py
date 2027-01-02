"""thankyou-retime: audio-evidence retime proposals for cheer-pinned intro "Thank you very much!" cues.

Member-intro beat: catchphrase -> crowd calls the member's name -> applause -> the member says
"arigatou gozaimasu" -> today's topic. ASR often pins the intro thank-you right after the crowd cheer,
with a gap before the member's next line. thankyou-audit flags those cues (CHEER_PINNED) but never moves
them, and thankyou-fix leaves them alone because they overlap the cheering.

  subs thankyou-retime --ver vNN [--apply] [--remote REL] [--workdir DIR]

For every CHEER_PINNED intro thank-you (thankyou-audit's own detection), a crop from the cheer end - 0.5 s
to the next line's start + 0.5 s is transcribed with faster-whisper large-v3 (word timestamps, VAD off,
temperatures 0.0 and 0.4). When that crop hears no arigatou, a second crop starting at the cue end is
tried (the loud cheer tail can hide a quiet thank-you). Decisions use only heard arigatou tokens:
  MOVE        one arigatou, more than 0.4 s away from the cue start -> move the cue onto the heard span
  KEEP        one arigatou within 0.4 s of the cue start
  KEEP+INSERT two arigatou -> keep/move the first, propose a second cue (insert is never applied)
  DELETE      no arigatou, and the next line itself starts with a thank-you (duplicate over cheers)
  EAR_CHECK   no evidence -> keep the cue, flag it for an ear check (nothing is invented)
Dry run by default: prints the TSV and writes logs/thankyou_retime_vNN.tsv. --apply applies MOVE proposals
(and only those) to stitched_<ver>.json, versions/<ver>_cues.json, versions/<ver>.ass and the promoted root
ASS when it is byte-identical, with the same consistency checks as subs set. DELETE / INSERT stay proposals.
Moved cues are marked, and every later subs gate carries their current timing into the rebuilt ASS.
Audio: original.wav, else the talk-segment WAVs (segments/<seg>/original.wav + meta.json offset), else
crops from the user's PC over the restricted SSH (--remote REL or subs.json remote_media).
"""
from __future__ import annotations
import argparse, datetime, json, os, re, time
from pathlib import Path

from .common import fmt
from . import viewdata as V
from . import thankyou_audit as TA

PAD = 0.5               # crop padding before the cheer end / after the next line start
MOVE_MIN = 0.4          # a heard arigatou within this of the cue start means the cue is in place
MIN_DUR = 0.5           # thankyou-fix minimum cue duration
NEXT_GAP = 0.08         # thankyou-fix gap kept before the next line
WORD_PAD = 0.05
SAME_UTTERANCE = 0.6    # arigatou tokens closer than this belong to one utterance
GLUED = 0.15            # a word starting this close to a follow-up crop start is pinned to the boundary
ARI = re.compile(r"ありがと|有り?難う|ありがた|アリガト")


# ---------------------------------------------------------------- flagged cues
def flagged_cues(sh, ver, gap=1.2, missing_gap=1.0):
    """CHEER_PINNED intro thank-you cues, using thankyou-audit's detection unchanged."""
    cs, src = V.default_cues(sh, ver)
    if not src:
        raise SystemExit(f"versions/{ver}_cues.json not found")
    segs = V.segments(sh)
    groups = {}
    for c in cs:
        n = c.get("seg") or next((s for s, x, y in segs if x <= c["start"] < y), "")
        if TA.is_intro_name(n) or c.get("intro") is True or c.get("kind") == "intro":
            groups.setdefault(n or "intro", []).append(c)
    lex = TA.Lexicon(sh)
    flags = []
    for n, group in groups.items():
        _, f = TA.audit_segment(group, lex, gap, missing_gap)
        flags += [x for x in f if x["flag"] == "CHEER_PINNED"]
    out = []
    for f in sorted(flags, key=lambda f: f["start"]):
        idx = next((i for i, c in enumerate(cs) if abs(c["start"] - f["start"]) < 0.005 and TA.is_ty(c)), None)
        if idx is None:
            continue
        prev = cs[idx - 1] if idx else None
        nxt = cs[idx + 1] if idx + 1 < len(cs) else None
        if nxt is None:
            continue
        out.append(dict(i=idx, cue=cs[idx], prev=prev, next=nxt, flag=f))
    return cs, out


# ---------------------------------------------------------------- audio
class AudioSource:
    def __init__(self, sh, remote=None, cache=None, log=print):
        self.sh = sh
        self.log = log
        self.segs = []
        for meta in sorted((sh.w / "segments").glob("*/meta.json")):
            wav = meta.parent / "original.wav"
            if wav.exists():
                try:
                    m = json.loads(meta.read_text())
                    self.segs.append((float(m["offset_sec"]), float(m["offset_sec"]) + float(m["dur"]), wav))
                except Exception:
                    pass
        self.remote = None
        self.kind = None
        if sh.audio.exists():
            self.kind = f"local {sh.audio.name}"
        elif self.segs:
            self.kind = f"local segment WAVs ({len(self.segs)})"
        else:
            rel = remote or sh.cfg.get("remote_media")
            if rel:
                from .finder_remote import RemoteCrops
                self.remote = RemoteCrops(rel, cache or (sh.w / "crops" / "thankyou_retime_remote"), log=log)
                self.kind = f"remote {rel}"
        if not self.kind:
            raise SystemExit("no audio: original.wav and segment WAVs are missing, and no --remote / subs.json remote_media")

    def read(self, a, b):
        import numpy as np
        import soundfile as sf
        a = max(0.0, a)
        if sh_audio := self.sh.audio.exists():
            with sf.SoundFile(str(self.sh.audio)) as f:
                sr = f.samplerate
                f.seek(int(a * sr))
                x = f.read(max(0, int(b * sr) - int(a * sr)), dtype="float32")
        else:
            seg = next((s for s in self.segs if s[0] <= a and b <= s[1] + 0.01), None)
            if seg is not None:
                with sf.SoundFile(str(seg[2])) as f:
                    sr = f.samplerate
                    st = int((a - seg[0]) * sr)
                    f.seek(max(0, st))
                    x = f.read(max(0, int((b - seg[0]) * sr) - max(0, st)), dtype="float32")
            elif self.remote is not None:
                x, sr = self.remote.read(a, b)
            else:
                raise SystemExit(f"no local audio covers {a:.2f}-{b:.2f}; give --remote REL")
        if getattr(x, "ndim", 1) > 1:
            x = x.mean(1)
        if sr != 16000:
            raise SystemExit(f"expected 16 kHz audio, got {sr}")
        return np.asarray(x, dtype="float32")


# ---------------------------------------------------------------- ASR evidence
def transcribe(model, x, a, T):
    it, _ = model.transcribe(x, language="ja", vad_filter=False, beam_size=5, temperature=T,
                             word_timestamps=True, condition_on_previous_text=False)
    words = []
    for s in it:
        for w in (s.words or []):
            words.append(dict(s=round(w.start + a, 2), e=round(w.end + a, 2), t=w.word.strip(), p=round(w.probability, 2)))
    return words


def arigatou_hits(words):
    """Spans of arigatou tokens. A word counts only if it itself contains arigatou, or if it starts a
    fragment (あり / ありが / あ) that the following words complete."""
    hits = []
    for k, w in enumerate(words):
        txt = w["t"]
        if ARI.search(txt):
            hits.append(dict(s=w["s"], e=w["e"], t=txt, p=w["p"]))
            continue
        head = re.sub(r"\W", "", txt)
        if not head or not ("ありがとう".startswith(head) or "ありがと".startswith(head)):
            continue
        joined = txt
        for m in range(k + 1, min(k + 4, len(words))):
            joined += words[m]["t"]
            if ARI.search(joined):
                hits.append(dict(s=w["s"], e=words[m]["e"], t=joined, p=min(w["p"], words[m]["p"])))
                break
    hits.sort(key=lambda h: h["s"])
    merged = []
    for h in hits:
        if merged and h["s"] - merged[-1]["s"] < SAME_UTTERANCE:
            merged[-1]["e"] = max(merged[-1]["e"], h["e"])
            merged[-1]["p"] = max(merged[-1]["p"], h["p"])
            continue
        merged.append(dict(h))
    return merged


def cluster(hits_t0, hits_t04):
    """Utterances from T0.0, plus T0.4 utterances that T0.0 did not hear (marked T0.4-only)."""
    out = [dict(h, temps=["T0.0"] + (["T0.4"] if any(abs(h["s"] - g["s"]) < 1.0 for g in hits_t04) else []))
           for h in hits_t0]
    for g in hits_t04:
        if not any(abs(h["s"] - g["s"]) < 1.0 for h in hits_t0):
            out.append(dict(g, temps=["T0.4"]))
    return sorted(out, key=lambda h: h["s"])


def supported(groups, crop_start):
    """Drop T0.4-only hallucinations: keep a T0.4-only hit only if T0.0 heard nothing at all and the hit
    is not pinned to the crop start."""
    t0 = [g for g in groups if "T0.0" in g["temps"]]
    if t0:
        return t0
    return [g for g in groups if g["s"] - crop_start >= GLUED]


# ---------------------------------------------------------------- decision
def place(hit_s, hit_e, cue, nxt_start, prev_end):
    s = hit_s - WORD_PAD
    if prev_end is not None:
        s = max(s, min(prev_end, hit_s))
    e = max(hit_e + WORD_PAD, s + max(MIN_DUR, cue["end"] - cue["start"]))
    lim = nxt_start - NEXT_GAP
    if e > lim:
        e = max(lim, s + 0.2)
    return round(s, 2), round(e, 2)


def decide(fc, primary, follow, min_prob):
    cue, nxt = fc["cue"], fc["next"]
    prev_end = fc["prev"]["end"] if fc["prev"] else None
    nxt_ty = TA.is_ty(nxt)
    src = "crop1"
    groups = [g for g in primary if g["p"] >= min_prob]
    dropped = [g for g in primary if g["p"] < min_prob]
    if not groups and follow is not None:
        groups = [g for g in follow if g["p"] >= min_prob and not g.get("glued")]
        src = "crop2"
    res = dict(evidence="; ".join(
        f"{g['s']:.2f}-{g['e']:.2f} p={g['p']:.2f} {'/'.join(g['temps'])}" for g in (groups or dropped)) or "-")
    if len(groups) >= 2:
        g1, g2 = groups[0], groups[1]
        if abs(g1["s"] - cue["start"]) > MOVE_MIN:
            ns, ne = place(g1["s"], g1["e"], cue, g2["s"], prev_end)
            act = "MOVE+INSERT"
        else:
            ns, ne = cue["start"], cue["end"]
            act = "KEEP+INSERT"
        i_s, i_e = place(g2["s"], g2["e"], cue, nxt["start"], None)
        res.update(action=act, new_start=ns, new_end=ne, insert=(i_s, i_e), src=src)
        return res
    if len(groups) == 1:
        g = groups[0]
        if abs(g["s"] - cue["start"]) > MOVE_MIN:
            ns, ne = place(g["s"], g["e"], cue, nxt["start"], prev_end)
            res.update(action="MOVE", new_start=ns, new_end=ne, src=src)
        else:
            res.update(action="KEEP", new_start=cue["start"], new_end=cue["end"], src=src)
        return res
    if nxt_ty:
        res.update(action="DELETE", src="-")
        return res
    res.update(action="EAR_CHECK", src="-")
    return res


# ---------------------------------------------------------------- apply
def apply_moves(sh, ver, moves):
    """Retiming through the same files and consistency checks as subs set."""
    from .setcmd import ass_parse, ass_build, sha_b
    from .common import tm
    from .gate import RETIME_MARK, logged_retimes, legacy_retime
    legacy = logged_retimes(sh, ver)
    W = sh.w
    cj = W / "versions" / f"{ver}_cues.json"; st = W / f"stitched_{ver}.json"; ass = W / "versions" / f"{ver}.ass"
    files = {p: p.read_bytes() for p in (cj, st) if p.exists()}
    C = json.loads(files[cj].decode("utf-8-sig"))["cues"]
    S = json.loads(files[st].decode("utf-8-sig"))["cues"] if st in files else None
    if S is not None and len(S) != len(C):
        raise SystemExit(f"{st.name} has {len(S)} cues, {cj.name} has {len(C)}; refusing")
    A = None
    if ass.exists():
        files[ass] = ass.read_bytes()
        A = ass_parse(files[ass])
        dl = [k for k, l in enumerate(A[2]) if l.startswith("Dialogue:")]
        if len(dl) != len(C):
            raise SystemExit(f"{ass.name} has {len(dl)} Dialogue lines, {cj.name} has {len(C)}; refusing")
    root = W / f"{sh.title}.ass"
    root_same = root.exists() and ass.exists() and root.read_bytes() == files[ass]
    plan = []
    for mv in moves:
        hits = [i for i, c in enumerate(C) if abs(float(c["start"]) - mv["old_start"]) <= 0.01]
        if len(hits) != 1:
            raise SystemExit(f"start {fmt(mv['old_start'])}: {len(hits)} cues matched; refusing")
        i = hits[0]
        c = C[i]
        if S is not None and abs(S[i]["start"] - c["start"]) > 0.011:
            recovered = legacy_retime(c, S[i], legacy.get(i))
            if recovered is None:
                raise SystemExit(f"cue {i}: {st.name} and {cj.name} disagree; refusing")
        if A is not None and abs(tm(A[2][dl[i]].split(",", 9)[1]) - c["start"]) > 0.011:
            raise SystemExit(f"cue {i}: {ass.name} and {cj.name} disagree; refusing")
        plan.append((i, mv))
    for i, mv in plan:
        for cues in [C] + ([S] if S is not None else []):
            cues[i]["start"], cues[i]["end"] = mv["new_start"], mv["new_end"]
            cues[i][RETIME_MARK] = True
        if A is not None:
            p = A[2][dl[i]].split(",", 9)
            p[1], p[2] = fmt(mv["new_start"]), fmt(mv["new_end"])
            A[2][dl[i]] = ",".join(p)
    new = {}
    for p in (cj, st):
        if p in files:
            d = json.loads(files[p].decode("utf-8-sig"))
            d["cues"] = C if p == cj else S
            new[p] = json.dumps(d, ensure_ascii=False, indent=1).encode("utf-8")
    if A is not None:
        new[ass] = ass_build(A[0], A[2], A[1])
        if root_same:
            new[root] = new[ass]
    for p, b in new.items():
        tmp = p.with_name(p.name + ".set_tmp")
        tmp.write_bytes(b); os.chmod(tmp, p.stat().st_mode & 0o777); os.replace(tmp, p)
    now = datetime.datetime.now().astimezone().isoformat(timespec="seconds")
    (W / "logs").mkdir(exist_ok=True)
    with open(W / "logs" / "set_edits.jsonl", "a", encoding="utf-8") as f:
        for i, mv in plan:
            f.write(json.dumps(dict(time=now, ver=ver, cue=i, key=C[i].get("cue_id"), start=fmt(mv["new_start"]),
                                    source="thankyou-retime",
                                    changes={"start": dict(old=mv["old_start"], new=mv["new_start"]),
                                             "end": dict(old=mv["old_end"], new=mv["new_end"])},
                                    files=[str(p.relative_to(W)) for p in new]), ensure_ascii=False) + "\n")
    print(f"applied {len(plan)} move(s); logged to logs/set_edits.jsonl")
    for p in new:
        print(f"  sha256 {sha_b(new[p])}  {p.relative_to(W)}")


# ---------------------------------------------------------------- main
def main(argv=None):
    ap = argparse.ArgumentParser(prog="subs thankyou-retime", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ver", required=True, help="version whose versions/<ver>_cues.json to check")
    ap.add_argument("--workdir", default=".")
    ap.add_argument("--apply", action="store_true", help="apply MOVE proposals (default: dry run)")
    ap.add_argument("--remote", help="relative media path on the user's PC (default: subs.json remote_media)")
    ap.add_argument("--min-prob", type=float, default=0.0, help="ignore arigatou words below this probability")
    ap.add_argument("--no-followup", action="store_true", help="do not run the second crop from the cue end")
    ap.add_argument("--gap", type=float, default=1.2, help="CHEER_PINNED gap, as in thankyou-audit")
    a = ap.parse_args(argv)
    t_start = time.time()
    sh = V.ReadShow(a.workdir)
    cs, flagged = flagged_cues(sh, a.ver, a.gap)
    print(f"thankyou-retime {a.ver}: {len(flagged)} CHEER_PINNED intro thank-you cue(s)")
    rows = []
    if flagged:
        audio = AudioSource(sh, a.remote)
        print(f"audio: {audio.kind}")
        from .crops import get_model
        model = get_model()
        for fc in flagged:
            cue, prev, nxt = fc["cue"], fc["prev"], fc["next"]
            cheer_end = prev["end"] if prev else cue["start"]
            a1 = max(0.0, min(cheer_end, cue["start"]) - PAD)
            b1 = nxt["start"] + PAD
            x = audio.read(a1, b1)
            prim = supported(cluster(arigatou_hits(transcribe(model, x, a1, 0.0)),
                                     arigatou_hits(transcribe(model, x, a1, 0.4))), a1)
            follow = None
            if not [g for g in prim if g["p"] >= a.min_prob] and not a.no_followup and cue["end"] + 0.3 < b1:
                a2 = cue["end"]
                x2 = audio.read(a2, b1)
                follow = supported(cluster(arigatou_hits(transcribe(model, x2, a2, 0.0)),
                                           arigatou_hits(transcribe(model, x2, a2, 0.4))), a2)
                for g in follow:
                    g["glued"] = g["s"] - a2 < GLUED
            d = decide(fc, prim, follow, a.min_prob)
            rows.append(dict(fc=fc, crop=(a1, b1), **d))
    hdr = ["cue", "start", "end", "speaker", "action", "new_start", "new_end", "insert_start", "insert_end",
           "next_start", "next_is_ty", "evidence_from", "evidence", "crop"]
    lines = ["\t".join(hdr)]
    for r in rows:
        fc = r["fc"]; c = fc["cue"]
        ins = r.get("insert") or ("", "")
        lines.append("\t".join(str(v) for v in [
            c.get("cue_id") if c.get("cue_id") is not None else fc["i"], fmt(c["start"]), fmt(c["end"]), V.speaker(c), r["action"],
            fmt(r["new_start"]) if "new_start" in r else "", fmt(r["new_end"]) if "new_end" in r else "",
            fmt(ins[0]) if ins[0] != "" else "", fmt(ins[1]) if ins[1] != "" else "",
            fmt(fc["next"]["start"]), "yes" if TA.is_ty(fc["next"]) else "no", r["src"], r["evidence"],
            f"{r['crop'][0]:.2f}-{r['crop'][1]:.2f}"]))
    print("\n".join(lines))
    (sh.w / "logs").mkdir(exist_ok=True)
    out = sh.w / "logs" / f"thankyou_retime_{a.ver}.tsv"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {out.relative_to(sh.w)}  ({time.time() - t_start:.1f} s)")
    # MOVE+INSERT means two arigatou were heard: which one the cue belongs to needs a person, so it is not applied.
    moves = [dict(old_start=r["fc"]["cue"]["start"], old_end=r["fc"]["cue"]["end"],
                  new_start=r["new_start"], new_end=r["new_end"])
             for r in rows if r["action"] == "MOVE"]
    if a.apply:
        if moves:
            apply_moves(sh, a.ver, moves)
        else:
            print("nothing to apply")
        skipped = [r for r in rows if r["action"] in ("DELETE", "KEEP+INSERT", "MOVE+INSERT")]
        if skipped:
            print(f"{len(skipped)} DELETE/INSERT/MOVE+INSERT proposal(s) left for review (never applied automatically)")
    else:
        print(f"dry run: {len(moves)} move(s) proposed, nothing changed (use --apply)")


if __name__ == "__main__":
    main()
