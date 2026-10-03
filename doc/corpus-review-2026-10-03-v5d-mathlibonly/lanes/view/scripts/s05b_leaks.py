"""s05b_leaks: NON-denoting proof occurrences whose TEXT spells their constant, and whether a DENOTING
occurrence of the same constant lies inside the span (then the outer one is a harmless notation span
around a pointer). An uncovered one is a constant NAME the view writes as text: not a pointer, not in
BASE, invisible to NC-11 (sentinel-replaced) and to the oracle (same classifier). Labels (`prov=field`,
case alternatives) are syntax by design and are counted apart. Writes out/leaks.json."""
from __future__ import annotations

import array
import collections
import json
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, "/home/maxbrain/LeanDLLM-v5d-view")
from scmd.data.vendor import scmdb_reader as R  # noqa: E402
from scmd.data.view.source import case_label_spans, occurrence_kind, _is_config_option, DENOTING  # noqa: E402

T0 = time.time()
REL = Path("/data/scmd/scratch/v5d/ml-review/release")
OUT = Path("/data/scmd/scratch/v5d/ml-review/lanes/view/out")
n_parent = array.array("i", [0]); n_kind = bytearray(b"s"); n_part: list = [""]
for line in open(REL / "names.jsonl", encoding="utf-8"):
    p, k, x = json.loads(line)[:3]
    n_parent.append(p); n_kind.append(ord(k)); n_part.append(sys.intern(x) if isinstance(x, str) else x)


def parts_of(i):
    out = []
    while i:
        out.append((chr(n_kind[i]), n_part[i])); i = n_parent[i]
    return tuple(reversed(out))


c_name = array.array("i")
for line in open(REL / "constants.jsonl", encoding="utf-8"):
    c_name.append(json.loads(line)["name"])
_nm = {}


def name(c):
    s = _nm.get(c)
    if s is None:
        s = _nm[c] = R.display_parts(R.user_parts(parts_of(c_name[c])))
    return s


def spelled_by(text, cname):
    t = text[1:] if text.startswith("@") else text
    t = t.split(".{")[0]
    return bool(t) and (t == cname or cname.endswith("." + t))


rows = [t for t in (json.loads(l) for l in open(REL / "text" / "rows.jsonl", encoding="utf-8")) if t["status"] == "ok"]
by_mod = collections.defaultdict(list)
for t in rows:
    by_mod[t["module"]].append(t)
db = R.Database(REL)
cnt = collections.Counter()
rows_unc = collections.defaultdict(set)
consts = collections.defaultdict(collections.Counter)
samples = collections.defaultdict(list)
seen = collections.Counter()
rng = random.Random(20261003)
for mod in sorted(by_mod):
    for t in by_mod[mod]:
        recs = db.proof_records_of(t, ("occ", "tactic"))
        text = t["proof"]
        tactics = [(o["s"], o["e"], str(o.get("kind", ""))) for o in recs if o["t"] == "tactic"]
        alts = case_label_spans(text, tactics)
        refs = []
        for o in recs:
            if o["t"] == "tactic" or o.get("const") is None:
                continue
            s, e = o["s"], o["e"]
            cn = name(o["const"])
            before, after = text[max(0, s - 2):s], text[e:e + 4]
            inlab = any(a <= s and e <= b for a, b in alts)
            k = occurrence_kind(o, cn, text[s:e], before=before, after=after, case_label=inlab)
            if k is None:
                continue
            prov = o.get("prov")
            why = ("prov=field" if prov == "field" else f"prov={prov}" if prov in ("option", "auxlocal")
                   else "not_original" if not o.get("original") else "case_label" if inlab
                   else "config_option" if _is_config_option(text[s:e], cn, before, after)
                   else f"kind:{o.get('kind')}")
            refs.append((s, e, o["const"], k, why, cn))
        den = [(s, e, c) for s, e, c, k, _, _ in refs if k in DENOTING]
        for s, e, c, k, why, cn in refs:
            if k in DENOTING or not spelled_by(text[s:e], cn):
                continue
            covered = any(c2 == c and s <= s2 and e2 <= e for s2, e2, c2 in den)
            key = f"{why}|{'covered' if covered else 'UNCOVERED'}"
            cnt[key] += 1
            if not covered:
                rows_unc[why].add(t["row"])
                consts[why][cn] += 1
                seen[why] += 1
                item = {"row": t["row"], "module": mod, "const": cn, "text": text[s:e],
                        "ctx": text[max(0, s - 45):s] + "⟦" + text[s:e] + "⟧" + text[e:e + 30]}
                if len(samples[why]) < 30:
                    samples[why].append(item)
                else:
                    j = rng.randrange(seen[why])
                    if j < 30:
                        samples[why][j] = item
out = {"counts": dict(sorted(cnt.items(), key=lambda kv: -kv[1])),
       "uncovered_rows_by_rule": {k: len(v) for k, v in rows_unc.items()},
       "uncovered_rows_excluding_labels": len(set().union(*[v for k, v in rows_unc.items() if k not in ("prov=field", "case_label")]) if rows_unc else set()),
       "uncovered_constants_by_rule": {k: dict(v.most_common()) for k, v in consts.items()},
       "uncovered_rows": {k: sorted(v) for k, v in rows_unc.items() if k == "config_option"},
       "n_uncovered_constants_by_rule": {k: len(v) for k, v in consts.items()},
       "samples": samples}
(OUT / "leaks.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
print(json.dumps({k: out[k] for k in ("counts", "uncovered_rows_by_rule", "uncovered_rows_excluding_labels", "n_uncovered_constants_by_rule")}, ensure_ascii=False, indent=1))
print(f"{time.time() - T0:.0f}s")
