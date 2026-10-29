"""S5's corpus pass: alignment, gold-label rendering and the `Ly` tail, over every parsed block.

Reads S2's `records.jsonl` and S3's `deps.jsonl` and elaborates nothing. Every question S5 asks is
a question about strings that two earlier passes already wrote down, and re-running the REPL to
answer it would cost ~100 minutes to learn nothing new — the same argument S3's canonicalisation
pass made about its own targets.

WHAT IT MEASURES, AND THE ONE PLACE THE PRE-REGISTRATION IS AMBIGUOUS
────────────────────────────────────────────────────────────────────
`span_alignment_frac` is written in `gates.toml` as "tactic-span↔token-boundary alignment", and
this pass reports exactly that: both ends of the span land on token boundaries. It also reports
`span_separable_frac` — no tactic in the antichain shares a token with another tactic — because
that is the property §6's "either masked in full or kept intact" actually rests on, and the two
diverge for a reason that is entirely mechanical: BPE glues a trailing `;`, `)` or `⟩` onto a
tactic's last token, so the span ends one character inside it. Masking that token masks the tactic
in full and takes the `;` with it, which disturbs no other tactic.

Both are reported. The gate is on the pre-registered one.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Iterator, Mapping, Sequence

from scmd.common.schemas import K_MAX, LY
from scmd.tok.align import _field, align_spans, canonical_text, dep_occurrences, gold_labels
from scmd.tok.codec import CODEC
from scmd.tok.render import render_proof


@dataclass
class AlignStats:
    """Counts only. Nothing here holds a proof, so the pass is O(1) in memory over 182,250 blocks."""

    n_blocks: int = 0
    n_with_spans: int = 0
    n_spans: int = 0
    n_spans_exact: int = 0
    n_spans_separable: int = 0
    n_deps_total: int = 0
    n_occurrences: int = 0
    n_occurrences_full_name: int = 0
    n_ambiguous_atoms: int = 0
    n_deps_unwritten: int = 0
    n_render: int = 0
    n_canonicalised: int = 0
    n_over_kmax: int = 0
    n_render_exact: int = 0
    n_render_error: int = 0
    n_over_ly: dict[str, int] = field(default_factory=dict)
    n_tokens: dict[str, int] = field(default_factory=dict)
    n_proofs: int = 0
    span_kind_inexact: dict[str, int] = field(default_factory=dict)
    examples: list[dict[str, Any]] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        d = dict(self.__dict__)
        d["span_alignment_frac"] = _frac(self.n_spans_exact, self.n_spans)
        d["span_separable_frac"] = _frac(self.n_spans_separable, self.n_spans)
        d["render_exact_frac"] = _frac(self.n_render_exact, self.n_render)
        d["dep_written_full_frac"] = _frac(self.n_occurrences_full_name, self.n_occurrences)
        d["over_ly_frac"] = {k: _frac(v, self.n_proofs) for k, v in self.n_over_ly.items()}
        d["span_kind_inexact"] = dict(sorted(self.span_kind_inexact.items(),
                                             key=lambda kv: -kv[1])[:20])
        return d


def _frac(num: int, den: int) -> float:
    return round(num / den, 6) if den else 1.0


def iter_blocks(records_path: str | Path, *,
                with_ord: bool = False) -> Iterator[dict[str, Any]]:
    """Every block with `is_thm` AND a proof — the ELABORATOR's predicate, NOT `parsed_pairs`.

    An earlier edition of this docstring claimed `parsed_pairs`. The two predicates differ by
    14,024 `instance` declarations (+1 empty-keyword): `ConstantInfo.isThm` is true for an
    `instance` of a Prop-valued class, while `parsed_pairs` selects on the SOURCE keyword
    (`extract.py` `is_theorem` documents exactly this trap). `deps_v3` is written over
    `parsed_pairs` (`scmd/lean/corpus.py` `deps_one`), so every block this yields beyond that
    population reaches `build_examples` with NO deps record and ships as a zero-gold row whose
    proof still cites real premises — GAP-RUNS-009 (`reports/gaps/S17.json`), 7.22% of corpus_v2.
    THE REPAIR IS DECIDED (2026-08-07) AND IT DOES NOT TOUCH THIS FUNCTION: the EXTRACTION widens to
    this population rather than this population narrowing to the extraction — GAP-RUNS-009 option
    (d), the maintainer's call, so the 14,025 blocks keep their targets and gain a real `BASE`
    instead of being deleted from the corpus. `scmd.lean.extract.TARGET_POPULATIONS` is now the one
    definition of "which blocks are targets" and `deps_one`/`build_gold` select from it by name;
    `resolve-deps --population elaborator` writes `deps_v4`, and a rebuild against it produces
    corpus_v3 with a new `corpus_id` (via the already-folded `deps_sha` — no `build_config` key
    moves). `deps_v3` and corpus_v2 are never overwritten, and corpus_v3 is NOT adopted for R4:
    both arms trained on corpus_v2 and keep it.

    So this predicate stays exactly as written, and the invariant that must now hold is an
    IDENTITY rather than a difference — `test_the_two_consumers_agree_under_the_elaborator_population`
    asserts that this function and `target_blocks(..., "elaborator")` accept the same blocks. Change
    either side and that test goes red, which is what forces the gap to move with the code.

    `with_ord=True` additionally stamps each yielded block with `_decl_ord`, its index among ALL
    declarations in `records.jsonl`. It exists so a shard row can be joined back to the record it
    was built from EXACTLY: `decls.txt` is not unique (corpus_v5b carries 995 names over 3,100 rows,
    every one of them declared in more than one module), so a `{name: row}` map is wrong on this
    corpus and a list-valued one cannot say WHICH declaration a row came from. The predicate is
    untouched, so the two modes accept exactly the same blocks.
    """
    with Path(records_path).open("r", encoding="utf-8") as fh:
        if not with_ord:
            for line in fh:
                for d in (json.loads(line).get("decls") or ()):
                    if d.get("is_thm") and d.get("proof_source"):
                        yield d
            return
        ordinal = 0
        for line in fh:
            for d in (json.loads(line).get("decls") or ()):
                # The counter advances over EVERY declaration, not only the ones this predicate
                # accepts: the ordinal must key on the BYTES of `records.jsonl` (already folded
                # into `corpus_id` as `records_sha`) rather than on the predicate, which has moved
                # once already (GAP-RUNS-009) and would silently renumber every row if it moved
                # again. It is also the row index of `scmd.data.atlas`, which scans `decls`
                # unconditionally — so the two indices are the same integer by construction.
                if d.get("is_thm") and d.get("proof_source"):
                    yield dict(d, _decl_ord=ordinal)
                ordinal += 1


def declaration_positions(records_path: str | Path) -> dict[str, tuple[str, int]]:
    """`full_name -> (module, char_start)` over EVERY declaration, not just the parsed theorems.

    Streamed, because `records.jsonl` carries source text and is ~700 MB. Every declaration, because
    a dep is frequently a `def` or a `lemma` whose proof S2 could not pair — `iter_blocks` would
    skip exactly the premises the position filter has to place.

    A position is only meaningful inside its own module, so the module rides along: comparing
    `char_start` across files would order two declarations that were never in one scope.
    """
    out: dict[str, tuple[str, int]] = {}
    with Path(records_path).open("r", encoding="utf-8") as fh:
        for line in fh:
            for d in (json.loads(line).get("decls") or ()):
                if d.get("full_name") and d.get("char_start") is not None:
                    out[d["full_name"]] = (d.get("module") or "", int(d["char_start"]))
    return out


def load_deps(deps_path: str | Path) -> dict[str, tuple[str, ...]]:
    """`full_name -> deps`. ~110k distinct premises over 182k theorems; a dict is ~60 MB and fine."""
    out: dict[str, tuple[str, ...]] = {}
    with Path(deps_path).open("r", encoding="utf-8") as fh:
        for line in fh:
            rec = json.loads(line)
            for r in (rec.get("decls") or ()):
                out[r["full_name"]] = tuple(r.get("deps") or ())
    return out


def load_deps_by_module(deps_path: str | Path) -> dict[tuple[str, str], tuple[str, ...]]:
    """`(module, full_name) -> deps`: the key `load_deps` cannot have on a multi-environment corpus.

    corpus_v5's FLT half is thousands of leaf files, each elaborated in its own environment, and one
    public name is declared in several of them with different bodies. `deps_ilean_v5c.jsonl` has
    1,351 names over 5,409 declarations, 512 of them with differing deps. `load_deps` keys by name
    and the LAST record wins, so a row can be presented another declaration's premises. The
    2026-09-27 mini gate found the `Mathlib.Algebra.Group.Defs` row for `inv_eq_of_mul` holding
    GroupWithZero's BASE, so its proof spelled `left_inv_eq_right_inv` with no slot.

    One environment declares a name once, so `(module, full_name)` is exact. It is unique over the
    whole v5c deps file (847,361 keys) and over `canon_v9`'s blocks (703,970). A repeated key whose
    records disagree is REFUSED: it would mean the file itself is ambiguous, and neither record is
    better evidence than the other.
    """
    out: dict[tuple[str, str], tuple[str, ...]] = {}
    with Path(deps_path).open("r", encoding="utf-8") as fh:
        for line in fh:
            rec = json.loads(line)
            mod = rec.get("module") or ""
            for r in (rec.get("decls") or ()):
                key = (str(r.get("module") or mod), r["full_name"])
                deps = tuple(r.get("deps") or ())
                if key in out and out[key] != deps:
                    raise ValueError(f"{deps_path}: {key} has two deps records that disagree")
                out[key] = deps
    return out


def deps_union_by_name(by_module: Mapping[tuple[str, str], Sequence[str]]) -> dict[str, tuple[str, ...]]:
    """`full_name -> deps` for the NAME-level consumers (splits, novel premises, the atlas).

    A name declared once keeps its record exactly, order included. A name declared in several
    modules gets the union of their deps in first-seen order. That is the conservative reading for
    every name-level question asked of it: a premise counts as cited if ANY declaration of the
    name cites it. BASE is never built from this table; `build_examples` reads `by_module`.
    """
    out: dict[str, list[str]] = {}
    for (_mod, name), deps in by_module.items():
        cur = out.get(name)
        if cur is None:
            out[name] = list(deps)
        else:
            have = set(cur)
            cur.extend(d for d in deps if d not in have and not have.add(d))
    return {k: tuple(v) for k, v in out.items()}


def load_uncertain(deps_path: str | Path) -> dict[str, tuple[str, ...]]:
    """`full_name -> deps M1 resolved AMBIGUOUSLY and could not confirm`, for the rewrite filter.

    A sibling of `load_deps` rather than a change to it, and not a widening of its return type: the
    two are consumed by different layers. `load_deps` feeds `deps_by_decl` at TRAIN time, where the
    labels are already baked and uncertainty has nothing left to decide; this feeds
    `build_examples`' `uncertain_by_name` at BUILD time, which is the only place the decision is
    still open.

    The set is `ambiguous ∩ unconfirmed`, and the intersection is load-bearing. A row carries
    `ambiguous` and `unconfirmed`, never `confirmed` (`scmd.lean.deps.DepResolution.as_dict`), so
    the "ambiguous minus confirmed" spelling subtracts a key that does not exist and hands the rule
    every ambiguous resolution instead of the unsettled ones.

    RETURNS AN EMPTY DICT FOR AN EXTRACTION THAT PREDATES THE FIELD, and that is indistinguishable
    here from an extraction where nothing was uncertain — which is why `build_examples` records
    whether the artifact offered the field at all rather than inferring it from the count.
    """
    out: dict[str, tuple[str, ...]] = {}
    with Path(deps_path).open("r", encoding="utf-8") as fh:
        for line in fh:
            rec = json.loads(line)
            for r in (rec.get("decls") or ()):
                amb, unc = r.get("ambiguous"), r.get("unconfirmed")
                if not amb or not unc:
                    continue
                both = frozenset(amb) & frozenset(unc)
                if both:
                    out[r["full_name"]] = tuple(sorted(both))
    return out


def load_resolved_refs(path: str | Path) -> dict[tuple[str, str], dict[tuple[int, int], str]]:
    """`(module, full_name) -> {(start, end): const}` from `scmd.lean.ilean`'s `occurrences.jsonl`.

    Keyed by MODULE too, and never joined across modules by name: a name is unique within one
    module's environment and not across the corpus (995 v5b names are declared twice)."""
    out: dict[tuple[str, str], dict[tuple[int, int], str]] = {}
    with Path(path).open("r", encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            out[(r["mod"], r["n"])] = {(int(a), int(b)): c for a, b, c in r["refs"]}
    return out


def load_resolved_ref_flags(path: str | Path) -> dict[tuple[str, str], dict[tuple[int, int], str]]:
    """`(module, full_name) -> {(start, end): "cont" | "label"}` for the proof references the deps
    rule excludes by position (`scmd.data.ilean_deps.decl_deps`: `proof_cont`, a piece after a `.`;
    `proof_label`, a case label). Only flagged references are stored. The build reads it to CLASSIFY
    a reference that is not a dep (`scmd.tok.align.DepAlignment.resolved_not_in_deps_by_class`),
    never to decide a pointer: `load_resolved_refs` is unchanged, so no label moves."""
    out: dict[tuple[str, str], dict[tuple[int, int], str]] = {}
    with Path(path).open("r", encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            refs = r["refs"]
            flags: dict[tuple[int, int], str] = {}
            for cls, key in (("label", "proof_label"), ("cont", "proof_cont")):
                for i in r.get(key) or ():
                    a, b, _c = refs[i]
                    flags[(int(a), int(b))] = cls
            if flags:
                out[(r["mod"], r["n"])] = flags
    return out


def load_target_refs(path: str | Path) -> dict[tuple[str, str], list[tuple[int, int, str]]]:
    """`(module, full_name) -> [(start, end, const)]` in TARGET-text coordinates, from the same
    `occurrences.jsonl` — the statement references `ilean_occurrences.py` carried through
    `from_source_with_map`, MINUS the non-first pieces (`target_cont`: field notation after a `.`).
    corpus_v5c's target pointers (ruling 2, 2026-09-26)."""
    out: dict[tuple[str, str], list[tuple[int, int, str]]] = {}
    with Path(path).open("r", encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            skip = set(r.get("target_cont") or ())
            out[(r["mod"], r["n"])] = [(int(a), int(b), c) for i, (a, b, c)
                                       in enumerate(r.get("target_refs") or ()) if i not in skip]
    return out


def deps_premise_prefixes(deps_path: str | Path, *, probe: int = 4096) -> set[tuple[str, ...]]:
    """The premise boundaries a `deps.jsonl` says it was resolved under (its records' stamps).

    Empty for an artifact that predates the stamp (every deps file before 2026-09-25), which is
    NOT evidence of the right boundary — only a stamp is. More than one element means the file was
    assembled from runs under different boundaries, which is the canon_v9 defect in its general
    form. Reads the head only, like `deps_carry_uncertainty`: the stamp is a property of the run.
    """
    out: set[tuple[str, ...]] = set()
    seen = 0
    with Path(deps_path).open("r", encoding="utf-8") as fh:
        for line in fh:
            rec = json.loads(line)
            if "premise_prefixes" in rec:
                out.add(tuple(sorted(rec["premise_prefixes"])))
            seen += 1
            if seen >= probe:
                break
    return out


def deps_carry_uncertainty(deps_path: str | Path, *, probe: int = 4096) -> bool:
    """Does this `deps.jsonl` emit the `ambiguous`/`unconfirmed` NAME lists at all?

    Separate from `load_uncertain` because "no row was uncertain" and "this artifact cannot say"
    are different facts that produce the same empty dict, and only the second one means a build is
    shipping rewrites the oracle would have refused. Reads the head of the file — the fields are a
    property of the emitting code, not of the module — so it costs nothing on a 100 MB artifact.
    """
    seen = 0
    with Path(deps_path).open("r", encoding="utf-8") as fh:
        for line in fh:
            rec = json.loads(line)
            for r in (rec.get("decls") or ()):
                if "ambiguous" in r and "unconfirmed" in r:
                    return True
                seen += 1
                if seen >= probe:
                    return False
    return False


def proof_offset(decl: dict[str, Any]) -> int:
    """Where `proof_source` starts in the file the spans were resolved against.

    S2 stores span offsets file-absolute and the proof as text, with no offset of its own. The
    proof is the declaration's tail, so `char_end - len(proof_source)` locates it — verified for
    every block by `test_the_proof_is_located_by_its_own_length`, and asserted per declaration here
    by the span check itself: a wrong offset places spans outside the text and raises.
    """
    return int(decl["char_end"]) - len(decl["proof_source"])


def antichain(spans: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The maximal antichain of raw span records, deduplicated. `outermost()` on dicts.

    Reimplemented on dicts rather than re-hydrating `TacticSpan`: 182,250 blocks x ~10 spans is
    1.8M dataclass constructions to read two integers each. The semantics are M1's and the test
    asserts the two agree on every committed fixture.
    """
    items = [(int(s["char_start"]), int(s["char_end"]), s) for s in spans]
    kept: list[dict[str, Any]] = []
    seen: set[tuple[int, int]] = set()
    for a, b, s in sorted(items, key=lambda t: (t[0], -t[1])):
        if any(c <= a and b <= d and (c, d) != (a, b) for c, d, _ in items):
            continue
        if (a, b) in seen:
            continue
        seen.add((a, b))
        kept.append(s)
    return kept


def run(records_path: str | Path, deps_path: str | Path, tokenizers: dict[str, Any], *,
        limit: int = 0, ly: int = LY, k_max: int = K_MAX,
        on_progress: Callable[[str], None] | None = None,
        pointer_rules: str = "v1",
        keep_names: frozenset[str] | None = None,
        resolved_refs: Mapping[tuple[str, str], Mapping[tuple[int, int], str]] | None = None,
        ) -> AlignStats:
    """One pass. `tokenizers` maps artifact key -> tokenizer; the alignment uses the first.

    `pointer_rules` is `scmd.tok.align.POINTER_RULES`' choice, so `render_exact_frac` can be
    re-measured under the rules a corpus is built with (v2 at corpus_v5c); `keep_names` restricts
    the pass to a keep list, as `build --only-names` does. Both default to the S5 pass as it was."""
    deps_by_name = load_deps(deps_path)
    if on_progress:
        on_progress(f"deps table: {len(deps_by_name)} declarations")
    keys = list(tokenizers)
    primary = tokenizers[keys[0]]
    st = AlignStats()
    st.n_over_ly = {k: 0 for k in keys}
    st.n_tokens = {k: 0 for k in keys}

    for decl in iter_blocks(records_path):
        if keep_names is not None and decl["full_name"] not in keep_names:
            continue
        proof = decl["proof_source"]
        st.n_blocks += 1
        try:
            CODEC.check(proof)
        except Exception:
            st.n_render_error += 1
            continue
        base = proof_offset(decl)

        spans = decl.get("spans") or ()
        if spans:
            st.n_with_spans += 1
            al = align_spans(proof, antichain(list(spans)), primary, base_offset=base)
            st.n_spans += al.n
            st.n_spans_exact += al.n_exact
            st.n_spans_separable += al.n_separable
            for s in al.inexact:
                after = proof[s.char_end:s.char_end + 1]
                st.span_kind_inexact[f"{s.kind or '?'} + {after!r}"] = \
                    st.span_kind_inexact.get(f"{s.kind or '?'} + {after!r}", 0) + 1

        deps = deps_by_name.get(decl["full_name"], ())
        st.n_deps_total += len(deps)
        if len(deps) > k_max:
            # More premises than BASE has slots. §5.3 has no id for slot 64, so there is no label
            # sequence to render and this is not a rendering failure — it is the `|deps| > K` policy
            # S6 pins, surfaced here as a count rather than absorbed into a denominator. S3 measured
            # K=64 coverage at 0.99985, and this rate is that number's other side.
            st.n_over_kmax += 1
            deps = ()
        if deps:
            # The declaration's own `usedConstants` where spans carry it, `None` for a spanless
            # block — byte-for-byte the convention of `scmd.data.build`, so what this pass measures
            # is the filter the corpus is actually built with (the [S15] configuration-difference
            # clause; before it, this path measured a strictly weaker one).
            used = ({c for sp in spans for c in (_field(sp, "used_constants", ()) or ())}
                    if spans else None)
            da = dep_occurrences(proof, deps, used_constants=used,
                                 stmt_source=decl.get("stmt_source") or "",
                                 pointer_rules=pointer_rules,
                                 resolved_refs=(resolved_refs.get(
                                     (decl.get("module") or "", decl["full_name"]), {})
                                     if resolved_refs is not None else None))
            st.n_occurrences += len(da.occurrences)
            st.n_occurrences_full_name += da.n_full
            st.n_ambiguous_atoms += len(da.ambiguous)
            st.n_deps_unwritten += len(da.unwritten)
            slots = {d: i for i, d in enumerate(deps)}
            base_names = list(deps)          # §5.3: a slot renders its RESOLVED full name
            st.n_render += 1
            try:
                canon = canonical_text(proof, da.occurrences, base_names, slots)
                st.n_canonicalised += canon != proof
                ids = gold_labels(proof, da.occurrences, slots, primary, primary.vocab_size,
                                  base_names=base_names)
                # `k_max` passed through: `render_proof` defaults to the frozen K_MAX = 64 and refuses
                # a pointer past it, so at a wide geometry (v5b's k_max = 208) every row with more
                # than 64 premises read as a render ERROR — found 2026-09-25 measuring v5c.
                if render_proof(ids, base_names, primary.vocab_size, tokenizer=primary,
                                k_max=k_max) == canon:
                    st.n_render_exact += 1
                elif len(st.examples) < 20:
                    st.examples.append({"name": decl["full_name"], "why": "render mismatch",
                                        "proof": proof[:200]})
            except Exception as exc:
                st.n_render_error += 1
                if len(st.examples) < 20:
                    st.examples.append({"name": decl["full_name"], "why": f"{type(exc).__name__}",
                                        "detail": str(exc)[:200]})

        st.n_proofs += 1
        for k, tok in tokenizers.items():
            n = len(tok.encode(proof))
            st.n_tokens[k] += n
            st.n_over_ly[k] += n > ly

        if on_progress and st.n_blocks % 20000 == 0:
            on_progress(f"{st.n_blocks} blocks")
        if limit and st.n_blocks >= limit:
            break
    return st


def measurements(st: AlignStats, gate: dict[str, Any], *, host: str = "",
                 ly: int = LY, k_max: int = K_MAX) -> list[dict[str, Any]]:
    """The four S5 keys `gates.toml` pre-registers, plus what explains them."""
    d = st.as_dict()
    on = f" [{host}]" if host else ""

    def row(key, measured, target, tol, source, ok=None):
        return {"key": key, "measured": measured, "target": target, "tol": tol, "source": source,
                "verdict": "pass" if (ok is None or ok) else "fail"}

    align_min = float(gate["span_alignment_frac_min"])
    render_want = float(gate["render_exact_frac"])
    ly_max = float(gate["ms16k_over_ly_frac_max"])
    over16 = d["over_ly_frac"].get("ms16k", 0.0)
    return [
        row("tok.span_alignment_frac", d["span_alignment_frac"], align_min, ">=",
            f"{st.n_spans} outermost tactic spans over {st.n_with_spans} proofs{on}; both ends on "
            "token boundaries, a leading Metaspace counted as the boundary it is",
            d["span_alignment_frac"] >= align_min),
        row("tok.span_separable_frac", d["span_separable_frac"],
            float(gate.get("span_separable_frac_min", 1.0)), ">=",
            "no tactic in the antichain shares a token with another tactic — the property §6's "
            "'masked in full or kept intact' rests on. Where it and the row above differ, the "
            "cause is a trailing `;`, `)` or `⟩` glued to the tactic's last token — which S5's "
            "pre-tokenizer now isolates, at 3.40% of the token budget",
            d["span_separable_frac"] >= float(gate.get("span_separable_frac_min", 1.0))),
        row("tok.render_exact_frac", d["render_exact_frac"], render_want, ">=",
            f"{st.n_render} proofs with >=1 premise{on}: gold pointer labels, rendered, compared "
            f"to the source byte for byte. {st.n_render_error} error(s)",
            d["render_exact_frac"] >= render_want and st.n_render_error == 0),
        row("tok.ms16k_over_ly_frac", over16, ly_max, "<=",
            f"proofs longer than Ly={ly} tokens at 16k, over {st.n_proofs}. Above this, R6 says Ly "
            "is re-derived for the pilot rather than the tail silently dropped",
            over16 <= ly_max),
        row("tok.ms32k_over_ly_frac", d["over_ly_frac"].get("ms32k", 0.0), "—", "report-only",
            f"the same tail at 32k, for the §5.2 budget table"),
        row("tok.dep_written_full_frac", d["dep_written_full_frac"], "—", "report-only",
            f"{st.n_occurrences} premise occurrences{on}: how often the source writes the RESOLVED "
            "full name rather than a namespace-abbreviated form. §5.3 presents BASE slots by full "
            "name, so this is the size of S6's choice between emitting the written form and the "
            "resolved one"),
        row("tok.canonicalised_proof_frac", _frac(st.n_canonicalised, st.n_render), "—",
            "report-only",
            "proofs whose text the canonicalisation changes. §5.3 gives a premise one slot serving "
            "every occurrence, so a pointer renders one string and an abbreviated occurrence must "
            "be expanded to the resolved name. Fully-qualified names always resolve in TERM "
            "position — and `tok.repl_clean_canonical_frac` measures where that is not enough: "
            "expanding a case-alternative label breaks the proof (GAP-M4-001)"),
        row("tok.over_kmax_frac", _frac(st.n_over_kmax, st.n_blocks), "—", "report-only",
            f"theorems with more than K_MAX={k_max} premises, so no pointer label exists for the "
            f"tail: {st.n_over_kmax} of {st.n_blocks}. The other side of S3's K=64 coverage 0.99985, "
            "and the `|deps| > K` policy S6 has to pin. Excluded from the render population — a "
            "sequence that cannot be built is not a sequence that renders wrong"),
        row("tok.dep_ambiguous_atoms", st.n_ambiguous_atoms, "—", "report-only",
            "written atoms matching two or more of this theorem's own deps. Not resolved here: "
            "which atom named which premise is M1's judgement against the real environment, and a "
            "second resolver could disagree with the first"),
        row("tok.dep_unwritten", st.n_deps_unwritten, "—", "report-only",
            f"deps named by no atom in the proof, of {st.n_deps_total} total. Expected non-zero — "
            "canonicalisation adds premises to a `simp only [...]` list and `usedConstants` can "
            "confirm a dep the lexer never saw as an identifier"),
        row("tok.mean_proof_tokens_ms16k", round(st.n_tokens.get("ms16k", 0) / st.n_proofs, 3)
            if st.n_proofs else 0.0, "—", "report-only",
            "against §3.2's 39.197 under the legacy tokenizer"),
    ]
