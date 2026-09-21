"""Which extraction, deps and bank artifacts a SHARD was built from — resolved by content, never
by position.

WHY THIS MODULE EXISTS
──────────────────────
`scmd.data.cli._corpus_inputs` resolved the corpus's two inputs through `ARTIFACT_DIRS`, which
carries exactly ONE `extract`/`deps` pair and no shard-aware route. On a host that has built more
than one corpus that is not a default, it is a wrong answer with an exit code of zero:

    _corpus_inputs(Namespace(host='node1', records='', deps=''))
      -> /data/scmd/corpus/extract_v2/records.jsonl      <- corpus_v2's
      -> /data/scmd/corpus/deps_v3/deps.jsonl            <- corpus_v2's
    corpus_v3's manifest expects  records_sha d3cacad4…  deps_sha aaf41026…

`doc/corpus-review-2026-08-19.md` §6 measured that live and §8 found the same defect in five shipped
`tools/measure/` instruments, which read corpus_v2's extraction under a `--shard corpus_v3`, exit 0,
with the error invisible in the headline figures. It is action A1/A11.

THE FIX IS NOT AN `ARTIFACT_DIRS` BUMP, and that is the design decision worth stating. Re-pointing
the constant would silently move every empty-string caller — ten of them across M2, M5 and M7 — to a
different corpus, which is the same failure with a different sign. Instead the SHARD names its own
inputs by sha256 (corpus_v3's manifest already carries `records_sha`/`deps_sha`/`hyp_bank_sha`), and
this module hashes the candidates and picks the match. With no shard named, behaviour is exactly
what it was, so nothing existing changes.

WHERE THIS CODE CAME FROM. `tools/measure/example_quality.py` already implemented this resolution
and is the calibrated precedent — it is the one instrument that reports
`sha-matched d3cacad4e51ada7f` rather than a guess. Lifting it into M2 rather than copying it a
sixth time is WR-21's rule (`test_no_versioned_artifact_dir_is_written_twice_in_the_source`), and
that instrument now imports from here.

WHAT IT REFUSES, AND WHY REFUSING BEATS DEFAULTING. A shard that records a sha and matches no
candidate is a hard error. A shard that records NO sha (corpus_v1 and corpus_v2 predate the field)
resolves only when exactly one candidate exists, and otherwise refuses and names them: on this host
the first candidate by any natural ordering is corpus_v3's sweep directory, so a positional default
would read v3's artifacts under `--shard corpus_v2`. There is no ordering that is right, which is
why there is no ordering.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Final

#: The corpus_v3 sweep writes its two inputs under ONE directory rather than a versioned pair, so
#: they are `<sweep>/extract` and `<sweep>/deps`. That name is not a versioned artifact dir and
#: deliberately does not go in `ARTIFACT_DIRS`; the versioned ones are imported from
#: `scmd.lean.corpus`, which owns them.
V3_SWEEP_DIR: Final[str] = "v3d"

#: Manifest field per input kind. `hyp_bank` has carried its sha since corpus_v2; the other two
#: arrived with corpus_v3, which is why a v2 shard resolves by uniqueness rather than by content.
MANIFEST_SHA_KEY: Final[dict[str, str]] = {
    "records": "records_sha",
    "deps": "deps_sha",
    "hyp_bank": "hyp_bank_sha",
}


class InputResolutionError(SystemExit):
    """Raised rather than returned: every caller's correct response is to stop."""


@dataclass(frozen=True)
class CorpusInputs:
    """The three artifacts, each with the string that says HOW it was chosen.

    `provenance` is carried rather than discarded because "sha-matched aaf41026" and "sole candidate
    on this host, shard records no sha" are very different warrants for the same path, and an
    instrument that prints its figures without saying which one it had is the defect this module
    exists to remove.
    """

    records: Path
    deps: Path
    hyp_bank: Path | None
    provenance: dict[str, str]

    def verified(self) -> bool:
        """True when every present input was chosen by CONTENT, not by being the only one there."""
        return all(v.startswith("sha-matched") or v.startswith("explicit")
                   for v in self.provenance.values())


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def candidates(corpus_root: Path, kind: str) -> list[Path]:
    """Every artifact on this host that could plausibly be a shard's input of this kind.

    Order is irrelevant to correctness — selection is by sha256 and there is no positional
    fallback — but the sweep's is listed first because it is the only one a current build uses.
    """
    from scmd.lean.corpus import ARTIFACT_DIRS

    if kind == "records":
        return [corpus_root / V3_SWEEP_DIR / "extract" / "records.jsonl",
                corpus_root / ARTIFACT_DIRS["extract"] / "records.jsonl"]
    if kind == "deps":
        out = [corpus_root / V3_SWEEP_DIR / "deps" / "deps.jsonl",
               corpus_root / ARTIFACT_DIRS["deps"] / "deps.jsonl"]
        superseded = ARTIFACT_DIRS.get("deps-superseded")
        if superseded:
            out.append(corpus_root / superseded / "deps.jsonl")
        return out
    if kind == "hyp_bank":
        return [corpus_root / V3_SWEEP_DIR / "hypo" / "hypo.jsonl",
                corpus_root / ARTIFACT_DIRS["hypo"] / "hypo.jsonl"]
    raise ValueError(f"unknown input kind {kind!r}")


def resolve_by_sha(want: str | None, cands: list[Path], what: str) -> tuple[Path, str]:
    """Pick the candidate whose sha256 is `want`, or refuse. Never falls back to a position."""
    present = [c for c in cands if c.is_file()]
    if not present:
        raise InputResolutionError(
            f"no {what} candidate exists on this host; looked at: "
            + ", ".join(str(c) for c in cands))
    if want:
        for c in present:
            if sha256_file(c) == want:
                return c, f"sha-matched {want[:16]} at {c}"
        raise InputResolutionError(
            f"REFUSED: no {what} candidate matches the shard's recorded sha {want[:16]}.\n"
            "  Candidates hashed: "
            + ", ".join(f"{c} -> {sha256_file(c)[:16]}" for c in present)
            + "\n  This is the defect doc/corpus-review-2026-08-19.md §6 measured: the training "
              "path resolving corpus_v2's artifacts for a corpus_v3 shard, exit 0, with the whole "
              "premise universe and distractor pool built from the wrong corpus. Pass the input "
              "explicitly if you mean it.")
    if len(present) == 1:
        return present[0], (f"UNVERIFIED: shard records no sha for {what}; {present[0]} is the "
                            "only candidate on this host")
    raise InputResolutionError(
        f"REFUSED: this shard records no sha for {what}, and {len(present)} candidates exist — so "
        "there is nothing to resolve by content and a default would be a guess.\n"
        "  Candidates: " + ", ".join(str(c) for c in present)
        + "\n  corpus_v1 and corpus_v2 predate the manifest field; corpus_v2's inputs are "
          "extract_v2/records.jsonl and deps_v3/deps.jsonl. Pass them explicitly.")


def shard_input_shas(shard_dir: Path) -> dict[str, str | None]:
    """The three shas a shard's manifest records, `None` where the field predates the shard."""
    import json

    extra = (json.loads((shard_dir / "manifest.json").read_text()).get("extra") or {})
    return {k: extra.get(key) for k, key in MANIFEST_SHA_KEY.items()}


def resolve_corpus_inputs(corpus_root: Path | str, *, shard_dir: Path | None = None,
                          records: Path | str = "", deps: Path | str = "",
                          hyp_bank: Path | str = "",
                          want_hyp_bank: bool = False,
                          missing_sha: str = "refuse") -> CorpusInputs:
    """`(records, deps, hyp_bank)` for a shard, resolved by content where the shard can say.

    An EXPLICIT path always wins and is never hashed — the caller has stated what it means, which is
    exactly the escape hatch a refusal needs. With no `shard_dir` the versioned-directory default
    applies unchanged, so every existing empty-string caller keeps its current behaviour and this
    module is inert until something opts in.

    `missing_sha` decides what happens for a kind THIS shard records no digest for, and the two
    callers genuinely want different answers:

      * `"refuse"` — an INSTRUMENT asked to measure a named shard. Guessing is the whole defect
        (`doc/corpus-review-2026-08-19.md` §8: five instruments read corpus_v2's extraction under a
        corpus_v3 `--shard`, exit 0), so it refuses and names the candidates.
      * `"versioned"` — the RUN path, where the pre-A1 behaviour for a pre-contract shard was a
        documented `corpus_inputs: "unrecorded"` state and NOT an error. corpus_v2 records only
        `hyp_bank_sha`, so refusing here would turn a corpus that trains today into a crash on
        resume. The versioned default is taken and the provenance says so, which keeps
        `CorpusInputs.verified()` false — the caller can still tell the difference.

    Note the granularity: it is per KIND, not per shard. corpus_v2 resolves `hyp_bank` by sha and
    the other two by default, and the provenance dict records exactly that mix.
    """
    if missing_sha not in ("refuse", "versioned"):
        raise ValueError(f"missing_sha must be 'refuse' or 'versioned', got {missing_sha!r}")
    root = Path(corpus_root)
    shas = shard_input_shas(shard_dir) if shard_dir is not None else dict.fromkeys(MANIFEST_SHA_KEY)
    given = {"records": records, "deps": deps, "hyp_bank": hyp_bank}
    out: dict[str, Path | None] = {}
    prov: dict[str, str] = {}
    for kind in ("records", "deps", "hyp_bank"):
        if kind == "hyp_bank" and not (want_hyp_bank or given[kind]):
            out[kind] = None
            continue
        if given[kind]:
            p = Path(given[kind])
            if not p.is_file():
                raise InputResolutionError(f"missing input: {p}")
            out[kind], prov[kind] = p, f"explicit {p}"
            continue
        if shard_dir is None:
            from scmd.lean.corpus import ARTIFACT_DIRS

            leaf = {"records": (ARTIFACT_DIRS["extract"], "records.jsonl"),
                    "deps": (ARTIFACT_DIRS["deps"], "deps.jsonl"),
                    "hyp_bank": (ARTIFACT_DIRS["hypo"], "hypo.jsonl")}[kind]
            p = root / leaf[0] / leaf[1]
            if not p.is_file():
                raise InputResolutionError(f"missing input: {p}")
            out[kind], prov[kind] = p, f"versioned default {p} (no shard named)"
            continue
        if shas[kind] is None and missing_sha == "versioned":
            from scmd.lean.corpus import ARTIFACT_DIRS

            leaf = {"records": (ARTIFACT_DIRS["extract"], "records.jsonl"),
                    "deps": (ARTIFACT_DIRS["deps"], "deps.jsonl"),
                    "hyp_bank": (ARTIFACT_DIRS["hypo"], "hypo.jsonl")}[kind]
            p = root / leaf[0] / leaf[1]
            if not p.is_file():
                raise InputResolutionError(f"missing input: {p}")
            out[kind] = p
            prov[kind] = (f"UNVERIFIED: shard records no sha for {kind}; versioned default {p}")
            continue
        out[kind], prov[kind] = resolve_by_sha(shas[kind], candidates(root, kind), kind)
    return CorpusInputs(records=out["records"], deps=out["deps"],  # type: ignore[arg-type]
                        hyp_bank=out["hyp_bank"], provenance=prov)


def check_shard_inputs(corpus_root: Path | str, shard_dir: Path) -> dict[str, Any]:
    """Re-hash a shard's three inputs against its manifest. The PREFLIGHT half (action A2).

    `cmd_corpus_preflight` checked `ambient_version` and hashed nothing, so the refusal that would
    fire at step 1 of a multi-day run was not the one the preflight checked. Returns a row per
    input; raises `InputResolutionError` on the first that cannot be resolved, which is the point:
    it costs a second instead of a launch.
    """
    inputs = resolve_corpus_inputs(corpus_root, shard_dir=shard_dir, want_hyp_bank=True,
                                   missing_sha="versioned")
    return {"shard": shard_dir.name, "provenance": inputs.provenance,
            "verified": inputs.verified(),
            "records": str(inputs.records), "deps": str(inputs.deps),
            "hyp_bank": str(inputs.hyp_bank) if inputs.hyp_bank else None}


# ══ the BM25 hard-negative cache ═════════════════════════════════════════════════════════════════
# Its own section because the defect it closes is not the one above. The extraction/deps/bank three
# were resolved to the WRONG artifact; this one was resolved to NO artifact, by a caller that simply
# did not ask for it, and nothing anywhere said so.

#: `assemble`'s cache of each target's top-`K_MAX` BM25 non-dependencies (S7 / `scmd.data.bm25`).
HARD_NEGATIVES_FILE: Final[str] = "hard_negatives.json"

#: WHICH SHARD THE UNSCOPED `hard_negatives.json` WAS BUILT AGAINST. Named rather than assumed: the
#: file carries `key.n_docs` but not the shard, and every reader of it before 2026-09-07 simply took
#: whatever was there. Asking for this shard's cache returns the historical path, so corpus_v2 runs
#: read exactly the bytes they always have.
LEGACY_HARD_NEGATIVES_SHARD: Final[str] = "corpus_v2"


def hard_negatives_path(data_root: Path | str, *, shard: str = "") -> Path:
    """Where the cache lives. One definition, for the reason `ARTIFACT_DIRS` is one.

    `shard` SCOPES IT, AND THE UNSCOPED NAME STAYS corpus_v2's. A hard-negative list is a function
    of a PREMISE UNIVERSE, so one file cannot serve two corpora — measured 2026-09-07, the committed
    cache covers 100.0000% of corpus_v2's targets and 74.92% of corpus_v3's, because corpus_v3 has
    64,536 targets corpus_v2 never had. Giving corpus_v3 its own file is what lets both be right.

    The bare `hard_negatives.json` is NOT renamed and that is deliberate: it is 395 MB of committed
    provenance that `tools/fixtures.py` and `tools/measure/slot_closure.py` read by name, and the
    finished R4 arms trained against it. A successor is an ADDITION.
    """
    from scmd.data.cli import measure_dir  # local: M2 CLI owns the measurement directory names

    d = measure_dir("assemble", data_root)
    if not shard or shard == LEGACY_HARD_NEGATIVES_SHARD:
        return d / HARD_NEGATIVES_FILE
    return d / f"hard_negatives-{shard}.json"


def load_hard_negatives(data_root: Path | str, *,
                        shard: str = "") -> tuple[dict[str, list[str]], str]:
    """`(lists, provenance)` — the BM25 hard-negative lists, or `({}, why)` if there are none.

    WHY THIS FUNCTION EXISTS, AND IT IS NOT A REFACTOR. `scmd.train.run.ShardSource.from_host`
    constructed `ScmdDataset` WITHOUT `hard_by_decl`, so `self.hard_by_decl` defaulted to `{}` and
    every training run drew `hard=()` for every example. `draw` then finds the `retrieval_hard`
    tier unable to supply and redistributes its share hardest-first over the tiers that can —
    working exactly as designed, and silently. Measured on node1 over 3,000 corpus_v2 targets at
    the curriculum endpoint, where §7.1 pre-registers `[random 0.10, sibling 0.25,
    retrieval_hard 0.65]`:

        cmd_assemble  (hard passed)   random 0.1003  sibling 0.2431  retrieval_hard 0.6566
        training loop (hard EMPTY)    random 0.2100  sibling 0.7900  retrieval_hard 0.0000

    `[S8b]`'s `tier_mix_end` / `tier_mix_maxdev` rows PASS because `cmd_assemble` computes them and
    `cmd_assemble` passes the cache. The gate measured a path the run did not take — the
    `SyntheticSource` lesson at a different seam, and the reason `CLAUDE.md` says one test must
    cross the seam with the real source.

    ABSENCE IS TOLERATED AND RECORDED, NEVER SILENT. Exactly one cache exists on node1
    (`assemble_v1/`, 395 MB, 192,827 lists of 64, built against corpus_v2), so a corpus_v3 or v4 run
    has none and refusing here would block a build this repair is meant to enable. The provenance
    string travels into the run's identity instead, so "trained without hard negatives" is a fact
    the record carries rather than one an audit has to rediscover. Turning it into a REFUSAL is a
    pre-registration act and belongs in a stage block, not here.

    Costs 1.2 s and 1.47 GB RSS measured on node1 — affordable in a training process, which is why
    the omission was never noticed as a performance win either.
    """
    import json

    # SHARD-SCOPED FIRST, THEN THE LEGACY FILE, AND THE FALLBACK SAYS SO IN THE PROVENANCE.
    # Falling back is what keeps a corpus_v3 or v4 run possible at all — the paragraph above is
    # about exactly that — but it is no longer silent, because the fallback is the case where the
    # cache and the corpus disagree and the run needs to be able to say which it got.
    p = hard_negatives_path(data_root, shard=shard)
    fell_back = ""
    if shard and not p.is_file():
        legacy = hard_negatives_path(data_root)
        if legacy.is_file():
            fell_back = (f" FALLBACK: no {p.name} for shard {shard!r}, so this is "
                         f"{LEGACY_HARD_NEGATIVES_SHARD}'s cache. A hard-negative list is a "
                         "function of a premise universe; read against another corpus it covers "
                         "only the targets the two share, and `retrieval_hard`'s pre-registered "
                         "share is redistributed on the rest.")
            p = legacy
    if not p.is_file():
        return {}, (f"ABSENT: no {p}. The retrieval_hard tier will draw nothing and its "
                    "pre-registered share is redistributed over sibling and random.")
    lists = json.loads(p.read_text(encoding="utf-8")).get("lists", {}) or {}
    if not lists:
        return {}, f"EMPTY: {p} carries no `lists` key"
    return lists, f"{len(lists)} lists from {p} (sha {sha256_file(p)[:16]}){fell_back}"
