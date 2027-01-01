"""handoff KIND --ver V [-o FILE]: ready-to-send Markdown handoff text. Only prints (or writes -o); never sends.

  KIND = passd            pre-Diarizer cues -> Diarizer (Pass D speaker hints), with the lore batch if present
  KIND = lore             lore/lore_batch_*.md (or lore_batch.md) -> HKT Loremaster
  KIND = publish          gated version + remap outputs + doubts/NOTES/... -> Stage Manager
  KIND = remap-diarizer   remap.py said NEEDS DIARIZER: yes -> Diarizer, with remap_<ver>_work/summary.json

Uses subs.json (title, repo_path, cast), falling back to show.json for older workdirs.
"""
from __future__ import annotations
import argparse, hashlib, json, re, sys
from collections import Counter
from pathlib import Path

KINDS = ("passd", "lore", "publish", "remap-diarizer")


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def cfg_of(W):
    cfg = {}
    for n in ("subs.json", "show.json"):
        p = W / n
        if p.exists():
            cfg = json.loads(p.read_text(encoding="utf-8-sig")); break
    if not cfg.get("title"):
        ass = [p for p in W.glob("*.ass")]
        cfg["title"] = ass[0].stem if len(ass) == 1 else W.name
    return cfg


def ncues(p):
    d = json.loads(Path(p).read_text(encoding="utf-8-sig"))
    return d["cues"] if isinstance(d, dict) else d


def rel(W, p):
    p = Path(p)
    try:
        return str(p.relative_to(W))
    except ValueError:
        return str(p)


def fline(W, p, label=None):
    p = Path(p)
    if not p.exists():
        return f"- {label or rel(W, p)}: missing"
    extra = ""
    if p.suffix == ".json":
        try:
            extra = f", {len(ncues(p))} cues"
        except Exception:
            pass
    elif p.suffix == ".ass":
        extra = f", {sum(1 for l in p.read_text(encoding='utf-8-sig').splitlines() if l.startswith('Dialogue:'))} lines"
    return f"- `{rel(W, p)}`{extra}, sha256 `{sha(p)}`"


def tags(C):
    c = Counter(x.get("speaker") or x.get("name") or "Member" for x in C)
    named = sum(v for k, v in c.items() if k not in ("Member", "Crowd", "Unknown"))
    return (f"{len(C)} cues: named {named}, Member {c.get('Member', 0)}, Crowd {c.get('Crowd', 0)}"
            + (f", Unknown {c['Unknown']}" if c.get("Unknown") else ""))


def gate_summary(W, ver):
    logs = sorted((W / "logs").glob(f"gate_{ver}*.log"), key=lambda p: p.stat().st_mtime)
    verdict, src = None, None
    for p in reversed(logs):
        m = re.findall(rf"GATE (PASS|FAIL) {re.escape(ver)}\b.*", p.read_text(errors="replace"))
        if m:
            verdict, src = m[-1], p; break
    cc = W / "logs" / f"check_cues_{ver}.txt"; og = W / "logs" / f"onset_gate_{ver}.txt"
    parts = []
    if verdict:
        parts.append(f"GATE {verdict} ({rel(W, src)})")
    elif cc.exists():
        t = cc.read_text(errors="replace")
        parts.append("check_cues " + ("PASS" if re.search(r"^PASS\s*$", t, re.M) else "FAIL" if re.search(r"^FAIL", t, re.M) else "?"))
    else:
        parts.append("no gate log found")
    if og.exists():
        last = og.read_text(errors="replace").strip().splitlines()[-1]
        m = re.search(r"LEAD (\d+), STUB (\d+)", last)
        if m:
            parts.append(f"LEAD {m.group(1)}, STUB {m.group(2)}")
    if cc.exists():
        t = cc.read_text(errors="replace")
        m = re.search(r"^cues=(\d+)", t, re.M)
        if m:
            parts.append(f"cues {m.group(1)}")
        for k in ("empty_en", "overlap_flags", "speech_holes", "glossary_rejects", "copyforward_groups", "over_max_dur"):
            m = re.search(rf"{k}=(\d+)", t)
            if m:
                parts.append(f"{k} {m.group(1)}")
    es = W / "logs" / f"earlystart_{ver}.tsv"
    if es.exists():
        parts.append(f"earlystart {max(0, len(es.read_text().splitlines()) - 1)}")
    return "; ".join(parts)


def diff_summary(W, ver):
    for p in (W / "logs" / f"cues_diff_{ver}.txt", W / "versions" / f"{ver}_cues_diff.txt"):
        if p.exists():
            first = next((l for l in p.read_text(errors="replace").splitlines() if l.strip()), "")
            return f"{first} (`{rel(W, p)}`)"
    return "no cues-diff log found"


def remap_files(W, ver):
    D = W / "diarization"
    return [D / f"speaker_hints_{ver}.tsv", D / f"possible_overlaps_{ver}.tsv", D / f"speaker_notes_{ver}.md"]


def remap_verdict(W, ver):
    p = W / "diarization" / f"remap_{ver}_work" / "summary.json"
    if not p.exists():
        return None, None
    try:
        s = json.loads(p.read_text())
    except Exception:
        return p, None
    if "needs_diarizer" in s:
        r = s.get("needs_diarizer_reasons") or []
        return p, ("NEEDS DIARIZER: yes: " + ", ".join(map(str, r)) if s["needs_diarizer"] else "NEEDS DIARIZER: no")
    return p, None


def lore_batches(W):
    out = sorted((W / "lore").glob("lore_batch_*.md")) if (W / "lore").is_dir() else []
    if (W / "lore_batch.md").exists():
        out.append(W / "lore_batch.md")
    return out


def build(W, kind, ver):
    cfg = cfg_of(W); title = cfg["title"]
    L = []
    head = f"Show: **{title}**  \nWorkdir: `{W}`"
    if kind == "passd":
        pre = W / "versions" / f"{ver}_pre_diar_cues.json"
        if not pre.exists():
            c = sorted((W / "versions").glob("*_pre_diar_cues.json"))
            if c:
                pre = c[-1]
        L += [f"## Pass D handoff -> Diarizer ({pre.name.split('_')[0]})", head, "", "Pre-Diarizer Japanese cues for speaker hints:", fline(W, pre)]
        st = W / f"stitched_{ver}_pre_diar.json"
        if st.exists() and pre.exists():
            L.append(f"- `{rel(W, st)}` {'identical' if st.read_bytes() == pre.read_bytes() else 'DIFFERS'} (sha256 `{sha(st)}`)")
        lb = lore_batches(W)
        if lb:
            L += ["", "Lore batch (for HKT Loremaster):"] + [fline(W, p) for p in lb]
        L += ["", "Please return `diarization/speaker_hints.tsv` (+ possible_overlaps.tsv, speaker_notes.md)."]
    elif kind == "lore":
        lb = lore_batches(W)
        L += ["## Lore batch -> HKT Loremaster", head, ""]
        if not lb:
            L.append("No lore batch found (lore/lore_batch_*.md or lore_batch.md).")
        for p in lb:
            L += [fline(W, p), "", p.read_text(encoding="utf-8").strip(), ""]
        ans = sorted((W / "lore").glob("lore_answers_*.md")) if (W / "lore").is_dir() else []
        if ans:
            L += ["Existing answers: " + ", ".join(f"`{rel(W, p)}`" for p in ans)]
    elif kind == "publish":
        ass = W / "versions" / f"{ver}.ass"; cj = W / "versions" / f"{ver}_cues.json"; root = W / f"{title}.ass"
        L += [f"## Publish {ver} -> Stage Manager", head]
        if cfg.get("repo_path"):
            L.append(f"Repo path: `{cfg['repo_path']}`")
        L += ["", "Subtitles:", fline(W, ass), fline(W, cj)]
        if root.exists():
            L.append(f"- root `{root.name}`: {'byte-identical to versions/' + ver + '.ass' if ass.exists() and root.read_bytes() == ass.read_bytes() else 'DIFFERS from versions/' + ver + '.ass'}")
        if cj.exists():
            L.append(f"- tags: {tags(ncues(cj))}")
        L += ["", f"Gate: {gate_summary(W, ver)}", f"cues-diff: {diff_summary(W, ver)}", ""]
        rf = remap_files(W, ver)
        sp, verdict = remap_verdict(W, ver)
        L.append(f"Diarization ({ver} remap{'; ' + verdict if verdict else ''}):")
        if all(p.exists() for p in rf):
            L += [fline(W, p) for p in rf]
        else:
            L += [fline(W, p) for p in rf if p.exists()] or ["- no version remap outputs"]
            pd = [W / "diarization" / n for n in ("speaker_hints.tsv", "possible_overlaps.tsv", "speaker_notes.md")]
            L += ["- Pass D files:"] + [fline(W, p) for p in pd]
        L += ["", "Notes:"]
        docs = [W / n for n in ("doubts.md", "NOTES.md", "POSTMORTEM.md")] + [W / "lore.md", W / "lore" / "lore.md"]
        L += [fline(W, p) for p in docs if p.exists()]
    elif kind == "remap-diarizer":
        L += [f"## Remap {ver} needs Diarizer", head, ""]
        sp, verdict = remap_verdict(W, ver)
        L.append(f"Verdict: {verdict or 'no remap summary with a verdict found'}")
        if sp:
            L.append(fline(W, sp))
        L += [fline(W, W / "versions" / f"{ver}.ass"), fline(W, W / "versions" / f"{ver}_cues.json")]
        L += [fline(W, p) for p in remap_files(W, ver) if p.exists()]
    return "\n".join(L).rstrip() + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(prog="subs handoff", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kind", choices=KINDS); ap.add_argument("--ver", required=True)
    ap.add_argument("--workdir", default="."); ap.add_argument("-o", "--out", help="write the message to this file instead of stdout")
    a = ap.parse_args(argv)
    W = Path(a.workdir).resolve()
    msg = build(W, a.kind, a.ver)
    if a.out:
        Path(a.out).write_text(msg, encoding="utf-8"); print("wrote", a.out)
    else:
        sys.stdout.write(msg)
