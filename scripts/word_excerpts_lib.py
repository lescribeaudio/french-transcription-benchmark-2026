"""Extract real word-level redlines (system output vs hand-typed gold) for chosen gold windows.

Comparison ignores case, punctuation, hyphen-vs-space and digits-vs-letters (1..20),
mirroring the "mots à corriger" metric which separates true word errors from style.
"""
import difflib, json, re, sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1] / "normalized_outputs"
SYSTEMS = sorted(p.name for p in BASE.iterdir() if p.is_dir() and p.name != "gold")
NUM = {str(i): w for i, w in enumerate(
    "zéro un deux trois quatre cinq six sept huit neuf dix onze douze treize quatorze quinze seize dix-sept dix-huit dix-neuf vingt".split())}


def norm(tok: str) -> str:
    t = tok.lower().replace("’", "'").replace("œ", "oe").replace("æ", "ae")
    t = re.sub(r"[^\w']", "", t, flags=re.UNICODE).strip("'")
    if t in NUM:
        t = NUM[t]
    return t


def tokens(text: str):
    """Sub-tokens split on whitespace and hyphens; each keeps its display text and a 'glue' flag."""
    out = []
    for raw in text.split():
        parts = raw.split("-")
        for k, p in enumerate(parts):
            disp = p + ("-" if k < len(parts) - 1 else "")
            n = norm(p)
            if n in NUM.values() and "-" in n:  # dix-sept etc. → split
                for sk, sp in enumerate(n.split("-")):
                    out.append({"d": disp if sk == 0 else "", "n": sp, "glue": k < len(parts) - 1})
                continue
            if n:
                out.append({"d": disp, "n": n, "glue": k < len(parts) - 1})
            elif out:  # pure punctuation: attach to previous display
                out[-1]["d"] += (" " if not out[-1]["glue"] else "") + p if p else ""
    return out


def join(toks):
    s = ""
    for t in toks:
        if not t["d"]:
            continue
        if s and not s.endswith("-"):
            s += " "
        s += t["d"]
    return s.strip()


def load(path: Path):
    return tokens(path.read_text(encoding="utf-8"))


def window_ops(gold, sysk, ga, gb):
    sm = difflib.SequenceMatcher(None, [g["n"] for g in gold], [s["n"] for s in sysk], autojunk=False)
    ops = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "insert":
            if ga < i1 < gb:
                ops.append({"t": "ins", "sys": join(sysk[j1:j2]), "n": j2 - j1})
            continue
        lo, hi = max(i1, ga), min(i2, gb)
        if lo >= hi:
            continue
        if tag == "equal":
            ops.append({"t": "eq", "gold": join(gold[lo:hi])})
        elif tag == "replace":
            a = j1 + round((lo - i1) * (j2 - j1) / (i2 - i1))
            b = j1 + round((hi - i1) * (j2 - j1) / (i2 - i1))
            ops.append({"t": "rep", "sys": join(sysk[a:b]), "gold": join(gold[lo:hi]), "n": max(b - a, hi - lo)})
        else:
            ops.append({"t": "del", "gold": join(gold[lo:hi]), "n": hi - lo})
    # merge consecutive eq
    merged = []
    for o in ops:
        if merged and o["t"] == "eq" and merged[-1]["t"] == "eq":
            merged[-1]["gold"] += " " + o["gold"]
        else:
            merged.append(o)
    return merged


def nrev(ops):
    return sum(o.get("n", 0) for o in ops if o["t"] != "eq")


def find(gold, phrase, start=0):
    p = [t["n"] for t in tokens(phrase)]
    g = [x["n"] for x in gold]
    for i in range(start, len(g) - len(p) + 1):
        if g[i:i + len(p)] == p:
            return i, i + len(p)
    raise SystemExit(f"not found: {phrase}")


def extract(sample, start_phrase, end_phrase, verbose=True):
    gold = load(BASE / "gold" / f"gold_sample_{sample}.txt")
    ga, _ = find(gold, start_phrase)
    _, gb = find(gold, end_phrase, ga)
    res = {}
    if verbose:
        print("GOLD:", join(gold[ga:gb]), f"({gb-ga} mots)")
    for s in SYSTEMS:
        f = BASE / s / f"sample_{sample}_text_only.txt"
        ops = window_ops(gold, load(f), ga, gb)
        res[s] = {"revisions": nrev(ops), "ops": ops}
        if verbose:
            diffs = [o for o in ops if o["t"] != "eq"]
            pretty = " | ".join(
                f"[{o['sys']}→{o['gold']}]" if o['t'] == 'rep' else f"[+{o['sys']}]" if o['t'] == 'ins' else f"[-→{o['gold']}]"
                for o in diffs)
            print(f"{s:30s} {nrev(ops):3d}  {pretty}")
    return {"gold": join(gold[ga:gb]), "goldWords": gb - ga, "systems": res}


if __name__ == "__main__":
    extract(sys.argv[1], sys.argv[2], sys.argv[3])
