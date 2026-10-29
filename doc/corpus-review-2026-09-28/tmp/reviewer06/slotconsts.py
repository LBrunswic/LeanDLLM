"""Candidate constant spellings in slot texts: identifiers (dotted pieces kept) minus the slot's own
binder names, bound variables of ∀/∃/fun/λ, sorts and keywords. Prints per slot; a human judges."""
import json, re, sys
D = "/data/scmd/scratch/v5c-review/dossiers"
ID = re.compile(r"(?<![\w.'₀-₉])([A-Za-z_α-ωΑ-Ω][\w.'₀-₉!?]*)")
SKIP = {"Type", "Prop", "Sort", "fun", "if", "then", "else", "let", "have", "show", "from", "by", "with",
        "match", "at", "in", "where", "extends", "deriving", "do", "return", "u", "v", "w", "u_1", "u_2",
        "u_3", "u_4", "max", "imax", "nat_lit", "true", "false", "True", "False", "_"}
for arg in sys.argv[1:]:
    i = int(arg)
    d = json.load(open(f"{D}/row_{i}.json"))
    tot = 0
    for s in d["slots"]:
        t = s["slot_text"]
        bound = set(re.findall(r"[({\[⦃]\s*([^:(){}\[\]⦃⦄]+?)\s*:", t))
        names = set()
        for b in bound:
            names.update(b.split())
        names.update(re.findall(r"(?:∀|∃|fun|λ|∃!)\s+([^,:=>]+?)\s*(?:,|:|=>|↦)", t) and
                     " ".join(re.findall(r"(?:∀|∃|fun|λ|∃!)\s+([^,:=>]+?)\s*(?:,|:|=>|↦)", t)).replace("(", " ").replace(")", " ").split() or [])
        cands = []
        for m in ID.finditer(t):
            x = m.group(1)
            if x in SKIP or x in names or (len(x) <= 2 and "." not in x and not x[0].isupper()):
                continue
            if len(x) == 1:
                continue
            cands.append(x)
        tot += len(cands)
        print(f"  P{s['j']:<3} n={len(cands):<3} {cands}")
    print("  total candidates", tot)
