"""s05c: rows whose proof has a REAL constant the view's config-option rule (source._is_config_option)
reads as a tactic option: written as text, not a pointer, not in BASE. Only the 1,126 candidate rows
from out/leaks.json are re-read. Writes out/option_misfires.json."""
import array, collections, json, re, sys
from pathlib import Path
sys.path.insert(0, "/home/maxbrain/LeanDLLM-v5d-view")
from scmd.data.vendor import scmdb_reader as R
from scmd.data.view.source import case_label_spans, occurrence_kind, _is_config_option, DENOTING
REL = Path("/data/scmd/scratch/v5d/ml-review/release"); OUT = Path("/data/scmd/scratch/v5d/ml-review/lanes/view/out")
want = set(json.loads((OUT / "leaks.json").read_text())["uncovered_rows"]["config_option"])
n_parent = array.array("i", [0]); n_kind = bytearray(b"s"); n_part = [""]
for line in open(REL / "names.jsonl", encoding="utf-8"):
    p, k, x = json.loads(line)[:3]; n_parent.append(p); n_kind.append(ord(k)); n_part.append(x)
def parts_of(i):
    out = []
    while i:
        out.append((chr(n_kind[i]), n_part[i])); i = n_parent[i]
    return tuple(reversed(out))
c_name = array.array("i")
for line in open(REL / "constants.jsonl", encoding="utf-8"):
    c_name.append(json.loads(line)["name"])
name = lambda c: R.display_parts(R.user_parts(parts_of(c_name[c])))
rows = [t for t in (json.loads(l) for l in open(REL / "text" / "rows.jsonl", encoding="utf-8")) if t["row"] in want]
rep = {}
for l in open(OUT / "replay_rows.jsonl"):
    o = json.loads(l); rep[o["row"]] = o["reason"]
db = R.Database(REL)
cfg = lambda n: bool(re.search(r"(Config|Cfg)\.[^.]+$", n))
hits = []
for t in sorted(rows, key=lambda t: t["module"]):
    recs = db.proof_records_of(t, ("occ", "tactic")); text = t["proof"]
    alts = case_label_spans(text, [(o["s"], o["e"], str(o.get("kind", ""))) for o in recs if o["t"] == "tactic"])
    for o in recs:
        if o["t"] == "tactic" or o.get("const") is None or o.get("prov") not in ("term", "syntax") or not o.get("original"):
            continue
        s, e = o["s"], o["e"]; cn = name(o["const"])
        if any(a <= s and e <= b for a, b in alts) or not _is_config_option(text[s:e], cn, text[max(0, s - 2):s], text[e:e + 4]):
            continue
        if cfg(cn):
            continue
        left = text[max(0, s - 3):s]
        shape = "simp_erase" if re.search(r"[\[,]\s*-$", left) else "named_arg" if text[e:e + 4].lstrip().startswith(":=") else "minus"
        hits.append({"row": t["row"], "reason": rep.get(t["row"]), "const": cn, "shape": shape,
                     "ctx": text[max(0, s - 40):s] + "⟦" + text[s:e] + "⟧" + text[e:e + 25]})
r = {"occurrences": len(hits), "rows": len({h["row"] for h in hits}),
     "rows_emitted": len({h["row"] for h in hits if h["reason"] == "emitted"}),
     "by_shape": dict(collections.Counter(h["shape"] for h in hits)), "examples": hits[:40]}
(OUT / "option_misfires.json").write_text(json.dumps(r, indent=1, ensure_ascii=False) + "\n")
print(json.dumps({k: v for k, v in r.items() if k != "examples"}))
for h in hits[:8]: print(h["row"], h["reason"], h["shape"], h["const"], "|", h["ctx"].replace("\n", "⏎"))
