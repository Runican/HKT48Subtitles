"""Shared helpers for the fixed HKT speaker-hint remap command.

Reuses the repo helpers (diar_common: nz, sha256, load_embedder, embed_chunk, load_bank)
without copying them. Everything here is read-only with respect to show folders, the
voice bank and the HKT48Subtitles repo.
"""
import csv, difflib, hashlib, json, os, re, sys
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True

REPO = Path("/home/box/shared/repos/HKT48Subtitles")
BANK = REPO / "assets/diarization/bank"
LAB_SCRIPTS = Path("/workspace/work/diarization_lab/repo_package/scripts")
LAB_MODEL = Path("/workspace/work/diarization_lab/.cache_models/wespeaker/voxceleb_resnet293_LM.onnx")
E17_DIR = Path("/workspace/work/diarization_lab/E17_overlap_detect")
OSD_PY = Path("/workspace/work/.venv_osd/bin/python")

for _p in (REPO / "assets/diarization/scripts", LAB_SCRIPTS):
    if (_p / "diar_common.py").exists():
        sys.path.insert(0, str(_p))
        DIAR_COMMON_PATH = _p / "diar_common.py"
        break
else:
    raise SystemExit("diar_common.py not found in repo or lab package")
import diar_common  # noqa: E402
from diar_common import nz, sha256, MODEL_SHA256  # noqa: E402

SR = 16000
NONPERSON = {"Crowd", "Fan", "All", "Multiple"}
HINT_HDR_10 = ["start", "end", "segment", "current_tag", "ja_text", "hint_name", "confidence",
               "top_cos", "margin", "runner_up"]
HINT_HDR_11 = HINT_HDR_10 + ["top_candidate"]
OV_HDR = ["cue_start", "cue_end", "segment", "text", "ja_text", "main_speaker", "main_confidence",
          "second_voice", "change_from", "change_to", "change_time", "conf", "margin", "sl", "sr",
          "n_cands", "source_mode", "cat"]

# Same cheer dictionary as the 261228 / 261229 runs (diarization/cheers.py).
CHEER_TOKENS = ["ありがとうございました", "ありがとうございます", "ありがとう", "よろしくおねがいします",
                "よろしくお願いします", "よろしく", "お願いします", "お願いしまーす", "イェーイ", "イエーイ",
                "いぇーい", "はーい", "おめでとうございまーす", "おめでとうございます", "おめでとう"]


class RemapError(SystemExit):
    def __init__(self, msg, code=2):
        super().__init__(code)
        self.msg = msg


def is_pure_cheer(ja):
    t = re.sub(r"[\s、。，．,.!！?？~〜ー…・「」『』()（）]", "", ja or "")
    t = t.replace("ー", "")
    if not t:
        return False
    toks = sorted([re.sub("ー", "", x) for x in CHEER_TOKENS], key=len, reverse=True)
    changed = True
    while t and changed:
        changed = False
        for tok in toks:
            if t.startswith(tok):
                t = t[len(tok):]
                changed = True
                break
    return t == ""


def blocked_label(tag, ja):
    if tag in NONPERSON:
        return "nonperson_" + tag
    if is_pure_cheer(ja):
        return "pure_cheer"
    return None


def t2s(s):
    h, m, x = s.split(":")
    return int(h) * 3600 + int(m) * 60 + float(x)


def fmt(t):
    cs = int(round(t * 100))
    h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000)
    return f"{h}:{m:02d}:{cs / 100:05.2f}"


def clean(v):
    return str(v).replace("\t", " ").replace("\n", " ").replace("\r", " ").replace('"', "'")


def clean_en(v):
    # Overlap "text" column: previous remaps replaced tabs/newlines but kept quote characters.
    return str(v).replace("\t", " ").replace("\n", " ").replace("\r", " ")


def rd(p):
    with open(p, encoding="utf-8") as f:
        return list(csv.reader(f, delimiter="\t", quoting=csv.QUOTE_NONE))


def tsv_text(rows):
    return "\n".join("\t".join(map(str, r)) for r in rows) + "\n"


def parse_ass(p):
    out = []
    for ln in Path(p).read_text(encoding="utf-8-sig").splitlines():
        if ln.startswith("Dialogue:"):
            x = ln[len("Dialogue:"):].strip().split(",", 9)
            out.append(dict(start=x[1], end=x[2], name=x[4], text=x[9]))
    return out


def load_cues(p):
    d = json.loads(Path(p).read_text(encoding="utf-8"))
    return d if isinstance(d, list) else d["cues"]


def cue_speaker(c):
    return c.get("speaker", c.get("name"))


def cue_en(c):
    for k in ("text_en", "en", "text"):
        if c.get(k) is not None:
            return c[k]
    return ""


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def find_model():
    for p in (LAB_MODEL, Path(diar_common.DEFAULT_MODEL)):
        if p.exists():
            return p
    raise RemapError(f"WeSpeaker model not found at {LAB_MODEL}")


# ---------------------------------------------------------------- alignment
def _norm(t):
    return re.sub(r"[\W_]+", "", t or "")


def _sim(a, b):
    a, b = _norm(a), _norm(b)
    if a == b:
        return 1.0
    return difflib.SequenceMatcher(None, a, b, autojunk=False).ratio()


def _group_cost(ps, cs, group):
    """Cost of matching old cues ps to new cues cs (times in seconds, text_ja)."""
    s, e = ps[0]["start"], ps[-1]["end"]
    s2, e2 = cs[0]["start"], cs[-1]["end"]
    inter = max(0.0, min(e, e2) - max(s, s2))
    union = max(e, e2) - min(s, s2)
    txt = "".join(p["text_ja"] for p in ps)
    txt2 = "".join(c["text_ja"] for c in cs)
    exact = (s, e) == (s2, e2)
    if exact and txt == txt2:
        return 0.0
    if inter <= 0:
        gap = max(s, s2) - min(e, e2)
        if not (len(ps) == 1 and len(cs) == 1 and txt == txt2 and gap <= 5):
            return None
    return (.5 * (1 - inter / max(union, 1e-9)) + .5 * (1 - _sim(txt, txt2))
            + (0 if exact else .02) + (0.1 if group else 0))


def _merge_ok(ps, c):
    """A merge (N old -> 1 new) needs every old part to overlap the new cue; otherwise a removed
    neighbour plus a retimed cue (261227 v02 1:26:15) would be read as a merge."""
    return all(min(p["end"], c["end"]) - max(p["start"], c["start"]) > 0 for p in ps)


def _split_ok(o, cs):
    """A re-split (1 old -> N new) is accepted only when the new parts together cover the old cue
    and carry essentially the same Japanese text. Inserted lines next to a retimed cue (261229
    closing, 261227 v02) fail this and become added cues plus a 1:1 match instead."""
    s, e = cs[0]["start"], cs[-1]["end"]
    inter = max(0.0, min(e, o["end"]) - max(s, o["start"]))
    union = max(e, o["end"]) - min(s, o["start"])
    if inter / max(union, 1e-9) < 0.6:
        return False
    for c in cs:
        if min(c["end"], o["end"]) - max(c["start"], o["start"]) < 0.5 * (c["end"] - c["start"]):
            return False
    txt = "".join(c["text_ja"] for c in cs)
    return _sim(o["text_ja"], txt) >= 0.75


def align(old, new, band=20):
    """Monotonic alignment by time and Japanese text (cue ids are renumbered between versions).

    Same DP as the 261228/261229 remap scripts (1:1, N:1 merges, deletions, insertions), plus
    1:N re-split transitions. Returns a list of (old_indices, new_indices) groups in order.
    """
    n, m = len(old), len(new)
    INF = 1e18
    back = {(0, 0): None}
    cost = {(0, 0): 0.0}

    def offer(i, j, k, pi, pj):
        st = (i, j)
        if abs(i - j) > band:
            return
        if k < cost.get(st, INF) - 1e-12:
            cost[st] = k
            back[st] = (pi, pj)

    for i in range(n + 1):
        lo, hi = max(0, i - band), min(m, i + band)
        for j in range(lo, hi + 1):
            if (i, j) not in cost:
                continue
            k = cost[(i, j)]
            if i < n:
                offer(i + 1, j, k + 1.5, i, j)
            if j < m:
                offer(i, j + 1, k + 1.5, i, j)
            if i < n and j < m:
                pc = _group_cost([old[i]], [new[j]], False)
                if pc is not None:
                    offer(i + 1, j + 1, k + pc, i, j)
                for cnt in range(2, 5):
                    if i + cnt <= n and _merge_ok(old[i:i + cnt], new[j]):
                        pc = _group_cost(old[i:i + cnt], [new[j]], True)
                        if pc is not None:
                            offer(i + cnt, j + 1, k + pc, i, j)
                for cnt in range(2, 5):
                    if j + cnt <= m and _split_ok(old[i], new[j:j + cnt]):
                        pc = _group_cost([old[i]], new[j:j + cnt], True)
                        if pc is not None:
                            offer(i + 1, j + cnt, k + pc + 0.3, i, j)
    mapping = []
    cur = (n, m)
    if cur not in back:
        raise RemapError("alignment failed: cue lists differ too much to align")
    while cur != (0, 0):
        i, j = back[cur]
        mapping.append((list(range(i, cur[0])), list(range(j, cur[1]))))
        cur = (i, j)
    mapping.reverse()
    return mapping


# ---------------------------------------------------------------- centroids
def load_centroids(D, cfg):
    """Return (CENT dict, source string). Uses saved centroids when present, otherwise rebuilds
    them exactly as save_centroids.py does (seed means + guest bank prototypes) and verifies
    that they reproduce the Pass D scores."""
    D = Path(D)
    cast = list(cfg["cast"])
    guests = list(cfg.get("bank_guest_candidates") or [])
    if (D / "centroids.npz").exists():
        with np.load(D / "centroids.npz", allow_pickle=False) as z:
            cent = {str(n): z["centroids"][i].copy() for i, n in enumerate(z["names"])}
        if (D / "centroids.json").exists():
            cj = json.loads((D / "centroids.json").read_text(encoding="utf-8"))
            if list(cj) == list(cent):
                for n in cent:
                    if not np.allclose(cent[n], np.asarray(cj[n], dtype=np.float32), atol=1e-7):
                        raise RemapError(f"centroids.npz and centroids.json disagree for {n}")
        return cent, "centroids.npz"
    # Rebuild.
    P = cfg["params"]
    mc = json.loads((D / "cache/show_emb.json").read_text())
    seeds = list(csv.DictReader(open(D / "seed_cues.tsv", encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE))

    def centre(X):
        m = np.mean(X, 0)
        return m / np.linalg.norm(m)

    cent = {}
    for nme in cast:
        X = [nz(mc[s["start"] + "|" + s["end"]]) for s in seeds if s["seed_member"] == nme]
        if not X:
            raise RemapError(f"cannot rebuild centroid: no seeds for {nme}")
        cent[nme] = centre(X)
    if guests:
        bdir = D / "bank_committed"
        idx = json.load(open(bdir / "index.json", encoding="utf-8")) if (bdir / "index.json").exists() else {"files": []}
        complete = bool(idx["files"]) and all((bdir / f[k]).exists() for f in idx["files"] for k in ("npz", "json"))
        if not complete:
            # Older snapshots list bank files that were not copied; the remap scripts of those
            # shows read the committed repo bank instead (read-only).
            bdir = BANK
        bank = diar_common.load_bank(bdir)
        for nme in guests:
            X = [nz(b["emb"]) for b in bank if b["speaker"] == nme
                 and (b["clean"] is True or (P["bank_allow_unknown_clean"] and b["clean"] == "unknown"))
                 and not (P["bank_exclude_outro"] and b.get("segment") == "outro")
                 and not any(x in str(b["show"]) for x in cfg.get("exclude_bank_shows", []))
                 and b["end"] - b["start"] >= P["min_dur"]]
            if len(X) < P["bank_min_lines"]:
                raise RemapError(f"cannot rebuild guest centroid for {nme}: {len(X)} bank lines")
            cent[nme] = centre(X)
    return cent, "rebuilt from seed_cues.tsv + cache/show_emb.json + bank_committed"


def verify_centroids(cent, D, cfg, passd_hints_json):
    """Check centroids reproduce Pass D top candidate / runner-up / score. Returns (ok, n)."""
    D = Path(D)
    cache = D / "cache/show_emb.json"
    if not cache.exists() or not Path(passd_hints_json).exists():
        return None, 0
    mc = json.loads(cache.read_text())
    P0 = json.loads(Path(passd_hints_json).read_text(encoding="utf-8"))
    cast = list(cfg["cast"])
    guests = list(cfg.get("bank_guest_candidates") or [])
    gw = set(cfg.get("guest_windows") or [])
    ok = n = 0
    for h in P0:
        if h.get("score", "") == "":
            continue
        k = h["start"] + "|" + h["end"]
        if k not in mc or mc[k] is None:
            continue
        e = nz(mc[k])
        pool = guests if h["segment"] in gw else cast
        sc = sorted(((float(e @ cent[x]), x) for x in pool), reverse=True)
        n += 1
        if sc[0][1] == h["top_candidate"] and sc[1][1] == h["runner_up"] and abs(round(sc[0][0], 3) - float(h["score"])) < 1.5e-3:
            ok += 1
    return ok, n
