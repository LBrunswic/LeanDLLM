"""MEASURED: does a hand-a row's STATEMENT render use a notation that is LOCAL to its source file?
For each row: collect the quoted tokens of every `local notation`/`local notation3`/`local infix(l|r)`/
`local prefix`/`local postfix`/`scoped[...]`-free local syntax line in text/src/<module>.lean; report
the tokens that occur in the statement render, with the statement spans covering them.
Reads dossiers/<row>.json and release/text/src/<module>.lean only."""
import json, re
from pathlib import Path
ROOT = Path("/data/scmd/scratch/v5d/ml-review")
LOC = re.compile(r'^\s*local\s+(notation3?|infixl?|infixr|prefix|postfix)\b(.*)$')
QUOTED = re.compile(r'"([^"]+)"')
rows = json.loads((ROOT / "sample.json").read_text())["hand-a"]
hits = {}
for r in rows:
    d = json.loads((ROOT / "dossiers" / f"{r}.json").read_text())
    st = d["statement"]
    if not st or not st["text"]:
        continue
    src = Path(d["source"]["path_node1"]).read_text()
    toks = set()
    for ln in src.split("\n"):
        m = LOC.match(ln)
        if m:
            for q in QUOTED.findall(m.group(2)):
                q = q.strip()
                if q:
                    toks.add(q)
    t = st["text"]
    found = []
    for q in sorted(toks):
        # token match: not part of a longer identifier
        for m in re.finditer(re.escape(q), t):
            a, b = m.span()
            before = t[a-1] if a > 0 else " "
            after = t[b] if b < len(t) else " "
            if q[0].isalnum() and (before.isalnum() or before in "_'.₀₁₂₃₄₅₆₇₈₉"):
                continue
            if q[-1].isalnum() and (after.isalnum() or after in "_'₀₁₂₃₄₅₆₇₈₉"):
                continue
            spans = [(sp[2], sp[4]) for sp in st["spans"] if sp[0] <= a and b <= sp[1] and sp[3] is not None and sp[1]-sp[0] <= len(q)+2]
            found.append((q, a, spans))
    if found:
        hits[r] = {"module": d["module"], "local_tokens": sorted(toks), "uses": found}
for r, v in hits.items():
    print(r, v["module"], v["local_tokens"], [(q, a, s) for q, a, s in v["uses"]][:12])
print("rows whose statement uses a file-local notation:", len(hits))
(Path(__file__).parent / "localnot.json").write_text(json.dumps(hits, ensure_ascii=False, indent=1))
