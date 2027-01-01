"""cues-diff: compare two cue JSONs for a redundant Diarizer remap.

Compares cue count, start/end bounds and normalized Japanese text. English and speaker tags are ignored.
Exit 0 + ZERO_DIFF = identical within tolerance; exit 1 = changed; exit 2 = input error.
Read-only. Segment-relative cues_ja.json files are converted to the original timeline.
"""
from __future__ import annotations
import argparse, difflib, math, sys, unicodedata
from pathlib import Path
from .common import fmt
from . import viewdata as V


def norm_ja(c):
    s = unicodedata.normalize("NFKC", V.ja(c))
    # Ignore whitespace and punctuation, but retain letters, numbers and long-vowel marks.
    return "".join(ch for ch in s if not ch.isspace() and unicodedata.category(ch)[0] not in "PZC")


def same_time(a, b, tol):
    return abs(a["start"] - b["start"]) <= tol + 1e-9 and abs(a["end"] - b["end"]) <= tol + 1e-9


def same(a, b, tol):
    return same_time(a, b, tol) and norm_ja(a) == norm_ja(b)


def compare(A, B, tol=0.01):
    """Return changes as (kind, a or None, b or None)."""
    if len(A) == len(B) and all(same(a, b, tol) for a, b in zip(A, B)):
        return []

    # Anchor on identical cues first, then align the remaining blocks by Japanese text.
    changes = []

    def pair_block(xs, ys):
        # Dynamic programming preserves order and avoids shifting every pair after an insertion.
        n, m = len(xs), len(ys)
        if n * m > 250000:
            # Very large rewritten block: use a compact fallback.
            k = min(n, m)
            for i in range(k):
                if not same(xs[i], ys[i], tol):
                    changes.append((kind(xs[i], ys[i], tol), xs[i], ys[i]))
            changes.extend(("removed", x, None) for x in xs[k:])
            changes.extend(("added", None, y) for y in ys[k:])
            return

        def cost(x, y):
            tx, ty = norm_ja(x), norm_ja(y)
            ov = max(0.0, min(x["end"], y["end"]) - max(x["start"], y["start"]))
            near = abs(x["start"] - y["start"]) <= 1.0 or ov > 0
            if tx == ty and same_time(x, y, tol):
                return 0.0
            if tx == ty and (near or abs(x["start"] - y["start"]) <= 5.0):
                return 0.3
            if near:
                return 0.8 + (0.0 if tx == ty else 0.2)
            return None

        dp = [[0.0] * (m + 1) for _ in range(n + 1)]
        bt = [[None] * (m + 1) for _ in range(n + 1)]
        for i in range(1, n + 1):
            dp[i][0], bt[i][0] = float(i), "d"
        for j in range(1, m + 1):
            dp[0][j], bt[0][j] = float(j), "a"
        for i in range(1, n + 1):
            for j in range(1, m + 1):
                best, op = dp[i - 1][j] + 1.0, "d"
                if dp[i][j - 1] + 1.0 < best:
                    best, op = dp[i][j - 1] + 1.0, "a"
                c = cost(xs[i - 1], ys[j - 1])
                if c is not None and dp[i - 1][j - 1] + c <= best:
                    best, op = dp[i - 1][j - 1] + c, "m"
                dp[i][j], bt[i][j] = best, op
        local = []
        i, j = n, m
        while i or j:
            op = bt[i][j]
            if op == "m":
                x, y = xs[i - 1], ys[j - 1]
                if not same(x, y, tol):
                    local.append((kind(x, y, tol), x, y))
                i -= 1
                j -= 1
            elif op == "d":
                local.append(("removed", xs[i - 1], None))
                i -= 1
            else:
                local.append(("added", None, ys[j - 1]))
                j -= 1
        changes.extend(reversed(local))

    # Exact keys anchor the alignment. Cues within tolerance but not exactly equal
    # fall into the blocks between anchors and are paired there.
    ka = [(round(c["start"], 3), round(c["end"], 3), norm_ja(c)) for c in A]
    kb = [(round(c["start"], 3), round(c["end"], 3), norm_ja(c)) for c in B]
    sm = difflib.SequenceMatcher(None, ka, kb, autojunk=False)
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op != "equal":
            pair_block(A[i1:i2], B[j1:j2])
    return changes


def kind(a, b, tol):
    t = not same_time(a, b, tol)
    j = norm_ja(a) != norm_ja(b)
    return "time+ja" if t and j else "time" if t else "ja"


def rng(c):
    return f"{fmt(c['start'])}-{fmt(c['end'])}"


def main(argv=None):
    ap = argparse.ArgumentParser(prog="subs cues-diff", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("before", help="earlier cues JSON, e.g. versions/v01_pre_diar_cues.json")
    ap.add_argument("after", help="later cues JSON, e.g. versions/v01_cues.json")
    ap.add_argument("--workdir", default=".", help="fallback directory for relative cue paths")
    ap.add_argument("--tol", "--tolerance", dest="tol", type=float, default=0.01,
                    help="allowed start/end difference in seconds (default 0.01)")
    ap.add_argument("--limit", type=int, default=20, help="maximum changed lines to print (default 20; 0 = all)")
    a = ap.parse_args(argv)
    if not math.isfinite(a.tol) or a.tol < 0 or a.limit < 0:
        ap.error("--tol and --limit must be >= 0")

    def path(p):
        p = Path(p)
        if not p.is_absolute() and not p.exists() and (Path(a.workdir) / p).exists():
            return Path(a.workdir) / p
        return p

    try:
        A, B = V.load(path(a.before)), V.load(path(a.after))
        if any(not math.isfinite(c[k]) for c in A + B for k in ("start", "end")):
            raise ValueError("non-finite cue timestamp")
    except (SystemExit, OSError, ValueError, KeyError, TypeError) as e:
        print(f"cues-diff: {e}", file=sys.stderr)
        raise SystemExit(2)

    changes = compare(A, B, a.tol)
    if not changes and len(A) == len(B):
        print(f"ZERO_DIFF: {len(A)} cues; timings (tol {a.tol:g}s) and JA identical")
        return
    counts = {}
    for k, _, _ in changes:
        counts[k] = counts.get(k, 0) + 1
    detail = ", ".join(f"{counts[k]} {k}" for k in ("time", "ja", "time+ja", "added", "removed") if k in counts)
    print(f"DIFF: {len(changes)} changes; cues {len(A)} -> {len(B)} ({detail})")
    shown = changes if a.limit == 0 else changes[:a.limit]
    for k, x, y in shown:
        if x is not None and y is not None:
            times = rng(x) if rng(x) == rng(y) else f"{rng(x)} -> {rng(y)}"
            if k == "time" and rng(x) == rng(y):
                times = f"{x['start']:.3f}-{x['end']:.3f} -> {y['start']:.3f}-{y['end']:.3f}"
        else:
            times = rng(x if x is not None else y)
        text = ""
        if k in ("ja", "time+ja"):
            text = f"\t{V.clean(V.ja(x), 30)} -> {V.clean(V.ja(y), 30)}"
        elif k in ("added", "removed"):
            text = "\t" + V.clean(V.ja(x if x is not None else y), 40)
        print(f"{k}\t{times}{text}")
    if len(shown) < len(changes):
        print(f"... {len(changes) - len(shown)} more (use --limit 0 to show all)")
    raise SystemExit(1)


if __name__ == "__main__":
    main()
