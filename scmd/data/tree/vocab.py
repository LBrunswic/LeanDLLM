"""The tree's action vocabulary: constructors, slots, legality and the grammar `expand` (vocab §1, D1/D2/D10/D11).

CONSTRUCTORS (`TreeVocab.kinds`, the index is the constructor id `c`), in this order:
* the top-K node kinds (D1: K = 500) ranked by occurrences in the canonical trees of the rows that
  are TRAIN-side in BOTH splits of `splits.json` (`assignment_by_id`), ties by name; `⟨cdot-paren⟩`
  competes like any kind (vocab §1.1);
* `null/0` … `null/32` and `null/more` (vocab §1.2): a list's length counts every original child,
  separators included (M1's `null/{len}`); `null/more` holds the first 32 and its 33rd child is the
  continuation, a list node at the slot `<slot>+` whose children continue the folded indices;
* `⟨other/1⟩` … `⟨other/32⟩` and `⟨other/more⟩`: an escape, L chained children (32 and a chained
  continuation for `more`). `⟨other/more⟩` is NOT in vocab §1.7's count of 586: a refused row
  becomes a root escape (D6) that carries the whole proof (up to 511 view ids), and an escape capped
  at 32 cannot hold it. So n_cons is 587 at K = 500 (`N_CONS_EXTRA`);
* `⟨dotted/1⟩` … `⟨dotted/8⟩` (k identifier pieces) and `⟨num/1⟩` … `⟨num/12⟩` (k numeral characters).
The four choice-atom slots reuse cst2k rows (a LEAF_TOKEN), so they add no constructor (D2).

SLOTS (`TreeVocab.slot_keys`): every slot key of the corpus's canonical trees
(`scmd.data.tree.canon.slot_key`), the continuation keys `<slot>+`, and the special slots of the
escape, dotted and numeral constructors (`SPECIAL_SLOTS`). Sorted, specials first, so ids are stable.

LEGALITY (D10, category closure, vocab §1.5), from the TRAIN rows' gold only:
* a slot whose constructor the corpus determines (D11) admits exactly that constructor;
* otherwise it admits what train shows there, closed under:
  - CATEGORY: a slot showing any `term` / `tactic` / `conv` kind admits every kind of that category
    plus every escape; a `term` slot also admits both leaf kinds, `⟨dotted/*⟩` and `⟨num/*⟩`;
  - NOTATION ARGUMENTS: a slot anchored at a `term` notation kind (last name component `term…`)
    that shows an identifier is a `term` slot (vocab §1.5's residue: `«termGal(_/_)»` never held an
    `app` in train);
  - LEAVES: a slot showing either leaf kind admits both — whether a name is LEAF_CONST or
    LEAF_TOKEN is the view's per-occurrence choice (D5), not the slot's;
  - LISTS: a slot showing any `null/k` admits every `null/*` (the length is the decision);
  - FAMILIES: a slot showing an escape, a dotted or a numeral constructor admits all of that family;
* the ROOT slot also admits every escape: a refused row is a root escape (D6);
* a slot train never shows (it occurs only in held-out rows, or only under escaped kinds) admits
  everything (`unseen_slots`): no observation, no mask;
* then every pair a sampler could not complete is REMOVED (`prune_unexpandable`, to a fixpoint): the
  closure is a superset of what `expand` can open — `group` is a `term` kind with per-slot arities
  only, so CATEGORY admits it at term slots it never stood at; LISTS admits `null/k` where its k-th
  child slot does not exist — and a sampler drawing such a pair would hit `GrammarError`. So every
  `c` in `allowed_cons[s]` expands at `s`, and every child slot it opens has a legal option
  (asserted on the fixture and over the built sidecar).
A kind's category is where it stands (a TermInfo range at its span: `term`; an element of a tactic
or conv sequence: `tactic`/`conv`), the majority over train. A kind with no such evidence takes the
majority category of the other kinds seen at its slots in train (`⟨cdot-paren⟩`, `Term.cdot`,
`byTactic` carry no TermInfo range of their own kind); one seen only beside uncategorised kinds
(`*_aux` helpers: `simpLemma`, `rwRule`) has none and stays exact.

THE GRAMMAR CONTRACT (`expand`): for every gold tree, expanding each constructor node reproduces
its children's slots, auto fills and chaining — asserted over the whole sidecar by
`scmd.data.tree.build` and over the fixtures by `tests/unit/test_tree_data.py`.
"""
from __future__ import annotations

import collections
import hashlib
import json
import weakref
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from scmd.data.tree.canon import (CDOT_PAREN, OPT_EMPTY, ROOT_SLOT, CanonTables, base_kind,
                                  slot_key, split_slot)
from scmd.data.tree.syntax import SEQ_KINDS, null_index, split_name
from scmd.data.tree.types import LEAF_CONST, LEAF_TOKEN, ChildSpec, TreeVocab

FORMAT = "scmd-tree-vocab/1"
K_DEFAULT = 500
NULL_CAP = 32
OTHER_CAP = 32
DOTTED_CAP = 8
NUM_CAP = 12
NULL_MORE = "null/more"
OTHER_MORE = "⟨other/more⟩"
#: `⟨other/more⟩`, beyond vocab §1.7's 586 (see the module docstring)
N_CONS_EXTRA = 1

ESC_TOK = "⟨other⟩#0"
ESC_MORE = "⟨other⟩#1"
DOT_HEAD = "⟨dotted⟩#0"
DOT_TAIL = "⟨dotted⟩#1"
NUM_DIGIT = "⟨num⟩#0"
SPECIAL_SLOTS = (ESC_TOK, ESC_MORE, DOT_HEAD, DOT_TAIL, NUM_DIGIT)
CATEGORIES = ("term", "tactic", "conv")


def other(n: int) -> str:
    return f"⟨other/{n}⟩"


def dotted(n: int) -> str:
    return f"⟨dotted/{n}⟩"


def num(n: int) -> str:
    return f"⟨num/{n}⟩"


def continuation(slot: str) -> str:
    return slot if slot.endswith("+") else slot + "+"


def list_is_chained(slot: str) -> bool:
    """D13: the list directly under a tactic/conv sequence kind is a chain (`after`)."""
    anchor, path = split_slot(slot.rstrip("+"))
    return anchor in SEQ_KINDS and len(path) == 1


def fixed_constructors() -> list[str]:
    return ([f"null/{k}" for k in range(NULL_CAP + 1)] + [NULL_MORE]
            + [other(k) for k in range(1, OTHER_CAP + 1)] + [OTHER_MORE]
            + [dotted(k) for k in range(1, DOTTED_CAP + 1)] + [num(k) for k in range(1, NUM_CAP + 1)])


def kind_components(kind: str) -> list[str]:
    """A kind as `Name` components (`Name.toString` does not round-trip `«…»`, sampler §2), so the
    Lean reader rebuilds it with `Name.str` (scmd-export `Verify.lean` `nameOfJson`)."""
    if kind == CDOT_PAREN:
        return ["Lean", "Parser", "Term", "paren"]
    return split_name(base_kind(kind))


def rank_kinds(counts: Mapping[str, int], k: int) -> list[str]:
    return [x for x, _ in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:k]]


def all_slot_keys(slot_cons: Mapping[str, Mapping[str, int]]) -> list[str]:
    keys = set(slot_cons)
    for s, c in slot_cons.items():
        if any(x.startswith("null/") and int(x[5:]) > NULL_CAP for x in c):
            keys.add(continuation(s))
    return list(SPECIAL_SLOTS) + sorted(keys - set(SPECIAL_SLOTS))


def _auto_id(det: str | None, cons_id: Mapping[str, int]) -> int:
    if det is None:
        return -1
    if det == OPT_EMPTY:
        det = "null/0"
    if det.startswith("null/") and int(det[5:]) > NULL_CAP:
        return -1
    return cons_id.get(det, -1) if not det.startswith(("atom:", "ident")) else -1


def make_vocab(kinds: Sequence[str], tables: CanonTables, slot_keys: Sequence[str],
               allowed_cons: Sequence[Iterable[int]], allowed_leaf: Sequence[Iterable[int]],
               grammar_extra: Mapping[str, Any], meta: Mapping[str, Any]) -> TreeVocab:
    names = list(kinds) + fixed_constructors()
    cons_id = {n: i for i, n in enumerate(names)}
    sid = {s: i for i, s in enumerate(slot_keys)}
    auto = {}
    for s, det in tables.determined.items():
        # the root is never auto (`TreeExample.validate`), whatever the corpus shows there
        if s in sid and s not in tables.strip and s != ROOT_SLOT:
            a = _auto_id(det, cons_id)
            if a >= 0:
                auto[sid[s]] = a
    grammar = {"tables": tables.to_json(), "auto": auto,
               "kind_components": [kind_components(k) for k in kinds], **dict(grammar_extra)}
    return TreeVocab(kinds=tuple(names), slot_keys=tuple(slot_keys),
                     allowed_cons=tuple(frozenset(int(x) for x in a) for a in allowed_cons),
                     allowed_leaf=tuple(frozenset(int(x) for x in a) for a in allowed_leaf),
                     grammar=grammar, meta=dict(meta))


# ── runtime caches on a TreeVocab (it is frozen; the caches live in a side table) ─────────────────────

_CACHE: dict[int, dict] = {}


def _rt(v: TreeVocab) -> dict:
    rt = _CACHE.get(id(v))
    if rt is None or rt["vocab"]() is not v:
        g = v.grammar
        tables = g["tables"] if isinstance(g["tables"], CanonTables) else CanonTables.from_json(g["tables"])
        rt = {"vocab": weakref.ref(v), "tables": tables, "cons_id": {n: i for i, n in enumerate(v.kinds)},
              "slot_id": {s: i for i, s in enumerate(v.slot_keys)},
              "auto": {int(k): int(a) for k, a in g["auto"].items()}, "expand": {}}
        _CACHE[id(v)] = rt
        weakref.finalize(v, _CACHE.pop, id(v), None)   # the side table never keeps a vocabulary alive
    return rt


def cons_id(v: TreeVocab, name: str) -> int:
    return _rt(v)["cons_id"][name]


def slot_id(v: TreeVocab, key: str) -> int:
    return _rt(v)["slot_id"][key]


def tables_of(v: TreeVocab) -> CanonTables:
    return _rt(v)["tables"]


class GrammarError(ValueError):
    pass


def expand(v: TreeVocab, c: int, slot: int) -> tuple[ChildSpec, ...]:
    """The child positions constructor `c` opens at a position of slot id `slot` (types.py)."""
    rt = _rt(v)
    memo = rt["expand"]
    hit = memo.get((c, slot))
    if hit is not None:
        return hit
    name = v.kinds[c]
    key = v.slot_keys[slot]
    tables: CanonTables = rt["tables"]
    sid, auto = rt["slot_id"], rt["auto"]

    def spec(ck: str, chained: bool) -> ChildSpec:
        if ck not in sid:
            raise GrammarError(f"{name} at {key}: child slot {ck} is not in the vocabulary")
        i = sid[ck]
        return ChildSpec(slot=i, auto=auto.get(i, -1), chained=chained)

    out: list[ChildSpec] = []
    if name.startswith("null/"):
        cont = key.endswith("+")
        anchor, path = split_slot(key.rstrip("+"))
        k = NULL_CAP if name == NULL_MORE else int(name[5:])
        chain = list_is_chained(key)
        for j in range(k):
            ck = slot_key(anchor, path + ((2 + j % 2) if cont else null_index(j),))
            if ck in tables.strip:
                continue
            out.append(spec(ck, chain and bool(out)))
        if name == NULL_MORE:
            out.append(spec(continuation(key), chain and bool(out)))
    elif name.startswith("⟨other/"):
        n = OTHER_CAP if name == OTHER_MORE else int(name[len("⟨other/"):-1])
        out = [spec(ESC_TOK, j > 0) for j in range(n)]
        if name == OTHER_MORE:
            out.append(spec(ESC_MORE, True))
    elif name.startswith("⟨dotted/"):
        n = int(name[len("⟨dotted/"):-1])
        out = [spec(DOT_HEAD if j == 0 else DOT_TAIL, False) for j in range(n)]
    elif name.startswith("⟨num/"):
        n = int(name[len("⟨num/"):-1])
        out = [spec(NUM_DIGIT, False) for _ in range(n)]
    else:
        a = 3 if name == CDOT_PAREN else tables.kind_arity(name, key)
        if a is None:
            raise GrammarError(f"no arity for {name} at {key}")
        for j in range(a):
            ck = slot_key(name, (j,))
            if ck in tables.strip:
                continue
            out.append(spec(ck, False))
    res = tuple(out)
    memo[(c, slot)] = res
    return res


# ── legality ─────────────────────────────────────────────────────────────────────────────────────────


def legality(v_kinds: Sequence[str], slot_keys: Sequence[str], obs_cons: Mapping[int, Mapping[int, int]],
             obs_leaf: Mapping[int, Mapping[int, int]], kind_cat: Mapping[str, str | None],
             auto: Mapping[int, int]) -> tuple[list[set], list[set], dict]:
    """`(allowed_cons, allowed_leaf, summary)` per slot id (module docstring)."""
    names = list(v_kinds) + fixed_constructors()
    cid = {n: i for i, n in enumerate(names)}
    nk = len(v_kinds)
    by_cat: dict[str, set] = collections.defaultdict(set)
    for i, k in enumerate(v_kinds):
        c = kind_cat.get(k)
        if c in CATEGORIES:
            by_cat[c].add(i)
    fam = {
        "null": {cid[f"null/{k}"] for k in range(NULL_CAP + 1)} | {cid[NULL_MORE]},
        "other": {cid[other(k)] for k in range(1, OTHER_CAP + 1)} | {cid[OTHER_MORE]},
        "dotted": {cid[dotted(k)] for k in range(1, DOTTED_CAP + 1)},
        "num": {cid[num(k)] for k in range(1, NUM_CAP + 1)},
    }

    def family(c: int) -> str | None:
        for f, s in fam.items():
            if c in s:
                return f
        return None

    allowed_cons: list[set] = []
    allowed_leaf: list[set] = []
    unseen = 0
    every = set(range(len(names)))
    for s, key in enumerate(slot_keys):
        if key in (ESC_TOK, DOT_HEAD, DOT_TAIL):
            allowed_cons.append(set())
            allowed_leaf.append({LEAF_TOKEN, LEAF_CONST})
            continue
        if key == NUM_DIGIT:
            allowed_cons.append(set())
            allowed_leaf.append({LEAF_TOKEN})
            continue
        if key == ESC_MORE:
            allowed_cons.append(set(fam["other"]))
            allowed_leaf.append(set())
            continue
        if s in auto:
            allowed_cons.append({auto[s]})
            allowed_leaf.append(set())
            continue
        oc = set(obs_cons.get(s, {}))
        ol = set(obs_leaf.get(s, {}))
        if not oc and not ol:
            unseen += 1
            allowed_cons.append(set(every))
            allowed_leaf.append({LEAF_TOKEN, LEAF_CONST})
            continue
        ac, al = set(oc), set(ol)
        cats = {kind_cat.get(v_kinds[c]) for c in oc if c < nk} & set(CATEGORIES)
        anchor = split_slot(key.rstrip("+"))[0]
        if ol and kind_cat.get(anchor) == "term" and split_name(anchor)[-1].startswith("term"):
            cats.add("term")
        for x in cats:
            ac |= by_cat[x] | fam["other"]
        if "term" in cats:
            al |= {LEAF_TOKEN, LEAF_CONST}
            ac |= fam["dotted"] | fam["num"]
        if al:
            al |= {LEAF_TOKEN, LEAF_CONST}
        fams = {family(c) for c in oc}
        for f in ("null", "other", "dotted", "num"):
            if f in fams:
                ac |= fam[f]
        if key == ROOT_SLOT:
            ac |= fam["other"]          # a refused row is a root escape (D6)
        allowed_cons.append(ac)
        allowed_leaf.append(al)
    return allowed_cons, allowed_leaf, {"unseen_slots": unseen,
                                       "entries": sum(len(a) for a in allowed_cons),
                                       "by_category": {c: len(by_cat[c]) for c in CATEGORIES}}


def prune_unexpandable(v: TreeVocab, allowed_cons: Sequence[Iterable[int]],
                       allowed_leaf: Sequence[Iterable[int]]) -> tuple[list[set], dict]:
    """`allowed_cons` with every pair a sampler could not complete removed (D10's closure is a
    superset of what the grammar can open), to a fixpoint:
    * `expand(c, s)` raises — `no_arity` (a kind with only per-slot arities, e.g. `group`, admitted by
      category closure at a slot it never stood at) or `missing_child` (a `null/k` admitted by the
      LISTS rule opening a child slot the corpus never shows, e.g. `rwRule#0` showing `null/0..1`);
    * a child it opens has no legal option at all (`dead_child`; reached only through pruning).
    `v` must carry the final vocabulary's kinds, slot keys and tables (the provisional vocabulary);
    its own legality is not read. Gold always expands, so no gold pair is ever removed (the build's
    `forbidden_rows_train` stays 0). Returns `(allowed_cons, counts by reason)`."""
    ac = [set(a) for a in allowed_cons]
    al = [set(a) for a in allowed_leaf]
    why = {"no_arity": 0, "missing_child": 0, "dead_child": 0}
    kids: dict[tuple[int, int], tuple[int, ...]] = {}
    for s, a in enumerate(ac):
        for c in sorted(a):
            try:
                kids[(s, c)] = tuple(sorted({x.slot for x in expand(v, c, s)}))
            except GrammarError as e:
                a.discard(c)
                why["no_arity" if str(e).startswith("no arity") else "missing_child"] += 1
    _rt(v)["expand"].clear()
    dead = {s for s in range(len(ac)) if not ac[s] and not al[s]}
    while dead:
        new = set()
        for (s, c), ks in list(kids.items()):
            if c in ac[s] and any(k in dead for k in ks):
                ac[s].discard(c)
                why["dead_child"] += 1
                del kids[(s, c)]
                if not ac[s] and not al[s]:
                    new.add(s)
        dead = new
    return ac, why


def cooccurrence_categories(kind_cat: Mapping[str, str | None],
                            slot_kinds: Mapping[str, Mapping[str, int]]) -> tuple[dict, int]:
    """`kind_cat` completed for kinds with no positional evidence: the majority category of the other
    kinds seen at the same slots (weighted by count). Returns the new map and how many it filled."""
    votes: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    for _slot, ks in slot_kinds.items():
        tally = collections.Counter()
        for k, n in ks.items():
            if kind_cat.get(k) in CATEGORIES:
                tally[kind_cat[k]] += n
        if not tally:
            continue
        for k in ks:
            if kind_cat.get(k) is None:
                votes[k].update(tally)
    out = dict(kind_cat)
    filled = 0
    for k, t in votes.items():
        (c, n), = t.most_common(1)
        if n * 2 > sum(t.values()):
            out[k] = c
            filled += 1
    return out, filled


def forbidden(v: TreeVocab, cons: Sequence[int], leaf_kind: Sequence[int], slot: Sequence[int]) -> int:
    """How many nodes of one tree the legality table forbids (0 for a legal tree)."""
    bad = 0
    for c, lk, s in zip(cons, leaf_kind, slot):
        if c >= 0:
            bad += c not in v.allowed_cons[s]
        else:
            bad += lk not in v.allowed_leaf[s]
    return bad


# ── persistence ──────────────────────────────────────────────────────────────────────────────────────


def to_json(v: TreeVocab) -> dict:
    g = dict(v.grammar)
    if isinstance(g.get("tables"), CanonTables):
        g["tables"] = g["tables"].to_json()
    g["auto"] = {str(k): int(a) for k, a in sorted(g["auto"].items(), key=lambda kv: int(kv[0]))}
    return {"format": FORMAT, "sha": v.sha(), "kinds": list(v.kinds), "slot_keys": list(v.slot_keys),
            "allowed_cons": [sorted(a) for a in v.allowed_cons],
            "allowed_leaf": [sorted(a) for a in v.allowed_leaf], "grammar": g, "meta": dict(v.meta)}


def save(v: TreeVocab, path: str | Path) -> str:
    doc = to_json(v)
    Path(path).write_text(json.dumps(doc, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    return doc["sha"]


def load(path: str | Path, *, expect_sha: str | None = None) -> TreeVocab:
    doc = json.loads(Path(path).read_text(encoding="utf-8"))
    if doc.get("format") != FORMAT:
        raise ValueError(f"{path}: format {doc.get('format')!r}, this reader reads {FORMAT}")
    v = TreeVocab(kinds=tuple(doc["kinds"]), slot_keys=tuple(doc["slot_keys"]),
                  allowed_cons=tuple(frozenset(a) for a in doc["allowed_cons"]),
                  allowed_leaf=tuple(frozenset(a) for a in doc["allowed_leaf"]),
                  grammar=doc["grammar"], meta=doc.get("meta") or {})
    got = v.sha()
    if got != doc["sha"] or (expect_sha is not None and got != expect_sha):
        raise ValueError(f"{path}: vocab sha {got[:16]} does not match "
                         f"{(expect_sha or doc['sha'])[:16]}")
    return v


def grammar_sha(v: TreeVocab) -> str:
    """sha256 over the whole vocabulary document, grammar and meta included (`TreeVocab.sha` covers
    the alphabet and the legality table only)."""
    return hashlib.sha256(json.dumps(to_json(v), sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":")).encode()).hexdigest()
