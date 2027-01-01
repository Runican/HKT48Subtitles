"""patch-en PATCHES.tsv: apply crop-resolved EN/speaker fixes to en_maps by key.

PATCHES.tsv rows: <seg>:<idx> \\t <Full Name or '='> \\t <EN>   ('=' keeps the current speaker; '#' comments).
Also accepts en_maps/<seg>_a.tsv / _b.tsv split sheets. Prints keys that matched nothing.
"""
import argparse, glob, os
from .common import Show


def main(argv=None):
    ap = argparse.ArgumentParser(prog="subs patch-en", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("patches"); ap.add_argument("--workdir", default=".")
    a = ap.parse_args(argv); W = str(Show(a.workdir).w); P = {}
    for ln in open(a.patches, encoding="utf-8"):
        if ln.strip() and not ln.startswith("#"):
            k, n, t = ln.rstrip("\n").split("\t"); P[k] = (n, t)
    done = set()
    for f in glob.glob(f"{W}/en_maps/*.tsv"):
        b = os.path.basename(f)[:-4]; slug = b.rsplit("_", 1)[0] if b.endswith(("_a", "_b")) else b
        L = open(f, encoding="utf-8").read().splitlines(); ch = 0
        for j, ln in enumerate(L):
            p = ln.split("\t"); k = f"{slug}:{p[0]}"
            if k in P:
                n, t = P[k]; L[j] = f"{p[0]}\t{p[1] if n == '=' else n}\t{t}"; ch += 1; done.add(k)
        if ch: open(f, "w", encoding="utf-8").write("\n".join(L) + "\n"); print(f, ch)
    print("missing", set(P) - done)
