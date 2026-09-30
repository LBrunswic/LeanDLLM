"""Pass C (labels lane): classify every corpus_v5c proof pointer the elaborator did NOT decide.

Pass B found 60,675 proof pointers (0.747%) sitting where `.ilean` records no constant reference —
the v2 TEXT rules' fallback (`scmd/tok/align.py:571-640`, reached when `by_start.get(a.char_start)`
misses at `:549`). This pass re-derives each one (same decode + alignment as pass_b3) and sorts it by
what the source text says stands there:

  pattern_rfl     `rfl` inside an rcases/obtain/rintro pattern — syntax, not the constant `rfl`
  alt_label       a case-alternative label (`| C a =>`, `| insert j s …`) — GAP-M4-001's shape
  field_label     a structure-instance / where field label, or a named-argument name
  tactic_keyword  a tactic or term keyword at a tactic head (`induction`, `trans`, `from`, …)
  universe        inside `.{…}` (a universe variable)
  local_proof     a name the PROOF binds earlier (intro/fun/∀/choose/obtain/set/… heuristic)
  local_section   a name a `variable` command of the SAME FILE binds before the declaration
  local_stmt      a name the statement binds (should have been demoted; counted for completeness)
  plausible       none of the above: plausibly the constant the dep names, unrecorded by .ilean
                  (`simp? … says`, aesop/grind arguments, `‹…›`, never-run branches)
Heuristic, and every class keeps examples. Analysis, not evidence. No Lean.
"""
import json
import multiprocessing as mp
import pickle
import re
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c")
sys.path.insert(0, str(Path(__file__).parent))
from scmd.data.shard import ShardReader  # noqa: E402
from scmd.lean.ambient import NON_IDENTIFIER_TOKENS  # noqa: E402
from scmd.lean.deps import is_tactic_head, local_binders  # noqa: E402
from scmd.tok.align import _is_alternative_label  # noqa: E402
from scmd.tok.pure import PureTokenizer  # noqa: E402

import pass_b3 as B  # noqa: E402
from fetch import fetch  # noqa: E402

TMP = Path("/data/scmd/scratch/v5c-review/tmp/labels")
KEYWORDS = {"from", "at", "using", "with", "fun", "by", "then", "else", "in", "do", "show", "at"}
BINDER_LINE = re.compile(
    r"(?:\bintro|\bintros|\brintro|\bfun|λ|∀|∃|∃!|\bchoose|\bobtain|\brcases|\bcases'?|\binduction'?|"
    r"\bset|\blet|\bhave|\bhaveI|\bletI|\bgeneralize|\bext|\bfunext|\blift|\bby_cases|\bby_contra!?|"
    r"\buse|\bmatch|\bpick_goal|\bcongr!?|\bsuffices|\bfilter_upwards)\b")


def section_vars(text, upto):
    names = set()
    for m in re.finditer(r"(?m)^[ \t]*variable\b", text[:upto]):
        e = m.end()
        # the command runs until a line starting at column 0 with a non-space (the next command)
        nxt = re.search(r"(?m)^\S", text[e:upto])
        body = text[e:e + (nxt.start() if nxt else upto - e)]
        for g in re.finditer(r"[({\[⦃]\s*([^:(){}\[\]⦃⦄]+?)\s*:", body):
            names.update(g.group(1).split())
    return names


def proof_binds(T, s, name):
    pat = re.compile(r"(?<![\w.'])" + re.escape(name) + r"(?![\w'])")
    for m in pat.finditer(T, 0, s):
        ls = T.rfind("\n", 0, m.start()) + 1
        prefix = T[ls:m.start()]
        if BINDER_LINE.search(prefix):
            # the name must be in the binder list: nothing but names / patterns / `with` between
            tail = prefix[BINDER_LINE.search(prefix).end():] if False else prefix
            last_kw = None
            for k in BINDER_LINE.finditer(prefix):
                last_kw = k
            seg = prefix[last_kw.end():]
            if re.fullmatch(r"[\s\w'⟨⟩,_|()@:.\-→×αβγ]*", seg) and ":=" not in seg:
                return True
    return False


G = {}


def work(rows):
    reader, tok, V, recs, idx = G["reader"], G["tok"], G["V"], G["recs"], G["idx"]
    c = Counter()
    ex = defaultdict(list)
    per_written = defaultdict(Counter)
    row_cls = defaultdict(Counter)
    fo, fd = open(B.OCC, "rb"), open(B.DEPS, "rb")
    file_cache = {}
    for i, o in rows:
        d = recs[o]
        mod, name = d.get("module") or d["_line_module"], d["full_name"]
        fo.seek(idx["occ"][(mod, name)])
        occ = json.loads(fo.readline())
        fd.seek(idx["deps"][mod])
        deps = next(x["deps"] for x in json.loads(fd.readline())["decls"] if x["full_name"] == name)
        T = d["proof_source"]
        marked = B.decode_marked(reader.example(i)["proof"], V, tok)
        segs, ptrs = B.split_marked(marked)
        ok, spans, why = B.align(T, segs, ptrs, deps)
        if not ok:
            c["align_fail"] += 1
            continue
        refs = {(B.norm_start(T, int(a)), int(b)) for a, b, _c in occ["refs"]}
        stmt = d.get("stmt_source") or ""
        svars = None
        sgroups = set()
        for j, s, e, at in spans:
            ps = s + 1 if at else s
            if (ps, e) in refs:
                continue
            w = T[ps:e]
            c["textrule"] += 1
            head = w.split(".")[0]
            if svars is None:
                fp = d.get("file") or ""
                if fp not in file_cache:
                    try:
                        file_cache.clear()
                        file_cache[fp] = Path(fp).read_text(encoding="utf-8")
                    except OSError:
                        file_cache[fp] = ""
                svars = section_vars(file_cache[fp], int(d.get("char_start") or 0))
                sgroups = set()
                from scmd.lean.deps import _top_level_groups, lean_atoms
                for ga, gb in _top_level_groups(stmt):
                    g = stmt[ga:gb]
                    hd = g.split(":", 1)[0] if ":" in g else g
                    sgroups.update(t.text for t in lean_atoms(hd))
            if w == "rfl":
                enc = B.enclosing_open(T, ps)
                ls = T.rfind("\n", 0, ps) + 1
                pre = T[ls:ps]
                if enc == "⟨" or re.search(r"\b(rintro|rcases|obtain|intro|cases)\b", pre) or pre.rstrip().endswith("|"):
                    cls = "pattern_rfl"
                else:
                    cls = "rfl_other"
            elif _is_alternative_label(T, ps, e):
                cls = "alt_label"
            elif B.label_like(T, ps, e):
                cls = "field_label"
            elif (w in NON_IDENTIFIER_TOKENS and is_tactic_head(T, ps)) or w in KEYWORDS:
                cls = "tactic_keyword"
            elif ps > 0 and T[ps - 1] == "[" and T[e:e + 1] == "]" and ps > 1 and (B.is_ident_char(T[ps - 2]) or T[ps - 2] in ")'"):
                cls = "notation_bracket"
            elif T[e:e + 1] == "(" and w in ("Γ",):
                cls = "notation_call"
            elif T.rfind(".{", 0, ps) > T.rfind("}", 0, ps) and T.rfind(".{", 0, ps) >= 0:
                cls = "universe"
            elif head in svars:
                cls = "local_section_variable"
            elif head in sgroups:
                cls = "local_statement_binder"
            elif "." not in w and proof_binds(T, ps, w):
                cls = "local_proof_binder"
            else:
                cls = "plausible"
            c[cls] += 1
            row_cls[i][cls] += 1
            per_written[cls][w] += 1
            if len(ex[cls]) < 14:
                ex[cls].append({"row": i, "decl": name, "written": w, "dep": deps[j], "ctx": T[max(0, ps - 70):e + 50]})
    return c, ex, per_written, row_cls


def main():
    t0 = time.time()
    a = np.load(TMP / "pass_b_full_v3_rows.npy")
    rows_tr = [int(r) for r in a[a[:, 6] > 0][:, 0]]
    reader = ShardReader(B.SHARD, check_geometry=False)
    ords = reader.decl_ords()
    want = {int(ords[i]): i for i in rows_tr}
    recs = fetch(set(want), keys=("full_name", "module", "stmt_source", "proof_source", "file", "char_start"))
    idx = pickle.loads((TMP / "occ_deps_index.pkl").read_bytes())
    G.update(reader=reader, tok=PureTokenizer.from_artifact("ms16k"), V=reader.manifest.geometry.vocab_size,
             recs=recs, idx=idx)
    items = sorted(((i, o) for o, i in want.items()), key=lambda x: (recs[x[1]].get("file") or "", x[0]))
    n = len(items) // 96 + 1
    chunks = [items[k:k + n] for k in range(0, len(items), n)]
    C = Counter()
    EX = defaultdict(list)
    PW = defaultdict(Counter)
    with mp.get_context("fork").Pool(12) as pool:
        RC = {}
        for c, ex, pw, rc in pool.imap_unordered(work, chunks):
            RC.update(rc)
            C.update(c)
            for k, v in ex.items():
                EX[k].extend(v[:14 - len(EX[k])] if len(EX[k]) < 14 else [])
            for k, v in pw.items():
                PW[k].update(v)
    WRONG = {"pattern_rfl", "local_section_variable", "notation_bracket", "notation_call", "alt_label", "tactic_keyword", "universe", "field_label"}
    rows_wrong = sum(1 for r, cc in RC.items() if any(k in WRONG for k in cc))
    rows_wrong_non_rfl = sum(1 for r, cc in RC.items() if any(k in WRONG - {"pattern_rfl"} for k in cc))
    z = np.load(B.SHARD / "atlas.npz")
    role = z["role"]
    by_role = Counter(int(role[r]) for r, cc in RC.items() if any(k in WRONG - {"pattern_rfl"} for k in cc))
    out = {"corpus_id": reader.manifest.corpus_id, "rows": len(rows_tr), "counts": dict(C),
           "rows_with_wrong_class": rows_wrong, "rows_with_wrong_class_non_rfl": rows_wrong_non_rfl,
           "rows_wrong_non_rfl_by_role": dict(by_role),
           "top_written": {k: v.most_common(25) for k, v in PW.items()}, "examples": EX,
           "elapsed_s": round(time.time() - t0, 1)}
    (TMP / "pass_c3.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print(json.dumps({"counts": out["counts"], "top_written": out["top_written"]}, indent=1, ensure_ascii=False)[:6000])


if __name__ == "__main__":
    main()
