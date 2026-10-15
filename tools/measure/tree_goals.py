"""X-064 M3 + M4: goals at every tactic of a gold proof, and goals at `?_` holes of partial proofs.

NOT A GATED MEASUREMENT. Nothing here moves a `config/gates.toml` threshold or edits an `[m]` figure;
the guides (M3 coverage >= 0.99, M4 >= 0.95 elaborate) are report-only (plan
`encapsulated-weaving-lollipop`, M3/M4).

The oracle is scmd-bench-tree `exp/proof-syntax` @ 7121862 (`scmd-oracle rowcheck` `"mode": "syntax"`,
`docs/proof-syntax.md`), unmodified; the driver is `scmdb.syntax_shard` (one capped worker per module).
Raw outputs: one directory per host, one `<module>.jsonl` per module, whose first line is the module
record (`_module`, `elab_ms` = the module's own elaboration, `check_ms` = every request after it,
`wall_s`, `maxrss_mb`) and whose other lines are the oracle's.

    # M4 inputs, from the M3 test outputs
    python tools/measure/tree_goals.py m4-cuts --raw DIR [DIR...] --test-ids test1000.ids.json \
        --out /data/scmd/data/x064/m34/req/m4.requests.jsonl
    python tools/measure/tree_goals.py amort-reqs --cuts .../m4.requests.jsonl --out-prefix .../req/amort
    # reductions
    python tools/measure/tree_goals.py m3 --raw DIR... --test-ids ... --train-ids ... \
        --release RELEASE --out /data/scmd/data/x064/m3.json
    python tools/measure/tree_goals.py m4 --raw DIR... --gold-raw DIR... --cuts ... \
        --amort-raw P1 P10 P100 --m3 /data/scmd/data/x064/m3.json --out /data/scmd/data/x064/m4.json

THE CUTS (M4). A partial proof is the gold proof's text with byte ranges replaced:
- `term`: an elaborated term range (`term_ranges`) replaced by `?_`, less the sites `scmdb.syntax_probe
  make-holes` excludes (simp/rw lemma slots, projection fields, binders, `location`s). Unlike make-holes,
  an identifier that is a node's direct child (`exact h`, `apply foo`) is a site (`ancestors`). Single-hole cuts
  are taken at the shallowest, median and deepest admissible site; two- and three-hole cuts are
  random pairwise-disjoint sites.
- `tac_tail`: the tail of a tactic sequence (`tacticSeq1Indented` / `tacticSeqBracketed`, never a
  conv sequence), from item i to the last item, replaced by `refine ?_` when the gold has one goal
  before item i, else `all_goals refine ?_` (a sequence's tail closes every goal still open, and a
  `?_` stands for one goal). i = 0 is the WHOLE block; i = n-1 is a single (the last) tactic.
  A sequence under `repeat`/`iterate` is never cut (`loop_seqs`), nor is a term under one: measured,
  `repeat refine ?_` and `repeat apply ?_` each held a worker past the 600 s module timeout.
- `tac_mid`: ONE non-last tactic replaced by `refine ?_`, the rest of the sequence kept. The tactics
  after it then run on the goal the cut tactic would have transformed, so this cut is ill-posed for
  a chain and is reported apart, as a diagnostic, never in the headline.
- `tac2`: two disjoint `tac_tail` cuts in different sequences; `mixed`: one `term` + one `tac_tail`.
The depth of a cut is the number of syntax nodes from the root to the cut node (`ancestors`).
"""
from __future__ import annotations

import argparse
import collections
import glob
import json
import math
import os
import random
import re
import statistics
import sys
from pathlib import Path

ACCEPTED = {"exact", "alpha", "alpha_univ"}
SEQ_KINDS = ("Lean.Parser.Tactic.tacticSeq1Indented", "Lean.Parser.Tactic.tacticSeqBracketed")
# TacticInfo nodes that are structure, not a tactic a proof writer chose
WRAPPERS = {"Lean.Parser.Term.byTactic", "by", "Lean.Parser.Tactic.tacticSeq",
            "Lean.Parser.Tactic.tacticSeq1Indented", "Lean.Parser.Tactic.tacticSeqBracketed"}
# scmdb.syntax_probe's site filter (make-holes), copied so the cut rule is visible here
EXCLUDE_ANCESTORS = ("Lean.Parser.Tactic.simpLemma", "Lean.Parser.Tactic.rwRule", "Lean.Parser.Tactic.simpErase",
                     "Lean.Parser.Tactic.location", "Lean.Parser.Term.funBinder", "Lean.Parser.Term.explicitBinder",
                     "Lean.Parser.Term.letIdDecl", "Lean.Parser.Term.haveId")
EXCLUDE_KINDS = ("Lean.Parser.Term.identProj",)
SEED_M4 = 20261012
PROOF_ARG_TACTICS = ("Lean.Parser.Tactic.exact", "Lean.Parser.Tactic.refine", "Lean.Parser.Tactic.refine'")
N_M4 = 300


# ── reading raw outputs ──────────────────────────────────────────────────────────────────────────

def read_raw(dirs):
    """(module records {module: rec}, rows [oracle line]) over every `<module>.jsonl` in `dirs`.
    A row id seen in two dirs keeps the LATER dir's line (a supplementary run re-checks requests a
    failed module lost); a module's record is the first dir's unless that one failed."""
    mods, by_id = {}, {}
    for d in dirs:
        for f in sorted(glob.glob(os.path.join(d, "*.jsonl"))):
            with open(f, encoding="utf-8") as fh:
                lines = fh.read().splitlines()
            if not lines:
                continue
            head = json.loads(lines[0])
            m = head.get("_module")
            head["_dir"] = d
            if m not in mods or mods[m].get("status") != "ok":
                mods[m] = head
            for l in lines[1:]:
                o = json.loads(l)
                if o.get("status") == "module_failed" and o.get("id") in by_id:
                    continue
                by_id[o.get("id")] = o
    return mods, list(by_id.values())


def q(xs, p):
    """The p-quantile (nearest rank) of a non-empty list."""
    xs = sorted(xs)
    if not xs:
        return None
    k = max(0, min(len(xs) - 1, math.ceil(p * len(xs)) - 1))
    return xs[k]


def dist(xs):
    xs = [x for x in xs if x is not None]
    if not xs:
        return {"n": 0}
    return {"n": len(xs), "mean": round(statistics.fmean(xs), 3), "p10": q(xs, .1), "p50": q(xs, .5),
            "p90": q(xs, .9), "p99": q(xs, .99), "max": max(xs), "sum": sum(xs)}


# ── the tree ─────────────────────────────────────────────────────────────────────────────────────

def nodes_with_path(stx):
    """Yield (node, ancestors-kinds) for every node of the tree, pre-order."""
    stack = [(stx, [])]
    while stack:
        n, path = stack.pop()
        if n[0] != "node":
            continue
        yield n, path
        here = path + [n[1]]
        for c in reversed(n[4]):
            stack.append((c, here))


def ancestors(stx, s, e):
    """Kinds from the root down to the DEEPEST node spanning exactly [s, e), or to an identifier leaf
    spanning it (path ending in "ident"), or None. `scmdb.syntax_probe.ancestors` looks at nodes only,
    so it drops every identifier that is a node's DIRECT child (`exact h`, `apply foo`) and keeps one
    only when a `null` list wraps it alone (an application's single argument); this one keeps both."""
    best = None
    stack = [(stx, [])]
    while stack:
        n, path = stack.pop()
        if n[0] == "ident":
            if n[3] == s and n[4] == e and (best is None or len(path) + 1 > len(best)):
                best = path + ["ident"]
            continue
        if n[0] != "node":
            continue
        _, k, a, b, kids = n
        here = path + [k]
        if a == s and b == e:
            if best is None or len(here) > len(best):
                best = here
        if a is None or (a <= s and e <= b):
            for c in kids:
                stack.append((c, here))
    return best


def seq_items(stx):
    """[(seq_node, depth, [item nodes])] for every tactic sequence whose items all have positions."""
    out = []
    for n, path in nodes_with_path(stx):
        if n[1] not in SEQ_KINDS:
            continue
        if any("Conv" in k for k in path):
            continue
        lst = n[4][0] if n[1].endswith("1Indented") else (n[4][1] if len(n[4]) > 1 else None)
        if lst is None or lst[0] != "node":
            continue
        items = [c for i, c in enumerate(lst[4]) if i % 2 == 0]
        if not items or any(c[0] != "node" or c[2] is None or c[3] is None for c in items):
            continue
        out.append((n, len(path) + 1, items))
    return out


def goal_at(o, s, e, k=None):
    """The first goals entry at exactly [s, e) (of kind k when given)."""
    for g in o.get("goals") or []:
        if g["s"] == s and g["e"] == e and (k is None or g["k"] == k):
            return g
    return None


def cut_text(o, cuts):
    """The checked proof with each (s, e, text) src byte range replaced; ranges disjoint."""
    src = o["src"].encode("utf-8")
    po = o["proof_off"]
    proof = src[po:]
    out, last = b"", 0
    for s, e, t in sorted(cuts):
        out += proof[last:s - po] + t.encode()
        last = e - po
    return (out + proof[last:]).decode("utf-8")


def inserted_offsets(sites):
    """src byte offsets of every `?_` the cut inserted, in the CUT text (each site moves the ones after
    it by len(text) - (e - s))."""
    out, delta = [], 0
    for c in sorted(sites, key=lambda c: c["s"]):
        t = c["text"].encode()
        base = c["s"] + delta
        i = t.find(b"?_")
        while i >= 0:
            out.append(base + i)
            i = t.find(b"?_", i + 2)
        delta += len(t) - (c["e"] - c["s"])
    return out


def disjoint(a, b):
    return a[1] <= b[0] or b[1] <= a[0]


# ── M4: cuts ─────────────────────────────────────────────────────────────────────────────────────

def term_sites(o):
    """Admissible `?_` sites, each with its depth and whether it is SAFE: no tactic runs after the
    tactic that holds it (every tactic-sequence item containing it is the last of its sequence), so
    nothing downstream consumes the term the hole stands for. A term-mode proof's sites are safe."""
    items = [(it, k == len(its) - 1) for _, _, its in seq_items(o["syntax"]) for k, it in enumerate(its)]
    heads = set()
    for n, _ in nodes_with_path(o["syntax"]):
        if n[1] == "Lean.Parser.Term.app" and n[4]:
            h = n[4][0]
            heads.add((h[3], h[4]) if h[0] == "ident" else (h[2], h[3]) if h[0] == "node" else None)
    out = []
    for t in o.get("term_ranges") or []:
        if t[0] <= o["proof_off"]:
            continue
        anc = ancestors(o["syntax"], t[0], t[1])
        if t[2] in EXCLUDE_KINDS or anc is None or any(k in EXCLUDE_ANCESTORS for k in anc):
            continue
        if any("epeat" in k or "terate" in k for k in anc):     # `repeat apply ?_` never stops (loop_seqs)
            continue
        enclosing = [last for it, last in items if it[2] <= t[0] and t[1] <= it[3]]
        out.append({"s": t[0], "e": t[1], "kind": t[2], "depth": len(anc), "parent": anc[-2] if len(anc) > 1 else None,
                    "safe": all(enclosing), "in_tactic": bool(enclosing), "app_head": (t[0], t[1]) in heads,
                    "text": "?_", "holes": 1})
    return out


def tail_text(o, s, ng):
    """The replacement for a tactic-sequence tail that starts at src byte s with ng goals open: one
    `refine ?_` per goal. One goal: `refine ?_`. Several, when the tail starts its own line: one
    `· refine ?_` bullet per goal at the tail's column (a bullet whose `?_` is left open is an
    `unsolved_holes` error, and error recovery moves on to the next goal). Several, mid-line:
    `all_goals refine ?_`, one `?_` that stands for every goal (`spell` says which)."""
    if (ng or 1) <= 1:
        return "refine ?_", 1, "refine"
    src = o["src"].encode("utf-8")
    ls = src.rfind(b"\n", 0, s) + 1
    prefix = src[ls:s].decode("utf-8", "replace")
    if prefix.strip() == "":
        col = len(prefix)
        return ("\n" + " " * col).join(["· refine ?_"] * ng), ng, "bullets"
    return "all_goals refine ?_", 1, "all_goals"


def loop_seqs(stx):
    """(s, e) of the tactic sequences under a LOOPING combinator (`repeat`, `iterate`): their body
    replaced by `refine ?_` never fails, so the loop never stops (measured: `repeat refine ?_` held a
    worker past the 600 s module timeout, twice). Not cut."""
    out = set()
    for n, path in nodes_with_path(stx):
        if n[1] in SEQ_KINDS and any("epeat" in k or "terate" in k for k in path):
            out.add((n[2], n[3]))
    return out


def tail_sites(o):
    out = []
    loops = loop_seqs(o["syntax"])
    for seq, depth, items in seq_items(o["syntax"]):
        if (seq[2], seq[3]) in loops:
            continue
        n = len(items)
        for i, it in enumerate(items):
            g = goal_at(o, it[2], it[3], it[1])
            ng = len(g["before"]) if g else None
            text, holes, spell = tail_text(o, it[2], ng)
            out.append({"s": it[2], "e": items[-1][3], "i": i, "n_items": n, "depth": depth + 1,
                        "item_kind": it[1], "n_goals_before": ng, "text": text, "holes": holes, "spell": spell,
                        "pos": "whole" if i == 0 else ("last" if i == n - 1 else "mid"),
                        "item_e": it[3]})
    return out


def m4_cuts(a):
    mods, rows = read_raw(a.raw)
    test = set(json.load(open(a.test_ids)))
    cand = [o for o in rows if o.get("c") in test and o.get("status") in ACCEPTED and o.get("syntax")]
    cand.sort(key=lambda o: (o["shape"]["nodes"], o["c"]))
    k = len(cand)
    thirds = [cand[:k // 3], cand[k // 3: 2 * k // 3], cand[2 * k // 3:]]
    rng = random.Random(SEED_M4)
    chosen = []
    for t, part in enumerate(thirds):
        for o in rng.sample(sorted(part, key=lambda o: o["c"]), min(N_M4 // 3, len(part))):
            chosen.append((t, o))
    reqs = []
    stats = collections.Counter()

    def emit(o, third, family, cuts, meta):
        rid = f"m4:{o['c']}:{family}:{len([r for r in reqs if r['cut']['from'] == o['id']])}"
        reqs.append({"id": rid, "kind": "holes", "module": o["module"], "const": o["const"], "c": o["c"],
                     "mode": "syntax", "sep": "\n", "proof": cut_text(o, [(c["s"], c["e"], c["text"]) for c in cuts]),
                     "roundtrip": False, "goals": "orig",
                     "cut": {"from": o["id"], "family": family, "third": third, "nodes": o["shape"]["nodes"],
                             "n_holes": sum(c["holes"] for c in cuts), "n_sites": len(cuts), "sites": cuts, **meta}})
        stats[family] += 1

    for third, o in chosen:
        r = random.Random(f"{SEED_M4}:{o['c']}")
        ts = term_sites(o)
        if ts:
            by_d = sorted(ts, key=lambda c: (c["depth"], c["s"]))
            picks = []
            for c in (by_d[0], by_d[len(by_d) // 2], by_d[-1]):
                if c not in picks:
                    picks.append(c)
            for c in picks:
                emit(o, third, "term", [c], {"depth": c["depth"], "safe": c["safe"], "in_tactic": c["in_tactic"],
                                             "app_head": c["app_head"]})
            for m in (2, 3):
                for _ in range(50):
                    pick = r.sample(ts, m) if len(ts) >= m else None
                    if pick and all(disjoint((x["s"], x["e"]), (y["s"], y["e"])) for i, x in enumerate(pick) for y in pick[i + 1:]):
                        emit(o, third, f"term{m}", pick, {"depth": max(c["depth"] for c in pick),
                                                          "safe": all(c["safe"] for c in pick)})
                        break
        else:
            stats["no_term_site"] += 1
        tails = tail_sites(o)
        if tails:
            for pos in ("whole", "mid", "last"):
                cs = [c for c in tails if c["pos"] == pos]
                if pos == "last":       # a one-item block's whole is its last: keep it as `last` only once
                    cs = [c for c in cs if c["n_items"] > 1] or cs
                if cs:
                    c = r.choice(cs)
                    emit(o, third, "tac_tail", [c], {"depth": c["depth"], "pos": c["pos"], "spell": c["spell"]})
            mids = [c for c in tails if c["pos"] != "last" and c["n_items"] > 1]
            if mids:
                c = dict(r.choice(mids))
                c.update({"e": c["item_e"], "text": "refine ?_", "holes": 1, "spell": "refine"})
                emit(o, third, "tac_mid", [c], {"depth": c["depth"]})
            # two tails in different sequences, disjoint (so not nested)
            pairs = [(x, y) for i, x in enumerate(tails) for y in tails[i + 1:]
                     if disjoint((x["s"], x["e"]), (y["s"], y["e"]))]
            if pairs:
                x, y = r.choice(pairs)
                emit(o, third, "tac2", [x, y], {"depth": max(x["depth"], y["depth"])})
            if ts:
                mx = [(x, y) for x in ts for y in tails if disjoint((x["s"], x["e"]), (y["s"], y["e"]))]
                if mx:
                    x, y = r.choice(mx)
                    emit(o, third, "mixed", [x, y], {"depth": max(x["depth"], y["depth"])})
        else:
            stats["no_tactic_seq"] += 1
    with open(a.out, "w", encoding="utf-8") as fh:
        for q_ in sorted(reqs, key=lambda q_: (q_["module"], q_["id"])):
            fh.write(json.dumps(q_, ensure_ascii=False) + "\n")
    sel = {"rule": f"accepted test targets (gold status in {sorted(ACCEPTED)}) sorted by (shape.nodes, c), cut into "
                   f"thirds by rank; random.Random({SEED_M4}).sample(sorted by c, {N_M4 // 3}) per third in order",
           "n_candidates": k, "third_node_ranges": [[p[0]["shape"]["nodes"], p[-1]["shape"]["nodes"]] for p in thirds],
           "targets": [o["c"] for _, o in chosen], "n_requests": len(reqs), "by_family": dict(stats),
           "n_modules": len({o["module"] for _, o in chosen})}
    Path(a.out + ".selection.json").write_text(json.dumps(sel, indent=1) + "\n")
    print(json.dumps({k_: v for k_, v in sel.items() if k_ != "targets"}, indent=1))
    return 0


def nat_cuts(a):
    """`term_nat`: every single-site `term` cut again, the hole spelled `_` (a natural metavariable,
    assignable by unification) instead of `?_` (synthetic opaque, never assigned by unification)."""
    _, rows = read_raw(a.raw)
    gold = {o["id"]: o for o in rows}
    n = 0
    with open(a.cuts, encoding="utf-8") as fh, open(a.out, "w", encoding="utf-8") as out:
        for l in fh:
            q_ = json.loads(l)
            if q_["cut"]["family"] != "term":
                continue
            o = gold[q_["cut"]["from"]]
            sites = [dict(c, text="_", holes=0) for c in q_["cut"]["sites"]]
            r = dict(q_, id=q_["id"].replace(":term:", ":term_nat:"), proof=cut_text(o, [(c["s"], c["e"], "_") for c in sites]))
            r["cut"] = dict(q_["cut"], family="term_nat", sites=sites, n_holes=0)
            out.write(json.dumps(r, ensure_ascii=False) + "\n")
            n += 1
    print(json.dumps({"n_requests": n, "out": a.out}))
    return 0


def amort_reqs(a):
    """Three request files over the same modules: each module's first 1, 10 and 100 requests, its own
    M4 cuts cycled (a repeated cut gets a `#r` suffix). The modules: random.Random(SEED) over those
    with >= 10 distinct cuts."""
    by_mod = collections.defaultdict(list)
    for l in open(a.cuts, encoding="utf-8"):
        o = json.loads(l)
        if o["cut"]["family"] != "tac_mid":
            by_mod[o["module"]].append(o)
    elig = sorted(m for m, v in by_mod.items() if len(v) >= 10)
    mods = sorted(random.Random(a.seed).sample(elig, min(a.modules, len(elig))))
    for n in (1, 10, 100):
        with open(f"{a.out_prefix}{n}.requests.jsonl", "w", encoding="utf-8") as fh:
            for m in mods:
                v = by_mod[m]
                for i in range(n):
                    o = dict(v[i % len(v)])
                    o["id"] = f"{o['id']}#r{i // len(v)}" if i >= len(v) else o["id"]
                    fh.write(json.dumps(o, ensure_ascii=False) + "\n")
    Path(f"{a.out_prefix}.modules.json").write_text(json.dumps({"modules": mods, "seed": a.seed,
                                                                "n_eligible": len(elig)}, indent=1) + "\n")
    print(json.dumps({"modules": mods, "n_eligible": len(elig)}))
    return 0


# ── M3 ───────────────────────────────────────────────────────────────────────────────────────────

IDENT = re.compile(r"[^\s()\[\]{}⟨⟩,:;=<>+*/^|&!@#$%~`\"\\·∘→↔∀∃λ≤≥≠∈∉⊆⊂∪∩×⁻¹⊢]+")


class Names:
    """BASE premise names for a row: the release's `rows.jsonl` `premises` (constant ids), named
    through `constants.jsonl` and `names.jsonl`."""

    def __init__(self, release, cs):
        release = Path(release)
        prem = {}
        with open(release / "rows.jsonl", encoding="utf-8") as fh:
            for l in fh:
                r = json.loads(l)
                if r["const"] in cs:
                    prem[r["const"]] = r["premises"]
        need = {p for v in prem.values() for p in v}
        cname, ckind = {}, {}
        with open(release / "constants.jsonl", encoding="utf-8") as fh:
            for i, l in enumerate(fh):
                if i in need:
                    o = json.loads(l)
                    cname[i] = o["name"]
                    ckind[i] = o.get("kind")
        self.kinds = {c: [ckind.get(p) for p in v] for c, v in prem.items()}
        names = [json.loads(l) for l in open(release / "names.jsonl", encoding="utf-8")]

        def full(n):
            out = []
            while n:
                parent, t, v = names[n - 1]
                out.append(str(v))
                n = parent
            return ".".join(reversed(out))
        self.prem = {c: [full(cname[p]) for p in v if p in cname] for c, v in prem.items()}

    def sets(self, c):
        fulls = set(self.prem.get(c, []))
        sufs = set()
        for f in fulls:
            parts = f.split(".")
            for i in range(len(parts)):
                sufs.add(".".join(parts[i:]))
        return fulls, sufs


def tokenizer():
    sys.path.insert(0, os.environ.get("SCMD_CST_REPO", "/home/maxbrain/LeanDLLM-v5e-train"))
    from scmd.tok.cst.tokenizer import Cst2k
    from scmd.tok.cst.lex import lex, IDENT as LIDENT
    from scmd.tok.cst.symbols import CANONICAL_LOCAL
    card = os.environ.get("SCMD_CST_CARD", "/home/maxbrain/LeanDLLM-v5e-train/scmd/tok/artifacts/cst2k")
    tok = Cst2k.load(card)
    matcher = tok.table.matcher(())
    inacc = re.compile(r"[\w'!?.₀-₉]*✝[⁰¹²³⁴⁵⁶⁷⁸⁹]*")

    def ntok(text):
        """cst2k ids for a goal: every identifier that is not a canonical local is a name slot (one
        id, as a constant's hole is); an inaccessible name (`inst✝⁵`, never in a proof, so outside the
        alphabet) is given a canonical local row, one id, as a local costs. `⋯` (an elided proof term, `pp.proofs`) is spelled `_`, one id."""
        seen = {}

        def sub(m):
            k = m.group(0)
            if k not in seen:
                seen[k] = "h" + "".join("₀₁₂₃₄₅₆₇₈₉"[int(d)] for d in str(min(32 + len(seen), 63)))
            return seen[k]
        t = inacc.sub(sub, text).replace("⋯", "_")
        refs, locs = [], set()
        for lx in lex(t, matcher):
            if lx.kind == LIDENT:
                w = t[lx.start:lx.end]
                if CANONICAL_LOCAL.fullmatch(w):
                    locs.add(w)
                else:
                    refs.append((lx.start, lx.end, 0, "term"))
        sym = tok.symbolise(t, refs, sorted(locs), kind="print")
        return len(tok.encode(sym)[0])
    return tok, ntok


def _tok_worker(texts):
    _, ntok = tokenizer()
    out = []
    for t in texts:
        try:
            out.append((ntok(t), None))
        except Exception as e:  # noqa: BLE001 — a refusal is counted, with its reason
            out.append((None, type(e).__name__ + ":" + str(getattr(e, "reason", ""))[:40]))
    return out


def count_tokens(texts, jobs):
    from concurrent.futures import ProcessPoolExecutor
    texts = list(texts)
    chunks = [texts[i:i + 500] for i in range(0, len(texts), 500)]
    res = []
    with ProcessPoolExecutor(jobs) as ex:
        for r in ex.map(_tok_worker, chunks):
            res.extend(r)
    return dict(zip(texts, res))


def m3(a):
    mods, rows = read_raw(a.raw)
    test = set(json.load(open(a.test_ids)))
    train = set(json.load(open(a.train_ids)))
    want = test | train
    rows = [o for o in rows if o.get("c") in want]
    names = Names(a.release, {o["c"] for o in rows})
    per_pop = {}
    all_goal_texts = set()
    rec = []
    for o in rows:
        goals = o.get("goals")
        has_tree = o.get("syntax") is not None
        n_ti = len(goals or [])
        ppf = o.get("goals_pp_failed") or 0
        missing_ba = sum(1 for g in goals or [] if "before" not in g or "after" not in g)
        items = []
        uncovered = []
        if has_tree:
            for seq, depth, its in seq_items(o["syntax"]):
                for it in its:
                    g = goal_at(o, it[2], it[3], it[1])
                    items.append((it, g))
                    if g is None:
                        uncovered.append(it[1])
        distinct = []
        for g in goals or []:
            for t in (g.get("before") or []) + (g.get("after") or []):
                if t not in distinct:
                    distinct.append(t)
        all_goal_texts.update(distinct)
        main_before = [g["before"][0] for it, g in items if g and g.get("before")]
        fulls, sufs = names.sets(o["c"])
        ment_full = [t for t in distinct if fulls & set(IDENT.findall(t))]
        ment_suf = [t for t in distinct if sufs & set(IDENT.findall(t))]
        elided = sum(1 for t in distinct if "⋯" in t)
        rec.append({"c": o["c"], "pop": "test" if o["c"] in test else "train", "status": o.get("status"),
                    "tree": has_tree, "n_ti": n_ti, "n_ti_tactic": sum(1 for g in goals or [] if g["k"] not in WRAPPERS),
                    "pp_failed": ppf, "missing_ba": missing_ba, "n_items": len(items), "uncovered": uncovered,
                    "goals_per_item": [len(g["before"]) for it, g in items if g],
                    "item_kinds": [it[1] for it, g in items],
                    "distinct": distinct, "main_before": main_before, "n_base": len(fulls),
                    "ment_full": len(ment_full), "ment_suf": len(ment_suf), "elided": elided,
                    "pp_errors": [g.get("pp_error") for g in goals or [] if g.get("pp_error")][:2],
                    "elab_ms": o.get("elab_ms"), "probe_ms": o.get("probe_ms"), "request_ms": o.get("request_ms")})
    ntok = count_tokens(sorted(all_goal_texts), a.jobs) if not a.no_tokens else {}
    out = {"what": "X-064 M3: goals before/after every TacticInfo of a gold proof (scmd-oracle rowcheck "
                   "\"mode\": \"syntax\", goals \"orig\", scmd-bench-tree exp/proof-syntax 7121862)",
           "not_gated": "Analysis only: nothing here moves a config/gates.toml threshold or edits an [m] figure. "
                        "Guide (plan M3, report-only): coverage >= 0.99.",
           "inputs": {"raw": a.raw, "test_ids": a.test_ids, "train_ids": a.train_ids, "release": a.release},
           "modules": {"n": len(mods), "failed": sorted(m for m, r in mods.items() if r.get("status") != "ok"),
                       "by_host": dict(collections.Counter(r.get("host") for r in mods.values()))},
           "definitions": {
               "coverage_pp": "a proof is covered when every TacticInfo the oracle returns carries both goal lists "
                              "and none failed to pretty-print (goals_pp_failed == 0); over proofs with >= 1 TacticInfo",
               "coverage_items": "stronger: every item of every (non-conv) tactic sequence of the parsed tree has a "
                                 "TacticInfo goals entry at exactly its range and kind",
               "goals_per_tactic": "len(goalsBefore) at each tactic-sequence item (the goals open when it runs)",
               "goal_size": "over the DISTINCT goal strings of a proof (before or after any TacticInfo), "
                            "pretty-printed characters and cst2k ids; 'main_before' = the first goal before each "
                            "sequence item, what a model would be conditioned on at that step",
               "cst2k_tokens": "scmd/tok/artifacts/cst2k (V=2,560) via the repo's own Cst2k.symbolise/encode, "
                               "ON THE GOAL TEXT WITHOUT THE VIEW: every identifier that is not a canonical "
                               "local x0..x63/h0..h63 is a name slot (1 id, as a constant's hole is); an "
                               "inaccessible name (n✝, inst✝⁵; outside the alphabet because proofs never contain "
                               "one) is given a spare canonical local row (1 id). A refusal is counted and the "
                               "goal is reported in characters only",
               "base_mention": "a distinct goal mentions a BASE premise when one of its identifier tokens equals a "
                               "BASE premise's full name (strict) or any dotted suffix of it (suffix: how the "
                               "pretty-printer shortens a name under the declaration's open namespaces); BASE = "
                               "release rows.jsonl `premises`"}}
    for pop in ("test", "train", "all"):
        R = [r for r in rec if pop == "all" or r["pop"] == pop]
        if not R:
            continue
        tac = [r for r in R if r["n_ti"] > 0]
        cov_pp = sum(1 for r in tac if r["pp_failed"] == 0 and r["missing_ba"] == 0)
        withitems = [r for r in R if r["n_items"] > 0]
        cov_items = sum(1 for r in withitems if not r["uncovered"])
        unc = collections.Counter(k for r in R for k in r["uncovered"])
        dchars = [len(t) for r in R for t in r["distinct"]]
        mchars = [len(t) for r in R for t in r["main_before"]]
        dt = [ntok.get(t, (None, None))[0] for r in R for t in r["distinct"]] if ntok else []
        mt = [ntok.get(t, (None, None))[0] for r in R for t in r["main_before"]] if ntok else []
        refused = collections.Counter(ntok[t][1] for r in R for t in r["distinct"] if ntok and ntok[t][0] is None)
        ndist = sum(len(r["distinct"]) for r in R)
        tok_ok = [(len(t), ntok[t][0]) for r in R for t in r["distinct"] if ntok and ntok[t][0]]
        stat = collections.Counter(r["status"] for r in R)
        per_pop[pop] = {
            "n_proofs": len(R), "status": dict(stat), "n_with_tree": sum(r["tree"] for r in R),
            "n_with_tacticinfo": len(tac), "n_term_mode_no_tacticinfo": len(R) - len(tac),
            "coverage_pp": {"covered": cov_pp, "of": len(tac), "rate": round(cov_pp / len(tac), 6) if tac else None},
            "coverage_items": {"covered": cov_items, "of": len(withitems),
                               "rate": round(cov_items / len(withitems), 6) if withitems else None,
                               "uncovered_item_kinds": dict(unc.most_common(15))},
            "pp_failures": {"tacticinfo": sum(r["pp_failed"] for r in R), "proofs": sum(1 for r in R if r["pp_failed"]),
                            "missing_before_or_after": sum(r["missing_ba"] for r in R),
                            "examples": [{"c": r["c"], "pp_error": r["pp_errors"]} for r in R if r["pp_errors"]][:10]},
            "tacticinfo_per_proof": dist([r["n_ti"] for r in tac]),
            "tacticinfo_non_wrapper_per_proof": dist([r["n_ti_tactic"] for r in tac]),
            "tactic_items_per_proof": dist([r["n_items"] for r in withitems]),
            "distinct_goals_per_proof": dist([len(r["distinct"]) for r in tac]),
            "goals_per_tactic": {**dist([x for r in R for x in r["goals_per_item"]]),
                                 "hist": dict(sorted(collections.Counter(min(x, 8) for r in R for x in r["goals_per_item"]).items()))},
            "goals_with_elided_proof_term": {"n": sum(r["elided"] for r in R), "of": ndist,
                                             "rate": round(sum(r["elided"] for r in R) / ndist, 6) if ndist else None,
                                             "note": "the pretty-printer writes a proof term as ⋯ (pp.proofs false): a goal string is not the full goal"},
            "goal_chars_distinct": dist(dchars),
            "goal_chars_main_before": dist(mchars),
            "goal_cst2k_distinct": {**dist(dt), "n_goals": ndist, "n_refused": sum(refused.values()),
                                    "refusals": dict(refused.most_common(8))} if ntok else "not computed",
            "goal_cst2k_main_before": dist(mt) if ntok else "not computed",
            "chars_per_cst2k_id": round(sum(c for c, _ in tok_ok) / sum(n for _, n in tok_ok), 4) if tok_ok else None,
            "goal_total_cst2k_per_proof": dist([sum(ntok[t][0] or 0 for t in r["distinct"]) for r in tac]) if ntok else None,
            "base_mention": {
                "distinct_goals": ndist,
                "goals_mentioning_base_full": sum(r["ment_full"] for r in R),
                "goals_mentioning_base_suffix": sum(r["ment_suf"] for r in R),
                "proofs_with_goals": len(tac),
                "proofs_any_goal_mentions_base_full": sum(1 for r in tac if r["ment_full"]),
                "proofs_any_goal_mentions_base_suffix": sum(1 for r in tac if r["ment_suf"]),
                "base_size": dist([r["n_base"] for r in R]),
                "base_premise_kinds": dict(collections.Counter(k for r in R for k in names.kinds.get(r["c"], [])))},
            "gold_latency_ms": {"elab_ms": dist([r["elab_ms"] for r in R]), "probe_ms": dist([r["probe_ms"] for r in R])},
        }
        bm = per_pop[pop]["base_mention"]
        for k in ("full", "suffix"):
            bm[f"frac_goals_{k}"] = round(bm[f"goals_mentioning_base_{k}"] / ndist, 6) if ndist else None
            bm[f"frac_proofs_{k}"] = round(bm[f"proofs_any_goal_mentions_base_{k}"] / len(tac), 6) if tac else None
    out["populations"] = per_pop
    item_kinds = collections.Counter(k for r in rec for k in r["item_kinds"])
    out["tactic_item_kinds_top"] = dict(item_kinds.most_common(30))
    out["module_cost"] = {"elab_ms": dist([r.get("elab_ms") for r in mods.values()]),
                          "maxrss_mb": dist([r.get("maxrss_mb") for r in mods.values()])}
    Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    print(json.dumps({p: {k: v for k, v in d.items() if k in ("n_proofs", "coverage_pp", "coverage_items")} for p, d in per_pop.items()}, indent=1))
    return 0


# ── M4 ───────────────────────────────────────────────────────────────────────────────────────────

def norm(s):
    return " ".join((s or "").split())


def drop_case(s):
    lines = (s or "").split("\n")
    if lines and lines[0].startswith("case "):
        lines = lines[1:]
    return norm("\n".join(lines))


def gold_reference(gold, site):
    """The gold goal at a cut site: for a tactic cut, goalsBefore of the cut item; for a term cut, the
    goalsBefore of the tactic the term is the whole argument of (`exact e`, `refine e`, `apply e`, …),
    when there is one. None when the gold has no TacticInfo there."""
    if "item_kind" in site:
        g = goal_at(gold, site["s"], site["item_e"] if site.get("pos") else site["e"], site["item_kind"])
        if g is None:
            g = goal_at(gold, site["s"], site.get("item_e", site["e"]))
        return g["before"] if g else None
    # term: the cut is the whole PROOF argument of `exact e` / `refine e` / `refine' e`, so the hole
    # stands for a proof of that tactic's goal (an `induction ?_` / `change ?_` / `apply ?_` hole stands
    # for a target, a type or a function, and its goal is not the tactic's)
    for n, path in nodes_with_path(gold["syntax"]):
        if n[1] not in PROOF_ARG_TACTICS:
            continue
        kids = [c for c in n[4] if c[0] in ("node", "ident") and (c[-2] if c[0] == "ident" else c[2]) is not None]
        for c in kids:
            cs, ce = (c[3], c[4]) if c[0] == "ident" else (c[2], c[3])
            if cs == site["s"] and ce == site["e"]:
                g = goal_at(gold, n[2], n[3], n[1])
                return g["before"] if g else None
    return None


def m4(a):
    _, gold_rows = read_raw(a.gold_raw)
    gold = {o["id"]: o for o in gold_rows}
    cuts = {}
    for f in a.cuts:
        for l in open(f, encoding="utf-8"):
            q_ = json.loads(l)
            cuts[q_["id"]] = q_
    out = {"what": "X-064 M4: partial proofs with ?_ holes cut from accepted gold proofs of the [S43f] test "
                   "population; goals at the holes, elaboration, latency, memory (scmd-oracle rowcheck "
                   "\"mode\": \"syntax\", scmd-bench-tree exp/proof-syntax 7121862)",
           "not_gated": "Analysis only: nothing here moves a config/gates.toml threshold or edits an [m] figure. "
                        "Guide (plan M4, report-only): >= 0.95 elaborate; the median latency prices the loop.",
           "selection": json.load(open(a.cuts[0] + ".selection.json")),
           "inputs": {"cuts": a.cuts, "raw_node1": a.raw, "raw_laptop": a.raw_laptop, "gold_raw": a.gold_raw,
                      "amort_node1": a.amort_raw, "amort_laptop": a.amort_raw_laptop},
           "definitions": {
               "strict": "only_hole_errors: every error is `hole` (located in a hole) or `unsolved_holes` "
                         "(unsolved goals that are all hole metavariables) — docs/proof-syntax.md",
               "lax": "only_hole_errors_lax: also `unsolved_at_hole` (the main goal of a tactic containing a hole)",
               "holes_returned": "holes entries of kind synthetic (?_) whose goal is not null",
               "goal_match": "a returned hole goal equals the gold's goalsBefore at the same position after "
                             "collapsing whitespace ('raw'); 'nocase' also drops a leading `case tag` line; for "
                             "all_goals tails, a match with ANY gold goal before the item; term cuts only where "
                             "the cut term is the whole proof argument of exact/refine/refine' (PROOF_ARG_TACTICS)",
               "latency": "elab_ms = processCommands on the checked text with the module already loaded; "
                          "request_ms = the whole request (elab + goals/holes extraction)",
               "headline_families": "term, term2, term3, tac_tail, tac2, mixed (tac_mid is ill-posed for a chain; "
                                    "reported apart)"},
           "hosts": {}}
    for host, dirs in (("node1", a.raw), ("hyperlolipop", a.raw_laptop or [])):
        if not dirs:
            continue
        mods, rows = read_raw(dirs)
        R = []
        for o in rows:
            c = cuts.get(o["id"])
            if c is None:
                continue
            cut = c["cut"]
            g = gold.get(cut["from"])
            # the checked src's header differs between requests (`scmd_ty% <k>` numbers the stored type
            # per worker), so gold offsets are moved by the proof start's difference
            shift = (o["proof_off"] - g["proof_off"]) if (g is not None and o.get("proof_off") is not None) else 0
            ins = [x + shift for x in inserted_offsets(cut["sites"])]
            allsyn = [h for h in o.get("holes") or [] if h.get("kind") == "synthetic"]
            holes = [h for h in allsyn if h["s"] in set(ins)]      # the inserted ones, not the gold's own ?_
            ret = [h for h in holes if h.get("goal") is not None]
            # goal match: each site's expected goals in text order (a term site: its tactic's
            # goalsBefore[0] when the term is the tactic's whole argument; a tail: goalsBefore[j]
            # for its j-th bullet, any of them for all_goals) against the synthetic holes in text order
            match = {"raw": 0, "nocase": 0, "compared": 0}
            sites = sorted(cut["sites"], key=lambda s: s["s"])
            hs = sorted(holes, key=lambda h: h["s"])
            if g is not None and len(hs) == len(ins):
                k = 0
                for s_ in sites:
                    ref = gold_reference(g, s_)
                    for j in range(s_["holes"]):
                        h = hs[k]
                        k += 1
                        if not ref or h.get("goal") is None:
                            continue
                        match["compared"] += 1
                        hg = h["goal"]
                        if s_.get("spell") == "all_goals":
                            match["raw"] += any(norm(hg) == norm(x) for x in ref)
                            match["nocase"] += any(drop_case(hg) == drop_case(x) for x in ref)
                        elif j < len(ref):
                            match["raw"] += norm(hg) == norm(ref[j])
                            match["nocase"] += drop_case(hg) == drop_case(ref[j])
            # where the non-hole errors are, relative to the holes
            loc = collections.Counter()
            hole_rng = [(h["s"], h["e"]) for h in hs]
            last_e = max((e for _, e in hole_rng), default=0)
            for e_ in o.get("errors") or []:
                if e_.get("cls") != "other":
                    continue
                txt = e_.get("text", "")
                if any(p in txt for p in ("is not known; cannot resolve field", "typeclass instance problem is stuck",
                                          "don't know how to synthesize", "is a metavariable", "major premise type is not an inductive type")):
                    loc["hole_type_undetermined"] += 1
                elif e_.get("s") is not None and e_["s"] >= last_e:
                    loc["downstream_of_holes"] += 1
                else:
                    loc["at_or_before_holes"] += 1
            errs = collections.Counter(e.get("cls") for e in o.get("errors") or [])
            R.append({"id": o["id"], "family": cut["family"], "third": cut["third"], "depth": cut["depth"],
                      "pos": cut.get("pos"), "n_ins": len(ins), "n_ret": len(ret), "n_found": len(holes),
                      "n_gold_own": len(allsyn) - len(holes), "n_errors": len(o.get("errors") or []),
                      "err_texts": [e_.get("text", "") for e_ in o.get("errors") or []][:3],
                      "strict": bool(o.get("only_hole_errors")), "lax": bool(o.get("only_hole_errors_lax")),
                      "status": o.get("status"), "errs": dict(errs), "match": match, "loc": dict(loc),
                      "safe": cut.get("safe"), "spell": cut.get("spell"), "app_head": cut.get("app_head"),
                      "elab_ms": o.get("elab_ms"), "request_ms": o.get("request_ms"), "module": o.get("module"),
                      "n_goals_before": [s.get("n_goals_before") for s in cut["sites"]],
                      "example": {"proof": c["proof"][:400], "errors": [e.get("text", "")[:200] for e in (o.get("errors") or []) if e.get("cls") == "other"][:2]}})
        H = {"n_requests": len(R), "n_cut_requests_total": len(cuts), "n_modules": len(mods),
             "modules_failed": sorted(m for m, r in mods.items() if r.get("status") != "ok")}

        def summ(S):
            if not S:
                return {"n": 0}
            n = len(S)
            cmpd = sum(r["match"]["compared"] for r in S)
            return {"n": n, "strict": round(sum(r["strict"] for r in S) / n, 6),
                    "lax": round(sum(r["lax"] for r in S) / n, 6),
                    "n_strict": sum(r["strict"] for r in S), "n_lax": sum(r["lax"] for r in S),
                    "holes_inserted": sum(r["n_ins"] for r in S), "holes_returned": sum(r["n_ret"] for r in S),
                    "holes_found_at_inserted_offsets": sum(r["n_found"] for r in S),
                    "gold_own_synthetic_holes": sum(r["n_gold_own"] for r in S),
                    "requests_all_holes_returned": sum(r["n_ret"] == r["n_ins"] for r in S),
                    "goal_match_compared": cmpd, "goal_match_raw": sum(r["match"]["raw"] for r in S),
                    "goal_match_nocase": sum(r["match"]["nocase"] for r in S),
                    "goal_match_raw_rate": round(sum(r["match"]["raw"] for r in S) / cmpd, 6) if cmpd else None,
                    "goal_match_nocase_rate": round(sum(r["match"]["nocase"] for r in S) / cmpd, 6) if cmpd else None,
                    "error_classes": dict(collections.Counter(k for r in S for k, v in r["errs"].items() for _ in range(v))),
                    "other_error_location": dict(collections.Counter(k for r in S for k, v in r["loc"].items() for _ in range(v))),
                    "elab_ms": dist([r["elab_ms"] for r in S]), "request_ms": dist([r["request_ms"] for r in S]),
                    "elab_ms_strict_ok": dist([r["elab_ms"] for r in S if r["strict"]]),
                    "elab_ms_not_ok": dist([r["elab_ms"] for r in S if not r["strict"]])}
        head_f = ("term", "term2", "term3", "tac_tail", "tac2", "mixed")
        R_nat = [r for r in R if r["family"] == "term_nat"]
        H["headline"] = summ([r for r in R if r["family"] in head_f])
        H["all_including_tac_mid"] = summ([r for r in R if r["family"] != "term_nat"])
        H["by_family"] = {f: summ([r for r in R if r["family"] == f]) for f in sorted({r["family"] for r in R})}
        H["tac_tail_by_pos"] = {p: summ([r for r in R if r["family"] == "tac_tail" and r["pos"] == p]) for p in ("whole", "mid", "last")}
        H["tac_tail_by_spelling"] = {k: summ([r for r in R if r["family"] == "tac_tail" and r["spell"] == k]) for k in ("refine", "bullets", "all_goals")}
        H["term_by_safety"] = {f"{f}:{'safe' if sf else 'downstream_consumers'}": summ([r for r in R if r["family"] == f and r["safe"] == sf])
                               for f in ("term", "term2", "term3") for sf in (True, False)}
        H["term_by_app_head"] = {str(k): summ([r for r in R if r["family"] == "term" and bool(r["app_head"]) == k]) for k in (True, False)}
        H["safe_subset"] = summ([r for r in R if r["family"] in ("term", "term2", "term3") and r["safe"]]
                                + [r for r in R if r["family"] in ("tac_tail", "tac2")])
        H["by_n_holes"] = {str(k): summ([r for r in R if r["family"] in head_f and r["n_ins"] == k]) for k in (1, 2, 3)}
        dbin = lambda d: "<=6" if d <= 6 else ("7-10" if d <= 10 else ("11-15" if d <= 15 else ">15"))
        H["by_depth"] = {b: summ([r for r in R if r["family"] in head_f and dbin(r["depth"]) == b]) for b in ("<=6", "7-10", "11-15", ">15")}
        H["by_node_third"] = {str(t): summ([r for r in R if r["family"] in head_f and r["third"] == t]) for t in (0, 1, 2)}
        # `_` instead of `?_` at the same single term site: a natural metavariable the elaborator may
        # assign by unification. `solved` = no error at all (the subtree is determined by its context);
        # `needs_goal` = only "don't know how to synthesize placeholder" errors
        nat = {r["id"].replace(":term_nat:", ":term:"): r for r in R if r["family"] == "term_nat"}
        if nat:
            T = [r for r in R if r["family"] == "term"]
            both = [(r, nat.get(r["id"])) for r in T if nat.get(r["id"])]
            solved = lambda n: n["n_errors"] == 0
            H["term_nat"] = {"n_pairs": len(both),
                             "nat_no_error": sum(1 for _, n in both if solved(n)),
                             "qhole_strict": sum(1 for r, _ in both if r["strict"]),
                             "qhole_strict_or_nat_no_error": sum(1 for r, n in both if r["strict"] or solved(n)),
                             "qhole_lax_or_nat_no_error": sum(1 for r, n in both if r["lax"] or solved(n)),
                             "qhole_fails_nat_no_error": sum(1 for r, n in both if not r["lax"] and solved(n)),
                             "safe_only": {"n": sum(1 for r, _ in both if r["safe"]),
                                           "qhole_strict_or_nat_no_error": sum(1 for r, n in both if r["safe"] and (r["strict"] or solved(n)))},
                             "nat_error_texts_top": dict(collections.Counter(t.split("\n")[0][:60] for _, n in both for t in n.get("err_texts", [])).most_common(8))}
            for k in ("qhole_strict_or_nat_no_error", "qhole_lax_or_nat_no_error"):
                H["term_nat"][k + "_rate"] = round(H["term_nat"][k] / len(both), 6) if both else None
            sf = H["term_nat"]["safe_only"]
            sf["rate"] = round(sf["qhole_strict_or_nat_no_error"] / sf["n"], 6) if sf["n"] else None
        H["failure_examples"] = [{"id": r["id"], "family": r["family"], "errs": r["errs"], **r["example"]}
                                 for r in R if r["family"] in head_f and not r["lax"]][:15]
        H["memory_mb_per_worker"] = dist([r.get("maxrss_mb") for r in mods.values()])
        H["module_load"] = {"elab_ms": dist([r.get("elab_ms") for r in mods.values()]),
                            "wall_s": dist([r.get("wall_s") for r in mods.values()])}
        out["hosts"][host] = H
    # amortisation: the same modules with 1, 10 and 100 requests in one loaded worker
    out["amortisation"] = {}
    for host, dirs3 in (("node1", a.amort_raw), ("hyperlolipop", a.amort_raw_laptop)):
        if not dirs3:
            continue
        am = {}
        for tag, d in zip(("1", "10", "100"), dirs3):
            mods, rows = read_raw([d])
            per = []
            for m, rec in sorted(mods.items()):
                rs = [o for o in rows if o.get("module") == m]
                n = len(rs)
                wall_ms = (rec.get("wall_s") or 0) * 1000
                req = sum(o.get("request_ms") or 0 for o in rs)
                per.append({"module": m, "n": n, "wall_ms": wall_ms, "load_ms": round(wall_ms - (rec.get("check_ms") or 0)),
                            "module_elab_ms": rec.get("elab_ms"), "check_ms": rec.get("check_ms"),
                            "sum_request_ms": req, "per_request_amortised_ms": round(wall_ms / n, 1) if n else None,
                            "maxrss_mb": rec.get("maxrss_mb"),
                            "strict": sum(bool(o.get("only_hole_errors")) for o in rs)})
            am[tag] = {"modules": per,
                       "per_request_amortised_ms": dist([p_["per_request_amortised_ms"] for p_ in per]),
                       "total_wall_ms_over_total_requests": round(sum(p_["wall_ms"] for p_ in per) / max(1, sum(p_["n"] for p_ in per)), 1),
                       "load_ms": dist([p_["load_ms"] for p_ in per]),
                       "request_ms": dist([o.get("request_ms") for o in rows]),
                       "elab_ms": dist([o.get("elab_ms") for o in rows]),
                       "maxrss_mb": dist([p_["maxrss_mb"] for p_ in per])}
        out["amortisation"][host] = am
    out["cost_model"] = cost_model(out, a)
    Path(a.out).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    print(json.dumps({h: {"headline": {k: v for k, v in d["headline"].items() if k in ("n", "strict", "lax", "holes_inserted", "holes_returned", "goal_match_nocase_rate")},
                          "elab_ms": d["headline"].get("elab_ms")} for h, d in out["hosts"].items()}, indent=1))
    return 0


def cost_model(out, a):
    """Checks per target x latency against what a CPU pool sustains. A check is one partial proof
    elaborated in a worker that already holds the target's module; a worker holding a module serves
    every check of that module's targets, so the module load is paid once per (worker, module) and
    amortised over the checks it serves (`amortisation`)."""
    cm = {"assumptions": {
        "check": "one holed partial proof, module already loaded; latency = M4 request_ms (elab + goals/holes)",
        "pool": "node1's spare CPUs 16-31 (16 workers) capped at 24 GB in total, or one remote; workers = "
                "min(cpus, floor(cap_gb*1024 / p90 maxrss_mb of the M4 workers))",
        "load": "module load (wall_s - check_ms of a worker) paid once per module per sampling pass, "
                "amortised over every check of that module",
        "targets": "the 1,000 [S43f] test targets, 653 modules (M3 request file)",
        "feedback": "R = feedback rounds per draw (one check per round), D = draws per target"}}
    for host, H in out["hosts"].items():
        lat = H["headline"]["request_ms"]
        if not lat.get("n"):
            continue
        rss = H["memory_mb_per_worker"]
        load = H["module_load"]["wall_s"]
        rows = []
        for cpus, cap in ((16, 24), (24, 56), (8, 20)):
            w = max(1, min(cpus, int(cap * 1024 // max(1, rss["p90"]))))
            per_s = w * 1000.0 / lat["mean"]
            for D in (32, 128):
                for R in (1, 4, 16):
                    checks = 1000 * D * R
                    load_cpu_s = 653 * (load["mean"] or 0)
                    hours = (checks * lat["mean"] / 1000.0 + load_cpu_s) / w / 3600
                    rows.append({"pool": f"{cpus} cpus / {cap} GB", "workers": w, "checks_per_s": round(per_s, 1),
                                 "draws_per_target": D, "rounds_per_draw": R, "checks_per_target": D * R,
                                 "total_checks": checks, "module_load_cpu_h": round(load_cpu_s / 3600, 2),
                                 "wall_h": round(hours, 2)})
        cm[host] = {"latency_ms_mean": lat["mean"], "latency_ms_p50": lat["p50"], "latency_ms_p90": lat["p90"],
                    "latency_ms_p99": lat["p99"], "maxrss_mb_p90": rss.get("p90"), "module_load_wall_s_mean": load.get("mean"),
                    "table": rows}
    return cm


def main(argv=None):
    ap = argparse.ArgumentParser(prog="tree_goals")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("m4-cuts")
    c.add_argument("--raw", nargs="+", required=True)
    c.add_argument("--test-ids", required=True)
    c.add_argument("--out", required=True)
    nc = sub.add_parser("nat-cuts")
    nc.add_argument("--raw", nargs="+", required=True)
    nc.add_argument("--cuts", required=True)
    nc.add_argument("--out", required=True)
    am = sub.add_parser("amort-reqs")
    am.add_argument("--cuts", required=True)
    am.add_argument("--out-prefix", required=True)
    am.add_argument("--modules", type=int, default=12)
    am.add_argument("--seed", type=int, default=SEED_M4)
    r3 = sub.add_parser("m3")
    r3.add_argument("--raw", nargs="+", required=True)
    r3.add_argument("--test-ids", required=True)
    r3.add_argument("--train-ids", required=True)
    r3.add_argument("--release", required=True)
    r3.add_argument("--jobs", type=int, default=6)
    r3.add_argument("--no-tokens", action="store_true")
    r3.add_argument("--out", required=True)
    r4 = sub.add_parser("m4")
    r4.add_argument("--raw", nargs="+", required=True, help="node1's M4 output dirs")
    r4.add_argument("--raw-laptop", nargs="*", help="hyperlolipop's M4 output dirs")
    r4.add_argument("--gold-raw", nargs="+", required=True)
    r4.add_argument("--cuts", nargs="+", required=True, help="the M4 request files (first: the one with .selection.json)")
    r4.add_argument("--amort-raw", nargs="*", help="node1: three dirs, 1, 10 and 100 requests per module")
    r4.add_argument("--amort-raw-laptop", nargs="*", help="hyperlolipop: the same three")
    r4.add_argument("--m3")
    r4.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    return {"m4-cuts": m4_cuts, "nat-cuts": nat_cuts, "amort-reqs": amort_reqs, "m3": m3, "m4": m4}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
