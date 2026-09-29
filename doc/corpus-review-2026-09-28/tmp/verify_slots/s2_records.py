"""verify_slots step 2 — one pass over canon_v9/records.jsonl (8.7 GB append log), my own reader.

Collects, with the declaration ordinal counted over EVERY decl of EVERY line (the `prov` convention):
  prem[name]  the FIRST record carrying `name` and a truthy pp_type (the build's premise_universe rule),
              for every premise the shard's slots cite
  rowrec[ord] every shard row's own record
  typedecls   every decl whose keyword is structure / class / inductive (all lines, superseded included)
  line_mod    module of each line (so superseded lines can be told from canonical ones)
  mismatch    every decl whose elaborator full_name does not end with its written declId
  pp_names    the set of every full_name that carries a pp_type anywhere
"""
import json, pickle, re, sys, time
from collections import Counter
from pathlib import Path
import numpy as np

T0 = time.time()
OUT = Path("/data/scmd/scratch/v5c-review/tmp/verify_slots")
RECORDS = Path("/data/scmd/corpus/v5_p2m_gcp/canon_v9/records.jsonl")
SH = Path("/data/scmd/shards/corpus_v5c")

meta = pickle.load(open(OUT / "names.pkl", "rb"))
need = set(meta["names"])
prov = np.memmap(SH / "prov.u16", dtype=np.uint16, mode="r").astype(np.int64)
ords = (prov[0::2] << 16) | prov[1::2]
row_of_ord = {int(o): r for r, o in enumerate(ords)}
assert len(row_of_ord) == len(ords), "two rows share an ordinal"
print("need", len(need), "row ordinals", len(row_of_ord), flush=True)

FIELDS = ("keyword", "source_name", "stmt_source", "pp_type", "file", "module", "char_start", "char_end",
          "decl_start", "name_pos", "value_sep", "prefix_source", "is_private", "stx_kind", "full_name")
TYPEKW = {"structure", "class", "inductive"}
UNIV = re.compile(r"\.\{[^}]*\}$")


def written_matches(full, src):
    s = UNIV.sub("", (src or "").strip())
    if not s:
        return None
    if s.startswith("_root_."):
        s = s[len("_root_."):]
    return full == s or full.endswith("." + s)


prem, rowrec, typedecls, line_mod, mismatch = {}, {}, [], [], []
pp_names = set()
kw_total, kw_mis = Counter(), Counter()
ordinal = 0
with RECORDS.open("r", encoding="utf-8") as fh:
    for li, line in enumerate(fh):
        rec = json.loads(line)
        line_mod.append((rec.get("module") or "", rec.get("library") or "", len(rec.get("decls") or ())))
        for d in rec.get("decls") or ():
            n = d.get("full_name")
            pp = d.get("pp_type")
            if pp:
                pp_names.add(n)
            kw = d.get("keyword") or ""
            if n in need and n not in prem and pp:
                prem[n] = {k: d.get(k) for k in FIELDS} | {"ord": ordinal, "line": li}
            r = row_of_ord.get(ordinal)
            if r is not None:
                rowrec[r] = {k: d.get(k) for k in FIELDS} | {"ord": ordinal, "line": li,
                            "proof_len": len(d.get("proof_source") or "")}
            if kw in TYPEKW:
                typedecls.append({"line": li, "ord": ordinal, "full_name": n, "source_name": d.get("source_name"),
                                  "keyword": kw, "file": d.get("file"), "module": d.get("module"),
                                  "name_pos": d.get("name_pos"), "decl_start": d.get("decl_start"),
                                  "stmt_head": (d.get("stmt_source") or "")[:600],
                                  "stmt_len": len(d.get("stmt_source") or ""), "has_pp": bool(pp),
                                  "pp_head": (pp or "")[:300], "value_sep": d.get("value_sep"),
                                  "proof_head": (d.get("proof_source") or "")[:300]})
            wm = written_matches(n or "", d.get("source_name"))
            kw_total[kw] += 1
            if wm is False:
                kw_mis[kw] += 1
                mismatch.append((li, ordinal, n, d.get("source_name"), kw, d.get("file"), d.get("module"),
                                 bool(pp)))
            ordinal += 1
        if li % 10000 == 0:
            print(li, ordinal, f"{time.time()-T0:.0f}s", flush=True)
print("lines", len(line_mod), "decls", ordinal, "prem", len(prem), "rowrec", len(rowrec),
      "typedecls", len(typedecls), "mismatch", len(mismatch), f"{time.time()-T0:.0f}s", flush=True)
pickle.dump({"prem": prem, "rowrec": rowrec, "typedecls": typedecls, "line_mod": line_mod,
             "mismatch": mismatch, "kw_total": kw_total, "kw_mis": kw_mis, "n_decls": ordinal},
            open(OUT / "records_extract.pkl", "wb"), protocol=5)
pickle.dump(pp_names, open(OUT / "pp_names.pkl", "wb"), protocol=5)
print("done", f"{time.time()-T0:.0f}s")
