"""s05_classifier: the view's reference classifier, audited on its NON-denoting side.

The builder (`build.py`) and the gold oracle (`oracle.judge`, condition 3) read every proof occurrence
through ONE classifier, `scmd.data.view.source.occurrence_kind` (+ `case_label_spans`). A denoting
occurrence the classifier calls `label`/`option`/`notation` is written as TEXT: it is not a pointer,
not in BASE, and (because NC-11's spelled check sentinel-replaces EVERY reference span, denoting or
not) it is invisible to the spelled check, to the audit's pointer reconciliation and to the oracle.
So this census is the only instrument on it.

Streams the release's ok text rows grouped by module (the reader's per-module cache), classifies every
proof occurrence exactly as `ScmdbTextLayer._proof` does (with the lead's option-null patch), and
every statement render span as `_render_refs` does. Counts by (prov, original, syntax kind) -> view
kind, and keeps seeded reservoir samples per rule that produced a non-denoting kind, flagging the
occurrences whose TEXT spells the constant (the text, `@`-stripped, is the constant's name or a
dotted suffix of it). Writes out/classifier.json.
"""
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
from scmd.data.view.source import (case_label_spans, occurrence_kind, span_kind, _is_config_option,  # noqa: E402
                                   _FIELD_PIECE, _LEADING_DOT, DENOTING)

T0 = time.time()
REL = Path("/data/scmd/scratch/v5d/ml-review/release")
OUT = Path("/data/scmd/scratch/v5d/ml-review/lanes/view/out")


def log(*a):
    print(f"[{time.time() - T0:7.0f}s]", *a, flush=True)


n_parent = array.array("i", [0]); n_kind = bytearray(b"s"); n_part: list = [""]
for line in open(REL / "names.jsonl", encoding="utf-8"):
    p, k, x = json.loads(line)[:3]
    n_parent.append(p); n_kind.append(ord(k)); n_part.append(sys.intern(x) if isinstance(x, str) else x)


def parts_of(i):
    out = []
    while i:
        out.append((chr(n_kind[i]), n_part[i])); i = n_parent[i]
    return tuple(reversed(out))


c_name = array.array("i"); c_role = []
for line in open(REL / "constants.jsonl", encoding="utf-8"):
    c = json.loads(line)
    c_name.append(c["name"]); c_role.append(sys.intern(R.Database.role(c)))
_nm = {}


def name(c):
    s = _nm.get(c)
    if s is None:
        s = _nm[c] = R.display_parts(R.user_parts(parts_of(c_name[c])))
    return s


log("names/constants loaded")
rows = [t for t in (json.loads(l) for l in open(REL / "text" / "rows.jsonl", encoding="utf-8")) if t["status"] == "ok"]
want_stmt = {(t["c"], t["stmt"]) for t in rows if t.get("stmt")}
stmt_spans = {}
for line in open(REL / "text" / "renders.jsonl", encoding="utf-8"):
    r = json.loads(line)
    if (r["c"], r["form"]) in want_stmt and r.get("text") is not None:
        stmt_spans[r["c"]] = [(s, e, k, c, r["text"][s:e]) for s, e, k, c, _ in r["spans"] if c is not None]
log("ok rows", len(rows), "statement renders", len(stmt_spans))

db = R.Database(REL)
census = collections.Counter()
rule = collections.Counter()
spells = collections.Counter()
rng = random.Random(20261003)
res_samples: dict = collections.defaultdict(list)
seen = collections.Counter()


def keep(cls, item, n=40):
    seen[cls] += 1
    if len(res_samples[cls]) < n:
        res_samples[cls].append(item)
    else:
        j = rng.randrange(seen[cls])
        if j < n:
            res_samples[cls][j] = item


def spelled_by(text, cname):
    t = text[1:] if text.startswith("@") else text
    t = t.split(".{")[0]
    return bool(t) and (t == cname or cname.endswith("." + t))


option_consts = collections.Counter()
label_consts = collections.Counter()
selfref = collections.Counter()
selfrows = set()
import re as _re
CANON = _re.compile(r"^(?:[xh][₀-₉]+|[xh]_scmdb\d+)$")
noncanon = collections.Counter()
noncanon_rows = set()
noncanon_text = collections.Counter()
denform = collections.Counter()
by_mod = collections.defaultdict(list)
for t in rows:
    by_mod[t["module"]].append(t)
n_rows = 0
for mod in sorted(by_mod):
    for t in by_mod[mod]:
        n_rows += 1
        recs = db.proof_records_of(t, ("occ", "tactic"))
        text = t["proof"]
        tactics = [(o["s"], o["e"], str(o.get("kind", ""))) for o in recs if o["t"] == "tactic"]
        alts = case_label_spans(text, tactics)
        for o in recs:
            if o["t"] == "tactic":
                continue
            if "const" not in o:
                census[("fvar/local", "-", "-", "-")] += 1
                lt_ = text[o["s"]:o["e"]]
                if lt_ == "this":
                    noncanon["this"] += 1
                elif not CANON.match(lt_):
                    noncanon["occurrences"] += 1
                    noncanon_rows.add(t["row"])
                    noncanon_text[lt_] += 1
                    keep("noncanonical_local", {"row": t["row"], "module": mod, "text": lt_, "binder": o.get("binder"),
                                                "ctx": text[max(0, o["s"] - 40):o["s"]] + "⟦" + lt_ + "⟧" + text[o["e"]:o["e"] + 30]}, 40)
                continue
            if o.get("const") is None:
                census[(o.get("prov"), "const=null", str(o.get("kind")), "skipped(patch)")] += 1
                keep("const_null", {"row": t["row"], "text": text[o["s"]:o["e"]], "prov": o.get("prov"),
                                    "name": ".".join(str(x[1]) for x in o.get("name", []))}, 20)
                continue
            s, e = o["s"], o["e"]
            cn = name(o["const"])
            before, after = text[max(0, s - 2):s], text[e:e + 4]
            inlab = any(a <= s and e <= b for a, b in alts)
            k = occurrence_kind(o, cn, text[s:e], before=before, after=after, case_label=inlab)
            census[(o.get("prov"), bool(o.get("original")), str(o.get("kind")), str(k))] += 1
            if k in DENOTING:
                tx = text[s:e]
                if o["const"] == t["c"]:
                    selfref["occurrences"] += 1
                    selfrows.add(t["row"])
                    keep("self_reference", {"row": t["row"], "const": cn, "text": tx,
                                            "ctx": text[max(0, s - 40):s] + "⟦" + tx + "⟧" + text[e:e + 30]}, 30)
                if tx.startswith("@"):
                    denform["starts_with_@"] += 1
                    keep("denoting_starts_with_@", {"row": t["row"], "const": cn, "kind": k, "text": tx,
                                                   "ctx": text[max(0, s - 30):s] + "⟦" + tx + "⟧" + text[e:e + 30]}, 30)
                if ".{" in tx:
                    denform["has_universe_inst"] += 1
                if k == "term" and not spelled_by(tx, cn) and not tx.startswith("_root_."):
                    denform["term_text_not_name_or_suffix"] += 1
                    keep("term_text_not_name_or_suffix", {"row": t["row"], "const": cn, "text": tx}, 30)
            # which rule decided a non-denoting kind
            if k in DENOTING or k is None:
                continue
            prov = o.get("prov")
            if prov == "field":
                why = "prov=field"
            elif prov in ("option", "auxlocal"):
                why = f"prov={prov}"
            elif not o.get("original"):
                why = "not_original"
            elif inlab:
                why = "case_label"
            elif _is_config_option(text[s:e], cn, before, after):
                why = "config_option"
            else:
                why = f"syntax_kind:{o.get('kind')}"
            rule[why] += 1
            sp = spelled_by(text[s:e], cn)
            spells[(why, sp)] += 1
            if why == "config_option":
                option_consts[cn] += 1
            if why == "case_label":
                label_consts["last_component_equals_text" if cn.split(".")[-1] == text[s:e].lstrip("@") else "other"] += 1
            keep(f"{why}|spells={sp}", {"row": t["row"], "module": mod, "const": cn, "role": c_role[o["const"]],
                                        "text": text[s:e], "ctx": text[max(0, s - 40):s] + "⟦" + text[s:e] + "⟧" + text[e:e + 30]})
        for s, e, kind, c, tx in stmt_spans.get(t["c"], ()):
            k = span_kind(kind)
            census[("render", "-", kind, str(k))] += 1
            if k == "notation" and spelled_by(tx, name(c)):
                spells[("render_notation", True)] += 1
                keep("render_notation|spells=True", {"row": t["row"], "const": name(c), "text": tx}, 40)
    if n_rows % 20000 < len(by_mod[mod]):
        log("rows", n_rows)
out = {"n_ok_rows": n_rows,
       "census": sorted(([*map(str, k), v] for k, v in census.items()), key=lambda x: -x[-1]),
       "nondenoting_rule": dict(rule.most_common()),
       "nondenoting_rule_spells_constant": {f"{a}|{b}": v for (a, b), v in spells.items()},
       "config_option_constants": dict(option_consts.most_common(80)),
       "n_config_option_constants": len(option_consts),
       "case_label_shape": dict(label_consts),
       "self_reference": {"occurrences": selfref["occurrences"], "rows": len(selfrows)},
       "noncanonical_local_occurrences": {"occurrences": noncanon["occurrences"], "rows": len(noncanon_rows), "this_occurrences": noncanon["this"],
                                          "top_texts": dict(noncanon_text.most_common(40))},
       "denoting_text_forms": dict(denform),
       "samples": res_samples}
(OUT / "classifier.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
log("done", json.dumps(out["nondenoting_rule"]), json.dumps(out["nondenoting_rule_spells_constant"]))
