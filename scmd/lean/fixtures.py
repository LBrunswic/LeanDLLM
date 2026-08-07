"""Emit `tests/fixtures/corpus_mini/` — the keystone edge in the dependency graph.

WHAT THIS BUYS
──────────────
It ships, for a stratified selection of real mathlib declarations, the **verbatim REPL reply** plus the
source slices. With that on disk, M1's extraction and span tests, M2's masking tests, M3's repair-loop
tests and M4's token-alignment tests all run in the `cpu` tier: no live Lean, no mathlib checkout, no
2 s import, no 8 GB of oleans. Four modules get a fast hermetic tier from one generator.

STRATIFICATION IS THE WHOLE VALUE
────────────────────────────────
A random 60 declarations would be 90% one-line `by simp` proofs, and every interesting failure mode —
nested combinators, Unicode before a tactic on the same line, term-mode values, `calc`, `conv`,
namespaced names — would be absent. So selection is by CATEGORY, with a required count each, and the
generator fails if a category cannot be filled rather than quietly shipping a weaker fixture set.

DETERMINISM
───────────
Selection is seeded and ordered, so regenerating on another host produces the same set. Files are
visited in sorted order and candidates are ranked by a hash of the declaration's full name, never by
dict iteration order — `PYTHONHASHSEED` is unset by default, and set iteration would make the fixture
set differ run to run.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Sequence

from scmd.common import ids, rng
from scmd.lean.corpus import CORPUS_SUBDIR
from scmd.lean.extract import (DEFAULT_TARGET_POPULATION, Decl, FileExtract, dump_module_decls,
                               extract_from_reply, module_name_of, prune_infotree, target_blocks)
from scmd.lean.repl import ReplPoisoned, ReplSession
from scmd.lean.tactics import SpanError, outermost


@dataclass(frozen=True)
class Category:
    """One required slice of the fixture set."""

    key: str
    want: int
    why: str
    test: Callable[[Decl, str], bool]


def _has_unicode_before_tactic(d: Decl, _src: str) -> bool:
    """A non-ASCII character earlier on the same LINE as a tactic.

    This is the case that separates a codepoint-correct implementation from a byte-indexed one: `𝕜` is
    1 codepoint and 4 UTF-8 bytes, `∀` is 1 and 3. A byte-indexed span passes every ASCII fixture and
    misaligns here, so the category is required rather than hoped for.
    """
    for s in d.spans:
        line_start = d.stmt_source  # unused; we work from the span's own line prefix below
        del line_start
        prefix = s.src_slice
        del prefix
    lines = (d.proof_source or "").split("\n")
    for s in d.spans:
        rel_line = s.start.line - (d.decl_start.line)
        if 0 <= rel_line < len(lines):
            before = lines[rel_line][:s.start.column]
            if any(ord(c) > 127 for c in before):
                return True
    return any(ord(c) > 127 for c in (d.stmt_source or ""))


CATEGORIES: tuple[Category, ...] = (
    Category("zero_dep_automation", 8,
             "§3.1's 11.2% zero-dependency proofs — `by simp`/`omega`/`aesop` close them from the "
             "GLOBAL simp set, so BASE is not load-bearing and the sufficiency framing is vacuous. "
             "S3's canonicalisation must convert these; R3 tracks it.",
             lambda d, s: bool(d.proof_source) and len(d.spans) <= 2
             and any(sp.kind in ("simp", "omega", "aesop", "decide", "norm_num", "rfl", "trivial",
                                 "positivity", "linarith", "ring")
                     for sp in d.spans)),
    Category("single_tactic", 6, "the common case; the baseline everything else is measured against",
             lambda d, s: len(outermost(d.spans)) == 1 and "\n" not in (d.proof_source or "x")),
    Category("multiline_block", 8,
             "multi-line tactic blocks — the ONLY case where the REPL's `tactic` text is re-indented "
             "rather than a source slice (0/27 byte-exact, measured), so `src_slice` must be the "
             "authoritative text and S4's layout codec must read source",
             lambda d, s: "\n" in (d.proof_source or "") and len(d.spans) >= 3),
    Category("nested_combinator", 6,
             "`<;>`, `·`, `all_goals`, `first`, `try`, `repeat` — the nesting that makes "
             "'spans tile the proof' false except on the antichain (GAP-M1-002)",
             lambda d, s: any(sp.depth >= 1 for sp in d.spans)),
    Category("unicode_heavy", 6,
             "non-ASCII BEFORE a tactic on the same line — separates codepoint offsets from byte "
             "offsets, which is invisible on ASCII",
             _has_unicode_before_tactic),
    Category("term_mode", 5,
             "`:= h`, `:= fun x => ...` — no `byTactic` node, so the value range has to be found as "
             "the widest descendant flush against the declaration end",
             lambda d, s: bool(d.proof_source) and not d.has_tactic_proof),
    Category("namespaced", 6,
             "full name differs from the source name — the case a namespace stack got wrong, and it "
             "is most of mathlib",
             lambda d, s: d.full_name != d.source_name),
    Category("calc_or_conv", 3,
             "`calc` and `conv` blocks: layout-sensitive, and the forms most likely to break a "
             "flatten-to-one-line tokenizer",
             lambda d, s: any(sp.kind in ("calc", "conv") for sp in d.spans)),
    Category("long_proof", 4,
             "proofs over ~300 characters — the tail §5.2 truncates at Ly=384 tokens and R6 tracks",
             lambda d, s: len(d.proof_source or "") > 300),
    Category("many_tactics", 4,
             "10+ tactic spans, so masking and repair have something to be wrong about",
             lambda d, s: len(d.spans) >= 10),
)


def classify(d: Decl, source: str) -> list[str]:
    """Every category a declaration satisfies. Overlap is expected and useful."""
    return [c.key for c in CATEGORIES if c.test(d, source)]


def _decl_record(d: Decl, source: str) -> dict[str, Any]:
    rec = d.to_json()
    rec["categories"] = classify(d, source)
    rec["spans"] = [{
        "start": list(s.start), "end": list(s.end),
        "char_start": s.char_start, "char_end": s.char_end,
        "src_slice": s.src_slice, "tactic_src": s.tactic_src,
        "used_constants": list(s.used_constants), "depth": s.depth, "kind": s.kind,
        "reindented": s.reindented, "trivia_suffix": s.trivia_suffix,
    } for s in d.spans]
    rec["stmt_canonical"] = d.stmt_canonical
    return rec


#: Fixture candidates are capped by source size. `infotree: "full"` returns the ENTIRE elaboration
#: tree, which on a large mathlib module is tens of megabytes of JSON and killed the REPL outright
#: ("closed its output stream") during the first fixture run on the 45 GB laptop. Fixtures want small
#: diverse files anyway, so the cap costs nothing here — but the corpus-wide pass in S2 has to reckon
#: with it, and `max_source_bytes` is the knob that records the decision rather than hiding it.
DEFAULT_MAX_SOURCE_BYTES = 40_000


def build(session: ReplSession, mathlib_root: Path, out_dir: Path, *,
          files: Sequence[Path] | None = None, seed: int = 0,
          max_files: int = 60,
          max_source_bytes: int = DEFAULT_MAX_SOURCE_BYTES,
          new_session: Callable[[], ReplSession] | None = None) -> dict[str, Any]:
    """Walk files until every category is filled, then write the fixture set.

    Returns a manifest. Raises if a category cannot be filled — a fixture set missing its
    Unicode-before-tactic or nested-combinator cases would pass while leaving the two failure modes
    those categories exist to catch completely untested.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "replies").mkdir(exist_ok=True)
    (out_dir / "sources").mkdir(exist_ok=True)

    if files is None:
        # Sorted, then seeded-shuffled: deterministic across hosts, and not alphabetically biased
        # toward whatever `Mathlib/Algebra/...` happens to contain.
        all_files = sorted(mathlib_root.rglob("*.lean"))
        order = sorted(range(len(all_files)),
                       key=lambda i: rng.derive("fixture-file", seed, str(all_files[i])))
        files = [all_files[i] for i in order]

    problems_files: list[str] = []
    chosen: dict[str, dict[str, Any]] = {}
    counts: dict[str, int] = {c.key: 0 for c in CATEGORIES}
    want = {c.key: c.want for c in CATEGORIES}
    visited: list[str] = []
    per_file_extract: dict[str, FileExtract] = {}

    skipped_large = 0
    skipped_dead = 0
    for path in files:
        if len(visited) >= max_files or all(counts[k] >= want[k] for k in want):
            break
        try:
            if path.stat().st_size > max_source_bytes:
                skipped_large += 1
                continue
            source = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        module = module_name_of(path, mathlib_root)
        # A session killed by an oversized reply poisons itself (GAP-M1-001's fix), so the generator
        # has to be able to replace it. Without this one bad file ends the whole run, and which file
        # is bad depends on the host's memory — a generator that fragile could never be re-run.
        try:
            reply = session.run_file(path, all_tactics=True, infotree="full", timeout_s=900)
        except ReplPoisoned:
            skipped_dead += 1
            if new_session is None:
                raise
            session.close()
            session = new_session()
            continue
        if not reply.ok or reply.env is None:
            continue
        try:
            mods, _probs = dump_module_decls(session, reply.env)
        except ReplPoisoned:
            skipped_dead += 1
            if new_session is None:
                raise
            session.close()
            session = new_session()
            continue
        try:
            ex = extract_from_reply(reply, source, path, module, module_decls=mods,
                                    strict_spans=True)
        except SpanError as exc:
            # A span whose LEADING TOKEN disagrees with the REPL means our offset arithmetic is wrong
            # for this file, and a fixture built on it would encode the bug as the expectation. Skip
            # and record, never silently accept.
            problems_files.append(f"{module}: {exc}")
            continue
        if not ex.decls:
            continue
        visited.append(module)
        per_file_extract[module] = ex

        # Rank candidates by a hash of the full name, so selection is stable and not source-ordered.
        cands = sorted(ex.decls, key=lambda d: rng.derive("fixture-decl", seed, d.full_name))
        took_from_file = False
        for d in cands:
            cats = classify(d, source)
            if not cats or d.full_name in chosen:
                continue
            if not any(counts[c] < want[c] for c in cats):
                continue
            chosen[d.full_name] = _decl_record(d, source)
            for c in cats:
                counts[c] += 1
            took_from_file = True
        if took_from_file:
            # Verbatim reply, trimmed to what the extractor and span machinery actually read.
            (out_dir / "replies" / f"{module}.json").write_text(
                json.dumps({"tactics": reply.tactics, "infotree": prune_infotree(reply.infotree),
                            "module_decls": [{
                                "name": m.full_name, "type": m.pp_type, "is_thm": m.is_thm,
                                "has_value": m.has_value,
                                "decl_start": list(m.decl_start), "decl_end": list(m.decl_end),
                                "sel": list(m.sel)} for m in mods]},
                           ensure_ascii=False, sort_keys=True),
                encoding="utf-8")
            (out_dir / "sources" / f"{module}.lean").write_text(source, encoding="utf-8")

    missing = {k: (counts[k], want[k]) for k in want if counts[k] < want[k]}
    if missing:
        raise RuntimeError(
            f"could not fill {len(missing)} fixture category/ies after {len(visited)} files: "
            f"{missing}. Raise --max-files, or reconsider the category test — shipping a fixture set "
            "without these leaves the failure modes they exist to catch untested."
        )

    decls = [chosen[k] for k in sorted(chosen)]
    (out_dir / "decls.jsonl").write_text(
        "".join(json.dumps(d, ensure_ascii=False, sort_keys=True) + "\n" for d in decls),
        encoding="utf-8")

    manifest = {
        "generator": "scmd.lean.fixtures", "generator_version": 1, "seed": seed,
        "n_decls": len(decls), "n_modules": len(visited),
        "skipped_large_files": skipped_large, "skipped_dead_session": skipped_dead,
        "max_source_bytes": max_source_bytes,
        "span_problems": problems_files[:20],
        "categories": {k: counts[k] for k in sorted(counts)},
        "category_why": {c.key: c.why for c in CATEGORIES},
        "files": sorted(per_file_extract),
        "regenerate_cmd": "python -m scmd.lean.cli fixtures",
        "sha256": {},
    }
    for f in sorted(out_dir.rglob("*")):
        if f.is_file() and f.name != "MANIFEST.json":
            manifest["sha256"][str(f.relative_to(out_dir))] = ids.sha256_file(f)
    (out_dir / "MANIFEST.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")

    total = sum(f.stat().st_size for f in out_dir.rglob("*") if f.is_file())
    manifest["total_bytes"] = total
    return manifest


def load(out_dir: Path) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Read the committed fixture set. Used by the `cpu` tier."""
    decls = [json.loads(ln) for ln in (out_dir / "decls.jsonl").read_text(
        encoding="utf-8").splitlines() if ln.strip()]
    manifest = json.loads((out_dir / "MANIFEST.json").read_text(encoding="utf-8"))
    return decls, manifest


# ══ S3: the gold-proof oracle set ════════════════════════════════════════════════════════════════
def _in_env(session: Any, env: Any, name: str, cache: dict[str, bool]) -> bool:
    """Does `name` denote a constant in this session's `env`? One `#check @name`, cached per file."""
    hit = cache.get(name)
    if hit is None:
        reply = session.run(f"#check @{name}", env=env, timeout_s=60)
        hit = bool(reply.ok) and not reply.errors
        cache[name] = hit
    return hit


def _file_rows(session: Any, path: Path, mathlib_root: Path, universe: Any, *,
               with_confirmed: bool = False,
               population: str = DEFAULT_TARGET_POPULATION) -> list[dict[str, Any]]:
    """Every parsed (statement, proof) pair in one file, with its resolved dependency set.

    `population` selects which blocks count as TARGETs and defaults to the one every committed
    fixture was drawn from — see `scmd.lean.extract.TARGET_POPULATIONS`. Passing `"elaborator"`
    draws from `iter_blocks`' population instead, which is how GAP-RUNS-009's repair gets its
    pre-flight: an oracle draw over the 14,025 blocks the extraction never saw, scored against
    `[S3].gold_oracle_min` as it stands.

    Both S3 fixture builders draw from this. They differ only in which rows they keep, and that
    difference must not become two copies of the elaborate-dump-extract-resolve sequence: a drift
    between them would show up as a gold oracle that passes on a set the canonicalisation sample
    would have failed.

    Two things this adds beyond resolution itself, both `[S15]` lessons:

      * every resolved dep NOT in `used_constants` is asked of the live session — one
        `#check @name` in the file's own environment — and the absent ones are COUNTED on the row
        (`deps_not_in_closure`), never repaired here. The repair that is safe lives in `resolve`
        itself (namespace-relative open candidates + `prefer`), because it is the one both the
        extraction and `verify`'s stage 2 apply: any row-local rewrite of `deps` that stage 2
        cannot re-derive from the same written token would break the two sides' agreement and turn
        a phantom BASE entry into an `inadmissible` gold proof. A non-empty count is
        `references/lean/notes/syntax-and-parsing.md` §2's unmeasured number, measured — a `deps`
        entry the target's file cannot name is not a premise that file's proof could have used,
        and it bears on §3's sufficiency guarantee, not only on this harness;
      * the row carries `used_constants` (the union over the declaration's spans) whenever spans
        exist, so every consumer of the fixture can call `dep_occurrences` with the SAME inputs
        `scmd.data.build` uses — the oracle must not measure a weaker filter than the corpus is
        built with. Omitted for spanless (term-mode) declarations, exactly as `build.py` does: an
        empty set from a spanless block would claim elaborator knowledge nobody has.
    """
    from scmd.lean.deps import ident_atoms, resolve_deps
    from scmd.lean.tactics import LineIndex

    source = path.read_text(encoding="utf-8")
    reply = session.run_file(path, all_tactics=True, infotree="full", timeout_s=900)
    if not reply.ok or reply.env is None or reply.errors:
        return []
    mods, problems = dump_module_decls(session, reply.env, timeout_s=600)
    if problems:
        return []
    module = module_name_of(path, Path(mathlib_root))
    ex = extract_from_reply(reply, source, path, module, module_decls=mods, strict_spans=False)
    idx = LineIndex(source)
    all_atoms, _ = ident_atoms(reply.infotree, source, idx, char_start=0, char_end=len(source))

    rows: list[dict[str, Any]] = []
    env_has: dict[str, bool] = {}
    for d in target_blocks(ex, population):
        # A private target cannot be cited from elsewhere, but it IS a legitimate TARGET (S2).
        start = d.value_char_start if d.value_char_start is not None else d.char_start
        atoms = [a for a in all_atoms if start <= a.char_start and a.char_end <= d.char_end]
        used = {c for sp in d.spans for c in sp.used_constants}
        r = resolve_deps(full_name=d.full_name, source_name=d.source_name, module=module,
                         atoms=atoms, universe=universe, opens=d.opens,
                         prefix_source=d.prefix_source, used_constants=used)
        not_in_closure = [dep for dep in r.deps
                          if dep not in used and not _in_env(session, reply.env, dep, env_has)]
        rows.append({
            "full_name": d.full_name, "source_name": d.source_name, "module": module,
            "file": str(path.relative_to(Path(mathlib_root))),
            "char_start": d.char_start,
            "stmt_source": d.stmt_source, "proof_source": d.proof_source,
            "prefix_source": d.prefix_source, "value_sep": d.value_sep,
            "opens": list(d.opens), "deps": list(r.deps),
            "has_tactic_proof": d.has_tactic_proof, "is_private": d.is_private,
            **({"used_constants": sorted(used)} if d.spans else {}),
            **({"deps_uncertain": sorted(set(r.ambiguous) - set(r.confirmed))}
               if set(r.ambiguous) - set(r.confirmed) else {}),
            **({"deps_not_in_closure": not_in_closure} if not_in_closure else {}),
            # Only for callers auditing the extractor against the elaborator (WR-07). Kept out of the
            # committed fixtures: it is derivable, and 200 copies of it is fixture weight, not evidence.
            **({"confirmed": list(r.confirmed)} if with_confirmed else {}),
        })
    # A proof that cites the theorem it proves cannot be posed as a §3 task — the TARGET would have
    # to be in its own `BASE` — and `verify.Target.render` renames the declaration, so the
    # self-reference stops resolving. 910 of 182,904 corpus-wide (0.50%), reported as
    # `deps.self_recursive` so this filter is a measured exclusion and not a silent one.
    return [r for r in rows if r["full_name"] not in r["deps"]]


def _walk(session_factory: Callable[[], Any], mathlib_root: Path, universe: Any, *,
          seed: int, max_files: int, recycle_after: int, recycle_rss_gb: float = 3.0,
          with_confirmed: bool = False, population: str = DEFAULT_TARGET_POPULATION):
    """Yield `(path, rows)` for candidate files, replacing the session before it gets heavy.

    A REPL session keeps every environment it elaborates, so memory grows with files SERVED rather
    than with the current file; spreading a draw across ~50 modules killed a single session outright.

    Both bounds are needed, and the RSS one is the one that actually holds. A file-count bound
    assumes files cost the same, and under `infotree: "full"` they do not: measured on the 45 GB
    laptop, a session eight files into the canonicalisation walk reached **21.2 GB** — every file
    inside the 2–30 KB filter, none of them individually heavy. That is the same fact
    `recycle_after_rss_gb` encodes in the corpus pool, and this is the same 3.0 GB bound.
    """
    files = sorted(Path(mathlib_root).joinpath(CORPUS_SUBDIR).rglob("*.lean"))
    files = [f for f in files if 2_000 < f.stat().st_size < 30_000]
    files.sort(key=lambda p: ids.sha256_str(f"{seed}:{p}"))
    limit = int(recycle_rss_gb * 2**30)

    session = None
    since_recycle = 0
    try:
        for path in files[:max_files]:
            heavy = session is not None and session.rss_bytes() > limit
            if session is None or since_recycle >= recycle_after or heavy:
                if session is not None:
                    session.close()
                session = session_factory()
                session.import_mathlib()
                since_recycle = 0
            since_recycle += 1
            try:
                rows = _file_rows(session, path, mathlib_root, universe,
                                  with_confirmed=with_confirmed, population=population)
            except ReplPoisoned:
                session.close()
                session = None
                continue
            if rows:
                yield path, rows
    finally:
        if session is not None:
            session.close()


def build_gold(session_factory: Callable[[], Any], mathlib_root: Path, universe: Any,
               out_path: Path, *, n_targets: int = 200, seed: int = 0, max_files: int = 120,
               per_file: int = 4, recycle_after: int = 8,
               population: str = DEFAULT_TARGET_POPULATION) -> dict[str, Any]:
    """Emit `tests/fixtures/gold_oracle.jsonl` — `(TARGET, BASE, gold proof)` triples.

    THE MOST VALUABLE INTEGRATION TEST IN M1, AND WHY
    ─────────────────────────────────────────────────
    `config/gates.toml` sets `gold_oracle_min = 1.0`: the human proof, given the dependency set this
    repo extracted for it, must verify. Every single one. That is a joint assertion about four
    things at once, and it is the only test that makes all four true together:

      * `deps.py` did not MISS a premise — otherwise `BASE` is short and the proof fails to elaborate;
      * `verify.py` agrees with `deps.py` about what a library reference IS — the dot-notation rule
        in particular, where a disagreement makes gold proofs inadmissible against their own gold BASE;
      * `env_cache.py` builds an environment the proof actually elaborates in, prefix included;
      * `Target.render` reconstructs a declaration the elaborator accepts.

    A failure here is never "the model is bad". It is one of those four, and the verdict says which:
    `inadmissible` blames the first two, `incorrect` the last two.

    Committed rather than generated at test time — ~200 records at a few hundred bytes each — because
    the `lean` tier must be reproducible on a host that has the REPL but has not run a corpus pass.

    `per_file` caps how many targets one module may contribute. Without it the first 18 files filled
    all 200 slots, and an oracle drawn from 18 modules tests 18 import headers and one corner of
    mathlib. The `header` is NOT stored: the `lean` tier requires a built mathlib at the pinned
    revision anyway, so it is read from `file` at test time, which removes ~700 duplicated bytes per
    record and keeps the fixture honest about where it came from.
    """
    rows: list[dict[str, Any]] = []
    seen_files = 0
    for _path, file_rows in _walk(session_factory, mathlib_root, universe, seed=seed,
                                  max_files=max_files, recycle_after=recycle_after,
                                  population=population):
        seen_files += 1
        rows.extend(file_rows[:per_file])
        if len(rows) >= n_targets:
            rows = rows[:n_targets]
            break

    rows.sort(key=lambda x: x["full_name"])
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n"
                                for r in rows), encoding="utf-8")
    n_tac = sum(1 for r in rows if r["has_tactic_proof"])
    return {"n_targets": len(rows), "n_files_used": seen_files, "path": str(out_path),
            "bytes": out_path.stat().st_size, "n_tactic": n_tac, "n_term": len(rows) - n_tac,
            "mean_deps": round(sum(len(r["deps"]) for r in rows) / max(1, len(rows)), 3),
            "zero_dep": sum(1 for r in rows if not r["deps"]),
            # The count `references/lean/notes/syntax-and-parsing.md` §2 asked for, over this draw:
            # deps the import-Mathlib table offered that the target's own closure cannot name.
            "n_deps_not_in_closure": sum(len(r.get("deps_not_in_closure", ()))
                                         for r in rows)}


def build_gold_named(session_factory: Callable[[], Any], mathlib_root: Path, universe: Any,
                     out_path: Path, *, names_by_file: dict[str, list[str]],
                     population: str = DEFAULT_TARGET_POPULATION) -> dict[str, Any]:
    """Re-extract EXACTLY the named declarations, with today's rules. The draw is an input.

    WHY THE DRAW MUST BE PINNED, MEASURED THE EXPENSIVE WAY
    ──────────────────────────────────────────────────────
    `build_gold` selects the first `per_file` survivors of a walk, so its membership is a function
    of the extraction code. At [S15] that stopped being theoretical: regenerating after the atom-rule
    repairs produced 200 declarations sharing **zero** rows with the committed set, and a control
    build at the repairs' parent commit reproduced the NEW draw exactly — so the drift predated the
    repairs and had been latent since the fixture was written.

    A moving draw destroys the evidence keyed to it. `test_v2_containment_in_v1_is_recorded_rather_
    than_assumed` compares each declaration's v2 deps against a committed v1 extract BY NAME and
    silently paired nothing; the zero-dependency and dep-count pins in `test_data_goldhyp`,
    `test_eval_diagnostics` and `test_eval_passk` all moved for a reason that was the sample rather
    than the code. A regression fixture whose membership depends on the code it regresses cannot
    separate the two.

    So the draw is now an INPUT: the committed fixture's own `(file, full_name)` pairs are re-fed
    here and everything else — deps, `used_constants`, `deps_uncertain` — is re-derived. What moves
    between two runs is then attributable to the extraction alone, which is what the control
    experiment had to be built by hand to answer.
    """
    rows: list[dict[str, Any]] = []
    missing: list[str] = []
    for rel in sorted(names_by_file):
        want = set(names_by_file[rel])
        session = session_factory()
        try:
            got = {r["full_name"]: r for r in
                   _file_rows(session, Path(mathlib_root) / rel, Path(mathlib_root), universe,
                              population=population)}
        finally:
            try:
                session.close()
            except Exception:  # noqa: BLE001 — a session that will not close is not a fixture error
                pass
        for n in sorted(want):
            if n in got:
                rows.append(got[n])
            else:
                missing.append(n)

    rows.sort(key=lambda x: x["full_name"])
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n"
                                for r in rows), encoding="utf-8")
    n_tac = sum(1 for r in rows if r["has_tactic_proof"])
    return {"n_targets": len(rows), "n_requested": sum(len(v) for v in names_by_file.values()),
            "n_missing": len(missing), "missing": missing[:20],
            "n_files_used": len(names_by_file), "path": str(out_path),
            "bytes": out_path.stat().st_size, "n_tactic": n_tac, "n_term": len(rows) - n_tac,
            "mean_deps": round(sum(len(r["deps"]) for r in rows) / max(1, len(rows)), 3),
            "zero_dep": sum(1 for r in rows if not r["deps"]),
            "n_deps_not_in_closure": sum(len(r.get("deps_not_in_closure", ())) for r in rows)}


# ══ S3: the canonicalisation sample ══════════════════════════════════════════════════════════════
def build_canon_sample(session_factory: Callable[[], Any], mathlib_root: Path, universe: Any,
                       out_path: Path, *, n_targets: int = 150, seed: int = 7,
                       max_files: int = 400, per_file: int = 3,
                       recycle_after: int = 8) -> dict[str, Any]:
    """Emit `tests/fixtures/canon_sample.jsonl` — proofs that ARE a single canonicalisable call.

    `canon.yield` is a required S3 measurement, and the gold oracle set cannot carry it: drawn at
    random, 24 of its 200 proofs are a whole-proof automation call and only ONE of those is a bare
    `simp`. A yield over a denominator of one measures nothing.

    So this samples the bucket directly. Selection is `automation_call(proof) in CANONICALISABLE` —
    `simp`, `simp_all`, `aesop`, `exact?` — which is exactly the set `canonicalise` will attempt and
    exactly §3.1's problem case: a proof whose premises are chosen by the elaborator and appear
    nowhere in the source. The irreducible ones (`omega`, `decide`, `ring`, …) are deliberately NOT
    here; they have no `?` variant to interrogate and counting them as failures would report a
    property of Lean's tactic library as a property of this pipeline.

    A wider `max_files` than `build_gold` because the filter is far more selective — roughly one
    qualifying proof per file rather than every parsed pair.
    """
    from scmd.lean.canon import CANONICALISABLE, automation_call

    rows: list[dict[str, Any]] = []
    seen_files = 0
    for _path, file_rows in _walk(session_factory, mathlib_root, universe, seed=seed,
                                  max_files=max_files, recycle_after=recycle_after):
        seen_files += 1
        picked = 0
        for r in file_rows:
            if picked >= per_file or len(rows) >= n_targets:
                break
            call = automation_call(r["proof_source"])
            if call is None or call[0] not in CANONICALISABLE:
                continue
            r["tactic"] = call[0]
            r["bare"] = not call[1].strip()
            rows.append(r)
            picked += 1
        if len(rows) >= n_targets:
            break

    rows.sort(key=lambda x: x["full_name"])
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("".join(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n"
                                for r in rows), encoding="utf-8")
    by_tactic: dict[str, int] = {}
    for r in rows:
        by_tactic[r["tactic"]] = by_tactic.get(r["tactic"], 0) + 1
    return {"n_targets": len(rows), "n_files_seen": seen_files, "path": str(out_path),
            "bytes": out_path.stat().st_size, "by_tactic": by_tactic,
            "n_bare": sum(1 for r in rows if r["bare"]),
            "n_files_used": len({r["file"] for r in rows})}
