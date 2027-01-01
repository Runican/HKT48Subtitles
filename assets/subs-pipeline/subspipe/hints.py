"""hints: apply Diarizer speaker hints by the standing rules, then list lines for the pronoun pass.

Flow order: find/verify lines (incl. missing ones) -> Diarizer tags the untranslated JA -> this -> translate.
Rules (user-approved 2026-12-01..04):
  - confidence high or medium -> apply hint_name
  - unsure -> pure JA cheer in intro -> tag 'Crowd' (50/50 6-show blind check; never overridden by unsure top_candidate);
              otherwise apply top_candidate when margin >= 0.10 (needs a top_candidate column; else left as is)
  - skip a hint only on explicit content evidence (self-naming, speaker addressed/named in 3rd person,
    one continuous turn); put those in --skip as {"H:MM:SS.cc" or idx: "reason"}
  - Name field = members' full names exactly as Diarizer writes them; never nicknames
  - no hint / skipped -> keep the current tag (soft 'Member' when unknown)
Matching: hint rows to cues by start time (<= 0.06 s). Content-check list: cues whose JA/EN names the
hinted member (possible self-naming) are reported, not auto-skipped.
Outputs: <out cues JSON>, logs/hints_<tag>_decisions.tsv, logs/hints_<tag>_pronoun_pass.tsv
  (speaker-before-pronoun pass: every changed-speaker cue whose EN has I/me/my/she/her/he/his/you/we).
Filtered audit: logs/hints_<tag>_pronoun_audit.tsv (or --pronoun-out), also works before translation.
  subs hints --pronoun-only --cues <translated cues JSON> --out /tmp/...   audits existing speaker changes only.
"""
import argparse, csv, json, re
from pathlib import Path
from .common import Show, tm, fmt

PRON = re.compile(r"\b(I|I'm|I've|I'll|me|my|mine|she|she's|her|hers|he|he's|him|his|you|your|you're|we|our|us)\b", re.I)
CHEER_JA = re.compile(r"^[\sー〜~!！?？、。…・]*(わー+|わあ+|ワー+|いえー*い|イエー*イ|イェー*イ|ふー+|フー+|ふぅ+|やったー*|おー+|きゃー+|はーい|イエイ)[\sー〜~!！?？、。…・]*$")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="subs hints", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workdir", default="."); ap.add_argument("--out")
    ap.add_argument("--cues", required=True, help="input cue JSON (stitched or versions/<ver>_cues.json)")
    ap.add_argument("--hints", help="Diarizer speaker_hints TSV")
    ap.add_argument("--skip", help="JSON {start|idx: reason} of content-contradicted hints")
    ap.add_argument("-o", "--outp", help="output cue JSON")
    ap.add_argument("--tag", default="run"); ap.add_argument("--min-margin", type=float, default=0.10)
    ap.add_argument("--pronoun-out", help="filtered pronoun-audit TSV (default: <out>/logs/hints_<tag>_pronoun_audit.tsv)")
    ap.add_argument("--pronoun-only", action="store_true",
                    help="only write the filtered pronoun audit from existing speaker_changed_from fields; do not apply hints")
    a = ap.parse_args(argv)
    if not a.pronoun_only:
        if not a.hints:
            ap.error("--hints is required unless --pronoun-only is used")
        if not a.outp:
            ap.error("-o/--outp is required unless --pronoun-only is used")
    sh = Show(a.workdir, a.out)
    audit_path = Path(a.pronoun_out) if a.pronoun_out else sh.out / "logs" / f"hints_{a.tag}_pronoun_audit.tsv"
    protected = [Path(a.cues), sh.out / "logs" / f"hints_{a.tag}_pronoun_pass.tsv",
                 sh.out / "logs" / f"hints_{a.tag}_decisions.tsv"]
    if a.outp:
        protected.append(Path(a.outp))
    if a.hints:
        protected.append(Path(a.hints))
    if audit_path.resolve() in {p.resolve() for p in protected}:
        ap.error("--pronoun-out must be separate from the input and full output files")
    if a.pronoun_only:
        C = json.loads(Path(a.cues).read_text())["cues"]
        write_pronoun_audit(C, audit_path)
        return
    S = json.loads(Path(a.cues).read_text()); C = S["cues"]
    skip = json.loads(Path(a.skip).read_text()) if a.skip else {}
    R = list(csv.DictReader(open(a.hints, encoding="utf-8"), delimiter="\t"))
    first = {}
    for c in C:
        first.setdefault(round(c["start"], 1), []).append(c)
    dec, n = [], {"changed": 0, "confirmed": 0, "kept": 0, "skipped": 0, "unmatched": 0}
    for r in R:
        t = tm(r["start"]); cand = [c for c in C if abs(c["start"] - t) <= 0.06]
        if len(cand) != 1:
            n["unmatched"] += 1; dec.append((r["start"], "", "", "unmatched", f"{len(cand)} cues")); continue
        c = cand[0]; i = C.index(c); conf = (r.get("confidence") or "").lower()
        name = r.get("hint_name") or ""
        reason = f"{conf} m={r.get('margin')}"
        if conf == "unsure":
            seg = (c.get("seg") or c.get("segment") or r.get("seg") or r.get("segment") or "").lower()
            ja_txt = (c.get("text_ja") or c.get("ja") or r.get("text_ja") or "").strip()
            if seg == "intro" and ja_txt and CHEER_JA.match(ja_txt):
                name = "Crowd"; reason = "intro-ja-cheer"
            else:
                m = float(r.get("margin") or 0); top = r.get("top_candidate") or ""
                name = top if (top and m >= a.min_margin) else ""
        elif conf not in ("high", "medium"):
            name = ""
        why = skip.get(r["start"]) or skip.get(str(i)) or skip.get(fmt(c["start"]))
        old = c.get("name") or "Member"
        if not name or name == "unsure":
            n["kept"] += 1; dec.append((r["start"], old, old, "kept", conf)); continue
        if why:
            n["skipped"] += 1; dec.append((r["start"], old, old, "skipped", why)); continue
        given = name.split()[-1] if name != "Crowd" else ""
        selfname = bool(given and (given.lower() in (c.get("text") or "").lower()))
        c["name"] = c["speaker"] = name
        if old != name: c["speaker_changed_from"] = old
        n["changed" if old != name else "confirmed"] += 1
        dec.append((r["start"], old, name, ("changed" if old != name else "confirmed") + ("+CHECK-selfname" if selfname else ""), reason))
    json.dump(S, open(a.outp, "w"), ensure_ascii=False, indent=1)
    L = sh.out / "logs"
    with open(L / f"hints_{a.tag}_decisions.tsv", "w") as f:
        f.write("start\told\tnew\tdecision\twhy\n"); [f.write("\t".join(map(str, d)) + "\n") for d in dec]
    pp = [c for c in C if c.get("speaker_changed_from") and PRON.search(c.get("text") or "")]
    with open(L / f"hints_{a.tag}_pronoun_pass.tsv", "w") as f:
        f.write("start\told\tnew\ttext_ja\ttext\n")
        for c in pp: f.write(f"{fmt(c['start'])}\t{c['speaker_changed_from']}\t{c['name']}\t{c.get('text_ja','')}\t{c.get('text','')}\n")
    print(n, f"| pronoun-pass lines: {len(pp)} | decisions -> {L / f'hints_{a.tag}_decisions.tsv'}")
    write_pronoun_audit(C, audit_path, legacy=len(pp))


def write_pronoun_audit(C, path, legacy=None):
    from .pronoun_audit import select
    rows = select(C)
    path.parent.mkdir(parents=True, exist_ok=True)
    clean = lambda x: re.sub(r"[\t\r\n]+", " ", str(x or ""))
    with open(path, "w", encoding="utf-8") as f:
        f.write("start\told\tnew\trisk\ttext_ja\ttext\n")
        for c, r in rows:
            f.write("\t".join(clean(x) for x in (
                fmt(c["start"]), c["speaker_changed_from"], c.get("name") or c.get("speaker"),
                r, c.get("text_ja") or c.get("ja") or "", c.get("text") or c.get("text_en") or c.get("en") or ""
            )) + "\n")
    changed = sum(1 for c in C if c.get("speaker_changed_from"))
    extra = f", {legacy} full pronoun-pass lines" if legacy is not None else ""
    print(f"pronoun-audit: {len(rows)} flagged / {changed} changed-speaker lines{extra} -> {path}")
