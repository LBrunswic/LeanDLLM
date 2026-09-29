"""LEXICAL ESTIMATE of constants spelled inside slot texts (reviewer00 scratch). Counts identifier tokens that are
qualified (A.b), or capitalised and >=2 chars, or equal to the last component of any dep of this row / a small
lowercase-constant list; excludes names bound inside the slot text and Lean keywords/sorts. Field notation `x.foo`
counts `.foo` once. Approximate by construction."""
import json, re, sys
i = int(sys.argv[1])
d = json.load(open(f"/data/scmd/scratch/v5c-review/dossiers/row_{i}.json"))
last = {n.split(".")[-1] for n in (s["premise"] for s in d["slots"]) if n}
LOWER = {"span", "range", "id", "star", "sInf", "sSup", "exp", "log", "card", "ncard", "det", "val", "sum",
         "prod", "toFinset", "support", "asIdeal", "adicCompletion", "restrict", "succ", "symm", "outParam",
         "finrank", "comap", "map", "ker", "pow", "inv", "tan", "sin", "cos", "rexp"} | last
KW = {"Type", "Sort", "Prop", "fun", "where", "by", "let", "have", "show", "from", "if", "then", "else", "do",
      "match", "with", "at", "in", "_", "Type*", "max", "imax"}
IDENT = re.compile(r"[A-Za-z_Ͱ-Ͽἀ-῿𝓞ℓ][A-Za-z0-9_'Ͱ-Ͽ₀-₟!?₀-₉ᵢ]*(?:\.[A-Za-z_Ͱ-Ͽ][A-Za-z0-9_'Ͱ-Ͽ₀-₟!?₀-₉]*)*")
tot = 0; per = {}
for s in d["slots"]:
    t = s["slot_text"]
    bound = set()
    for m in re.finditer(r"[({⦃\[∀∃λ]\s*([^:()\[\]{}⦃⦄,]+?)\s*:", t):
        bound.update(m.group(1).split())
    for m in re.finditer(r"(?:fun|∀|∃|λ)\s+([^,=>:]+?)\s*(?:=>|↦|,|:)", t):
        bound.update(re.sub(r"[()]", " ", m.group(1)).split())
    n = 0
    for m in IDENT.finditer(t):
        tok = m.group(0); prev = t[m.start()-1:m.start()] if m.start() else ""
        if prev == ".":  # field notation continuation
            n += 1; continue
        if tok in KW or tok in bound: continue
        head = tok.split(".")[0]
        if "." in tok and head in bound:   # x.foo on a bound local -> field constant
            n += 1; continue
        if "." in tok or (tok[0].isupper() and len(tok) >= 2) or tok in LOWER:
            n += 1
    per[s["j"]] = n; tot += n
print("total", tot); print(per)
