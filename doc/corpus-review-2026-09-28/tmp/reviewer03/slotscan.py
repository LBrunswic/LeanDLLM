"""Reviewer 03: flag suspicious slot texts in a dossier (a triage aid; every flag is then read by hand).
usage: python slotscan.py <row> [all]"""
import json, re, sys

row = int(sys.argv[1]); show_all = len(sys.argv) > 2
d = json.load(open(f"/data/scmd/scratch/v5c-review/dossiers/row_{row}.json"))
CHK = [("EMPTY", lambda t: not t.strip()),
       ("TRUNC", None),
       (":=", lambda t: re.search(r":=", t) is not None),
       ("by", lambda t: re.search(r"(?<![\w.])by(?![\w.])", t) is not None),
       ("where", lambda t: re.search(r"(?<![\w.])where(?![\w.])", t) is not None),
       ("comment", lambda t: "--" in t or "/-" in t),
       ("kw", lambda t: re.search(r"(?<![\w.])(theorem|lemma|def|abbrev|instance|structure|class|inductive)\s", t) is not None),
       ("dangling", lambda t: re.search(r"(=>|↦|<\||,|\|)\s*$", t) is not None),
       ("alt", lambda t: re.search(r"\s\|\s", t) is not None),
       ("extends", lambda t: "extends" in t)]
n_flag = 0
for s in d["slots"]:
    t = s["slot_text"]
    flags = []
    for name, f in CHK:
        if name == "TRUNC":
            if s["truncated_at_lp"]: flags.append("TRUNC")
        elif f(t):
            flags.append(name)
    n_flag += bool(flags)
    if flags or show_all:
        print(f"slot {s['j']:3d} {s['slot_tokens']:4d}tok {s['type_source']:6s} by={s['pointed_by'] or '-':12s} nrec={s['n_records_with_this_name']} {s['premise']}  FLAGS={flags}")
        print("      ", t[:300].replace("\n", "⏎"))
print("slots", len(d["slots"]), "flagged", n_flag)
