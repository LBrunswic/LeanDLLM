"""s08_spelled: every NC-11 hit the view's builder found (`spelled_outside_reference`, replay field
`spelled`), classified, so the 595 refusals can be split into database gaps and checker artefacts.

NC-11 (`scmd.data.compliance.unreferenced_occurrences`) is LEXICAL: `lean_atoms` + the name resolver
over the row's text with every reference span replaced by a sentinel. It has no grammar, so a token in
a non-term position can resolve to a same-named constant of the row's namespace. Classes (lexical,
on the hit's stored context; each class's precision is then JUDGED by reading a seeded sample):
- recorded shapes (`compliance.UNRECORDED_SHAPES`): known Lean/scmd-bench gaps GAP-M2-036/037/038;
- `universe_level`: the token sits where a universe level goes (`Type w`, `Sort u`, `max u w`, inside
  `.{…}`, `w + 1`) - a level variable, not a term: a checker false positive;
- `open_namespace`: the token follows `open`/`open scoped` (`open scoped Fin.CommRing in`) - a
  namespace, not a constant: a checker false positive;
- `short_unqualified`: an undotted token of at most 3 identifier characters (`h`, `f₁`) - in every
  case read so far a LOCAL the database left uncanonical, which the resolver captured;
- `statement_written_name` / `proof_written_name`: the token is the constant's full name or a dotted
  suffix of at least two components - a constant written out with no reference span: a database
  span gap (render or occurrence record), unless the sample says otherwise;
- `other`.
Writes out/spelled.json (counts, row-level outcome, samples)."""
from __future__ import annotations

import collections
import json
import random
import re
from pathlib import Path

OUT = Path("/data/scmd/scratch/v5d/ml-review/lanes/view/out")
UNIV_LEFT = re.compile(r"(?:\bType|\bSort|\bmax|\bimax)\s*\(?\s*$|\.\{[^}⟦]*$")
UNIV_RIGHT = re.compile(r"^\s*\+\s*\d")
OPEN_LEFT = re.compile(r"\bopen(?:\s+scoped)?(?:\s+[\w.'₀-₉]+)*\s*$")
SHORT = re.compile(r"^[^\W\d][\w'₀-₉]{0,2}$")


def classify(h: dict) -> str:
    if h["shape"]:
        return "recorded:" + h["shape"]
    ctx = h["ctx"]
    i, j = ctx.index("⟦"), ctx.index("⟧")
    left, tok, right = ctx[:i], ctx[i + 1:j], ctx[j + 1:]
    if UNIV_LEFT.search(left) or (UNIV_RIGHT.match(right) and "." not in tok):
        return "universe_level"
    if OPEN_LEFT.search(left.split("\n")[-1]):
        return "open_namespace"
    if "." not in tok and SHORT.match(tok):
        return "short_unqualified"
    c = h["constant"]
    if tok == c or (tok.count(".") >= 1 and c.endswith("." + tok)):
        return f"{h['part'] if h['part'] == 'proof' else 'statement'}_written_name"
    return "other"


FALSE_POSITIVE = {"universe_level", "open_namespace", "short_unqualified"}
hits_by_class = collections.Counter()
rows_by_outcome = collections.Counter()
first_match_outcome = collections.Counter()
samples = collections.defaultdict(list)
rng = random.Random(20261003)
seen = collections.Counter()
consts = collections.defaultdict(collections.Counter)
for line in open(OUT / "replay_rows.jsonl", encoding="utf-8"):
    o = json.loads(line)
    hs = o.get("spelled")
    if not hs:
        continue
    cls = [classify(h) for h in hs]
    for h, k in zip(hs, cls):
        hits_by_class[k] += 1
        consts[k][h["constant"]] += 1
        seen[k] += 1
        item = {"row": o["row"], "module": o["module"], "part": h["part"], "token": h["token"],
                "constant": h["constant"], "ctx": h["ctx"]}
        if len(samples[k]) < 25:
            samples[k].append(item)
        else:
            m = rng.randrange(seen[k])
            if m < 25:
                samples[k][m] = item
    ks = set(cls)
    if ks <= FALSE_POSITIVE:
        out = "only_checker_false_positive_classes"
    elif any(k.startswith("recorded:") for k in ks) and not (ks - FALSE_POSITIVE - {k for k in ks if k.startswith("recorded:")}):
        out = "recorded_gap_shapes(+fp)"
    else:
        out = "has_unrecorded_written_name_or_other"
    rows_by_outcome[out] += 1
    if o["reason"] == "spelled_outside_reference":
        first_match_outcome[out] += 1
res = {"hits_by_class": dict(hits_by_class.most_common()),
       "rows_any_reason_by_outcome": dict(rows_by_outcome),
       "rows_refused_as_spelled_by_outcome": dict(first_match_outcome),
       "top_constants_by_class": {k: dict(v.most_common(15)) for k, v in consts.items()},
       "samples": samples}
(OUT / "spelled.json").write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n")
print(json.dumps({k: v for k, v in res.items() if k not in ("samples", "top_constants_by_class")}, indent=1))
