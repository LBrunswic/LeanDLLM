"""Heuristic count of constant-like identifiers spelled in each slot text (for hand-checking)."""
import json, re, sys
ROOT = "/data/scmd/scratch/v5c-review/dossiers"
KW = {"Type", "Sort", "Prop", "fun", "by", "where", "deriving", "calc", "abbrev", "def", "theorem", "lemma",
      "rw", "simp", "exact", "intro", "rintro", "rfl", "at", "with", "match", "if", "then", "else", "let", "have",
      "show", "from", "this", "in", "do", "extends", "instance", "structure", "class", "inductive", "max", "imax",
      "using", "only", "omega", "decide", "trivial", "infer_instance", "outParam", "semiOutParam", "noncomputable",
      "protected", "private", "open", "_root_"}
IDENT = re.compile(r"(?<![\w.'₀-₉])([A-Za-z_𝓞𝓝][\w'₀-₉!?]*(?:\.[A-Za-z_][\w'₀-₉!?]*)*)")
def binders(t):
    b = set()
    for m in re.finditer(r"[(\[{⦃]\s*([^:()\[\]{}⦃⦄]+?)\s*:", t):
        for x in m.group(1).split():
            b.add(x)
    for m in re.finditer(r"(?:∀|∃|fun|λ|∃!|⨆|⨅|∑|∏)\s+([^,:=>↦]+?)(?:\s*[,:]|\s*=>|\s*↦)", t):
        for x in re.split(r"[\s()⟨⟩]+", m.group(1)):
            if x: b.add(x)
    for m in re.finditer(r"\((\w+)\)", t):
        b.add(m.group(1))
    return b
def count(t):
    b = binders(t)
    out = []
    for m in IDENT.finditer(t):
        tok = m.group(1)
        head = tok.split(".")[0]
        if tok in KW or head in b or tok in b:
            # field notation on a bound local: count the projection part
            if "." in tok and head in b:
                out.extend("." + p for p in tok.split(".")[1:])
            continue
        if len(tok) <= 2 and tok[0].isupper() and "." not in tok:
            continue  # R, M, K, A, L: section variables
        if len(tok) == 1 or re.fullmatch(r"u(_\d+)?|v|w|__", tok):
            continue
        # a `where` field label: identifier directly followed by binders and `:=`
        after = t[m.end():m.end()+40]
        if re.match(r"(?:\s+[\w_']+)*\s*:=", after) and not re.search(r"(?:have|let)\s*$", t[:m.start()]):
            continue
        out.append(tok)
    for m in re.finditer(r"\)\.([A-Za-z_][\w'₀-₉]*)", t):
        out.append("." + m.group(1))
    return out
row = sys.argv[1]
d = json.load(open(f"{ROOT}/row_{row}.json"))
tot = 0
for s in d["slots"]:
    c = count(s["slot_text"])
    tot += len(set(c))
    print(s["j"], len(set(c)), sorted(set(c)))
print("TOTAL distinct-per-slot:", tot)
