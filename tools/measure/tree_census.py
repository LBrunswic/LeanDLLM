"""X-064 M1: syntax-kind census over the gold proof trees of the whole v5e corpus.

    python tools/measure/tree_census.py \
        --raw /data/scmd/data/x064/full-v2/raw \
        --populations ~/LeanDLLM-v5e-train/tests/fixtures/eval_populations_v5e.json \
        --release ~/ssd-scmd/scratch/v5e/ml/release-b5 \
        --view /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode3 \
        --out /data/scmd/data/x064/m1.json --jobs 12

NOT A GATED MEASUREMENT. Nothing here moves a `config/gates.toml` threshold or edits an `[m]` figure.

Input: the oracle's `rowcheck` `"mode": "syntax"` output (scmd-bench-tree `exp/proof-syntax`,
`docs/proof-syntax.md`), one `<module>.jsonl` per module under `--raw/<host>/`: a module line
(`_module`), then one line per row with its `syntax` tree. Tree format:
`["node", kind, s, e, [children]]`, `["atom", val, s, e]`, `["ident", raw, val, s, e]`, `["missing"]`;
positions are UTF-8 byte offsets in the row's `src`.

Definitions (each is stated again in the output's `definitions`):
- a NODE is a `node` record; `null` is Lean's list/option node and is counted apart from the KINDS
  (every other node kind). Atoms and idents are LEAVES, not nodes.
- a SLOT is where a child sits: the nearest non-`null` ancestor's kind, the child index under it, and
  each index taken inside `null` nodes below it folded by `null_index` (0, 1, then 2 + parity: a
  separated list alternates element, separator). A slot is DETERMINED when the whole corpus shows one constructor there (one kind, one
  atom spelling, or `null` of one arity).
- DECISIONS of a proof, naive: kinds + `null` nodes (each `null` is one list-length / option choice)
  + free leaves (idents other than `hygieneInfo`'s anonymous one, and literal atoms). Pruned: the same,
  less every node, `null` and atom whose slot is determined, plus the choice atoms (atoms at a slot
  with more than one spelling).
"""
from __future__ import annotations

import argparse
import collections
import json
import os
import re
import sys
from multiprocessing import Pool
from pathlib import Path

LITERAL_KINDS = {"num", "str", "char", "scientific", "name", "fieldIdx"}
# kinds the parser builds in with no declaring constant (Lean core: `Lean.groupKind`, `hygieneInfoKind`,
# `choiceKind`, the literal kinds)
BUILTIN_KINDS = LITERAL_KINDS | {"group", "hygieneInfo", "choice", "ident"}
WRAPPER_KINDS = {
    "hygieneInfo": "hygieneInfo",
    "Lean.Parser.Tactic.optConfig": "optConfig",
    "Lean.Parser.Term.paren": "paren",
    "Lean.Parser.Term.hygienicLParen": "hygienicLParen",
    "Lean.Parser.Termination.suffix": "Termination.suffix",
    "Lean.Parser.Term.typeAscription": "typeAscription",
    "Lean.Parser.Term.tuple": "tuple",
    "group": "group",
    "choice": "choice",
}
SEQ_KINDS = {
    "Lean.Parser.Tactic.tacticSeq1Indented": "tactic",
    "Lean.Parser.Tactic.tacticSeqBracketed": "tactic",
    "Lean.Parser.Tactic.Conv.convSeq1Indented": "conv",
    "Lean.Parser.Tactic.Conv.convSeqBracketed": "conv",
}
TOPK = (100, 200, 300, 500, 1000)
COVER = (0.9, 0.99, 0.999, 0.9999, 1.0)
N_TOP = 60


def name_category(kind: str) -> str:
    """The category a kind's NAME suggests, used when no position says (a kind seen at a tactic-sequence
    element is `tactic`, one carrying a TermInfo range is `term`). `*_aux` are helpers in that
    namespace that never stand alone (`simpLemma`, `rwRule`, `optConfig`, ...)."""
    if kind == "null":
        return "null"
    if kind in BUILTIN_KINDS:
        return "builtin"
    c = split_name(kind)
    last = c[-1]
    if "Conv" in c or last.startswith("conv"):
        return "conv_aux"
    if "Tactic" in c or last.startswith("tactic"):
        return "tactic_aux"
    if "Term" in c or last.startswith("term"):
        return "term_aux"
    if "Command" in c or "Termination" in c:
        return "command"
    if "Level" in c:
        return "level"
    return "other"


def split_name(s: str) -> list[str]:
    """Components of a `Name.toString`, honouring `«…»` escapes."""
    out, cur, i, n = [], [], 0, len(s)
    while i < n:
        ch = s[i]
        if ch == "«":
            j = s.index("»", i + 1)
            cur.append(s[i + 1:j])
            i = j + 1
        elif ch == ".":
            out.append("".join(cur))
            cur = []
            i += 1
        else:
            cur.append(ch)
            i += 1
    out.append("".join(cur))
    return out


# ---------------------------------------------------------------- tree walking


def walk(tree, visit):
    """Pre-order walk. visit(t, depth, anchor_kind, slot_path, parent_kind) for every record.
    anchor_kind is the nearest non-null ancestor's kind (None at the root)."""
    stack = [(tree, 1, None, (), None)]
    while stack:
        t, d, anchor, path, parent = stack.pop()
        visit(t, d, anchor, path, parent)
        if t[0] == "node":
            kind = t[1]
            ch = t[4]
            if kind == "null":
                for i in range(len(ch) - 1, -1, -1):
                    stack.append((ch[i], d + 1, anchor, path + (null_index(i),), "null"))
            else:
                for i in range(len(ch) - 1, -1, -1):
                    stack.append((ch[i], d + 1, kind, (i,), kind))


def null_index(i: int) -> int:
    """A child's slot index inside a `null` node: 0 and 1 exactly, then 2 + parity. A `null` is either
    a fixed sequence (`optional ("[" args "]")`: `[` at 0, `]` at 2) or a separated list (elements at
    even, separators at odd indices), and this keeps a sequence's positions apart while folding a
    list's later elements and separators onto two slots."""
    return i if i < 2 else 2 + (i % 2)


def constructor(t) -> str:
    k = t[0]
    if k == "node":
        return t[1] if t[1] != "null" else f"null/{len(t[4])}"
    if k == "atom":
        return "atom:" + t[1]
    if k == "ident":
        return "ident"
    return "missing"


def compact(t, budget=160) -> str:
    """A position-free one-line rendering of a subtree, for examples of unpositioned nodes."""
    k = t[0]
    if k == "atom":
        return repr(t[1])
    if k == "ident":
        return t[1]
    if k == "missing":
        return "<missing>"
    name = split_name(t[1])[-1] if t[1] != "null" else ""
    inner = " ".join(compact(c) for c in t[4])
    return f"({name} {inner})"[:budget] if name else f"[{inner}]"[:budget]


def proof_text(row) -> str:
    b = row["src"].encode()
    return b[row["proof_off"]:].decode(errors="replace")


def slice_src(row, s, e) -> str:
    if s is None or e is None:
        return ""
    return row["src"].encode()[s:e].decode(errors="replace")


def ident_class(t, parent_kind, by_span, by_start):
    """(coarse, fine) class of an ident leaf, from the row's `R` references.
    coarse is one of global / local / field_projection / other / internal."""
    raw, val, s, e = t[1], t[2], t[3], t[4]
    if parent_kind == "hygieneInfo" or val == "[anonymous]":
        return "internal", "hygieneInfo_anonymous"
    provs = by_span.get((s, e))
    if provs:
        if "term" in provs:
            return "global", "const"
        if "fvar" in provs:
            return "local", "local_use"
        if "fvarB" in provs:
            return "local", "local_binder"
        if "field" in provs:
            return "field_projection", "field"
        if "auxlocal" in provs or "auxlocalB" in provs:
            return "local", "self_reference"
        return "other", "ref:" + "+".join(sorted(provs))
    starts = by_start.get(s)
    if starts:
        shorter = {p for (ee, p) in starts if ee < e}
        longer = {p for (ee, p) in starts if ee > e}
        if shorter:
            # `h.foo` / `c.foo`: the reference covers a prefix, the rest is generalized field notation
            head = "const" if "term" in shorter else "local" if ({"fvar", "fvarB"} & shorter) else "other"
            return "field_projection", f"dotted_{head}_head"
        if longer:
            if "term" in longer:
                return "global", "const_in_larger_ref"
            if {"fvar", "fvarB"} & longer:
                return "local", "local_in_larger_ref"
    pk = parent_kind or ""
    if pk == "Lean.Parser.Term.dotIdent":
        return "global", "dotIdent_unresolved_in_refs"
    if pk in ("Lean.Parser.Tactic.rcasesPat.one", "Lean.binderIdent", "Lean.Parser.Term.binderIdent") \
            or "Pat" in pk or "binder" in pk.lower():
        return "local", "binder_no_ref"
    if pk == "Lean.Parser.Term.namedArgument":
        return "other", "named_argument"
    if pk.startswith("Lean.Parser.Level") or pk == "Lean.Parser.Term.explicitUniv":
        return "other", "universe"
    if pk == "Lean.Parser.Tactic.simpLemma":
        return "other", "simp_set_or_unresolved_lemma"
    if "featIdent" in pk:
        return "other", "aesop_feature"
    return "other", "unresolved:" + pk


def row_census(row, determined=None):
    """Everything M1 needs from one row. `determined` (pass 2) is the set of determined slots."""
    tree = row["syntax"]
    by_span = collections.defaultdict(set)
    by_start = collections.defaultdict(set)
    for r in row.get("refs") or []:
        if r[0] != "R":
            continue
        p = r[4] + ("B" if r[6] else "")
        by_span[(r[2], r[3])].add(p)
        by_start[r[2]].add((r[3], r[4] + ("B" if r[6] else "")))
    term_spans = {(a, b, k) for a, b, k in (row.get("term_ranges") or [])}

    st = {
        "kinds": collections.Counter(),       # non-null node kinds
        "n_null": 0, "n_null_empty": 0,
        "n_atoms": 0, "n_idents": 0, "n_missing": 0,
        "n_literal_atoms": 0, "n_free_idents": 0,
        "depth": 0,
        "arity": collections.Counter(),       # (kind, arity) for non-null kinds
        "null_arity": collections.Counter(),  # (anchor, path, arity)
        "slots": collections.Counter(),       # (anchor, path, constructor)
        "atom_slots": collections.Counter(),  # (anchor, path, atom value) for non-literal atoms
        "ident_class": collections.Counter(),
        "ident_fine": collections.Counter(),
        "pos_cat": collections.Counter(),     # (kind, category-by-position)
        "wrappers": collections.Counter(),
        "first_span": {},                     # kind -> (s, e) of its first positioned occurrence
        "first_tree": {},                     # kind -> compact tree of its first unpositioned one
        "dec_naive": 0, "dec_pruned": 0, "choice_atoms": 0, "det_atoms": 0,
    }

    def visit(t, d, anchor, path, parent):
        if d > st["depth"]:
            st["depth"] = d
        k = t[0]
        slot = (anchor or "<root>", path)
        cons = constructor(t)
        st["slots"][slot + (cons if not (k == "atom" and parent in LITERAL_KINDS) else "atom:<lit>",)] += 1
        is_det = determined is not None and slot in determined
        if k == "node":
            kind = t[1]
            ch = t[4]
            if kind == "null":
                st["n_null"] += 1
                if not ch:
                    st["n_null_empty"] += 1
                st["null_arity"][(slot[0], slot[1], len(ch))] += 1
                st["dec_naive"] += 1
                if determined is not None and not is_det:
                    st["dec_pruned"] += 1
                return
            st["kinds"][kind] += 1
            st["arity"][(kind, len(ch))] += 1
            st["dec_naive"] += 1
            if determined is not None and not is_det:
                st["dec_pruned"] += 1
            if kind not in st["first_span"] and t[2] is not None:
                st["first_span"][kind] = (t[2], t[3])
            elif kind not in st["first_tree"]:
                st["first_tree"][kind] = compact(t)
            if kind in WRAPPER_KINDS:
                st["wrappers"][WRAPPER_KINDS[kind]] += 1
            if (t[2], t[3], kind) in term_spans:
                st["pos_cat"][(kind, "term")] += 1
            if parent == "null" and anchor in SEQ_KINDS and path and path[-1] == 0:
                st["pos_cat"][(kind, SEQ_KINDS[anchor])] += 1
        elif k == "atom":
            st["n_atoms"] += 1
            if parent in LITERAL_KINDS:
                st["n_literal_atoms"] += 1
                st["dec_naive"] += 1
                st["dec_pruned"] += 1
            else:
                st["atom_slots"][(slot[0], slot[1], t[1])] += 1
                if determined is not None:
                    if is_det:
                        st["det_atoms"] += 1
                    else:
                        st["choice_atoms"] += 1
                        st["dec_pruned"] += 1
        elif k == "ident":
            st["n_idents"] += 1
            coarse, fine = ident_class(t, parent if parent != "null" else anchor, by_span, by_start)
            st["ident_class"][coarse] += 1
            st["ident_fine"][fine] += 1
            if coarse != "internal":
                st["n_free_idents"] += 1
                st["dec_naive"] += 1
                st["dec_pruned"] += 1
        else:
            st["n_missing"] += 1

    walk(tree, visit)
    st["n_nodes"] = sum(st["kinds"].values()) + st["n_null"]
    return st


# ---------------------------------------------------------------- reading


def iter_rows(path: Path):
    with open(path) as f:
        for line in f:
            r = json.loads(line)
            if "_module" in r and "id" not in r:
                continue
            if "syntax" not in r or r.get("syntax") is None:
                yield ("nosyntax", r)
                continue
            yield ("row", r)


def raw_files(raw: Path) -> list[Path]:
    files = []
    for host in sorted(p for p in raw.iterdir() if p.is_dir()):
        files.extend(sorted(host.glob("*.jsonl")))
    return files


_TEST: set = set()
_DET: set | None = None


def _init(test_ids, determined):
    global _TEST, _DET
    _TEST = test_ids
    _DET = determined


def pass1_file(path):
    """Per-file aggregates for pass 1 (kinds, slots, arities, ident classes, examples)."""
    agg = {
        "all": new_pop(), "test": new_pop(),
        "slots": collections.Counter(), "atom_slots": collections.Counter(),
        "null_arity": collections.Counter(), "arity": collections.Counter(),
        "pos_cat": collections.Counter(), "examples": {}, "examples_tree": {}, "nosyntax": 0, "ids": [],
    }
    for tag, r in iter_rows(Path(path)):
        if tag == "nosyntax":
            agg["nosyntax"] += 1
            continue
        st = row_census(r)
        agg["ids"].append(r["id"])
        for key, w in (("slots", "slots"), ("atom_slots", "atom_slots"), ("null_arity", "null_arity"),
                       ("arity", "arity"), ("pos_cat", "pos_cat")):
            agg[key].update(st[w])
        for kind, tr in st["first_tree"].items():
            if kind not in agg["examples_tree"]:
                agg["examples_tree"][kind] = {"id": r["id"], "module": r.get("module"), "tree": tr}
        for kind, (s, e) in st["first_span"].items():
            if kind not in agg["examples"]:
                agg["examples"][kind] = {"id": r["id"], "module": r.get("module"),
                                         "const": ".".join(str(c[1]) for c in r.get("const") or []),
                                         "text": slice_src(r, s, e)[:200]}
        pops = ["all"] + (["test"] if r.get("c") in _TEST else [])
        for p in pops:
            add_row(agg[p], r, st)
    return agg


def new_pop():
    return {"kinds": collections.Counter(), "kind_rows": collections.Counter(), "rows": [],
            "ident_class": collections.Counter(), "ident_fine": collections.Counter(),
            "wrappers": collections.Counter(), "wrapper_rows": collections.Counter(),
            "n_null": 0, "n_null_empty": 0, "n_atoms": 0, "n_literal_atoms": 0,
            "n_idents": 0, "n_missing": 0}


def add_row(pop, r, st):
    pop["kinds"].update(st["kinds"])
    pop["kind_rows"].update(st["kinds"].keys())
    pop["ident_class"].update(st["ident_class"])
    pop["ident_fine"].update(st["ident_fine"])
    pop["wrappers"].update(st["wrappers"])
    pop["wrapper_rows"].update(st["wrappers"].keys())
    for k in ("n_null", "n_null_empty", "n_atoms", "n_literal_atoms", "n_idents", "n_missing"):
        pop[k] += st[k]
    pop["rows"].append({
        "id": r["id"], "c": r.get("c"), "kinds": sorted(st["kinds"]),
        "nodes": st["n_nodes"], "depth": st["depth"], "kinds_n": sum(st["kinds"].values()),
        "null": st["n_null"], "atoms": st["n_atoms"], "lit": st["n_literal_atoms"],
        "idents": st["n_idents"], "free_idents": st["n_free_idents"],
        "chars": len(proof_text(r)), "dec_naive": st["dec_naive"],
        "records": st["n_nodes"] + st["n_atoms"] + st["n_idents"] + st["n_missing"],
        "shape_ok": shape_ok(r, st),
    })


def shape_ok(r, st) -> bool:
    """The oracle's own `shape` (nodes = every record, depth, atoms, idents, missing) agrees."""
    sh = r.get("shape") or {}
    tot = st["n_nodes"] + st["n_atoms"] + st["n_idents"] + st["n_missing"]
    return (sh.get("nodes"), sh.get("depth"), sh.get("atoms"), sh.get("idents"), sh.get("missing")) == \
        (tot, st["depth"], st["n_atoms"], st["n_idents"], st["n_missing"])


def pass2_file(path):
    """Per-row pruned decision counts, given the determined slots."""
    out = {}
    for tag, r in iter_rows(Path(path)):
        if tag != "row":
            continue
        st = row_census(r, _DET)
        out[r["id"]] = (st["dec_pruned"], st["choice_atoms"], st["det_atoms"])
    return out


def pmap(fn, items, jobs, initargs):
    """Ordered map; in-process when jobs <= 1 (no pickling, for tests)."""
    if jobs <= 1:
        _init(*initargs)
        yield from map(fn, items)
        return
    with Pool(jobs, initializer=_init, initargs=initargs) as pool:
        yield from pool.imap(fn, items, chunksize=8)


def merge_part(p, A, slots, atom_slots, null_ar, arity, pos_cat, examples, examples_tree, ids):
    merge_pop(A["all"], p["all"])
    merge_pop(A["test"], p["test"])
    slots.update(p["slots"])
    atom_slots.update(p["atom_slots"])
    null_ar.update(p["null_arity"])
    arity.update(p["arity"])
    pos_cat.update(p["pos_cat"])
    for k, v in p["examples"].items():
        examples.setdefault(k, v)
    for k, v in p["examples_tree"].items():
        examples_tree.setdefault(k, v)
    ids.extend(p["ids"])


def merge_pop(a, b):
    for k in ("kinds", "kind_rows", "ident_class", "ident_fine", "wrappers", "wrapper_rows"):
        a[k].update(b[k])
    for k in ("n_null", "n_null_empty", "n_atoms", "n_literal_atoms", "n_idents", "n_missing"):
        a[k] += b[k]
    a["rows"].extend(b["rows"])


# ---------------------------------------------------------------- statistics


def pct(xs, qs=(0.5, 0.9, 0.99)):
    if not xs:
        return {}
    s = sorted(xs)
    n = len(s)
    out = {f"p{int(q * 100)}": s[min(n - 1, int(q * n))] for q in qs}
    out["max"] = s[-1]
    out["mean"] = round(sum(s) / n, 3)
    out["n"] = n
    return out


def coverage_curve(counts: collections.Counter, fracs=COVER):
    tot = sum(counts.values())
    ranked = counts.most_common()
    out, acc, i = {}, 0, 0
    for f in fracs:
        while i < len(ranked) and acc < f * tot - 1e-9:
            acc += ranked[i][1]
            i += 1
        out[str(f)] = i
    return out


def row_coverage(rows, rank, ks=TOPK):
    n = len(rows)
    out = {}
    for k in ks:
        cov = sum(1 for r in rows if all(rank.get(x, 10 ** 9) < k for x in r["kinds"]))
        out[str(k)] = {"rows": cov, "of": n, "frac": round(cov / n, 6) if n else None}
    # the K that covers 90/99/99.9/100% of rows fully
    need = sorted(max((rank.get(x, 10 ** 9) for x in r["kinds"]), default=-1) + 1 for r in rows)
    out["kinds_needed_for_row_frac"] = {str(f): need[max(0, min(n - 1, int(round(f * n)) - 1))]
                                        for f in COVER} if n else {}
    return out


def kind_origin_table(kinds, release: Path | None, workspace: Path | None):
    """Package and defining module of each kind, from the release's constants (a parser kind is a
    constant); for kinds not found there, from the oleans that carry the kind's last component."""
    if release is None:
        return {}
    want = {tuple(split_name(k)): k for k in kinds if k not in ("null",) and k not in LITERAL_KINDS}
    names = []
    with open(release / "names.jsonl") as f:
        for line in f:
            names.append(json.loads(line))

    def comps(i):
        out = []
        while i:
            p, kd, s = names[i - 1]
            out.append(str(s))
            i = p
        return tuple(reversed(out))

    origin = {}
    with open(release / "constants.jsonl") as f:
        for line in f:
            c = json.loads(line)
            t = comps(c["name"])
            if t in want:
                origin[want[t]] = {"package": c.get("package"), "module": c.get("module"),
                                   "range": c.get("range"), "via": "constants"}
    return origin


def olean_layers(kinds, workspace: Path):
    """For kinds not in the release's constants: the lowest layer (core < dependency < mathlib)
    whose oleans contain the kind's last component as bytes. Best effort (substring match)."""
    import subprocess
    import tempfile
    layers = []
    tc = Path.home() / ".elan" / "toolchains"
    cores = sorted(tc.glob("*/lib/lean")) if tc.exists() else []
    if cores:
        layers.append(("core", [str(p) for p in cores]))
    pk = workspace / ".lake" / "packages"
    deps = [str(p / ".lake" / "build") for p in sorted(pk.iterdir()) if p.name != "mathlib"] if pk.exists() else []
    layers.append(("dependency", deps))
    layers.append(("mathlib", [str(pk / "mathlib" / ".lake" / "build")]))
    pats = {k: split_name(k)[-1] for k in kinds}
    remaining = dict(pats)
    out = {}
    for layer, dirs in layers:
        if not remaining or not dirs:
            continue
        with tempfile.NamedTemporaryFile("w", delete=False) as tf:
            tf.write("\n".join(sorted(set(remaining.values()))) + "\n")
            pf = tf.name
        found = set()
        for d in dirs:
            if not Path(d).exists():
                continue
            p = subprocess.run(["bash", "-c", f"find {d} -name '*.olean' -print0 | xargs -0 grep -aFoh -f {pf} | sort -u"],
                               capture_output=True, text=True, errors="replace")
            found.update(p.stdout.splitlines())
        os.unlink(pf)
        for k, last in list(remaining.items()):
            if last in found:
                out[k] = {"package": layer, "via": "olean_bytes"}
                del remaining[k]
    for k in remaining:
        out[k] = {"package": None, "via": "not_found"}
    return out


DOC_RE = re.compile(r"/--.*?-/", re.S)
ATTR_RE = re.compile(r"^\s*@\[[^\]]*\]\s*")
SCOPE_RE = re.compile(r"^(scoped(\[[^\]]+\])?|local)\b")


def declaring_scope(text: str) -> str | None:
    """`scoped` / `local` when a declaring command's text (docstring and attributes dropped) starts
    with that modifier, else None."""
    t = DOC_RE.sub("", text).lstrip()
    while True:
        m = ATTR_RE.match(t)
        if not m:
            break
        t = t[m.end():]
    m = SCOPE_RE.match(t)
    if not m:
        return None
    return "local" if m.group(0) == "local" else "scoped"


def scoped_kinds(origin: dict, release: Path | None, workspace: Path | None):
    """Kinds whose declaring command is `scoped`/`local` (best effort): the source text over the
    constant's declaration range, read from the release's module sources or the workspace."""
    out = {}
    if release is None:
        return out
    cache = {}
    for k, o in origin.items():
        if not o or o.get("via") != "constants" or not o.get("range") or not o.get("module"):
            continue
        mod = o["module"]
        if mod not in cache:
            cands = [release / "text" / "src" / f"{mod}.lean"]
            if workspace is not None:
                rel = Path(*mod.split(".")).with_suffix(".lean")
                pk = workspace / ".lake" / "packages"
                cands += [pk / p / rel for p in ("mathlib", "batteries", "aesop", "Qq", "plausible", "proofwidgets")]
            src = None
            for c in cands:
                if c.exists():
                    src = c.read_text(errors="replace").splitlines()
                    break
            cache[mod] = src
        src = cache[mod]
        if src is None:
            continue
        l0, l1 = o["range"][0], o["range"][2]
        text = "\n".join(src[max(0, l0 - 1):max(l0, min(l1, l0 + 8))])
        sc = declaring_scope(text)
        if sc:
            out[k] = {"module": mod, "scope": sc, "line": " ".join(DOC_RE.sub("", text).split())[:160]}
    return out


def view_token_lengths(view: Path | None):
    """const id -> cst2k proof token count, from an encoded view's examples/{const.i64,proof.off}."""
    if view is None:
        return {}
    import array
    ex = view / "examples"
    c = array.array("q")
    c.frombytes((ex / "const.i64").read_bytes())
    off = array.array("q")
    off.frombytes((ex / "proof.off").read_bytes())
    return {c[i]: off[i + 1] - off[i] for i in range(len(c))}


# ---------------------------------------------------------------- main


def summarize_pop(pop, rank_all, origin, cats, tok, pruned):
    kinds = pop["kinds"]
    rows = pop["rows"]
    n_kind_occ = sum(kinds.values())
    by_cat = collections.Counter()
    occ_cat = collections.Counter()
    for k, v in kinds.items():
        by_cat[cats.get(k, "other")] += 1
        occ_cat[cats.get(k, "other")] += v
    # origin
    occ_pkg, kinds_pkg = collections.Counter(), collections.Counter()
    for k, v in kinds.items():
        p = (origin.get(k) or {}).get("package") or "unknown"
        p = {"lean4": "core", "Init": "core", "Lean": "core", "Std": "core"}.get(p, p)
        occ_pkg[p] += v
        kinds_pkg[p] += 1
    # decisions vs tokens
    ratios_tok, ratios_chr, dec_n, dec_p, tok_n = [], [], [], [], []
    choice = det = 0
    n_tok = 0
    for r in rows:
        dn = r["dec_naive"]
        dp = pruned.get(r["id"], (None, 0, 0))
        dec_n.append(dn)
        if dp[0] is not None:
            dec_p.append(dp[0])
            choice += dp[1]
            det += dp[2]
        t = tok.get(r["c"])
        if t:
            n_tok += 1
            tok_n.append(t)
            ratios_tok.append((dn / t, (dp[0] / t) if dp[0] is not None else None))
        if r["chars"]:
            ratios_chr.append(dn / r["chars"])
    sum_tok_rows = [(r["dec_naive"], pruned.get(r["id"], (0,))[0], tok[r["c"]]) for r in rows if tok.get(r["c"])]
    agg_ratio = None
    if sum_tok_rows:
        a = sum(x[0] for x in sum_tok_rows)
        b = sum(x[1] for x in sum_tok_rows)
        t = sum(x[2] for x in sum_tok_rows)
        agg_ratio = {"rows_with_tokens": len(sum_tok_rows), "decisions_naive": a, "decisions_pruned": b,
                     "cst2k_tokens": t, "naive_per_token": round(a / t, 4), "pruned_per_token": round(b / t, 4)}
    ident_tot = sum(v for k, v in pop["ident_class"].items() if k != "internal")
    return {
        "n_rows": len(rows),
        "n_rows_shape_mismatch": sum(1 for r in rows if not r["shape_ok"]),
        "n_distinct_kinds": len(kinds),
        "n_distinct_kinds_incl_null": len(kinds) + (1 if pop["n_null"] else 0),
        "kind_occurrences": n_kind_occ,
        "null_occurrences": pop["n_null"], "null_empty": pop["n_null_empty"],
        "distinct_kinds_by_category": dict(by_cat.most_common()),
        "occurrences_by_category": dict(occ_cat.most_common()),
        "coverage_kinds_for_occurrence_frac": coverage_curve(kinds),
        "coverage_rows_fully_covered_by_topK": row_coverage(rows, rank_all),
        "per_proof": {
            "records_all": pct([r["records"] for r in rows]),
            "nodes_incl_null": pct([r["nodes"] for r in rows]),
            "kinds_excl_null": pct([r["kinds_n"] for r in rows]),
            "depth": pct([r["depth"] for r in rows]),
            "distinct_kinds": pct([len(r["kinds"]) for r in rows]),
            "atoms": pct([r["atoms"] for r in rows]),
            "idents": pct([r["idents"] for r in rows]),
            "source_chars": pct([r["chars"] for r in rows]),
            "cst2k_proof_tokens": pct(tok_n),
            "decisions_naive": pct(dec_n),
            "decisions_pruned": pct(dec_p),
        },
        "atoms": {
            "total": pop["n_atoms"],
            "literal_atoms_free": pop["n_literal_atoms"],
            "keyword_or_punct": pop["n_atoms"] - pop["n_literal_atoms"],
            "keyword_or_punct_kind_determined_slot": det,
            "keyword_or_punct_choice_slot": choice,
            "idents_total": pop["n_idents"],
            "idents_free": ident_tot,
            "free_leaves": ident_tot + pop["n_literal_atoms"],
        },
        "decisions_vs_tokens": agg_ratio,
        "decisions_per_source_char": pct(ratios_chr),
        "ident_classes": dict(pop["ident_class"].most_common()),
        "ident_classes_frac_of_free": {k: round(v / ident_tot, 6) for k, v in pop["ident_class"].most_common()
                                       if k != "internal"} if ident_tot else {},
        "ident_fine": dict(pop["ident_fine"].most_common(40)),
        "wrappers": {w: {"occurrences": pop["wrappers"][w], "rows": pop["wrapper_rows"][w],
                         "rows_frac": round(pop["wrapper_rows"][w] / len(rows), 6) if rows else None}
                     for w in sorted(set(WRAPPER_KINDS.values()))},
        "origin_kinds": dict(kinds_pkg.most_common()),
        "origin_occurrences": dict(occ_pkg.most_common()),
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--raw", type=Path, required=True)
    ap.add_argument("--populations", type=Path)
    ap.add_argument("--release", type=Path)
    ap.add_argument("--workspace", type=Path)
    ap.add_argument("--view", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--expect-rows", type=int)
    a = ap.parse_args(argv)

    test_ids, test_names = set(), []
    if a.populations:
        P = json.loads(a.populations.read_text())["populations"]["test1000"]
        test_ids = set(P["const_ids"])
        test_names = P["names"]
    files = [str(p) for p in raw_files(a.raw)]
    sys.setrecursionlimit(100000)

    A = {"all": new_pop(), "test": new_pop()}
    slots, atom_slots, null_ar, arity, pos_cat = (collections.Counter() for _ in range(5))
    examples, examples_tree, nosyntax, ids = {}, {}, 0, []
    for p in pmap(pass1_file, files, a.jobs, (test_ids, None)):
        merge_part(p, A, slots, atom_slots, null_ar, arity, pos_cat, examples, examples_tree, ids)
        nosyntax += p["nosyntax"]
    for k, v in examples_tree.items():
        examples.setdefault(k, v)
    n_dup = len(ids) - len(set(ids))
    if a.expect_rows is not None and len(set(ids)) != a.expect_rows:
        print(f"WARNING: {len(set(ids))} distinct rows, expected {a.expect_rows}", file=sys.stderr)

    # determined slots
    per_slot = collections.defaultdict(set)
    for (anchor, path, cons), _ in slots.items():
        per_slot[(anchor, path)].add(cons)
    determined = {s for s, v in per_slot.items() if len(v) == 1}
    pruned = {}
    for d in pmap(pass2_file, files, a.jobs, (test_ids, determined)):
        pruned.update(d)

    kinds_all = A["all"]["kinds"]
    rank = {k: i for i, (k, _) in enumerate(kinds_all.most_common())}
    origin = kind_origin_table(set(kinds_all), a.release, a.workspace)
    missing = [k for k in kinds_all if k not in origin and k not in BUILTIN_KINDS]
    if a.workspace is not None and missing:
        origin.update(olean_layers(missing, a.workspace))
    for k in BUILTIN_KINDS:
        if k in kinds_all:
            origin[k] = {"package": "core", "via": "builtin_kind"}
    scoped = scoped_kinds(origin, a.release, a.workspace)

    cats = {}
    pc = collections.defaultdict(collections.Counter)
    for (k, c), v in pos_cat.items():
        pc[k][c] += v
    for k in kinds_all:
        cats[k] = pc[k].most_common(1)[0][0] if pc[k] else name_category(k)
    tok = view_token_lengths(a.view)

    # variable-arity kinds
    ar = collections.defaultdict(collections.Counter)
    for (k, n), v in arity.items():
        ar[k][n] += v
    var_kinds = {k: dict(sorted(c.items())) for k, c in ar.items() if len(c) > 1}
    nar = collections.defaultdict(collections.Counter)
    for (anc, path, n), v in null_ar.items():
        nar[(anc, path)][n] += v
    var_null = sorted(((sum(c.values()), anc, path, c) for (anc, path), c in nar.items() if len(c) > 1),
                      reverse=True)
    atom_choice = collections.defaultdict(collections.Counter)
    for (anc, path, val), v in atom_slots.items():
        atom_choice[(anc, path)][val] += v
    choice_slots = sorted(((sum(c.values()), anc, path, c) for (anc, path), c in atom_choice.items() if len(c) > 1),
                          reverse=True)

    top = []
    tot = sum(kinds_all.values())
    for i, (k, v) in enumerate(kinds_all.most_common(N_TOP)):
        top.append({"rank": i + 1, "kind": k, "count": v, "frac": round(v / tot, 6),
                    "rows": A["all"]["kind_rows"][k], "category": cats.get(k),
                    "package": (origin.get(k) or {}).get("package"),
                    "module": (origin.get(k) or {}).get("module"),
                    "example": examples.get(k)})

    test_present = sum(1 for r in A["test"]["rows"])
    out = {
        "what": "X-064 M1: syntax-kind census of the gold proof trees (Lean surface Syntax) of the v5e corpus, release-b5",
        "not_gated": "Analysis only: nothing here moves a config/gates.toml threshold or edits an [m] figure.",
        "guide": "<= ~500 kinds at 99.9% of node occurrences is tractable (plan encapsulated-weaving-lollipop, M1)",
        "inputs": {"raw": str(a.raw), "n_files": len(files), "populations": str(a.populations) if a.populations else None,
                   "release": str(a.release) if a.release else None, "view": str(a.view) if a.view else None,
                   "workspace": str(a.workspace) if a.workspace else None},
        "n_rows_read": len(ids), "n_rows_distinct": len(set(ids)), "n_duplicate_rows": n_dup,
        "n_rows_without_syntax": nosyntax,
        "test1000": {"n_const_ids": len(test_ids), "n_found": test_present,
                     "names_found_check": None},
        "definitions": {
            "kind": "a `node` record's kind other than `null` (null = Lean's list/option node, counted apart)",
            "slot": "(nearest non-null ancestor kind, child index under it, each index inside null nodes folded as 0, 1, then 2 + parity)",
            "determined_slot": "a slot at which the whole corpus (all rows) shows exactly one constructor",
            "decisions_naive": "kinds + null nodes + free leaves (idents except hygieneInfo's anonymous one, literal atoms)",
            "decisions_pruned": "naive less nodes/nulls at determined slots, plus choice atoms (non-literal atoms at a slot with >1 spelling)",
            "category": "by position where seen (tactic: element of a tactic sequence; conv: of a conv sequence; term: a TermInfo range of that kind), else by name",
            "ident_classes": "from the row's R references: exact span match (term=global, fvar=local, field), prefix match = generalized field notation (field_projection), else by parent kind",
            "origin": "package of the kind's constant in the release's constants.jsonl; else the lowest olean layer (core < dependency < mathlib) containing the kind's last component as bytes",
            "scoped": "kind whose declaring command (constant range line in its module source) starts with scoped/local or scoped[NS]",
        },
        "n_determined_slots": len(determined), "n_slots": len(per_slot),
        "all": summarize_pop(A["all"], rank, origin, cats, tok, pruned),
        "test1000_rows": summarize_pop(A["test"], rank, origin, cats, tok, pruned),
        "variable_arity_kinds": {"n": len(var_kinds), "kinds": var_kinds},
        "variable_length_null_slots": {
            "n": len(var_null),
            "top": [{"anchor": anc, "path": list(path), "occurrences": n,
                     "arity": dict(sorted(c.items())[:40]), "n_distinct_arity": len(c),
                     "max_arity": max(c)} for n, anc, path, c in var_null[:60]]},
        "choice_atom_slots": {
            "n": len(choice_slots),
            "top": [{"anchor": anc, "path": list(path), "occurrences": n, "spellings": dict(c.most_common(10))}
                    for n, anc, path, c in choice_slots[:40]]},
        "categories": {k: cats[k] for k in sorted(cats)},
        "origin": {k: origin.get(k) for k in sorted(kinds_all)},
        "scoped_kinds": scoped,
        "scoped_occurrences": {k: kinds_all[k] for k in sorted(scoped, key=lambda x: -kinds_all[x])},
        "top60": top,
        "all_kinds_ranked": [[k, v, cats.get(k), (origin.get(k) or {}).get("package")] for k, v in kinds_all.most_common()],
    }
    out["scoped_summary"] = {"n_kinds": len(scoped), "occurrences": sum(kinds_all[k] for k in scoped),
                             "rows": sum(A["all"]["kind_rows"][k] for k in scoped)}
    if test_names:
        out["test1000"]["n_names"] = len(test_names)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    s = out["all"]
    print(json.dumps({"rows": out["n_rows_distinct"], "kinds": s["n_distinct_kinds"],
                      "coverage": s["coverage_kinds_for_occurrence_frac"],
                      "test_rows": out["test1000_rows"]["n_rows"],
                      "test_kinds": out["test1000_rows"]["n_distinct_kinds"]}, indent=1))


if __name__ == "__main__":
    main()
