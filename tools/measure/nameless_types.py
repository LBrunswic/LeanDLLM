"""What a nameless corpus_v5d keeps of the signal SCMD points with, and what it costs. Not a gate.

The question (maintainer, 2026-09-28): which tokenizer and embedding choices let the model represent
the internal structure of types WITHOUT names, and still find the features proof building needs?
The constitution already takes names out of the target and the proof (Art. 1: a constant is a
reference, never a spelling). corpus_v5c still spells every constant inside a slot's own type, and
Art. 4's canonical locals are v5d's. This instrument measures what a nameless design keeps and
costs, on corpus_v5c's own rows, before anything is built:

  pointing   M1 + M2. Slates drawn as training draws them (`choose_k`, `sample_distractors`), then
             ranked by non-neural scores standing for what each representation can see:
               ptr       the target references the slot itself (a target pointer / handle);
               id        |T ∩ C(slot)|, the constants the target names that the slot's type also
                         names. Carried by per-row handles, because T ⊆ BASE (Art. 3), so identity
                         restricted to BASE loses NOTHING of this score. The invariant is counted;
               id2       id plus the non-BASE constants a slot shares with the target's own
                         vocabulary slots (what row-local indices for non-BASE constants would add);
               name      BM25 over the statement TEXT, names spelled (what v5c's spelling carries);
               syntax    overlap of non-identifier lexemes only (no identity at all).
             M2 reads the same slates: constants in slot types that are NOT slots of the row.
  telescope  M3. Section-variable binders a source-rendered slot omits, which `pp_type` shows, and
             the ms16k cost of rendering them; comments left in slot text (Art. 13).
  locals     M4. Distinct local names per row (the index caps Art. 4 needs), the constructs a
             canonical rename must handle or refuse, and universe parameters per declaration.
  lengths    M5. Slot tokens today (ms16k REST + the randomised name) against one handle token per
             slot and one token per constant occurrence.
  kernel     Cross-checks on scmd-bench's mathlib-compliance kernel database: source vs kernel type
             references, and the M3 binder parser against the kernel telescope.

Reads only: the corpus_v5c shard (`prov`, `premise_len`, `manifest.json`, `atlas.sqlite` table
`ref`), `names.txt` of its atlas, `deps_ilean_v5c.jsonl`, `canon_v9/records.jsonl`, the ms16k
artifact, the Lean-rules lexer of `tools/measure/syntax_budget.py` (read from branch
`tok/v5c-small-vocab` at run time, as the architecture KB's `units.py` does), `scmd/data/premise.py`
of the v5c freeze (for `from_source_with_map`), and the scmdb database. Writes one JSON per
subcommand under `--out`. Run it under `ionice -c2 -n7`: `/data` is a shared RAID.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import random
import re
import sqlite3
import subprocess
import sys
import time
import types
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable, Iterator, Mapping, Sequence

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import numpy as np  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
SHARD = Path("/data/scmd/shards/corpus_v5c")
NAMES = Path("/data/scmd/data/atlas/v5c/names.txt")
DEPS = Path("/data/scmd/data/v5c/deps_ilean_v5c.jsonl")
RECORDS = Path("/data/scmd/corpus/v5_p2m_gcp/canon_v9/records.jsonl")
TOKEN_TABLE = Path("/data/scmd/tok/syntax_budget_v1/token_table.json")
CATEGORIES = Path("/data/scmd/tok/syntax_budget_v1/categories.json")
SCMDB = Path("/data/scmd-bench/builds/mathlib-compliance/database-c4a70c430c32f22d")
SCMDB_READER = Path.home() / "scmd-bench-v2"
LEXER_REF = "tok/v5c-small-vocab:tools/measure/syntax_budget.py"
PREMISE_REF = "0fc3df9:scmd/data/premise.py"
V5C_AMBIENT = ("inferInstance",)
LIBRARIES = ("mathlib", "flt_p2m", "flt_definitions", "flt_theorems")
K_CHOICES = (8, 16, 32, 64)
NAME_TOKENS_MEAN = 3.08  # ms16k tokens per randomised slot name (vocab-size-study V5B:143-144)


# ══ small, pure pieces (unit-tested) ══════════════════════════════════════════════════════════════
def raise_k(drawn: int, n_gold: int) -> int:
    """`assemble`'s sufficiency rule: the smallest K choice that holds every gold premise.

    Above 64 main's `assemble` raises; corpus_v5c's geometry allows 208, so such a row is scored at
    `K = n_gold` (no distractors) and reported in its own stratum rather than dropped silently.
    """
    if n_gold <= drawn:
        return drawn
    bigger = [c for c in K_CHOICES if c >= n_gold]
    return min(bigger) if bigger else n_gold


def mean_ranks(scores: Sequence[float]) -> list[float]:
    """1-based ranks, highest score first, TIES AVERAGED — a tie is neither a win nor a loss."""
    order = sorted(range(len(scores)), key=lambda i: -scores[i])
    ranks = [0.0] * len(scores)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and scores[order[j + 1]] == scores[order[i]]:
            j += 1
        r = (i + j) / 2 + 1
        for t in range(i, j + 1):
            ranks[order[t]] = r
        i = j + 1
    return ranks


def gold_rr(scores: Sequence[float], is_gold: Sequence[bool]) -> list[float]:
    """Reciprocal rank of each gold slot among ALL slots (`pointer_mrr.py`'s definition)."""
    r = mean_ranks(scores)
    return [1.0 / r[i] for i, g in enumerate(is_gold) if g]


def scheme_scores(T: set, slots: Sequence[str], C: Sequence[set | None], *, vocab_types: set,
                  base: set) -> dict[str, list[float]]:
    """The identity-based scores of one slate. `C[i] is None` means the slot's type is unknown.

    ptr: the target names the slot itself. id: |T ∩ C|. id2: id + 0.5·|C ∩ D| where D is the set of
    NON-BASE constants the target's vocabulary slots' types name — what a row-local index for a
    non-BASE constant would let the model link. An unknown type scores 0 on id/id2.
    """
    ptr = [1.0 if s in T else 0.0 for s in slots]
    D = vocab_types - base
    idv, id2 = [], []
    for c in C:
        if c is None:
            idv.append(0.0)
            id2.append(0.0)
            continue
        a = len(T & c)
        idv.append(float(a))
        id2.append(a + 0.5 * len(c & D))
    return {"ptr": ptr, "id": idv, "id2": id2}


_SYM = re.compile(r"[^\sA-Za-z0-9_'.«»(){}\[\],:⦃⦄]+")


def syntax_symbols(text: str) -> Counter:
    """Non-identifier, non-bracket symbol runs (`≤`, `∑`, `⁻¹`, `→`, `∈`) plus numerals.

    What a representation with NO identity at all still shows of a statement: its notation.
    """
    c: Counter = Counter(_SYM.findall(text or ""))
    c.update(re.findall(r"\b\d+\b", text or ""))
    return c


def symbol_overlap(a: Counter, b: Counter) -> float:
    return float(sum((a & b).values()))


# Binder groups at nesting depth 0: `(x y : T)`, `{α : Type*}`, `[Group G]`, `⦃x⦄`, `{{x}}`.
_OPEN = {"(": ")", "{": "}", "[": "]", "⦃": "⦄"}


def top_groups(s: str) -> list[tuple[str, str]]:
    """`(opener, inner text)` for every bracket group at depth 0, in order."""
    out, depth, start, opener = [], 0, 0, ""
    stack: list[str] = []
    for i, ch in enumerate(s):
        if ch in _OPEN:
            if not stack:
                start, opener = i + 1, ch
            stack.append(_OPEN[ch])
        elif stack and ch == stack[-1]:
            stack.pop()
            if not stack:
                out.append((opener, s[start:i]))
    return out


_IDENT = re.compile(r"[A-Za-z_α-ωΑ-Ωᴀ-ᶿ℀-⅏][\w'₀-₉ₐ-ₜ✝!?]*")


def group_binders(opener: str, inner: str) -> tuple[list[str], bool]:
    """Names a binder group binds, and whether it is an instance group. `[Group G]` binds one
    anonymous instance; `(a b : α)` binds `a`, `b`; `{α}` binds `α`."""
    inst = opener == "["
    head, sep, _ = inner.partition(":")
    if not sep:
        return (["_inst"] if inst else _IDENT.findall(inner)[:1]), inst
    names = [n for n in head.split() if _IDENT.fullmatch(n)]
    if inst and not names:
        names = ["_inst"]
    return names, inst


def signature_region(stmt_source: str) -> str:
    """The binder part of a source statement: after the keyword and the name, before the top-level
    colon that opens the type. Empty for `instance : C` and for anonymous examples."""
    s = stmt_source
    depth = 0
    for i, ch in enumerate(s):
        if ch in "([{⦃":
            depth += 1
        elif ch in ")]}⦄":
            depth -= 1
        elif ch == ":" and depth == 0 and not s.startswith(":=", i):
            head = s[:i]
            # Drop the leading `keyword name` words; what remains is the binder list.
            m = re.match(r"\s*(?:@\[[^\]]*\]\s*)*(?:[\w.]+\s+)*?(?:theorem|lemma|def|instance|abbrev|"
                         r"example|structure|class|inductive|opaque|axiom)\b\s*([^\s({\[⦃:]*)", head)
            return head[m.end():] if m else head
    return ""


def _type_part(stmt_source: str) -> str:
    """What follows the signature's top-level colon (the written type)."""
    s, depth = stmt_source, 0
    for i, ch in enumerate(s):
        if ch in "([{⦃":
            depth += 1
        elif ch in ")]}⦄":
            depth -= 1
        elif ch == ":" and depth == 0 and not s.startswith(":=", i):
            return s[i + 1:]
    return ""


def leading_forall_binders(type_text: str) -> list[str]:
    """Names a type's LEADING `∀ …,` binds — bracketed groups and bare names alike. The printer
    folds these into the same telescope as the signature's binders, so they are not section
    variables even though no signature group binds them."""
    t = type_text.lstrip()
    if not t.startswith(("∀", "forall")):
        return []
    head = t[1:] if t.startswith("∀") else t[len("forall"):]
    depth, cut = 0, len(head)
    for i, ch in enumerate(head):
        if ch in "([{⦃":
            depth += 1
        elif ch in ")]}⦄":
            depth -= 1
        elif ch == "," and depth == 0:
            cut = i
            break
    head = head[:cut]
    names = []
    for op, inner in top_groups(head):
        names.extend(group_binders(op, inner)[0])
    bare = re.sub(r"[(\[{⦃][^)\]}⦄]*[)\]}⦄]", " ", head).split(":")[0]
    names.extend(n for n in bare.split() if _IDENT.fullmatch(n))
    return names


def source_binders(stmt_source: str) -> tuple[list[str], int]:
    """(names bound in the source signature or its type's leading ∀, number of instance groups)."""
    names, n_inst = [], 0
    for op, inner in top_groups(signature_region(stmt_source)):
        b, inst = group_binders(op, inner)
        names.extend(b)
        n_inst += inst
    names.extend(leading_forall_binders(_type_part(stmt_source)))
    return names, n_inst


def pp_telescope(pp_type: str) -> tuple[list[str], int, list[str]]:
    """(names the pretty-printed type's LEADING telescope binds, instance binders, group texts).

    Handles both printed forms: `∀ {α : Type u_1} [inst : Group α] (a : α), body` and the arrow
    form `{G : Type u_1} → [inst : Group G] → body` that `pp_type` uses for definitions/instances.
    """
    s = pp_type.strip()
    names, n_inst, texts = [], 0, []
    if s.startswith("∀"):
        head = s[1:]
        depth, cut = 0, len(head)
        for i, ch in enumerate(head):
            if ch in "([{⦃":
                depth += 1
            elif ch in ")]}⦄":
                depth -= 1
            elif ch == "," and depth == 0:
                cut = i
                break
        for op, inner in top_groups(head[:cut]):
            b, inst = group_binders(op, inner)
            names.extend(b)
            n_inst += inst
            texts.append(op + inner + _OPEN[op])
        return names, n_inst, texts
    rest = s
    while rest and rest[0] in _OPEN:
        grp = top_groups(rest)
        if not grp:
            break
        op, inner = grp[0]
        end = len(op) + len(inner) + 1
        after = rest[end:].lstrip()
        if not after.startswith("→"):
            break
        b, inst = group_binders(op, inner)
        names.extend(b)
        n_inst += inst
        texts.append(op + inner + _OPEN[op])
        rest = after[1:].lstrip()
    return names, n_inst, texts


_CONSTRUCTS = {
    "named_arg": re.compile(r"\(\s*[A-Za-z_][\w'₀-₉]*\s*:=\s*"),
    "case_tag": re.compile(r"(?m)^\s*(?:case|next)\s+[^\s=]"),
    "rcases_pattern": re.compile(r"\b(?:rcases|obtain|rintro)\b[^\n]*⟨"),
    "with_alternatives": re.compile(r"\b(?:induction|cases|match)\b[^\n]*\bwith\b"),
    "assumption_quote": re.compile(r"‹[^›]*›"),
    "rename_i": re.compile(r"\brename_i\b"),
    "intro_names": re.compile(r"\b(?:intro|intros|rintro|fun)\s+[A-Za-z_⟨(]"),
}


def construct_flags(proof: str) -> dict[str, bool]:
    """Which rename-sensitive constructs a proof uses. `named_arg` names a CALLEE's binder, so a
    rename of the premise's own binders (slot types are Art. 4 text too) breaks it."""
    return {k: bool(r.search(proof or "")) for k, r in _CONSTRUCTS.items()}


#: A universe level expression: after `Type`/`Sort` (bare name, digits, or a parenthesised
#: `max u v` / `u+1`), or an explicit `.{u, v}` instantiation.
_LEVEL = re.compile(r"\b(?:Type|Sort)\s*(\([^()]*\)|[a-z_][\w]*|\d+)|\.\{([^}]*)\}")
_LEVEL_WORDS = frozenset({"max", "imax"})


def universe_params(pp_type: str) -> set[str]:
    """Universe parameter names a printed type mentions — the `u_i` cap Art. 4 would need."""
    out: set[str] = set()
    for a, b in _LEVEL.findall(pp_type or ""):
        for x in re.findall(r"[a-z_]\w*", a or b):
            if x not in _LEVEL_WORDS:
                out.add(x)
    return out


def quantiles(xs: Sequence[float], qs=(0.5, 0.9, 0.99, 1.0)) -> dict[str, float]:
    if not len(xs):
        return {}
    a = np.asarray(xs, dtype=np.float64)
    out = {f"p{int(q * 100) if q < 1 else 'max'}": float(np.quantile(a, q)) for q in qs}
    out["mean"] = float(a.mean())
    out["n"] = int(a.size)
    return out


def bootstrap_diff(a: Sequence[float], b: Sequence[float], *, n: int = 1000,
                   seed: int = 0) -> dict[str, float]:
    """Paired per-row mean difference a − b with a percentile 95% interval."""
    x = np.asarray(a, dtype=np.float64) - np.asarray(b, dtype=np.float64)
    if x.size == 0:
        return {}
    rng = np.random.default_rng(seed)
    boots = [float(x[rng.integers(0, x.size, x.size)].mean()) for _ in range(n)]
    return {"delta": float(x.mean()), "lo": float(np.quantile(boots, 0.025)),
            "hi": float(np.quantile(boots, 0.975)), "n_rows": int(x.size)}


# ══ loaders ═══════════════════════════════════════════════════════════════════════════════════════
def log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", file=sys.stderr, flush=True)


def sha_head(path: Path, n: int = 1 << 20) -> str:
    """sha256 of the first MiB plus the size — cheap provenance for multi-GB inputs."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        h.update(f.read(n))
    return f"{h.hexdigest()[:16]}:{path.stat().st_size}"


def load_git_module(ref: str, name: str) -> types.ModuleType:
    src = subprocess.run(["git", "-C", str(REPO), "show", ref], check=True, capture_output=True,
                         text=True).stdout
    mod = types.ModuleType(name)
    mod.__file__ = f"<git {ref}>"
    sys.modules[name] = mod
    exec(compile(src, mod.__file__, "exec"), mod.__dict__)
    return mod


class Corpus:
    """The v5c view, joined exactly: shard row -> decl_ord (`prov`) -> record, deps, refs."""

    def __init__(self, *, need_proofs_for: set[int] | None = None, texts: bool = True):
        t0 = time.time()
        self.names = NAMES.read_text().split("\n")
        if self.names and self.names[-1] == "":
            self.names.pop()
        log(f"names.txt: {len(self.names):,} declarations")
        off = np.fromfile(SHARD / "prov.off", dtype=np.int64)
        flat = np.fromfile(SHARD / "prov.u16", dtype=np.uint16).astype(np.int64)
        assert len(flat) == 2 * (len(off) - 1), "prov is not one (hi, lo) pair per row"
        self.row_decl = (flat[0::2] << 16) | flat[1::2]
        log(f"shard: {len(self.row_decl):,} rows")
        self._scan_records(need_proofs_for or set(), texts)
        self._load_deps()
        self._load_refs()
        log(f"corpus loaded in {time.time() - t0:.0f}s")

    def _scan_records(self, want_proofs: set[int], texts: bool) -> None:
        self.module, self.library, self.keyword = [], [], []
        self.stmt, self.pp, self.proof = {}, {}, {}
        self.by_name: dict[str, list[int]] = defaultdict(list)
        self.key_of: dict[tuple[str, str], int] = {}
        ords = 0
        with open(RECORDS, "rb") as f:
            for line in f:
                rec = json.loads(line)
                lib = rec.get("library", "")
                for d in rec.get("decls", ()):
                    name = d["full_name"]
                    if ords < len(self.names) and self.names[ords] != name:
                        raise SystemExit(f"records/names misaligned at decl_ord {ords}: "
                                         f"{name!r} vs {self.names[ords]!r}")
                    self.module.append(d.get("module", rec.get("module", "")))
                    self.library.append(lib)
                    self.keyword.append(d.get("keyword", ""))
                    self.by_name[name].append(ords)
                    self.key_of[(self.module[-1], name)] = ords
                    if texts:
                        self.stmt[ords] = d.get("stmt_source") or ""
                        self.pp[ords] = d.get("pp_type") or ""
                    if ords in want_proofs:
                        self.proof[ords] = d.get("proof_source") or ""
                    ords += 1
        if ords != len(self.names):
            raise SystemExit(f"records hold {ords} declarations, names.txt {len(self.names)}")
        log(f"records: {ords:,} declarations scanned")

    def _load_deps(self) -> None:
        self.deps: dict[int, list[str]] = {}
        miss = 0
        with open(DEPS, "rb") as f:
            for line in f:
                rec = json.loads(line)
                for d in rec.get("decls", ()):
                    o = self.key_of.get((d.get("module", rec.get("module")), d["full_name"]))
                    if o is None:
                        miss += 1
                        continue
                    self.deps[o] = list(d.get("deps", ()))
        log(f"deps: {len(self.deps):,} declarations ({miss} unjoined)")

    def _load_refs(self) -> None:
        """Statement references, written first pieces, per declaration — the `.ilean` source view."""
        con = sqlite3.connect(f"file:{SHARD / 'atlas.sqlite'}?mode=ro", uri=True)
        self.const_id: dict[str, int] = {}
        self.const_name: list[str] = []
        rows = con.execute("SELECT decl_ord, const, char_start, char_end FROM ref "
                           "WHERE \"where\"='statement' AND first_piece=1 AND source='ilean' "
                           "ORDER BY decl_ord")
        dec, cid, cs, ce = [], [], [], []
        for o, c, a, b in rows:
            i = self.const_id.get(c)
            if i is None:
                i = self.const_id[c] = len(self.const_name)
                self.const_name.append(c)
            dec.append(o)
            cid.append(i)
            cs.append(a)
            ce.append(b)
        con.close()
        self.ref_decl = np.asarray(dec, dtype=np.int64)
        self.ref_const = np.asarray(cid, dtype=np.int64)
        self.ref_cs = np.asarray(cs, dtype=np.int64)
        self.ref_ce = np.asarray(ce, dtype=np.int64)
        self.ref_off = np.searchsorted(self.ref_decl, np.arange(len(self.names) + 1))
        log(f"refs: {len(dec):,} written statement references, {len(self.const_name):,} constants")

    def stmt_refs(self, o: int) -> list[tuple[str, int, int]]:
        a, b = self.ref_off[o], self.ref_off[o + 1]
        return [(self.const_name[int(c)], int(s), int(e))
                for c, s, e in zip(self.ref_const[a:b], self.ref_cs[a:b], self.ref_ce[a:b])]

    def const_set(self, o: int) -> set[str]:
        a, b = self.ref_off[o], self.ref_off[o + 1]
        own = self.names[o]
        return {self.const_name[int(c)] for c in self.ref_const[a:b]} - {own}

    def decl_of_name(self, name: str) -> int | None:
        """A premise name's declaration. Duplicate names (GAP: 512 names over 1,842 declarations)
        take the first — reported as `ambiguous` by the callers that care."""
        ords = self.by_name.get(name)
        return ords[0] if ords else None

    def text_of(self, name: str) -> str:
        """The source statement of a premise, or "" when it has no record. (decl_ord 0 is a real
        declaration, so this never tests the ordinal for truth.)"""
        o = self.decl_of_name(name)
        return "" if o is None else self.stmt.get(o, "")


# ══ M1 + M2: pointing ═════════════════════════════════════════════════════════════════════════════
def cmd_pointing(a: argparse.Namespace) -> int:
    from scmd.data.assemble import choose_k
    from scmd.data.bm25 import Bm25Index, Bm25Params, brute_force_score, statement_terms
    from scmd.data.distractors import PremisePools, sample_distractors

    t0 = time.time()
    cp = Corpus()
    n_rows = len(cp.row_decl)
    rows_by_lib: dict[str, list[int]] = defaultdict(list)
    for r in range(n_rows):
        rows_by_lib[cp.library[int(cp.row_decl[r])]].append(r)
    rng = random.Random(a.seed)
    sample = []
    for lib in LIBRARIES:
        pool = rows_by_lib.get(lib, [])
        sample += sorted(rng.sample(pool, min(a.per_library, len(pool))))
    log(f"sample: {len(sample):,} rows ({a.per_library} per library)")

    # The premise universe: every premise any v5c row cites (the build refused rows whose premises
    # could not be rendered, so each one has a slot rendering), plus the targets' modules.
    universe: set[str] = set()
    for r in range(n_rows):
        universe.update(cp.deps.get(int(cp.row_decl[r]), ()))
    module_of = {}
    for n in universe:
        o = cp.decl_of_name(n)
        module_of[n] = cp.module[o] if o is not None else ""
    for r in sample:
        o = int(cp.row_decl[r])
        module_of.setdefault(cp.names[o], cp.module[o])
    pools = PremisePools.build(module_of, drawable=universe)
    log(f"universe: {len(universe):,} premises; pools built")

    # C(slot) for every universe premise with a record (the rest are environment-generated names or
    # bank renderings with no `.ilean` statement record: counted, scored as unknown).
    C: dict[str, set[str] | None] = {}
    n_amb = 0
    for n in universe:
        ords = cp.by_name.get(n)
        n_amb += bool(ords and len(ords) > 1)
        C[n] = cp.const_set(ords[0]) if ords else None
    n_known = sum(1 for v in C.values() if v is not None)
    log(f"slot types known for {n_known:,} of {len(universe):,} premises")

    # Slot RESTs exactly as the v5c build renders them (`premise_rest`, SOURCE style): the text a
    # slot shows, WITHOUT its own name (slot names are randomised). The target is shown as
    # `build.target_text` = its own resolved name + REST, which is what the shard encodes.
    prem_mod = load_git_module(PREMISE_REF, "_premise_v5c")

    def rest_of_decl(o: int) -> str:
        try:
            return prem_mod.premise_rest(cp.names[o], cp.pp.get(o, ""), style=prem_mod.SOURCE,
                                         stmt_source=cp.stmt.get(o, ""))
        except Exception:
            return ""

    rest: dict[str, str] = {}
    for n in universe:
        o = cp.decl_of_name(n)
        if o is not None:
            rest[n] = rest_of_decl(o)
    rest_terms: dict[str, list[str]] = {}
    log(f"rests: {len(rest):,} premises rendered")

    # Retrieval-hard lists, the project's own recipe (`scmd.data.cli._hard_lists`): BM25 at the
    # shipped (k1, b) = (20, 1) over `name + REST`, queried by the target's `target_text`, gold and
    # the target excluded. No v5c cache exists, so training on v5c today draws NONE of this tier.
    hard: dict[int, list[str]] = {}
    bm25 = None
    if a.hard_rows:
        docs = {n: n + r for n, r in rest.items()}
        log(f"BM25: indexing {len(docs):,} premise slots")
        bm25 = Bm25Index(docs, params=Bm25Params(k1=20.0, b=1.0))
        del docs
        log("BM25: index built")
        for r in sample[:: max(1, len(sample) // a.hard_rows)][: a.hard_rows]:
            o = int(cp.row_decl[r])
            gold = cp.deps.get(o, [])
            q = statement_terms(cp.names[o] + rest_of_decl(o))
            hard[r] = [n for n, _ in bm25.top(q, 64, exclude=set(gold) | {cp.names[o]})]
        log(f"BM25: hard lists for {len(hard):,} rows")

    def name_score(t_terms: list[str], s: str) -> float:
        """v5c's spelled view: the target text (own name included, as shipped) against the slot's
        REST (own name hidden, as shipped), BM25 with the index's df — or plain term overlap."""
        if s not in rest:
            return 0.0
        terms = rest_terms.get(s)
        if terms is None:
            terms = rest_terms[s] = statement_terms(rest[s])
        if bm25 is None:
            return float(len(set(t_terms) & set(terms)))
        return brute_force_score(t_terms, terms, df=bm25.df, n_docs=bm25.n_docs,
                                 avgdl=bm25.avgdl, params=bm25.params)

    regimes = [("start", 0, 0.0, False), ("end", 99, 1.0, False)]
    if hard:
        regimes.append(("end_hard", 99, 1.0, True))
    per = {g: defaultdict(list) for g, *_ in regimes}
    m2 = {g: defaultdict(list) for g, *_ in regimes}
    inv = Counter()
    for idx, r in enumerate(sample):
        o = int(cp.row_decl[r])
        target, gold = cp.names[o], list(dict.fromkeys(cp.deps.get(o, [])))
        T = cp.const_set(o)
        inv["target_refs"] += len(T)
        inv["target_refs_outside_base"] += len(T - set(gold) - set(V5C_AMBIENT))
        if not gold:
            continue
        t_rest = rest_of_decl(o)
        t_sym = syntax_symbols(t_rest)
        t_terms = statement_terms(cp.names[o] + t_rest)
        lib = cp.library[o]
        for reg, epoch, prog, use_hard in regimes:
            if use_hard and r not in hard:
                continue
            k = raise_k(choose_k(a.seed, epoch, r), len(gold))
            if k > len(gold):
                d = sample_distractors(target, gold, k=k, pools=pools,
                                       hard=hard.get(r, ()) if use_hard else (),
                                       progress=prog, seed=a.seed, epoch=epoch, example_id=r)
                dnames, tiers = list(d.names), list(d.tiers)
            else:
                dnames, tiers = [], []
            slots = gold + dnames
            is_gold = [True] * len(gold) + [False] * len(dnames)
            Cs = [C.get(s) for s in slots]
            base = set(slots)
            vocab = [s for s in gold if s in T]
            vocab_types = set().union(*[C.get(s) or set() for s in vocab]) if vocab else set()
            sc = scheme_scores(T, slots, Cs, vocab_types=vocab_types, base=base)
            # ptr_id: what a handle design shows in full — the target's own reference first, then
            # identity overlap. The natural all-gold score; in the lemma view it equals `id`.
            sc["ptr_id"] = [1000.0 * p + i for p, i in zip(sc["ptr"], sc["id"])]
            sc["name"] = [name_score(t_terms, s) for s in slots]
            sc["syntax"] = [symbol_overlap(t_sym, syntax_symbols(rest.get(s, ""))) for s in slots]
            # id_syn: everything a nameless slot still shows the target — shared references
            # (handles) AND shared notation — against `name`, the text with names spelled.
            sc["id_syn"] = [i + y for i, y in zip(sc["id"], sc["syntax"])]
            # Lemma view: proof-only gold against distractors, vocabulary gold removed (the
            # target's own reference already identifies it). `known`: the same, restricted to slots
            # whose type has a record — a slot with no `.ilean` statement record scores 0 on every
            # scheme, which depresses every MRR alike without saying anything about the schemes.
            lemma_idx = [i for i, s in enumerate(slots) if not is_gold[i] or s not in T]
            lemma_gold = [is_gold[i] for i in lemma_idx]
            known_idx = [i for i in lemma_idx if Cs[i] is not None]
            known_gold = [is_gold[i] for i in known_idx]
            rec = per[reg]
            if any(known_gold):
                for s_name, vals in sc.items():
                    rec[f"known_{s_name}"].append(float(np.mean(
                        gold_rr([vals[i] for i in known_idx], known_gold))))
                rec["known_row"].append(len(rec["lib"]))  # the index this row takes just below
            rec["lib"].append(lib)
            rec["k"].append(k)
            rec["n_gold"].append(len(gold))
            rec["n_vocab"].append(len(vocab))
            rec["n_unknown_slot"].append(sum(c is None for c in Cs))
            for s_name, vals in sc.items():
                rr = gold_rr(vals, is_gold)
                rec[f"all_{s_name}"].append(float(np.mean(rr)))
                if any(lemma_gold):
                    rr_l = gold_rr([vals[i] for i in lemma_idx], lemma_gold)
                    rec[f"lemma_{s_name}"].append(float(np.mean(rr_l)))
            rec["has_lemma"].append(bool(any(lemma_gold)))
            if any(lemma_gold):
                rec["lemma_row"].append(len(rec["lib"]) - 1)
            # M2: constants in slot types that are not slots of this row.
            known = [c for c in Cs if c is not None]
            occ = Counter()
            for c in known:
                occ.update(c - base - set(V5C_AMBIENT) - {target})
            U = set(occ)
            gold_sets = [Cs[i] - base for i in range(len(gold)) if Cs[i] is not None]
            dist_sets = [Cs[i] - base for i in range(len(gold), len(slots)) if Cs[i] is not None]
            gg = sum(1 for u in U if sum(u in g for g in gold_sets) >= 2)
            gd = sum(1 for u in U if any(u in g for g in gold_sets) and any(u in x for x in dist_sets))
            links = sum(len((c or set()) & base) for c in Cs)
            q = m2[reg]
            q["unslotted"].append(len(U))
            q["unslotted_shared2"].append(sum(1 for v in occ.values() if v >= 2))
            q["unslotted_gold_gold"].append(gg)
            q["unslotted_gold_distractor"].append(gd)
            q["stub_k"].append(k + len(U))
            q["handle_links"].append(links)
            q["unslotted_occurrences"].append(sum(occ.values()))
        if idx and idx % 2000 == 0:
            log(f"pointing: {idx:,}/{len(sample):,} rows")

    out: dict[str, Any] = {
        "_doc": "M1 + M2 of doc/v5d-nameless-types. NOT A GATED MEASUREMENT.",
        "provenance": provenance(a, t0),
        "universe": {"premises": len(universe), "with_type": n_known,
                     "ambiguous_names": n_amb},
        "invariant_target_refs_in_base": {
            "target_refs": inv["target_refs"], "outside_base": inv["target_refs_outside_base"],
            "frac_outside": inv["target_refs_outside_base"] / max(1, inv["target_refs"])},
        "regimes": {}}
    schemes = ["ptr", "id", "ptr_id", "id2", "name", "syntax", "id_syn"]
    for reg, *_ in regimes:
        rec, q = per[reg], m2[reg]
        libs = np.asarray(rec["lib"])
        res: dict[str, Any] = {"rows": len(libs),
                               "rows_with_lemma_gold": int(np.sum(rec["has_lemma"])),
                               "vocab_share_of_gold": float(np.sum(rec["n_vocab"]) /
                                                            max(1, np.sum(rec["n_gold"]))),
                               "unknown_slot_frac": float(np.sum(rec["n_unknown_slot"]) /
                                                          max(1, np.sum(rec["k"]))),
                               "k": quantiles(rec["k"])}
        for view, rows_key in (("all", None), ("lemma", "lemma_row"), ("known", "known_row")):
            res[view] = {}
            for s in schemes:
                vals = rec[f"{view}_{s}"]
                res[view][s] = {"mrr": float(np.mean(vals)) if vals else None, "n": len(vals)}
                if rows_key and vals:
                    vlibs = libs[rec[rows_key]]
                    res[view][s]["by_library"] = {
                        lib: float(np.mean(np.asarray(vals)[vlibs == lib]))
                        for lib in LIBRARIES if np.any(vlibs == lib)}
        for view in ("lemma", "known"):
            L = {s: rec[f"{view}_{s}"] for s in schemes}
            res[f"{view}_contrasts"] = {
                "id_minus_syntax": bootstrap_diff(L["id"], L["syntax"]),
                "name_minus_id": bootstrap_diff(L["name"], L["id"]),
                "name_minus_id_syn": bootstrap_diff(L["name"], L["id_syn"]),
                "id_syn_minus_syntax": bootstrap_diff(L["id_syn"], L["syntax"]),
                "id2_minus_id": bootstrap_diff(L["id2"], L["id"]),
            }
        res["m2"] = {k2: quantiles(v) for k2, v in q.items()}
        res["m2"]["stub_k_over_208_frac"] = float(np.mean(np.asarray(q["stub_k"]) > 208))
        res["m2"]["stub_k_over_64_frac"] = float(np.mean(np.asarray(q["stub_k"]) > 64))
        out["regimes"][reg] = res
    write(a.out / "pointing.json", out)
    return 0


# ══ M3: telescope faithfulness ════════════════════════════════════════════════════════════════════
def cmd_telescope(a: argparse.Namespace) -> int:
    from scmd.tok.pure import PureTokenizer

    t0 = time.time()
    cp = Corpus()
    tok = PureTokenizer.from_artifact("ms16k")
    prem_mod = load_git_module(PREMISE_REF, "_premise_v5c")
    universe: set[str] = set()
    for r in range(len(cp.row_decl)):
        universe.update(cp.deps.get(int(cp.row_decl[r]), ()))
    prem = sorted(o for o in (cp.decl_of_name(n) for n in universe) if o is not None)
    rng = random.Random(a.seed)
    if a.limit and len(prem) > a.limit:
        prem = sorted(rng.sample(prem, a.limit))
    stats = defaultdict(list)
    by_lib = defaultdict(lambda: Counter())
    examples = []
    for o in prem:
        src, pp = cp.stmt.get(o, ""), cp.pp.get(o, "")
        if not src or not pp:
            continue
        # Art. 13 reads the SLOT TEXT, i.e. the rendering the shard encodes (attributes and the
        # head docstring are already stripped there), not the raw source.
        try:
            slot_text = prem_mod.premise_rest(cp.names[o], pp, style=prem_mod.SOURCE,
                                              stmt_source=src)
        except Exception:
            slot_text = ""
        lexed_comment = bool(re.search(r"(?<![-\w])--(?!>)|/-", slot_text))
        s_names, s_inst = source_binders(src)
        p_names, p_inst, p_texts = pp_telescope(pp)
        idents = set(_IDENT.findall(src))
        free_missing = [n for n in p_names if n not in s_names and n in idents and
                        not n.startswith(("inst", "_inst"))]
        inst_missing = max(0, p_inst - s_inst)
        missing = bool(free_missing or inst_missing)
        add_text = " ".join(t for t in p_texts if any(n in t for n in free_missing) or
                            t.startswith("["))[:4000] if missing else ""
        add_tokens = len(tok.encode(add_text)) if add_text else 0
        lib = cp.library[o]
        by_lib[lib]["n"] += 1
        by_lib[lib]["missing"] += missing
        by_lib[lib]["comment"] += lexed_comment
        stats["free_missing"].append(len(free_missing))
        stats["inst_missing"].append(inst_missing)
        stats["add_tokens"].append(add_tokens)
        stats["pp_binders"].append(len(p_names))
        stats["src_binders"].append(len(s_names))
        if missing and len(examples) < 12:
            examples.append({"name": cp.names[o], "stmt_source": src[:300], "pp_type": pp[:300],
                             "free_missing": free_missing, "inst_missing": inst_missing})
    n = len(stats["free_missing"])
    fm = np.asarray(stats["free_missing"])
    im = np.asarray(stats["inst_missing"])
    at = np.asarray(stats["add_tokens"])
    miss = (fm > 0) | (im > 0)
    out = {"_doc": "M3 of doc/v5d-nameless-types. NOT A GATED MEASUREMENT.",
           "provenance": provenance(a, t0),
           "premises": n,
           "frac_missing_any": float(miss.mean()) if n else None,
           "frac_missing_free_var": float((fm > 0).mean()) if n else None,
           "frac_missing_instance": float((im > 0).mean()) if n else None,
           "free_missing": quantiles(fm[fm > 0]), "inst_missing": quantiles(im[im > 0]),
           "add_tokens_when_missing": quantiles(at[miss]),
           "pp_binders": quantiles(stats["pp_binders"]),
           "src_binders": quantiles(stats["src_binders"]),
           "by_library": {k: {"n": v["n"], "frac_missing": v["missing"] / max(1, v["n"]),
                              "frac_comment": v["comment"] / max(1, v["n"])}
                          for k, v in sorted(by_lib.items())},
           "examples": examples}
    write(a.out / "telescope.json", out)
    return 0


# ══ M4: canonical-locals feasibility ══════════════════════════════════════════════════════════════
def cmd_locals(a: argparse.Namespace) -> int:
    t0 = time.time()
    names_all = NAMES.read_text().split("\n")
    off = np.fromfile(SHARD / "prov.off", dtype=np.int64)
    flat = np.fromfile(SHARD / "prov.u16", dtype=np.uint16).astype(np.int64)
    row_decl = (flat[0::2] << 16) | flat[1::2]
    rng = random.Random(a.seed)
    rows = sorted(rng.sample(range(len(row_decl)), min(a.limit, len(row_decl))))
    want = {int(row_decl[r]) for r in rows}
    cp = Corpus(need_proofs_for=want)
    lexmod = load_git_module(LEXER_REF, "_syntax_budget_lexer")
    lexer = lexmod.Lexer(json.loads(TOKEN_TABLE.read_text()))
    # Every parser category's leading words (`simp`, `exact`, `intro`, …): non-reserved syntax the
    # lexer reads as identifiers. Excluded wholesale, which over-excludes a local literally named
    # `simp` — rare, and the direction that keeps the cap an honest upper bound on binder names.
    syntax_words = {w.strip("«»") for c in json.loads(CATEGORIES.read_text())
                    for w in c.get("lead", ())} | set(lexmod.NONRESERVED_INNER)
    con = sqlite3.connect(f"file:{SHARD / 'atlas.sqlite'}?mode=ro", uri=True)
    stats = defaultdict(list)
    flags = Counter()
    by_lib = defaultdict(Counter)
    univ = Counter()
    for r in rows:
        o = int(row_decl[r])
        src, proof, pp = cp.stmt.get(o, ""), cp.proof.get(o, ""), cp.pp.get(o, "")
        spans = {(w, s) for w, s in con.execute(
            "SELECT \"where\", char_start FROM ref WHERE decl_ord=?", (o,))}
        def locals_of(text: str, where: str) -> set[str]:
            out = set()
            for kind, t, s, _e in lexer.lex(text):
                if kind != "ident" or (where, s) in spans:
                    continue
                head = t.split(".")[0]
                if head in syntax_words or head in (names_all[o], names_all[o].rsplit(".", 1)[-1]):
                    continue
                if head and head[0].isupper():
                    continue  # a capitalised head is a type/namespace, not a canonical local
                out.add(head)
            return out
        ls, lp = locals_of(src, "statement"), locals_of(proof, "proof")
        stats["stmt_locals"].append(len(ls))
        stats["proof_locals"].append(len(lp))
        stats["row_locals"].append(len(ls | lp))
        fl = construct_flags(proof)
        lib = cp.library[o]
        by_lib[lib]["n"] += 1
        for k, v in fl.items():
            flags[k] += v
            by_lib[lib][k] += v
        up = universe_params(pp)
        stats["universe_params"].append(len(up))
        univ.update(up)
    con.close()
    n = len(rows)
    out = {"_doc": "M4 of doc/v5d-nameless-types. NOT A GATED MEASUREMENT. Locals are identifiers "
                   "the .ilean view does not resolve to a constant, first segment only, capitalised "
                   "heads excluded — an UPPER bound on binder names, a lower bound is Lean's.",
           "provenance": provenance(a, t0),
           "rows": n,
           "stmt_locals": quantiles(stats["stmt_locals"]),
           "proof_locals": quantiles(stats["proof_locals"]),
           "row_locals": quantiles(stats["row_locals"]),
           "construct_frac": {k: v / max(1, n) for k, v in sorted(flags.items())},
           "construct_frac_by_library": {
               lib: {k: v / max(1, c["n"]) for k, v in c.items() if k != "n"} | {"n": c["n"]}
               for lib, c in sorted(by_lib.items())},
           "universe_params": quantiles(stats["universe_params"]),
           "universe_names_top": univ.most_common(12)}
    write(a.out / "locals.json", out)
    return 0


# ══ M5: length accounting ═════════════════════════════════════════════════════════════════════════
def cmd_lengths(a: argparse.Namespace) -> int:
    from scmd.tok.align import encode_continuation
    from scmd.tok.pure import PureTokenizer

    t0 = time.time()
    cp = Corpus()
    prem_mod = load_git_module(PREMISE_REF, "_premise_v5c")
    tok = PureTokenizer.from_artifact("ms16k")
    universe: set[str] = set()
    for r in range(len(cp.row_decl)):
        universe.update(cp.deps.get(int(cp.row_decl[r]), ()))
    prem = sorted(o for o in (cp.decl_of_name(n) for n in universe) if o is not None)
    rng = random.Random(a.seed)
    prem = sorted(rng.sample(prem, min(a.limit, len(prem))))
    today, handle, per_const, n_refs = [], [], [], []
    bad = 0
    for o in prem:
        name, src = cp.names[o], cp.stmt.get(o, "")
        if not src:
            continue
        try:
            whole, pos = prem_mod.from_source_with_map(name, src)
        except Exception:
            bad += 1
            continue
        # The slot REST is the rendering minus its leading resolved name (`premise_rest`); the map
        # is into `whole`, so every position shifts by the name's length.
        rest = whole[len(name):]
        full = len(encode_continuation(tok, rest))
        # Cut REST at every written constant (its own name excluded) and encode the pieces between —
        # exactly how pointer labels are built — then charge ONE token per reference. A span is
        # mapped through its FIRST and LAST characters: its exclusive end may be a dropped space.
        cuts = []
        for c, s, e in cp.stmt_refs(o):
            if c == name or not (0 <= s < e <= len(src)):
                continue
            a0, a1 = pos[s], pos[e - 1]
            if a0 < 0 or a1 < 0:
                continue
            rs, re_ = a0 - len(name), a1 + 1 - len(name)
            if 0 <= rs < re_ <= len(rest):
                cuts.append((rs, re_))
        cuts.sort()
        merged: list[tuple[int, int]] = []
        for s, e in cuts:
            if merged and s < merged[-1][1]:
                continue
            merged.append((s, e))
        pieces, at = [], 0
        for s, e in merged:
            pieces.append(rest[at:s])
            at = e
        pieces.append(rest[at:])
        body = sum(len(encode_continuation(tok, p)) for p in pieces if p.strip())
        h = 1 + body + len(merged)
        today.append(NAME_TOKENS_MEAN + full)
        handle.append(h)
        if merged:
            # NET saving per reference, not the spelling's own cost: cutting at a reference also
            # splits the brackets BPE had merged into the name (`▁[Set.mem`), and that cost is
            # charged here exactly as the shard's pointer labels pay it.
            per_const.append((full - body - len(merged)) / len(merged))
        n_refs.append(len(merged))
    t = np.asarray(today)
    h = np.asarray(handle)
    out = {"_doc": "M5 of doc/v5d-nameless-types. NOT A GATED MEASUREMENT. `today` = ms16k REST + "
                   "the randomised name's mean 3.08 tokens; `handle` = 1 handle + REST with each "
                   "written constant as one token. REST is NOT truncated here (the shard cuts at "
                   "Lp - name_lp = 248).",
           "provenance": provenance(a, t0),
           "premises": int(t.size), "render_errors": bad,
           "today": quantiles(t), "handle": quantiles(h),
           "freed_per_slot": quantiles(t - h),
           "ratio_handle_over_today": float(h.sum() / t.sum()) if t.size else None,
           "net_tokens_saved_per_reference": quantiles(per_const),
           "refs_per_slot": quantiles(n_refs),
           "fits": {str(L): {"today": float(np.mean(t <= L)), "handle": float(np.mean(h <= L))}
                    for L in (64, 80, 128, 256)}}
    write(a.out / "lengths.json", out)
    return 0


# ══ kernel cross-checks ═══════════════════════════════════════════════════════════════════════════
def cmd_kernel(a: argparse.Namespace) -> int:
    t0 = time.time()
    sys.path.insert(0, str(SCMDB_READER))
    from reader.scmdb_reader import Database  # type: ignore

    db = Database(SCMDB)
    consts = db.constants
    cp = Corpus()
    rng = random.Random(a.seed)
    picks = [c for c in consts if c.get("zone") in ("boundary", "target")]
    picks = rng.sample(picks, min(a.limit, len(picks)))
    jac, cover, surplus, tele_eq, inst_eq, tele_n = [], [], [], [], [], 0
    for c in picks:
        name = db.name(c["name"])
        o = cp.decl_of_name(name)
        if o is None:
            continue
        kset = {db.name(consts[i]["name"]) for i in c.get("type_refs", ())} - {name}
        sset = cp.const_set(o)
        if sset or kset:
            jac.append(len(sset & kset) / max(1, len(sset | kset)))
        if sset:
            cover.append(len(sset & kset) / len(sset))
        if kset:
            surplus.append(len(kset - sset) / len(kset))
        # Kernel leading telescope vs the pp_type parser.
        bis, v = [], c.get("type")
        while v is not None and db.tag[v] in (5, 9):
            if db.tag[v] == 9:
                v = db.F[1][v]
                continue
            bis.append(db.F[1][v])
            v = db.F[3][v]
        pp = cp.pp.get(o, "")
        if pp:
            p_names, p_inst, _ = pp_telescope(pp)
            tele_n += 1
            tele_eq.append(len(p_names) == len(bis))
            inst_eq.append(p_inst == sum(1 for b in bis if b == 3))
    out = {"_doc": "kernel cross-checks of doc/v5d-nameless-types. NOT A GATED MEASUREMENT. "
                   "`coverage` = share of the .ilean statement refs the kernel type also contains; "
                   "`surplus` = share of kernel type_refs no written name gives.",
           "provenance": provenance(a, t0) | {"database": db.database_id},
           "constants": len(picks),
           "jaccard_source_kernel": quantiles(jac),
           "coverage_of_source_by_kernel": quantiles(cover),
           "kernel_surplus": quantiles(surplus),
           "pp_telescope_matches_kernel_binders": float(np.mean(tele_eq)) if tele_eq else None,
           "pp_instance_binders_match_kernel": float(np.mean(inst_eq)) if inst_eq else None,
           "telescopes_compared": tele_n}
    write(a.out / "kernel.json", out)
    return 0


# ══ plumbing ══════════════════════════════════════════════════════════════════════════════════════
def provenance(a: argparse.Namespace, t0: float) -> dict[str, Any]:
    rev = subprocess.run(["git", "-C", str(REPO), "rev-parse", "HEAD"], capture_output=True,
                         text=True).stdout.strip()
    man = json.loads((SHARD / "manifest.json").read_text())
    tool_sha = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:16]
    return {"argv": sys.argv[1:], "code_rev": rev, "tool_sha": tool_sha,
            "host": os.uname().nodename,
            "seed": a.seed, "elapsed_s": round(time.time() - t0, 1),
            "corpus_id": man.get("corpus_id"),
            "inputs": {"records": sha_head(RECORDS), "deps": sha_head(DEPS),
                       "names": sha_head(NAMES), "atlas": sha_head(SHARD / "atlas.sqlite")},
            "lexer_ref": LEXER_REF, "premise_ref": PREMISE_REF}


def write(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, indent=1, sort_keys=False, default=float) + "\n")
    log(f"wrote {path}")


def main(argv: Sequence[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--seed", type=int, default=0)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("pointing")
    s.add_argument("--per-library", type=int, default=5000)
    s.add_argument("--hard-rows", type=int, default=4000)
    s.set_defaults(fn=cmd_pointing)
    for name, fn, lim in (("telescope", cmd_telescope, 0), ("locals", cmd_locals, 60000),
                          ("lengths", cmd_lengths, 40000), ("kernel", cmd_kernel, 20000)):
        s = sub.add_parser(name)
        s.add_argument("--limit", type=int, default=lim)
        s.set_defaults(fn=fn)
    a = p.parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
