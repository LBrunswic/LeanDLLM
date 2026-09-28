"""Choose the mathlib compliance subset — the declarations `doc/corpus-constitution.md` is tested on.

    python tools/corpus/select_compliance_subset.py \
        --records /data/scmd/corpus/v5_p2m_gcp/canon_v9/records.jsonl \
        --deps    /data/scmd/corpus/v5_p2m_gcp/canon_v9/deps.jsonl \
        --names   /data/scmd/lean/env_names_v5_mathlib.tsv \
        --bank    /data/scmd/corpus/v5_bank/hypo.jsonl \
        --shard   /data/scmd/shards/corpus_v5b \
        --out     tests/fixtures/compliance_subset.json

CHOSEN, NOT DRAWN. Every member is a mathlib declaration that exhibits a failure class the corpus_v2
and corpus_v5b reviews measured, found by a rule written down in `CLASSES` below, then frozen. The
fixture is an INPUT: it is regenerated only by a constitution amendment, never re-derived by a test
— the lesson of S15's gold-oracle draw, whose membership moved under an extractor change and voided
every name-keyed test. Within a class the order is `sha1(full_name)`, so the pick is deterministic
and spread across mathlib rather than clustered at the front of the alphabet.

The rules classify under the OLD boundary on purpose (`A` = every module outside `Mathlib.`), because
the subset must REPRODUCE the defects: a member of `init_constant_written` is exactly a declaration
the old rules would have handed a free constant, and the compliance suite requires it to be a slot.

Amendment row 5 added the three `comment_in_*` classes (Article 13), which read the `--shard` it was
already given, DECODED. The thirteen classes before them are unchanged: re-run on 2026-09-28 with
the original inputs, the pre-amendment script reproduced the committed fixture byte for byte (file
sha256 `54752342…`, internal sha `bf448a55…`). The amendment's diff is therefore the new classes
and nothing else.

Reads mathlib rows only, at the corpus_v5 pin (mathlib `db584cd6`, Lean v4.33.1) — the pin scmdb
builds at, so the same subset can be exported as kernel terms. No Lean is run.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import multiprocessing as mp
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scmd.lean.ambient import (AUTOMATION_TACTICS, NON_IDENTIFIER_TOKENS,  # noqa: E402
                               STRUCTURAL_TACTICS, NameUniverse)
from scmd.lean.deps import is_tactic_head, lean_atoms, local_binders, resolve_deps  # noqa: E402

#: Per class: why it is in the subset, where it was met, and what the constitution requires of it.
CLASSES: dict[str, dict[str, str]] = {
    "no_deps_record": {
        "met": "v5b 24,630 rows / v2 13,926 / v3 7.28% (corpus-review-2026-08-15 s5.4)",
        "rule": "a shard row whose declaration has no deps.jsonl record",
        "required": "slots, or refused `no_deps_record`; never an empty BASE (Articles 3, 6)"},
    "automation_argument": {
        "met": "v5b resolver misses (aesop (add ...), grind [...], simp (disch := ...))",
        "rule": "a constant resolvable from the proof, absent from the recorded deps, whose "
                "occurrence sits inside an aesop/grind/disch argument",
        "required": "a reference (Articles 1, 3)"},
    "same_module_private": {
        "met": "v5b: private helpers filed ambient by NameUniverse.is_premise",
        "rule": "the proof cites a private constant declared in its own module",
        "required": "a slot (Article 3.4)"},
    "init_constant_written": {
        "met": "Article 2: A was 'every module outside Mathlib.'",
        "rule": "the proof writes a public constant from Init/Std/Lean/Batteries, not at a tactic "
                "head",
        "required": "a slot, not ambient (Article 2)"},
    "protected_through_open": {
        "met": "scmd/lean/ambient.py: 41,010 protected names; `open Nat` + `add_comm`",
        "rule": "the declaration opens N and writes t where N.t is protected AND a root constant "
                "t exists, so the right answer is the root t and a flag-blind resolver picks N.t",
        "required": "the right constant, as a reference (Article 1)"},
    "dotted_declaration_name": {
        "met": "S3: 16.2% of mathlib declarations write part of their namespace into the name",
        "rule": "source_name contains '.', and the proof cites at least one constant",
        "required": "a reference; the namespace resolution is the elaborator's (Article 1)"},
    "wrapped_declaration": {
        "met": "S2: set_option/open/variable ... in nest the declaration (9,636 headers)",
        "rule": "prefix_source is non-empty",
        "required": "the prefix is preserved and the gold still verifies (Articles 3, 4)"},
    "case_alternative_label": {
        "met": "GAP-M4-001: `| one =>` rewritten to `| Submonoid.one =>`",
        "rule": "an alternative label `| <name> ... =>` whose name also names a constant in scope",
        "required": "not a reference; the gold still verifies (Article 1)"},
    "local_named_like_constant": {
        "met": "corpus-review-2026-08-19 FR-2 (binder demotion 14.25%), Appendix A4 (`sq`, `abs`)",
        "rule": "the deps record carries a shadowed binder or field notation on a local",
        "required": "a local index, never a slot (Article 4)"},
    "environment_only_constant": {
        "met": "GAP-M2-001: projections, to_additive and recursors with no source record",
        "rule": "a recorded dep with no declaration record in the extraction (its type can only "
                "come from the environment / the hypothesis bank)",
        "required": "a slot with a verified type (Article 3)"},
    "zero_written_premise": {
        "met": "R7; the 97,393-lemma default simp set",
        "rule": "the recorded deps are empty and the proof is one automation call",
        "required": "the source references A only; the term surplus is reported (Article 3.3)"},
    "label_builder_residual": {
        "met": "GAP-M4-001's three residuals (S15): a tactic keyword suffix-matching a dep, a "
               "resolved name that will not parse back in its own namespace, a TermInfo range "
               "inside an identifier",
        "rule": "named by the GAP-M4-001 ledger; kept whatever the rules find",
        "required": "the relabelled gold verifies (Articles 1, 4)"},
    "duplicate_name": {
        "met": "S16 pre-flight: decls.txt carries duplicate names",
        "rule": "the declaration name occurs more than once in the shard's decls.txt",
        "required": "positional identity holds (Article 9)"},
    # Amendment row 5. The three comment classes read the SHARD, decoded as the model reads it,
    # because the claim is about what a token stream carries; a record only predicts that. Members
    # are taken round-robin over comment kinds (doc, moddoc, block, line), sha1 order within a kind,
    # so a class of 12 cannot be twelve `-- Porting note`s.
    "comment_in_target": {
        "met": "Article 13: corpus_v2, v5b and v5c all ship targets with comments — a "
               "`-- Porting note` after `:=`, a `/- … -/` in a statement that carries its proof",
        "rule": "the TARGET the shard shows for the row carries comment text (`comment_spans`)",
        "required": "no comment text: stripped and still elaborating, or refused `comment_text` "
                    "(Article 13)"},
    "comment_in_proof": {
        "met": "Article 13: corpus_v2, v5b and v5c all ship proofs with `-- …` and "
               "`#adaptation_note /-- … -/`",
        "rule": "the gold PROOF the shard shows carries comment text",
        "required": "no comment text: stripped and still elaborating, or refused `comment_text` "
                    "(Article 13)"},
    "comment_in_slot": {
        "met": "Article 13: a class or structure slot rendered from source keeps its fields' "
               "`/-- … -/` (`CompleteSpace`, `T1Space`, `Irreducible`)",
        "rule": "a gold slot the shard shows for the row carries comment text",
        "required": "no comment text in any slot (Article 13)"},
}

#: Article 13's classes, and the stream each reads. Kinds are preferred in `KIND_ORDER` when the
#: round-robin assigns a candidate its kind (a row can carry several).
COMMENT_CLASSES: dict[str, str] = {"comment_in_target": "target", "comment_in_proof": "proof",
                                   "comment_in_slot": "slot"}
KIND_ORDER = ("doc", "moddoc", "block", "line")

#: Named members that the reviews identified by name. Kept whatever the rules above find.
NAMED: dict[str, tuple[str, ...]] = {
    "label_builder_residual": (
        "IsNonarchimedean.apply_sum_le",
        "CategoryTheory.PreGaloisCategory.exists_lift_of_mono",
        "Profinite.NobelingProof.GoodProducts.linearIndependentAux",
    ),
    "automation_argument": (
        "SkewMonoidAlgebra.support_update",
        "AbsoluteValue.isEquiv_trivial_iff_eq_trivial",
        "PowerSeries.derivative_subst",
    ),
    "no_deps_record": (
        "Subalgebra.instSubsemiringClass",
        "Subalgebra.isDomain",
    ),
}

PER_CLASS = 12
CORE = ("Init.", "Std.", "Lean.", "Batteries.")
AUTO_ARG = re.compile(r"(?:aesop|grind|simp_all|simp)\b[^\n]*?(?:\(add\b|\(disch\b|\[)[^\n]*")
ALT_LABEL = re.compile(r"(?m)^\s*\|\s*@?([A-Za-z_][\w']*)[^\n]*=>")
ONE_CALL = re.compile(r"^by\s+(?:simp|simp_all|aesop|norm_num|decide|omega|rfl|exact rfl|"
                      r"grind|tauto|positivity|ring|linarith|trivial)\s*$")
TACTIC_WORDS = frozenset(STRUCTURAL_TACTICS | AUTOMATION_TACTICS)

_G: dict[str, Any] = {}


def _init(names: str, deps: str, bank: str, shard: str) -> None:
    _G["U"] = NameUniverse.load(names, premise_prefixes=("Mathlib.",))
    rec: dict[str, dict[str, Any]] = {}
    with open(deps, encoding="utf-8") as f:
        for line in f:
            if '"library": "mathlib"' not in line:
                continue
            r = json.loads(line)
            for d in r.get("decls", ()):
                rec[d["full_name"]] = d
    _G["deps"] = rec
    bank_names: set[str] = set()
    with open(bank, encoding="utf-8") as f:
        for line in f:
            try:
                chunk = json.loads(line)
            except json.JSONDecodeError:
                continue
            # One line per bank CHUNK; the rendered premises are its `rows`.
            bank_names.update(r.get("name", "") for r in chunk.get("rows", ())
                              if r.get("hyp_type"))
    _G["bank"] = bank_names
    _G["shard"] = set(Path(shard, "decls.txt").read_text(encoding="utf-8").split("\n"))


def _features(d: dict[str, Any], module: str) -> dict[str, Any]:
    U: NameUniverse = _G["U"]
    fn, proof = d["full_name"], d.get("proof_source") or ""
    rec = _G["deps"].get(fn)
    out: dict[str, Any] = {"full_name": fn, "module": module, "classes": {}}
    c = out["classes"]
    if rec is None:
        c["no_deps_record"] = {}
    if not proof:
        return out
    try:
        atoms = lean_atoms(proof)
    except Exception:  # noqa: BLE001 — a lexer stall is a skip for SELECTION, never for a gate
        return out
    binders = local_binders(d.get("stmt_source", ""), proof)
    res = resolve_deps(full_name=fn, source_name=d.get("source_name", fn), module=module,
                       atoms=atoms, universe=U, opens=d.get("opens") or (),
                       prefix_source=d.get("prefix_source") or "", extra_binders=binders)
    recorded = set(rec["deps"]) if rec else set()
    miss = [n for n in res.deps if n not in recorded]
    if miss and rec is not None:
        spans = [(m.start(), m.end()) for m in AUTO_ARG.finditer(proof)]
        inside = [n for n in miss if any(proof.find(n.rsplit(".", 1)[-1], s, e) >= 0
                                         for s, e in spans)]
        if inside:
            c["automation_argument"] = {"missing": inside[:6]}
    priv = [n for n in res.ambient
            if n not in U and U.private_modules.get(n) == module]
    if priv:
        c["same_module_private"] = {"cited": priv[:6]}
    core = []
    for a in atoms:
        if a.text in NON_IDENTIFIER_TOKENS or a.text in TACTIC_WORDS or a.text in binders:
            continue
        m = U.module_of(a.text)
        if m and m.startswith(CORE) and not is_tactic_head(proof, a.char_start, paren_heads=False):
            core.append(a.text)
    if core:
        c["init_constant_written"] = {"written": sorted(set(core))[:6]}
    opens = tuple(d.get("opens") or ())
    prot = sorted({a.text for a in atoms for o in opens
                   if "." not in a.text and a.text not in binders and a.text in U
                   and U.is_protected(f"{o}.{a.text}")})
    if prot:
        c["protected_through_open"] = {"opens": list(opens)[:4], "tokens": prot[:6]}
    if "." in (d.get("source_name") or "") and res.deps:
        c["dotted_declaration_name"] = {"source_name": d["source_name"]}
    if d.get("prefix_source"):
        c["wrapped_declaration"] = {"prefix": d["prefix_source"][:120]}
    labels = []
    for m in ALT_LABEL.finditer(proof):
        tok = m.group(1)
        if tok not in binders and any(n.rsplit(".", 1)[-1] == tok for n in res.deps + res.ambient):
            labels.append(tok)
    if labels:
        c["case_alternative_label"] = {"labels": sorted(set(labels))[:6]}
    if rec and (rec.get("shadowed") or rec.get("n_dot_on_local", 0) > 0):
        c["local_named_like_constant"] = {"shadowed": list(rec.get("shadowed", ()))[:6],
                                          "n_dot_on_local": rec.get("n_dot_on_local", 0),
                                          "_rank": 0 if rec.get("shadowed") else 1}
    if rec:
        # Resolved in `main` against every record name; carried here because only `main` has
        # the whole extraction's declaration table.
        out["recorded_deps"] = [n for n in rec["deps"] if n in _G["bank"]]
        if not rec["deps"] and ONE_CALL.match(proof.strip()):
            c["zero_written_premise"] = {"proof": proof.strip()}
    return out


def _work(rng: tuple[str, int, int]) -> list[tuple[str, int, list[dict[str, Any]]]]:
    path, lo, hi = rng
    out = []
    with open(path, "rb") as f:
        f.seek(lo)
        if lo:
            f.readline()
        while f.tell() <= hi:
            off = f.tell()
            raw = f.readline()
            if not raw:
                break
            if b'"library": "mathlib"' not in raw:
                continue
            r = json.loads(raw)
            module = r.get("module", "")
            feats = [_features(d, d.get("module", module)) for d in r.get("decls", ())
                     if d.get("full_name") in _G["shard"]]
            names = [d.get("full_name") for d in r.get("decls", ())]
            out.append((module, off, feats, names))
    return out


def _order(name: str) -> str:
    return hashlib.sha1(name.encode()).hexdigest()


def _comment_rows(shard: str, names: set[str]) -> dict[str, dict[str, list[tuple[str, str]]]]:
    """Per declaration in `names`, the comment text each stream the shard shows carries (Article 13).

    Decoded with the tokenizer the shard declares, pointers sentineled, exactly as
    `compliance_bundle.py` decodes a bundle row. Slots are decoded once per distinct token
    sequence, because a slot recurs in every row that cites its premise. A name's first row with
    comment text is the one recorded. The remaining rows of a duplicated name are Article 9's
    business, not this class's.
    """
    from scmd.data.compliance import comment_spans
    from scmd.data.shard import ShardReader
    from tools.corpus.compliance_bundle import _decode, _tokenizer_for

    manifest = json.loads(Path(shard, "manifest.json").read_text(encoding="utf-8"))
    vocab = int(manifest["geometry"]["vocab_size"])
    tok = _tokenizer_for(manifest["tokenizer_id"])
    reader = ShardReader(shard, check_geometry=False)

    def found(ids: Any) -> list[tuple[str, str]]:
        text, _ = _decode(tok, [int(x) for x in ids], vocab)
        return [(s.kind, text[s.start:s.end][:80]) for s in comment_spans(text)]

    slot_cache: dict[bytes, list[tuple[str, str]]] = {}
    out: dict[str, dict[str, list[tuple[str, str]]]] = {}
    for i, name in enumerate(reader.decls):
        if name not in names or name in out:
            continue
        ex = reader.example(i)
        hits = {s: f for s in ("target", "proof") if (f := found(ex[s]))}
        slot: list[tuple[str, str]] = []
        for p in ex["premises"]:
            key = p.tobytes()
            if key not in slot_cache:
                slot_cache[key] = found(p)
            slot.extend(slot_cache[key])
        if slot:
            hits["slot"] = slot
        if hits:
            out[name] = hits
    return out


def _round_robin(cands: list[dict[str, Any]]) -> None:
    """Rank a comment class's candidates so the sort takes one per kind in turn (sets `_rank`)."""
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for m in cands:
        kind = next(k for k in KIND_ORDER if k in m["evidence"]["kinds"])
        groups[kind].append(m)
    for kind, ms in groups.items():
        for pos, m in enumerate(sorted(ms, key=lambda m: _order(m["full_name"]))):
            m["evidence"]["_rank"] = (pos, KIND_ORDER.index(kind))


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    for k in ("records", "deps", "names", "bank", "shard", "out"):
        ap.add_argument(f"--{k}", required=True)
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--per-class", type=int, default=PER_CLASS)
    a = ap.parse_args()

    size = os.path.getsize(a.records)
    step = size // (a.workers * 8) + 1
    ranges = [(a.records, i, min(i + step, size)) for i in range(0, size, step)]
    last: dict[str, tuple[int, list[dict[str, Any]], list[str]]] = {}
    with mp.Pool(a.workers, initializer=_init,
                 initargs=(a.names, a.deps, a.bank, a.shard)) as pool:
        for chunk in pool.imap_unordered(_work, ranges):
            for module, off, feats, names in chunk:
                # records.jsonl is an append log (WR-128): the LAST line of a module is its record.
                if module not in last or off > last[module][0]:
                    last[module] = (off, feats, names)
    declared = {n for _, _, names in last.values() for n in names}

    by_class: dict[str, list[dict[str, Any]]] = defaultdict(list)
    all_names: Counter[str] = Counter()
    for _, feats, _ in last.values():
        for x in feats:
            env_only = [n for n in x.get("recorded_deps", ()) if n not in declared]
            if env_only:
                x["classes"]["environment_only_constant"] = {"deps": env_only[:6]}
            all_names[x["full_name"]] += 1
            for cls, ev in x["classes"].items():
                by_class[cls].append({"full_name": x["full_name"], "module": x["module"],
                                      "evidence": ev})
    decls_txt = Path(a.shard, "decls.txt").read_text(encoding="utf-8").split("\n")
    shard_count = Counter(decls_txt)
    index = {x["full_name"]: (x["module"]) for _, fs, _ in last.values() for x in fs}
    by_class["label_builder_residual"] = [{"full_name": n, "module": index[n], "evidence": {}}
                                          for n in NAMED["label_builder_residual"] if n in index]
    by_class["duplicate_name"] = [{"full_name": n, "module": index[n],
                                   "evidence": {"rows": shard_count[n]}}
                                  for n in sorted(index) if shard_count[n] > 1]
    for name, streams in sorted(_comment_rows(a.shard, set(index)).items()):
        for cls, stream in COMMENT_CLASSES.items():
            if stream in streams:
                kinds = sorted({k for k, _ in streams[stream]}, key=KIND_ORDER.index)
                by_class[cls].append({"full_name": name, "module": index[name],
                                      "evidence": {"kinds": kinds,
                                                   "first": streams[stream][0][1]}})
    for cls in COMMENT_CLASSES:
        _round_robin(by_class[cls])

    classes: dict[str, Any] = {}
    for cls, spec in CLASSES.items():
        cand = {m["full_name"]: m for m in by_class.get(cls, [])}
        named = [cand[n] | {"named": True} for n in NAMED.get(cls, ()) if n in cand]
        missing_named = [n for n in NAMED.get(cls, ()) if n not in cand]
        rest = sorted((m for n, m in cand.items() if n not in NAMED.get(cls, ())),
                      key=lambda m: (m["evidence"].pop("_rank", 0), _order(m["full_name"])))
        members = named + rest[:max(0, a.per_class - len(named))]
        classes[cls] = dict(spec, n_candidates=len(cand), members=members,
                            named_not_exhibiting=missing_named)
    modules = sorted({m["module"] for c in classes.values() for m in c["members"]})
    body = {
        "version": 1,
        "constitution": "doc/corpus-constitution.md",
        "pin": {"mathlib": "db584cd6d46c92f209a44c0f1c829460d327499d",
                "toolchain": "leanprover/lean4:v4.33.1"},
        "inputs": {k: str(getattr(a, k)) for k in ("records", "deps", "names", "bank", "shard")},
        "shard_corpus_id": json.loads(Path(a.shard, "manifest.json").read_text())["corpus_id"],
        "per_class": a.per_class,
        "classes": classes,
        "modules": modules,
    }
    body["sha256"] = hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False)
                                    .encode()).hexdigest()
    Path(a.out).write_text(json.dumps(body, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    for cls, c in classes.items():
        print(f"{cls:28s} candidates={c['n_candidates']:7d} members={len(c['members']):3d}"
              + (f"  named-not-exhibiting={c['named_not_exhibiting']}"
                 if c["named_not_exhibiting"] else ""))
    print(f"modules={len(modules)} members={sum(len(c['members']) for c in classes.values())}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
