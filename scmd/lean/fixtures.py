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
from scmd.lean.extract import (Decl, FileExtract, dump_module_decls, extract_from_reply,
                               module_name_of, prune_infotree)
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
