"""`python -m scmd.data.cli` — the corpus build and the figures S6 and S7 gate on.

    python -m scmd.data.cli f2-gate        # premise.under_lp_frac: does `name : type` fit Lp=32?
    python -m scmd.data.cli build          # S6: records + deps -> shards, splits, every S6 gate
    python -m scmd.data.cli bm25           # S7: the k1/b sweep and the discriminability gap
    python -m scmd.data.cli nearmiss       # S7: the three-sidedly verified near-miss bank

Every pass reads S2's `records.jsonl` and S3's `deps.jsonl`. All but `nearmiss` spawn no Lean:
their questions are about text two earlier passes already wrote down. `nearmiss` is the exception
and cannot be otherwise — "not provably equal to the original" is a question only an elaborator
answers — so it asks `scmd.lean.pool` for sessions and remains the only M2 pass with a `lean` tier.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path
from typing import Any, Callable, Final, Mapping, Sequence

from scmd.common.paths import load_host_config, repo_root, source_exclusions
from scmd.common.schemas import CURRICULUM_END, K_MAX, LP

#: Where M2's measurement passes write, under `$data_root/`. One definition — the WR-21 lesson.
DATA_SUBDIR = "data"
F2_DIR = "f2_v1"
BM25_DIR = "bm25_v1"
NEARMISS_DIR = "nearmiss_v1"
#: the build writes under `$data_root/shards/`, not `$data_root/data/` — it is an artifact, not a
#: measurement pass. `data-path` resolves both so the Makefile spells neither.
ASSEMBLE_DIR = "assemble_v1"
HYP_DIR = "hyp_v1"
GOLDHYP_DIR = "goldhyp_v1"
S25_DIR = "s25_v1"
#: The v2-input rebuild with the sixth array ([S25]) — a SIBLING of corpus_v2, which is never
#: written to (its manifest sha is attested in S8b's report and pinned by checkpoints).
V2S_DIR = "corpus_v2s"
#: GAP-RUNS-016's per-tier re-encode: the MAIN tier's ms32k sibling of corpus_v2, also never
#: written in place. First built 2026-08-16: 193,249 examples, corpus_id 37a4dffa1fb8eb4e.
V2_MS32K_DIR = "corpus_v2_ms32k"
#: S30's signature-channel siblings of corpus_v2 — same examples, ms16ks vocabulary, the sig
#: suffix rendered into every gold slot (`--sig tele` / `--sig d8`). Never written in place.
V2_MS16KS_TELE_DIR = "corpus_v2_ms16ks_tele"
V2_MS16KS_D8_DIR = "corpus_v2_ms16ks_d8"
#: [S33]'s content-depth siblings. Two RENDERINGS of one walk plus the matched broken control:
#: `cdepth` spells every constant it reaches, `cdepthground` writes `*` for anything outside the
#: frozen top-256 splice, and `cdepthrand` redraws the constants from the declaration's own pool.
#: The screen chooses between the first two before either takes a 100-epoch slot.
V2_MS16KS_CDEPTH_DIR = "corpus_v2_ms16ks_cdepth"
V2_MS16KS_CDEPTHGROUND_DIR = "corpus_v2_ms16ks_cdepthground"
V2_MS16KS_CDEPTHRAND_DIR = "corpus_v2_ms16ks_cdepthrand"
#: shard keys `data-path` answers, beyond the `MEASURE_DIRS` passes
SHARD_KEYS = ("shards", "shards_v2s", "shards_v2_ms32k", "shards_v2_ms16ks_tele",
              "shards_v2_ms16ks_d8", "shards_v2_ms16ks_cdepth",
              "shards_v2_ms16ks_cdepthground", "shards_v2_ms16ks_cdepthrand")
MEASURE_DIRS = {"f2": F2_DIR, "bm25": BM25_DIR, "nearmiss": NEARMISS_DIR,
                "assemble": ASSEMBLE_DIR, "hyp": HYP_DIR, "goldhyp": GOLDHYP_DIR,
                "s25": S25_DIR}


def measure_dir(key: str, data_root: str | Path) -> Path:
    if key == "shards":
        from scmd.data.build import BUILD_DIR, SHARD_SUBDIR
        return Path(data_root) / SHARD_SUBDIR / BUILD_DIR
    if key == "shards_v2s":
        from scmd.data.build import SHARD_SUBDIR
        return Path(data_root) / SHARD_SUBDIR / V2S_DIR
    if key == "shards_v2_ms32k":
        from scmd.data.build import SHARD_SUBDIR
        return Path(data_root) / SHARD_SUBDIR / V2_MS32K_DIR
    if key == "shards_v2_ms16ks_tele":
        from scmd.data.build import SHARD_SUBDIR
        return Path(data_root) / SHARD_SUBDIR / V2_MS16KS_TELE_DIR
    if key == "shards_v2_ms16ks_d8":
        from scmd.data.build import SHARD_SUBDIR
        return Path(data_root) / SHARD_SUBDIR / V2_MS16KS_D8_DIR
    if key == "shards_v2_ms16ks_cdepth":
        from scmd.data.build import SHARD_SUBDIR
        return Path(data_root) / SHARD_SUBDIR / V2_MS16KS_CDEPTH_DIR
    if key == "shards_v2_ms16ks_cdepthground":
        from scmd.data.build import SHARD_SUBDIR
        return Path(data_root) / SHARD_SUBDIR / V2_MS16KS_CDEPTHGROUND_DIR
    if key == "shards_v2_ms16ks_cdepthrand":
        from scmd.data.build import SHARD_SUBDIR
        return Path(data_root) / SHARD_SUBDIR / V2_MS16KS_CDEPTHRAND_DIR
    try:
        return Path(data_root) / DATA_SUBDIR / MEASURE_DIRS[key]
    except KeyError:
        raise KeyError(f"unknown pass {key!r}; known: "
                       f"{sorted(MEASURE_DIRS) + list(SHARD_KEYS)}") from None


def sigkeys_path_for(corpus_root: Any, family: str = "") -> Path:
    """The sigkeys artifact's one path, resolved through the registry (WR-21). M5 calls this
    rather than spelling the directory, because `scmd.train` must not import `scmd.lean`.

    `family` selects WHICH bank, because the content-depth channel is a sibling artifact rather
    than a field added to `sigkeys_v1`. The default is the DiscrTree bank, so every existing
    caller — and every d8/tele shard already built against its sha — resolves exactly as before.
    """
    from scmd.lean.corpus import ARTIFACT_DIRS
    key = "sigkeys-cdepth" if family.startswith("cdepth") else "sigkeys"
    return Path(corpus_root) / ARTIFACT_DIRS[key] / "sigkeys.jsonl"


def cmd_data_path(args: argparse.Namespace) -> int:
    """Where a pass writes. The `Makefile` asks this instead of spelling a directory (WR-21)."""
    cfg = load_host_config(args.host or None)
    d = measure_dir(args.key, cfg.data_root)
    print(d / args.file if args.file else d)
    return 0


def _gate_thresholds(stage: str = "S6") -> dict[str, Any]:
    import tomllib
    with (repo_root() / "config" / "gates.toml").open("rb") as fh:
        return (tomllib.load(fh).get(stage) or {}).get("thresholds", {})


#: The rows that describe the SPLIT GEOMETRY rather than a corpus, and which every corpus build's
#: report states whichever stage is judging it. `[S6]` and `[S8b]` each declare all three with the
#: same values (0.05 / 0.005 / 408); `[S21]` deliberately declares none of them, because its block
#: restates only what corpus_v3 changed and the geometry is not it — §7.3's ≈5% and the tokenizer's
#: 408-file holdout are properties of the partition, unaffected by which libraries it partitions.
_SPLIT_GEOMETRY_KEYS: Final[tuple[str, ...]] = (
    "novel_premises_test_frac", "novel_premises_test_frac_tol", "holdout_file_count")


def _build_gate(stage: str) -> dict[str, Any]:
    """`[stage].thresholds`, completed with the split geometry when the block does not restate it.

    MERGED HERE AND NOT IN `gates.toml`. Adding the three rows to `[S21]` would be a fourth copy of
    a number nothing re-derives, and `build_measurements` hard-indexes all three — so a corpus_v3
    build against `[S21]` alone dies with a `KeyError` after the whole corpus has been written,
    which is where this function came from.

    The two donors must AGREE, and the disagreement is a hard error rather than a merge order: if a
    later stage moves `novel_premises_test_frac` in one block and not the other, silently taking
    `[S6]`'s would judge a corpus against a bound whose owner had changed it.
    `test_the_two_donor_blocks_agree_on_every_geometry_row` fails the same way one layer earlier.
    """
    gate = _gate_thresholds(stage)
    if all(k in gate for k in _SPLIT_GEOMETRY_KEYS):
        return dict(gate)
    s6, s8b = _gate_thresholds("S6"), _gate_thresholds("S8b")
    disagree = [k for k in _SPLIT_GEOMETRY_KEYS if s6.get(k) != s8b.get(k)]
    if disagree:
        raise SystemExit(
            f"[S6] and [S8b] disagree on {disagree} — the split-geometry rows [{stage}] inherits. "
            "One of them was moved for one stage's reasons; decide which value [" + stage +
            "] is judged against and say so in that block rather than letting merge order pick.")
    missing = {k: s6[k] for k in _SPLIT_GEOMETRY_KEYS if k in s6}
    return {**missing, **gate}


def premise_universe(records_path: Path,
                     deps_path: Path) -> tuple[dict[str, tuple[str, str]], dict[str, int]]:
    """`(full_name -> pp_type, full_name -> citation count)` over every premise any dep set names.

    Two passes over the same files rather than one big join: `records.jsonl` is 707 MB, and holding
    a type string per declaration for all 248,902 of them costs more than holding one per PREMISE.
    So the dep sets are read first to learn which names matter, and the types are collected for
    those only.
    """
    cited: dict[str, int] = {}
    with deps_path.open("r", encoding="utf-8") as fh:
        for line in fh:
            for r in (json.loads(line).get("decls") or ()):
                for d in (r.get("deps") or ()):
                    cited[d] = cited.get(d, 0) + 1
    types: dict[str, tuple[str, str]] = {}
    with records_path.open("r", encoding="utf-8") as fh:
        for line in fh:
            for d in (json.loads(line).get("decls") or ()):
                name = d.get("full_name")
                if name in cited and name not in types and d.get("pp_type"):
                    types[name] = (d["pp_type"], d.get("stmt_source") or "")
    return types, cited


def cmd_f2_gate(args: argparse.Namespace) -> int:
    """`premise.under_lp_frac` — GAP-F2-001's gate, over the real premise universe."""
    from scmd.data.premise import FLAT, RAW, SOURCE, measure_lp, render_premise
    from scmd.lean.corpus import ARTIFACT_DIRS
    from scmd.tok.artifacts import ARTIFACTS, TRAINABLE

    # WHICH TOKENIZER `Lp` IS MEASURED AGAINST, AND IT IS NOT A DETAIL. `premise.under_lp_frac` is
    # a count of TOKENS, so it is a statement about one artifact — and this pass iterated
    # `TRAINABLE` = (ms32k, ms16k) with no way to say otherwise. corpus_v4 is built with `ms16kv4`,
    # whose alphabet is 647 codepoints against ms16k's 458, so measuring its `Lp` coverage under
    # ms16k would report a budget for a tokenizer the corpus is not built with. `TRAINABLE` itself
    # must NOT grow: eight sites read it, including `[S4]`'s and `[S5]`'s measurement loops and
    # `tok-train`'s default, and every one of them would silently gain an artifact.
    keys = [k.strip() for k in (getattr(args, "which", "") or "").split(",") if k.strip()]
    for k in keys:
        if k not in ARTIFACTS:
            raise SystemExit(f"unknown tokenizer {k!r}; known: {sorted(ARTIFACTS)}")
    keys = keys or list(TRAINABLE)

    cfg = load_host_config(args.host or None)
    corpus = Path(cfg.corpus_root)
    records = Path(args.records) if args.records else \
        corpus / ARTIFACT_DIRS["extract"] / "records.jsonl"
    deps = Path(args.deps) if args.deps else corpus / ARTIFACT_DIRS["deps"] / "deps.jsonl"
    for p in (records, deps):
        if not p.is_file():
            raise SystemExit(f"missing input: {p}")

    t0 = time.time()
    types, cited = premise_universe(records, deps)
    missing = [n for n in cited if n not in types]
    print(f"premise universe: {len(cited)} cited, {len(types)} with a type, "
          f"{len(missing)} without", file=sys.stderr, flush=True)

    def open_tok(key: str):
        if args.pure:
            from scmd.tok.pure import PureTokenizer
            return PureTokenizer.from_artifact(key)
        from scmd.tok.hf import LeanTokenizer
        return LeanTokenizer.from_artifact(key)

    pairs = sorted(types.items())
    detail: dict[str, Any] = {"host": cfg.name, "n_cited": len(cited), "n_typed": len(types),
                              "n_untyped": len(missing), "lp": args.lp, "tokenizers": keys,
                              "untyped_examples": sorted(missing)[:10]}
    for key in keys:
        tok = open_tok(key)
        for style in (SOURCE, FLAT, RAW):
            st = measure_lp(pairs, tok, lp=args.lp, style=style)
            detail[f"{key}.{style}"] = st.as_dict()
            print(f"{key:6s} {style:4s}  under Lp={args.lp}: {st.frac_under:.4f}  "
                  f"mean {st.mean}  p50 {st.p50}  p90 {st.p90}  p99 {st.p99}  max {st.p_max}")
        # Occurrence-weighted, and PER RENDERING. The curve was computed for `SOURCE` only while
        # the source signature was the shipped slot text; the v1.2 hypothesis-style substrate makes
        # the slot a BINDER, whose type must be the fully-explicit `pp_type` — so `FLAT` is the
        # rendering `Lp` now has to be sized against, and it is a different distribution, not a
        # rescaling of the same one. Both are curved so the cost of the substrate change is a
        # comparison rather than an assertion.
        for style in (SOURCE, FLAT, RAW):
            tok_len = {n: len(tok.encode(render_premise(n, t, style=style, stmt_source=src)))
                       for n, (t, src) in pairs}
            tot = sum(cited[n] for n in tok_len)
            under = sum(cited[n] for n, ln in tok_len.items() if ln <= args.lp)
            wkey = f"{key}.weighted" if style == SOURCE else f"{key}.weighted_{style}"
            detail[wkey] = {"n": tot, "n_under": under,
                            "frac_under": round(under / tot, 6) if tot else 1.0}
            print(f"{key:6s} {style:6s} weighted by citations: {detail[wkey]['frac_under']:.4f}")
            # What fraction of PREMISES fit, and what fraction of dep-set MEMBERSHIPS. The first
            # says how much of the library can be presented at all; the second how often a training
            # example carries a truncated slot. They differ by 16 points at Lp=32 under SOURCE
            # because the premises that do not fit are the ones nobody cites.
            ck = f"{key}.curve" if style == SOURCE else f"{key}.curve_{style}"
            wck = f"{key}.curve_weighted" if style == SOURCE else f"{key}.curve_weighted_{style}"
            for lp in (24, 32, 40, 48, 56, 64, 80, 96, 128, 160, 192, 256):
                n_u = sum(1 for ln in tok_len.values() if ln <= lp)
                w_u = sum(cited[n] for n, ln in tok_len.items() if ln <= lp)
                detail.setdefault(ck, {})[str(lp)] = round(n_u / len(tok_len), 6)
                detail.setdefault(wck, {})[str(lp)] = round(w_u / tot, 6) if tot else 1.0
    # ═══ THE MIXED POPULATION — [S8b]'s arbiter for the GAP-M2-001 bank join ═════════════════════
    # The join recovers ~34,836 dropped blocks by taking a premise's type from S7b's verified
    # hypothesis bank where S2's SOURCE extraction has no record. That widens the corpus and
    # LENGTHENS the slot surface, because a `pp_type` rendering makes every implicit and every
    # instance binder explicit — so `premise_under_lp_frac_min` has to be re-measured on the
    # population that actually ships, and `[S8b].lp_ladder` names the rungs.
    #
    # Two things are charged differently from the S6 curve above, and both make this the honest
    # number rather than a re-run of an old one. The slot's NAME is randomised (S8b), so `Lp` pays
    # `NAME_LP` — the pool's worst case — instead of the mathlib name's 7.193-token mean; and the
    # rest is what the shard stores, encoded as a continuation. This is exactly the arithmetic
    # `build.py` performs per premise.
    if args.bank:
        from scmd.common.schemas import NAME_LP
        from scmd.data.premise import HYP, premise_rest
        from scmd.lean.hypo import load_bank
        from scmd.tok.align import encode_continuation

        bank = {n: r.hyp_type for n, r in load_bank(Path(args.bank) / "hypo.jsonl").items()}
        # THIS IS THE GATED ROW'S TOKENIZER AND IT WAS HARDCODED. Everything above curves `Lp`
        # against several artifacts for comparison; THIS block produces `premise.under_lp_frac`,
        # the row `[S8b]`'s `lp_ladder` arbitrated `Lp = 80` on and the one `[S21]` gates. It is
        # the shard's own arithmetic — `name_lp` plus the continuation-encoded rest, exactly what
        # `build.py` does per premise — so it must use the artifact THE SHARD IS BUILT WITH.
        #
        # corpus_v4 is built with `ms16kv4`, whose alphabet is 647 codepoints against ms16k's 458.
        # Measuring its gated `Lp` coverage under ms16k would report a budget for a tokenizer the
        # corpus does not use, and the ladder would arbitrate on it. The rule is deliberately
        # narrow: ONE key in `--which` selects it, anything else keeps ms16k, so every existing
        # invocation — which passes no `--which` at all — is byte-identical.
        mixed_key = keys[0] if len(keys) == 1 else "ms16k"
        detail["mixed_tokenizer"] = mixed_key
        tok = open_tok(mixed_key)
        name_lp = int(args.name_lp)
        lens: dict[str, int] = {}
        n_source = n_bank = n_absent = 0
        for n in cited:
            rec = types.get(n)
            try:
                if rec is not None:
                    rest = premise_rest(n, rec[0], style=SOURCE, stmt_source=rec[1])
                    n_source += 1
                elif n in bank:
                    rest = premise_rest(n, bank[n], style=HYP)
                    n_bank += 1
                else:
                    n_absent += 1
                    continue
            except ValueError:
                n_absent += 1
                continue
            lens[n] = name_lp + len(encode_continuation(tok, rest))
        tot_w = sum(cited[n] for n in lens)
        mixed: dict[str, Any] = {
            "n": len(lens), "n_source": n_source, "n_bank": n_bank, "n_absent": n_absent,
            "n_cited": len(cited), "name_lp": name_lp,
            "mean": round(sum(lens.values()) / len(lens), 3) if lens else 0.0,
            "curve": {}, "curve_weighted": {},
        }
        for lp in (32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 256):
            mixed["curve"][str(lp)] = round(
                sum(1 for x in lens.values() if x <= lp) / len(lens), 6) if lens else 1.0
            mixed["curve_weighted"][str(lp)] = round(
                sum(cited[n] for n, x in lens.items() if x <= lp) / tot_w, 6) if tot_w else 1.0
        detail["mixed"] = mixed
        print(f"\nMIXED population (S2 source {n_source} + bank {n_bank}, absent {n_absent}), "
              f"name budget {name_lp}:")
        for lp, frac in mixed["curve"].items():
            print(f"  Lp={lp:>4s}  {frac:.4f}   weighted {mixed['curve_weighted'][lp]:.4f}")

    detail["wall_s"] = round(time.time() - t0, 1)

    ms = f2_measurements(detail, _gate_thresholds())
    for m in ms:
        print(f"  {m['verdict'].upper():4s} {m['key']:32s} {m['measured']!s:>12s} "
              f"{m['tol']} {m['target']}")
    out_dir = Path(args.out) if args.out else measure_dir("f2", cfg.data_root)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "measurements.json").write_text(json.dumps(ms, indent=2, sort_keys=True) + "\n",
                                               encoding="utf-8")
    (out_dir / "SUMMARY.json").write_text(
        json.dumps({"measurements": ms, "detail": detail}, indent=2, sort_keys=True) + "\n",
        encoding="utf-8")
    print(f"wrote {out_dir / 'measurements.json'} and {out_dir / 'SUMMARY.json'}")
    return 1 if any(m["verdict"] == "fail" for m in ms) else 0


def cmd_hyp_gate(args: argparse.Namespace) -> int:
    """S7b's gate: does the hypothesis bank cover the premise universe, and at what `Lp`?

    Two questions the S6 `f2-gate` cannot answer together. That one curves renderings nobody has
    checked are legal Lean; this one curves the ONE rendering Lean has confirmed, and reports the
    coverage it was confirmed at beside it — because a rendering that fits in 96 tokens and does not
    elaborate is worth nothing, and the two failure modes trade against each other rung by rung.
    """
    from scmd.data.premise import HYP, SOURCE, render_premise
    from scmd.lean.corpus import ARTIFACT_DIRS, cited_premise_counts
    from scmd.lean.hypo import RUNGS, load_bank, summarise_bank
    from scmd.tok.artifacts import TRAINABLE

    cfg = load_host_config(args.host or None)
    corpus = Path(cfg.corpus_root)
    deps = Path(args.deps) if args.deps else corpus / ARTIFACT_DIRS["deps"] / "deps.jsonl"
    bank_dir = Path(args.bank) if args.bank else corpus / ARTIFACT_DIRS["hypo"]
    bank_path = bank_dir / "hypo.jsonl"
    for p in (deps, bank_path):
        if not p.is_file():
            raise SystemExit(f"missing input: {p}")

    t0 = time.time()
    cited = cited_premise_counts(deps)
    st = summarise_bank(bank_path)
    bank = load_bank(bank_path)
    print(f"premise universe: {len(cited)} cited · bank: {len(bank)} rendered "
          f"({st.standalone_frac:.4f})", file=sys.stderr, flush=True)

    def open_tok(key: str):
        if args.pure:
            from scmd.tok.pure import PureTokenizer
            return PureTokenizer.from_artifact(key)
        from scmd.tok.hf import LeanTokenizer
        return LeanTokenizer.from_artifact(key)

    # A rendering carrying `⋯` or `✝` makes `render_premise` raise. Found FIRST and excluded from
    # the curves rather than caught per premise: the gate is that there are none, and a crash here
    # would suppress the very number that explains the failure. The gate still fails — it just fails
    # with the rest of the report in hand.
    from scmd.data.premise import _DAGGER, _ELISION
    unparseable = sorted(n for n, r in bank.items()
                         if _DAGGER in r.hyp_type or _ELISION.search(r.hyp_type))
    n_unparseable = len(unparseable)
    for n in unparseable:
        bank.pop(n, None)
    detail: dict[str, Any] = {
        "host": cfg.name, "n_cited": len(cited), "n_rendered": len(bank),
        "standalone_frac": st.standalone_frac, "compact_frac": st.compact_frac,
        "n_no_check": st.n_no_check, "n_failed": st.n_failed,
        "n_unparseable": n_unparseable, "unparseable_examples": unparseable[:10],
        "rung_mix": {r: round(st.by_rung.get(r, 0) / max(1, st.n_rendered), 6) for r in RUNGS},
        "by_rung": dict(st.by_rung), "errors": dict(sorted(st.errors.items(),
                                                          key=lambda kv: -kv[1])[:20]),
    }
    if args.joint:
        detail["joint"] = json.loads(Path(args.joint).read_text(encoding="utf-8"))

    lp_grid = (32, 48, 64, 80, 96, 112, 128, 160, 192, 256, 320, 384)
    for key in TRAINABLE:
        tok = open_tok(key)
        lens = {n: len(tok.encode(render_premise(n, r.hyp_type, style=HYP)))
                for n, r in bank.items()}
        # THE SHIPPED SLOT IS NOT `Full.Mathlib.Name : β`. Slot names are randomised
        # Lean-conventional ones (decided 2026-08-01), so the name a slot carries is a design
        # parameter of a naming scheme that does not exist yet, and charging `Lp` for
        # `CategoryTheory.Limits.FormalCoproduct.isLimitPullbackCone` measures a string the model
        # will never see. The type alone is the part that is fixed; the name budget is reported
        # beside it so the two can be added once the scheme is chosen.
        type_lens = {n: len(tok.encode(render_premise("p", r.hyp_type, style=HYP)))
                     - len(tok.encode("p : ")) for n, r in bank.items()}
        name_cost = sorted(lens[n] - type_lens[n] for n in lens)
        detail[f"{key}.name_tokens"] = {
            "mean": round(sum(name_cost) / max(1, len(name_cost)), 3),
            "p50": name_cost[len(name_cost) // 2], "p90": name_cost[int(len(name_cost) * 0.9)],
            "max": name_cost[-1]}
        detail[f"{key}.curve_type_only"] = {
            str(lp): round(sum(1 for x in type_lens.values() if x <= lp) / len(type_lens), 6)
            for lp in lp_grid}
        tot_w = sum(cited.get(n, 0) for n in lens)
        # Per RUNG as well as overall: `explicit` is the rung that blows the budget, and a mix that
        # drifted onto it would meet the coverage gate and quietly cost 500 tokens a slot.
        by_rung_len: dict[str, list[int]] = {}
        for n, r in bank.items():
            by_rung_len.setdefault(r.rung, []).append(lens[n])
        detail[f"{key}.rung_mean_tokens"] = {
            r: round(sum(v) / len(v), 1) for r, v in sorted(by_rung_len.items())}
        curve = {str(lp): round(sum(1 for x in lens.values() if x <= lp) / len(lens), 6)
                 for lp in lp_grid}
        wcurve = {str(lp): round(sum(cited.get(n, 0) for n, x in lens.items() if x <= lp) / tot_w, 6)
                  if tot_w else 1.0 for lp in lp_grid}
        detail[f"{key}.curve_hyp"] = curve
        detail[f"{key}.curve_weighted_hyp"] = wcurve
        # RENDERABLE AND WITHIN Lp, against the CITED universe rather than the bank. The two ways a
        # premise fails to reach a slot are different — no rendering elaborates, or the only one
        # that does is 1,882 tokens long — and they are not interchangeable, but their SUM is what
        # the corpus build has to work with. Reported against `n_cited` so a bank that covered less
        # of the universe cannot look better by having a smaller denominator.
        detail[f"{key}.curve_usable"] = {
            str(lp): round(sum(1 for x in lens.values() if x <= lp) / max(1, len(cited)), 6)
            for lp in lp_grid}
        xs = sorted(lens.values())
        detail[f"{key}.tokens"] = {
            "n": len(xs), "mean": round(sum(xs) / len(xs), 3), "p50": xs[len(xs) // 2],
            "p90": xs[int(len(xs) * 0.9)], "p99": xs[int(len(xs) * 0.99)], "max": xs[-1]}
        want = float(_gate_thresholds("S6").get("premise_under_lp_frac_min", 0.90))
        at = next((lp for lp in lp_grid if curve[str(lp)] >= want), 0)
        detail[f"{key}.lp_at_gate"] = at
        detail[f"{key}.lp_at_gate_type_only"] = next(
            (lp for lp in lp_grid if detail[f"{key}.curve_type_only"][str(lp)] >= want), 0)
        print(f"{key:6s} hyp: mean {detail[f'{key}.tokens']['mean']}  "
              f"p90 {detail[f'{key}.tokens']['p90']}  "
              f"clears {want} at Lp={at or 'never in grid'}  "
              f"(weighted {wcurve.get(str(at), 0.0)}, "
              f"usable {detail[f'{key}.curve_usable'].get(str(at), 0.0)})")
        print(f"       type alone (the slot name is randomised, so it is not this): "
              f"clears at Lp={detail[f'{key}.lp_at_gate_type_only'] or 'never'}  "
              f"· the mathlib name it replaces costs "
              f"{detail[f'{key}.name_tokens']['mean']} mean, "
              f"{detail[f'{key}.name_tokens']['p90']} p90")
        for r, m in detail[f"{key}.rung_mean_tokens"].items():
            print(f"         {r:9s} n={len(by_rung_len[r]):6d}  mean {m}")
    # The SOURCE signature the corpus is built on today, over the SAME names, so the substrate's
    # cost is a difference and not two numbers from two populations.
    if args.records:
        types, _ = premise_universe(Path(args.records), deps)
        tok = open_tok("ms16k")
        both = [n for n in bank if n in types]
        src = sorted(len(tok.encode(render_premise(n, types[n][0], style=SOURCE,
                                                   stmt_source=types[n][1]))) for n in both)
        hyp = sorted(len(tok.encode(render_premise(n, bank[n].hyp_type, style=HYP))) for n in both)
        detail["ms16k.source_vs_hyp"] = {
            "n": len(both), "source_mean": round(sum(src) / max(1, len(src)), 3),
            "hyp_mean": round(sum(hyp) / max(1, len(hyp)), 3)}
        print(f"same {len(both)} names: SOURCE mean {detail['ms16k.source_vs_hyp']['source_mean']}"
              f" · HYP mean {detail['ms16k.source_vs_hyp']['hyp_mean']}")
    detail["wall_s"] = round(time.time() - t0, 1)

    ms = hyp_measurements(detail, _gate_thresholds("S7b"))
    for m in ms:
        print(f"  {m['verdict'].upper():4s} {m['key']:32s} {m['measured']!s:>12s} "
              f"{m['tol']} {m['target']}")
    out_dir = Path(args.out) if args.out else measure_dir("hyp", cfg.data_root)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "measurements.json").write_text(json.dumps(ms, indent=2, sort_keys=True) + "\n",
                                               encoding="utf-8")
    (out_dir / "SUMMARY.json").write_text(
        json.dumps({"measurements": ms, "detail": detail}, indent=2, sort_keys=True) + "\n",
        encoding="utf-8")
    print(f"wrote {out_dir / 'measurements.json'} and {out_dir / 'SUMMARY.json'}")
    return 1 if any(m["verdict"] == "fail" for m in ms) else 0


def hyp_measurements(detail: dict[str, Any], gate: dict[str, Any]) -> list[dict[str, Any]]:
    """S7b's pre-registered gate, read off the bank.

    `hyp.lp_at_gate` is REPORT-ONLY by pre-registration and stays that way here: the value that
    clears `premise_under_lp_frac_min` under a binder rendering is a fact about the substrate, and
    whether the encoder it implies is affordable is a §5.2 design decision no threshold can pre-empt.
    """
    on = f" [{detail['host']}]" if detail.get("host") else ""
    ms: list[dict[str, Any]] = []

    def row(key, measured, target, tol, source, ok):
        ms.append({"key": key, "measured": measured, "target": target, "tol": tol,
                   "verdict": "pass" if ok else "fail", "source": source + on})

    want = float(gate["hyp_standalone_frac_min"])
    frac = float(detail["standalone_frac"])
    row("hyp.standalone_frac", frac, want, ">=",
        f"hypo.jsonl over {detail['n_cited']} cited premises", frac >= want)

    cap = int(gate["hyp_unparseable_max"])
    n_bad = int(detail["n_unparseable"])
    row("hyp.unparseable", n_bad, cap, "<=", "accepted renderings carrying ⋯ or ✝", n_bad <= cap)

    if "joint" in detail:
        jwant = float(gate["hyp_joint_frac_min"])
        j = float(detail["joint"].get("joint_frac", 0.0))
        row("hyp.joint_frac", j, jwant, ">=",
            f"K={detail['joint'].get('k')} over {detail['joint'].get('groups')} groups",
            j >= jwant)

    # Report-only rows. Emitted as measurements so they appear in the report, with `verdict` pass by
    # construction — the point is visibility, and a report-only row that could fail would be a gate
    # nobody pre-registered.
    lp = detail.get("ms16k.lp_at_gate", 0)
    ms.append({"key": "hyp.lp_at_gate", "measured": lp, "target": "report-only", "tol": "",
               "verdict": "pass", "source": f"ms16k, premise_under_lp_frac_min{on}"})
    ms.append({"key": "hyp.rung_mix", "measured": json.dumps(detail.get("rung_mix", {})),
               "target": "report-only", "tol": "", "verdict": "pass",
               "source": f"fraction of accepted renderings per ladder rung{on}"})
    return ms


def f2_measurements(detail: dict[str, Any], gate: dict[str, Any]) -> list[dict[str, Any]]:
    """The F2 gate, decided on the PILOT's tokenizer.

    ms16k, not ms32k: `Lp` is a property of the sequence the pilot trains on (§8.2), and the pilot
    is the arm R4 is decided with. The 32k figure is reported beside it — a threshold met on one
    artifact and missed on the other is a fact the report should show rather than resolve.
    """
    want = float(gate["premise_under_lp_frac_min"])
    lp = int(detail["lp"])
    on = f" [{detail['host']}]" if detail.get("host") else ""

    def row(key, measured, target, tol, source, ok=None):
        return {"key": key, "measured": measured, "target": target, "tol": tol, "source": source,
                "verdict": "pass" if (ok is None or ok) else "fail"}

    pilot = detail["ms16k.source"]
    mixed = detail.get("mixed")
    if mixed:
        # [S8b]'s arbiter. The MIXED population is the one that ships: S2's SOURCE record where
        # there is one, S7b's verified bank where there is not (GAP-M2-001's join), and the slot's
        # randomised NAME charged at its worst case rather than the mathlib name's 7.193-token
        # mean. `lp_resolved` is the smallest rung of `lp_ladder` clearing this row — a rule
        # pre-registered before the number, which is what makes 0.8994 at Lp=64 a decision instead
        # of a rounding question.
        got = float(mixed["curve"][str(lp)])
        out = [
            row("premise.under_lp_frac", got, want, ">=",
                f"{mixed['n']} of {mixed['n_cited']} cited premises{on} on the MIXED population "
                f"({mixed['n_source']} SOURCE + {mixed['n_bank']} bank, {mixed['n_absent']} with "
                f"no usable rendering), tokenised at ms16k against Lp={lp} with "
                f"NAME_LP={mixed['name_lp']} reserved for the randomised slot name. "
                f"mean {mixed['mean']}. Ladder: "
                + " · ".join(f"{k}:{v:.4f}" for k, v in mixed["curve"].items()),
                got >= want),
            row("premise.under_lp_weighted_mixed", float(mixed["curve_weighted"][str(lp)]), "—",
                "report-only",
                "the same weighted by citation count — how often a TRAINING example carries a "
                "truncated slot, as opposed to how much of the library can be presented at all. "
                + " · ".join(f"{k}:{v:.4f}" for k, v in mixed["curve_weighted"].items())),
            row("premise.under_lp_frac_source_only", pilot["frac_under"], "—", "report-only",
                f"the SOURCE-only population at Lp={lp} for comparison — {pilot['n']} distinct "
                f"premises, mean {pilot['mean']}, p90 {pilot['p90']}. NOT the gated figure: it "
                "excludes the 9,263 premises the bank join recovers, which are the longer ones."),
        ]
    else:
        out = [
            row("premise.under_lp_frac", pilot["frac_under"], want, ">=",
                f"{pilot['n']} DISTINCT premises{on} rendered `name : type` with the "
                f"pretty-printer's line wrapping flattened, tokenised at ms16k (the pilot's, §8.2), "
                f"against Lp={lp}. mean {pilot['mean']}, p50 {pilot['p50']}, p90 {pilot['p90']}, "
                f"p99 {pilot['p99']}, max {pilot['p_max']}",
                pilot["frac_under"] >= want),
        ]
    for key in ("ms32k", "ms16k"):
        flat, raw = detail[f"{key}.flat"], detail[f"{key}.raw"]
        src = detail[f"{key}.source"]
        out.append(row(f"premise.under_lp_frac_{key}_source", src["frac_under"], "—",
                       "report-only",
                       f"mathlib's own signature at {key}: mean {src['mean']}, p50 {src['p50']}, "
                       f"p90 {src['p90']}, p99 {src['p99']}. This is the rendering §3.2's 28.9 "
                       "measured and §5.2 sized Lp against"))
        out.append(row(f"premise.under_lp_frac_{key}", flat["frac_under"], "—", "report-only",
                       f"the same figure at {key}: mean {flat['mean']}, p90 {flat['p90']}"))
        out.append(row(f"premise.under_lp_frac_{key}_raw", raw["frac_under"], "—", "report-only",
                       "with the pretty-printer's line breaks KEPT. Each one costs a `↵<n>` token "
                       "and carries no information a premise slot needs; the gap to the flattened "
                       "figure is the cost of a rendering choice, not a fact about mathlib"))
        out.append(row(f"premise.under_lp_weighted_{key}", detail[f"{key}.weighted"]["frac_under"],
                       "—", "report-only",
                       f"weighted by citation count over {detail[f'{key}.weighted']['n']} dep-set "
                       "memberships — how often a TRAINING example carries a truncated slot, "
                       "against the unweighted figure's 'how many premises can be presented'"))
        out.append(row(f"premise.lp_curve_{key}", json.dumps(detail[f"{key}.curve"]), "—",
                       "report-only",
                       "distinct premises fitting, by Lp. Encoder cost is K x Lp, so every step of "
                       "8 is +25% of Lp=32 on the dominant term of the sequence budget (§5.2)"))
        out.append(row(f"premise.lp_curve_weighted_{key}",
                       json.dumps(detail[f"{key}.curve_weighted"]), "—", "report-only",
                       "the same curve weighted by citation count — how often a TRAINING example "
                       "would carry a truncated slot, rather than how much of the library can be "
                       "presented at all"))
    out.append(row("premise.universe_typed", detail["n_typed"], detail["n_cited"], "of",
                   f"premises with a pretty-printed type, of {detail['n_cited']} cited by any dep "
                   f"set. {detail['n_untyped']} have none — a premise M1 resolved that S2's "
                   "extraction never produced a declaration record for, e.g. "
                   f"{detail['untyped_examples'][:3]}"))
    return out


# ══ S7 — the two distractor tiers ════════════════════════════════════════════════════════════════
def _corpus_inputs(args: argparse.Namespace) -> tuple[Any, Path, Path]:
    """`(host config, records.jsonl, deps.jsonl)`, or a `SystemExit` naming what is missing.

    SHARD-AWARE SINCE A1, AND INERT WITHOUT A SHARD. If `args` carries a `shard` (any caller that
    knows which corpus it means), the inputs are resolved by sha256 against that shard's manifest —
    `scmd.data.inputs`, which is where the reasoning lives. Otherwise the versioned-directory
    default applies exactly as before, so the ten existing empty-string callers are unchanged.

    The defect this closes is not hypothetical: `_corpus_inputs(Namespace(host='node1',
    records='', deps=''))` returns corpus_v2's two artifacts, and `scmd/train/run.py` feeds them to
    `premise_universe` -> `premise_rest` -> `PremisePools.build`, so a corpus_v3 run would have
    built its entire premise universe and distractor pool from corpus_v2 with exit 0
    (`doc/corpus-review-2026-08-19.md` §6, measured live).
    """
    from scmd.data.inputs import resolve_corpus_inputs

    cfg = load_host_config(args.host or None)
    shard = getattr(args, "shard", "") or ""
    shard_dir = Path(cfg.shard_root) / shard if shard else None
    if shard_dir is not None and not shard_dir.is_dir():
        raise SystemExit(f"no such shard: {shard_dir}")
    # `missing_sha="versioned"` because this is the RUN/CLI path: corpus_v2 records no
    # records/deps digest, and refusing there would turn a corpus that trains today into a crash.
    # An INSTRUMENT wanting the strict answer calls `resolve_corpus_inputs` directly.
    got = resolve_corpus_inputs(Path(cfg.corpus_root), shard_dir=shard_dir,
                                records=args.records or "", deps=args.deps or "",
                                missing_sha="versioned")
    return cfg, got.records, got.deps


def hypo_bank_path(cfg: Any) -> Path:
    """Where S7b's verified binder-type bank lives on this host.

    A function rather than a literal at each caller, for the reason `_corpus_inputs` is one: the
    versioned directory name lives in `scmd.lean.corpus` and every copy of it is a copy waiting to
    go stale (WR-21, and `test_no_versioned_artifact_dir_is_written_twice_in_the_source` is the
    enforcement). It is exported rather than private because `scmd.train.run` needs it to re-hash
    the bank at run start and **must not import `scmd.lean`** — M5 -> M1 inverts the module DAG.
    """
    from scmd.lean.corpus import ARTIFACT_DIRS

    return Path(cfg.corpus_root) / ARTIFACT_DIRS["hypo"] / "hypo.jsonl"


def _bm25_queries(deps_path: Path, statements: dict[str, str], *, n: int, seed: int) -> list[Any]:
    """`n` (target, statement, gold deps) rows, sampled from the declarations that HAVE deps.

    Sampled and not exhaustive: the sweep scores every premise against every query at every point of
    a 25-cell grid, and 182,904 declarations times 25 is a pass nobody would re-run. Seeded through
    `scmd.common.rng` so the committed `bm25.k1` is a property of the corpus and not of a draw.

    Targets with no dependency are excluded because mean-rank-of-true-deps is undefined for them —
    they are 25.8% of mathlib [m] and would otherwise silently shrink the effective sample.

    `statements` MUST BE KEYED BY TARGET, NOT BY PREMISE. Passing the premise universe here selects
    only the targets that some dependency set happens to cite — 66,880 of the corpus's 160,654 —
    and those are the better-connected lemmas by construction, so every figure below would be
    measured on a subsample biased toward exactly the theorems a lexical retriever finds easiest.
    The same mistake cost the `retrieval-hard` tier 58% of its coverage in `_hard_lists` before it
    was caught; it is one call site apart and the same one line.
    """
    import json

    from scmd.common.rng import numpy_generator, stream_seed

    rows: list[tuple[str, str, list[str]]] = []
    with deps_path.open(encoding="utf-8") as fh:
        for line in fh:
            for r in (json.loads(line).get("decls") or ()):
                name, ds = r["full_name"], (r.get("deps") or [])
                if ds and name in statements:
                    rows.append((name, statements[name], ds))
    rows.sort()
    if len(rows) <= n:
        return rows
    rng = numpy_generator(stream_seed(seed, "bm25/queries"))
    idx = rng.choice(len(rows), size=n, replace=False)
    return [rows[int(i)] for i in sorted(idx)]


def cmd_bm25(args: argparse.Namespace) -> int:
    """§7.1's `retrieval-hard` tier: the `k1`/`b` sweep, the gap, and the exclusion postcondition."""
    from scmd.data.bm25 import (Bm25Params, best_cell, bruteforce_max_abs_err, build_index,
                                discriminability, sweep)
    from scmd.data.premise import SOURCE, premise_rest, render_premise

    cfg, records, deps = _corpus_inputs(args)
    t0 = time.time()
    types, cited = premise_universe(records, deps)
    premise_text = {n: render_premise(n, pp, style=SOURCE, stmt_source=src)
                    for n, (pp, src) in types.items()}
    print(f"premise universe: {len(premise_text)} documents", file=sys.stderr, flush=True)
    ix = build_index(premise_text)
    print(f"index: {ix.as_dict()}", file=sys.stderr, flush=True)

    # The query statements are rendered EXACTLY as the premises are, because a retrieval tier scored
    # on a rendering the corpus does not carry measures a different corpus. `build.target_text` is
    # the same call, so `TARGET` and `BASE` stay one language here too.
    # The QUERY side is keyed by target, the DOCUMENT side by premise. Two different populations,
    # and conflating them is what biased the first measurement — see `_bm25_queries`.
    target_text_by_decl = _target_texts(records, _decls_with_deps(deps))
    queries = _bm25_queries(deps, target_text_by_decl, n=args.queries, seed=args.seed)
    print(f"queries: {len(queries)} targets with >= 1 dependency, drawn from "
          f"{len(target_text_by_decl)} with a rendered statement", file=sys.stderr, flush=True)

    cells = sweep(ix, queries[:args.sweep_queries])
    best = best_cell(cells)
    p = Bm25Params(k1=best.k1, b=best.b)
    d = discriminability(ix, queries, params=p, hard_k=args.hard_k, seed=args.seed)
    bf_err, bf_n = bruteforce_max_abs_err(ix, queries[:args.bruteforce_queries], params=p,
                                          seed=args.seed)
    # The DEFAULT cell too, so "we re-tuned" is a comparison rather than a claim (§7.1's caution).
    default = next((c for c in cells if (c.k1, c.b) == (1.2, 0.75)), best)
    d_default = discriminability(ix, queries, params=Bm25Params(), hard_k=args.hard_k,
                                 seed=args.seed)

    detail: dict[str, Any] = {
        "host": cfg.name, "index": ix.as_dict(), "n_queries": len(queries),
        "n_eligible_targets": len(target_text_by_decl),
        "n_sweep_queries": min(args.sweep_queries, len(queries)), "hard_k": args.hard_k,
        "seed": args.seed, "best": best.as_dict(n_docs=ix.n_docs),
        "default": default.as_dict(n_docs=ix.n_docs),
        "grid": [c.as_dict(n_docs=ix.n_docs) for c in cells],
        "discriminability": d.as_dict(), "discriminability_default": d_default.as_dict(),
        "bruteforce_max_abs_err": bf_err, "bruteforce_pairs": bf_n,
        "wall_s": round(time.time() - t0, 1),
    }
    ms = bm25_measurements(detail, _gate_thresholds("S7"))
    return _emit(ms, detail, args.out or measure_dir("bm25", cfg.data_root))


def bm25_measurements(detail: dict[str, Any], gate: dict[str, Any]) -> list[dict[str, Any]]:
    b, d, dd = detail["best"], detail["discriminability"], detail["discriminability_default"]
    on = f" [{detail['host']}]" if detail.get("host") else ""
    n_docs = detail["index"]["n_docs"]

    def row(key, measured, target, tol, source, ok=None):
        return {"key": key, "measured": measured, "target": target, "tol": tol, "source": source,
                "verdict": "pass" if (ok is None or ok) else "fail"}

    tol = float(gate["bm25_vs_bruteforce_tol"])
    err = float(detail["bruteforce_max_abs_err"])
    lo = float(gate["hard_over_random_min"])
    return [
        row("bm25.k1", b["k1"], "—", "swept",
            f"chosen by mean-rank-of-true-deps over a {len(detail['grid'])}-cell grid{on}, "
            f"{detail['n_sweep_queries']} query targets against {n_docs} premises. §7.1 asks for "
            "`k1`/`b` to be re-tuned or at minimum reported, because the defaults are tuned for "
            f"prose. The prose default (1.2, 0.75) scores {detail['default']['mean_rank']}"),
        row("bm25.b", b["b"], "—", "swept",
            f"the same sweep. `b` is length normalisation, and `b = 0` turns it off: Lean "
            "signatures vary in length for reasons (instance binders, universe levels) that say "
            "nothing about how much a statement is about the query"),
        row("bm25.mean_rank_true_deps", b["mean_rank"], "—", "report-only",
            f"mean rank of the {b['n_ranked']} true dependencies of {detail['n_sweep_queries']} "
            f"targets, over {n_docs} premises — a uniform ranker would score {n_docs / 2:.0f}. "
            f"median {b['median_rank']}, recall@10 {b['recall_at_10']}, "
            f"recall@64 (= K_MAX) {b['recall_at_64']}. This is not a gate: it measures whether the "
            "ranking is ABOUT the query, which is what makes 'top-scoring non-dependency' mean "
            "anything"),
        row("bm25.discriminability_gap", round(d["gap"], 4), "—", "report-only",
            f"gold premises score {d['gold_mean']} against {d['hard_mean']} for the top "
            f"{detail['hard_k']} hard negatives, over {d['n_targets']} targets. A LARGE gap is "
            "R2's signature — the tier is lexically filterable and a model can reach the right "
            "slot without reading a type. `discriminability_gap_report_only = true`: there is no "
            "threshold at which this becomes a pass before the model exists, and the point is that "
            f"it is visible per commit. At the prose default it is {dd['gap']:.4f}"),
        row("bm25.hard_over_random", round(d["hard_over_random"], 4), lo, ">",
            f"hard negatives score {d['hard_mean']} against {d['random_mean']} for uniform draws "
            "at the same seed. The direction the tier exists for: if the top-scoring "
            "non-dependencies do not outscore a uniform draw, `retrieval-hard` is not hard",
            d["hard_over_random"] > lo),
        row("bm25.gold_in_hard_negatives", d["n_gold_in_hard"],
            int(gate["gold_in_hard_negatives_max"]), "== 0",
            f"gold dependencies appearing in a hard-negative list, over all {d['n_targets']} rows "
            f"and {d['n_hard']} drawn negatives. Excluded documents are set to -inf BEFORE the "
            "selection rather than filtered after it, so this is structural; the number exists "
            "because the gate is about the rows, not about the function",
            d["n_gold_in_hard"] <= int(gate["gold_in_hard_negatives_max"])),
        row("bm25.bruteforce_max_abs_err", err, tol, "<=",
            f"max |indexed - brute force| over {detail['bruteforce_pairs']} (query, document) "
            "pairs stratified across the gold premises, the top of the ranking and uniform draws. "
            "`brute_force_score` recomputes from raw term lists with no index and no accumulation "
            "order a textbook would not have",
            err <= tol),
        row("bm25.negative_idf_terms", detail["index"]["negative_idf_terms"], "—", "report-only",
            f"of {detail['index']['n_terms']} distinct terms, the number the UNCLAMPED "
            "Robertson-Sparck-Jones idf would score below zero — i.e. that a document would be "
            "PENALISED for containing. Over prose this is a stopword rounding error; over Lean "
            "signatures it is `:`, `(`, `→` and the type-class preamble. The shipped scheme is "
            "Lucene's `ln(1 + x)`, which is strictly positive"),
        row("bm25.grid", json.dumps({f"{c['k1']}/{c['b']}": c["mean_rank"]
                                     for c in detail["grid"]}), "—", "report-only",
            "mean rank of the true deps at every swept point. §7.1 asks for the sweep to be "
            "reported, not just its argmin"),
    ]


def cmd_nearmiss(args: argparse.Namespace) -> int:
    """§7.1's `near-miss` tier: the bank, three-sidedly REPL-verified, and what it covers."""
    from scmd.data.nearmiss import (BANK_CHUNK, OPERATORS, build_bank, load_bank,
                                    nearmiss_targets, per_example_availability, summarise_bank)
    from scmd.lean.ambient import NameUniverse
    from scmd.lean.repl import LeanPaths
    from scmd.tok.corpus import load_deps

    cfg, records, deps = _corpus_inputs(args)
    names = Path(args.env_names) if args.env_names else \
        Path(cfg.data_root) / "lean" / "env_names_v1.tsv"
    if not names.is_file():
        raise SystemExit(f"no name table at {names}. Run `python -m scmd.lean.cli env-names`.")
    universe = NameUniverse.load(names)
    out_dir = Path(args.out) if args.out else measure_dir("nearmiss", cfg.data_root)

    t0 = time.time()
    targets, coverage = nearmiss_targets(records, deps, theorems=universe.theorems,
                                         top_cited=args.top_cited)
    n = sum(len(v) for v in targets.values())
    print(f"targets: {n} premise(s) over {len(targets)} module(s); "
          f"membership coverage {coverage['membership_coverage']}", file=sys.stderr, flush=True)
    stats_run = build_bank(LeanPaths.from_host(cfg), out_dir, universe, targets=targets,
                           mathlib_root=cfg.lean.mathlib_root, sources=cfg.lean.sources,
                           workers=args.workers,
                           limit=args.limit, resume=not args.no_resume,
                           max_per_op=args.max_per_op, chunk=args.chunk or BANK_CHUNK,
                           on_progress=lambda m: print(m, file=sys.stderr, flush=True))
    (out_dir / "RUN.json").write_text(json.dumps(stats_run.as_dict(), indent=2, sort_keys=True)
                                      + "\n", encoding="utf-8")

    st = summarise_bank(out_dir / "nearmiss.jsonl")
    bank = load_bank(out_dir / "nearmiss.jsonl")
    # PER EXAMPLE means per SHARD ROW, not per declaration. S6 emitted 160,654 of 182,904 — the
    # 22,250 it dropped are not examples, and counting them would report the availability of a
    # corpus no trainer opens. The shard is read when it exists and the declaration set falls back
    # to `deps.jsonl` when it does not, with which one was used recorded.
    deps_by_decl = load_deps(deps)
    basis = "deps.jsonl declarations"
    shard_dir = measure_dir("shards", cfg.data_root)
    decls_file = shard_dir / "decls.txt"
    if decls_file.is_file():
        emitted = set(decls_file.read_text(encoding="utf-8").split("\n")[:-1])
        deps_by_decl = {k: v for k, v in deps_by_decl.items() if k in emitted}
        basis = f"the {len(deps_by_decl)} declarations in {shard_dir.name}"
    avail = per_example_availability(deps_by_decl, bank)
    avail["basis"] = basis
    # mathlib's OWN rate for the SAME suffix set, so `primed_name_frac` is compared to the corpus
    # rather than to an intuition about what looks synthetic. Counting only `'` on the mathlib side
    # while the mutant side counts every `DISAMBIGUATORS` rung would compare two different things
    # and make the tier look more distinctive than it is.
    from scmd.data.nearmiss import DISAMBIGUATORS
    sfx = tuple(s for s in DISAMBIGUATORS if s)
    prim = sum(1 for f in targets.values() for r in f
               if r["full_name"].rsplit(".", 1)[-1].endswith(sfx))
    detail: dict[str, Any] = {
        "host": cfg.name, "out": str(out_dir), "n_target_premises": n,
        "n_target_modules": len(targets), "operators": list(OPERATORS),
        "max_per_op": args.max_per_op, "chunk": args.chunk or BANK_CHUNK,
        "bank": st.as_dict(), "availability": avail, "n_banked_premises": len(bank),
        "coverage": coverage, "mathlib_primed_frac": round(prim / n, 4) if n else 0.0,
        "run": stats_run.as_dict(), "wall_s": round(time.time() - t0, 1),
    }
    ms = nearmiss_measurements(detail, _gate_thresholds("S7"))
    return _emit(ms, detail, out_dir)


def _ceiling(a: dict[str, Any], b: dict[str, Any]) -> float:
    """What `per_example` would be at FULL premise coverage, same yield, same corpus.

    Not a projection of a future run — the corpus terms are measured and only the coverage term is
    moved to 1. It exists so a failing gate says which lever reaches it: growing the pass cannot,
    because every cited theorem was already attempted; widening the operators can, because half the
    attempted premises produced no surviving mutant at all.
    """
    cov = float(b.get("premise_coverage") or 0.0)
    if cov <= 0:
        return 0.0
    return float(a["mean"]) / cov


def nearmiss_measurements(detail: dict[str, Any], gate: dict[str, Any]) -> list[dict[str, Any]]:
    b, a, c = detail["bank"], detail["availability"], detail["coverage"]
    on = f" [{detail['host']}]" if detail.get("host") else ""

    def row(key, measured, target, tol, source, ok=None):
        return {"key": key, "measured": measured, "target": target, "tol": tol, "source": source,
                "verdict": "pass" if (ok is None or ok) else "fail"}

    want = float(gate["nearmiss_per_example_min"])
    per_op = ", ".join(f"{k} {v['accepted']}/{v['attempted']} ({v['yield']})"
                       for k, v in sorted(b["by_op"].items()))
    reasons = ", ".join(f"{k} {v}" for k, v in b["by_reason"].items())
    # The artifact's full row count against the classified-candidate denominator. Derived, never
    # hand-typed: the hand-typed version published 225,012 candidates out of a 225,953-row
    # artifact, with 941 context-failure rows in no bucket at all (WR-41).
    n_rows = b.get("n_rows", b["attempted"] + b["n_context_failed"])
    ill = b["by_reason"].get("ill-formed", 0)
    ill_pct = round(100 * ill / b["attempted"], 1) if b["attempted"] else 0.0
    return [
        row("nearmiss.per_example", a["mean"], want, ">=",
            f"mean verified near-misses available to a training example{on}: mutations of ITS OWN "
            f"dependencies, over {a['n_examples']} examples ({a.get('basis', '')}). "
            f"median {a['median']}, {a['frac_at_least_3']} have at least 3, "
            f"{a['frac_with_none']} have NONE. "
            f"WHERE THE SHORTFALL IS, because the number alone does not say: "
            f"{a['zero_dep_frac']} of examples have no dependency at all and can never have a "
            "near-miss however large the bank grows — the tier is defined as a mutation of a true "
            f"dependency. Over the examples that DO have one the mean is {a['mean_with_deps']}. "
            f"The other lever is premise coverage: {b['n_premises_covered']} of "
            f"{b['n_premises']} attempted premises ({b['premise_coverage']}) yielded at least one "
            f"surviving mutant, so roughly half the dependency slots point at a premise the bank "
            f"cannot mutate. At full premise coverage the same yield would give about "
            f"{_ceiling(a, b):.2f} — i.e. the gate is reachable by widening the OPERATORS, not by "
            f"growing the pass, and {ill} of the {b['attempted']} classified candidates "
            f"({ill_pct}%) died `ill-formed` before any mathematics was asked of them",
            a["mean"] >= want),
        row("nearmiss.per_example_with_deps", a["mean_with_deps"], "—", "report-only",
            f"the same mean over only the {round((1 - a['zero_dep_frac']) * a['n_examples'])} "
            "examples that have at least one dependency. Reported beside the gated figure because "
            "the two answer different questions: this one measures the BANK, and the gated one "
            "measures the bank against a corpus a third of which has nothing to mutate"),
        row("nearmiss.reject_frac", b["reject_frac"], "—", "report-only",
            f"{b['attempted'] - b['accepted']} of {b['attempted']} candidate mutants failed at "
            f"least one of the three sides. Outcomes: {reasons}. The artifact holds {n_rows} rows "
            f"in all: the {b['attempted']} classified candidates plus {b['n_context_failed']} "
            "`context-failed`, where the premise's own file context did not elaborate and no "
            "candidate was judged — stated here rather than silently excluded from the "
            "denominator (WR-41). A bounded battery makes this a "
            "one-sided error in the safe direction — a mutant that IS equivalent but that the "
            "battery cannot see survives, so the bound inflates the bank rather than corrupting "
            "the corpus"),
        row("nearmiss.per_operator_yield", json.dumps(
            {k: v["yield"] for k, v in sorted(b["by_op"].items())}), "—", "report-only",
            f"§7.1 names four mutation families and this pass runs {len(detail['operators'])}; a "
            f"single yield would hide a family that never produces a surviving mutant. {per_op}"),
        row("nearmiss.premise_coverage", b["premise_coverage"], "—", "report-only",
            f"{b['n_premises_covered']} of {b['n_premises']} premises attempted have at least one "
            f"verified near-miss. {b['n_context_failed']} premises had a file context that did not "
            "elaborate — an S2/S3 fact about the file, counted outside `attempted` rather than "
            "charged to a mutation"),
        row("nearmiss.three_sided_frac", round(
            b["by_reason"].get("ok", 0) / b["accepted"], 4) if b["accepted"] else 0.0,
            "—", "report-only",
            f"of {b['accepted']} accepted mutants, the fraction side 3 actually returned a verdict "
            f"on. THE REST SPLIT TWO WAYS AND THE SPLIT MATTERS: {b['n_eq_na_unchanged']} left the "
            "conclusion unchanged, so side 3 is `X ↔ X` and vacuous BY CONSTRUCTION — that is the "
            f"whole binder-mutation family and it is fine. The other {b['n_eq_na_undecided']} "
            "DID change their conclusion, side 3 was posed, and the equivalence goal itself failed "
            "to elaborate: undecided, not not-applicable, and weaker evidence than either. Both "
            "were stored under one reason string until a test asserted `ok-eq-na` implied an "
            "unchanged conclusion and found the ones where it did not"),
        row("nearmiss.primed_name_frac", b["primed_frac"], "—", "report-only",
            f"mutants whose name fell back to a prime, against mathlib's own primed-name rate of "
            f"{detail['mathlib_primed_frac']} over the same premises. A tier where every slot ends "
            "in `'` is one a model filters on a single character; the per-operator renaming exists "
            "to keep this near the corpus's own rate"),
        row("nearmiss.bank_size", detail["n_banked_premises"], "—", "report-only",
            f"premises with at least one verified near-miss, of {detail['n_target_premises']} "
            f"cited THEOREMS over {detail['n_target_modules']} modules. Definitions are excluded: "
            "they are cited and occupy slots, but a mutated `def` is not a mutated fact and side 1 "
            "rejects every one of them"),
        row("nearmiss.membership_coverage", c["membership_coverage"], "—", "report-only",
            f"the fraction of the corpus's {c['n_memberships']} dep-set MEMBERSHIPS whose premise "
            f"is in this pass's population — {c['n_selected']} of {c['n_cited']} cited names. "
            + (f"Capped at the {c['top_cited']} most-cited; the cap is reported rather than left "
               "to be inferred from the bank's size. " if c["top_cited"] else
               "No citation cap: every cited theorem with a source record is in. ")
            + f"The ceiling is {c['theorem_membership_frac']} either way, because that is the "
              "share of citations that go to THEOREMS — the rest are definitions, which have no "
              "near-miss"),
        row("nearmiss.repl_commands", b["n_commands"], "—", "report-only",
            f"REPL commands over the pass, {b['repl_seconds']} s of elaboration in "
            f"{detail['run'].get('wall_s', 0)} s wall at {detail['run'].get('pool', {}).get('n_workers', '?')} "
            "workers. Each mutant costs up to three: well-formed, not provable, not equivalent"),
    ]


# ══ S8 — the per-epoch assembler ═════════════════════════════════════════════════════════════════
def cmd_goldhyp(args: argparse.Namespace) -> int:
    """GAP-M2-008: the gold proofs re-elaborated against hypothesis-style targets.

    Three modes, in the pre-registered order, each writing its own directory so no later run
    overwrites an earlier population's evidence:

      --fixture     the 200-row gold-oracle fixture — the shakeout, no gate claim from it
      --sample N    a stratified sample (|deps| bucket × universe-mentioning deps), control arm on
      (neither)     the full pass over every eligible target, control arm off

    The gate binds on the largest population measured at claim time; `measurements.json` in each
    directory says which population produced it.
    """
    from scmd.data.goldhyp import (GOLDHYP_CHUNK, build_goldhyp, goldhyp_measurements,
                                   goldhyp_targets, run_fixture, stratified_sample, summarise)
    from scmd.lean.corpus import ARTIFACT_DIRS, read_fixture
    from scmd.lean.hypo import load_bank
    from scmd.lean.repl import LeanPaths

    cfg, records, deps = _corpus_inputs(args)
    bank_path = Path(args.bank) if args.bank else \
        Path(cfg.corpus_root) / ARTIFACT_DIRS["hypo"] / "hypo.jsonl"
    if not bank_path.is_file():
        raise SystemExit(f"no hypothesis bank at {bank_path}. Run `make hypo-bank` first — a slot "
                         "cannot be built from a rendering that does not exist.")
    bank = load_bank(bank_path)
    paths = LeanPaths.from_host(cfg)
    base_out = Path(args.out) if args.out else measure_dir("goldhyp", cfg.data_root)
    t0 = time.time()

    if args.fixture:
        rows = read_fixture(repo_root() / "tests" / "fixtures" / "gold_oracle.jsonl")
        out_dir = base_out / "fixture"
        out_dir.mkdir(parents=True, exist_ok=True)
        print(f"fixture: {len(rows)} oracle rows, control arm on\nout: {out_dir}", flush=True)
        rep = run_fixture(paths, rows, cfg.lean.mathlib_root, bank,
                          on_result=lambda _r, res: print(
                              f"  {'ok ' if res.get('ok') else res.get('skip') or res.get('class', 'CTX'):12s}"
                              f" {res['full_name']}", flush=True) if args.verbose else None)
        (out_dir / "ORACLE.json").write_text(json.dumps(rep, indent=2, sort_keys=True) + "\n",
                                             encoding="utf-8")
        stats_d, coverage = rep["stats"], None
        population = f"the {len(rows)}-row gold-oracle fixture (shakeout)"
        ms = goldhyp_measurements(_stats_from_dict(stats_d), _gate_thresholds("S7b"),
                                  population=population, host=cfg.name)
    else:
        targets, coverage = goldhyp_targets(records, deps, bank_names=bank)
        n_all = sum(len(v) for v in targets.values())
        if args.sample:
            targets = stratified_sample(targets, bank, args.sample, seed=args.seed)
            out_dir = base_out / f"sample_{args.sample}_seed{args.seed}"
            control = not args.no_control
            population = (f"a stratified sample of "
                          f"{sum(len(v) for v in targets.values())} of {n_all} eligible targets "
                          f"(seed {args.seed})")
        else:
            out_dir = base_out / "full"
            control = bool(args.control)
            population = f"all {n_all} eligible targets"
        out_dir.mkdir(parents=True, exist_ok=True)
        n = sum(len(v) for v in targets.values())
        print(f"targets: {n} over {len(targets)} module(s); coverage {coverage}\n"
              f"out: {out_dir}", flush=True)
        stats_run = build_goldhyp(paths, out_dir, bank, targets=targets,
                                  mathlib_root=cfg.lean.mathlib_root, sources=cfg.lean.sources,
                                  workers=args.workers,
                                  limit=args.limit, resume=not args.no_resume, control=control,
                                  chunk=args.chunk or GOLDHYP_CHUNK,
                                  record_code=bool(args.sample),
                                  on_progress=lambda m: print(m, file=sys.stderr, flush=True))
        (out_dir / "RUN.json").write_text(json.dumps(stats_run.as_dict(), indent=2,
                                                     sort_keys=True) + "\n", encoding="utf-8")
        st = summarise(out_dir / "goldhyp.jsonl")
        ms = goldhyp_measurements(st, _gate_thresholds("S7b"), population=population,
                                  coverage=coverage, host=cfg.name)
        stats_d = st.as_dict()

    for m in ms:
        print(f"  {m['verdict'].upper():4s} {m['key']:32s} {m['measured']!s:>12s} "
              f"{m['tol']} {m['target']}")
    detail = {"host": cfg.name, "out": str(out_dir), "population": population,
              "coverage": coverage, "stats": stats_d, "bank": str(bank_path),
              "wall_s": round(time.time() - t0, 1)}
    (out_dir / "measurements.json").write_text(json.dumps(ms, indent=2, sort_keys=True) + "\n",
                                               encoding="utf-8")
    (out_dir / "SUMMARY.json").write_text(
        json.dumps({"measurements": ms, "detail": detail}, indent=2, sort_keys=True) + "\n",
        encoding="utf-8")
    print(f"wrote {out_dir / 'measurements.json'} and {out_dir / 'SUMMARY.json'}")
    # A FAILED gate here is the fork clause firing. Exit non-zero so nothing scripts past it —
    # the substrate decision belongs to the maintainer (R12), not to whatever ran this.
    return 1 if any(m["verdict"] == "fail" for m in ms) else 0


def _stats_from_dict(d: dict[str, Any]) -> Any:
    """Rehydrate `GoldHypStats` from `run_fixture`'s serialised form."""
    from scmd.data.goldhyp import GoldHypStats

    st = GoldHypStats()
    for k in ("n_rows", "n_attempted", "n_ok", "n_failed", "n_context_failed",
              "n_control", "n_control_ok", "n_shared", "n_shared_ok"):
        setattr(st, k, int(d.get(k) or 0))
    st.by_class = dict(d.get("by_class") or {})
    st.by_class_control = dict(d.get("by_class_control") or {})
    st.by_class_shared = dict(d.get("by_class_shared") or {})
    st.skips = dict(d.get("skips") or {})
    st.errors = dict(d.get("errors") or {})
    return st


def cmd_assemble(args: argparse.Namespace) -> int:
    """§7 step 5 over the real shard: slot uniformity, the `K` draw, and dataloader throughput."""
    from scmd.data.assemble import gold_slot_histogram
    from scmd.data.dataset import EpochSpec, ScmdDataset, build_slot_tokens, collate
    from scmd.data.distractors import PremisePools
    from scmd.data.premise import SOURCE, premise_rest
    from scmd.data.shard import ShardReader
    from scmd.tok.corpus import load_deps

    cfg, records, deps_path = _corpus_inputs(args)
    shard_dir = measure_dir("shards", cfg.data_root)
    if not (shard_dir / "manifest.json").is_file():
        raise SystemExit(f"no shard at {shard_dir}; run `make shards` first")

    t0 = time.time()
    types, _cited = premise_universe(records, deps_path)
    # The slot's REST, not the whole slot: since S8b the leading name is randomised per example and
    # prepended at assembly, so what a lookup can hold per premise is everything after it.
    premise_rests = {n: premise_rest(n, pp, style=SOURCE, stmt_source=src)
                     for n, (pp, src) in types.items()}
    premise_text = {n: n + r for n, r in premise_rests.items()}   # BM25 queries read the whole slot
    # THE TARGETS' MODULES TOO, and in the SAME pass — `records.jsonl` is 707 MB and a second walk
    # to learn one column would cost more than the tier it feeds. `siblings_of` looks up the
    # TARGET's module, and a target no theorem cites is not in the premise universe, so keying the
    # map on the universe alone left 108,165 of 192,836 targets with no file at all (GAP-M2-012).
    # `drawable` keeps the DRAW confined to the universe, which is the constraint that made the two
    # sets look like one: a slot must be renderable, a lookup key need not be.
    reader = ShardReader(shard_dir)
    module_of = _modules_of(records, set(premise_rests) | set(reader.decls))
    print(f"universe {len(premise_rests)} premises, {len(reader.decls)} targets",
          file=sys.stderr, flush=True)

    pools = PremisePools.build(module_of, drawable=set(premise_rests))
    if args.pure:
        from scmd.tok.pure import PureTokenizer
        tok = PureTokenizer.from_artifact(args.which)
    else:
        from scmd.tok.hf import LeanTokenizer
        tok = LeanTokenizer.from_artifact(args.which)
    slot_tokens = build_slot_tokens(premise_rests, tok)
    name_pool, collision_table = _name_pool(cfg, tok, seed=args.seed)
    print(f"name pool {len(name_pool)} names, widened {name_pool.widened}, "
          f"max {name_pool.name_lp} tokens", file=sys.stderr, flush=True)
    print(f"slot tokens {len(slot_tokens)} in {time.time() - t0:.0f}s", file=sys.stderr, flush=True)

    deps_by_decl = load_deps(deps_path)
    n = min(args.examples, len(reader))
    examples = [{**reader.example(i), "deps": list(deps_by_decl.get(reader.decls[i], ()))}
                for i in range(n)]

    # The BM25 hard-negative lists, for the sampled targets only. Building them for all 160,654
    # would be ~80 minutes of scoring; the plan puts that ONCE beside the shard rather than in a
    # measurement pass, and the sample is what this pass is about.
    out_dir = Path(args.out) if args.out else measure_dir("assemble", cfg.data_root)
    query_text = _target_texts(records, {ex["decl"] for ex in examples})
    n_no_query = sum(1 for ex in examples if ex["decl"] not in query_text)
    print(f"targets with a statement to query by: {len(query_text)} of {len(examples)}",
          file=sys.stderr, flush=True)
    # THE CACHE MUST BE ABLE TO FILL THE TIER, or the gate measures our own provisioning.
    # `retrieval_hard` draws only from this precomputed list, so a list shorter than the tier's
    # maximum demand caps it silently and the shortfall redistributes — which is exactly what
    # `mixture_realised_maxdev` then reports as a corpus finding. The demand is the endpoint weight
    # at `K_MAX` with no gold slots: ceil(0.65 x 64) = 42 under the 3-tier endpoint, against the 24
    # that sufficed while the weight was 0.35 (ceil(0.35 x 64) = 23). Derived, not chosen.
    need = math.ceil(max(CURRICULUM_END) * K_MAX)
    if args.hard_k and args.hard_k < need:
        raise SystemExit(
            f"--hard-k {args.hard_k} cannot fill the retrieval_hard tier: the curriculum endpoint "
            f"{tuple(CURRICULUM_END)} asks for up to {need} of K_MAX={K_MAX} slots, so the tier "
            f"would be capped by this cache rather than by the corpus and the realised mixture "
            f"would miss its gate for a reason that is ours. Pass --hard-k {K_MAX}.")
    hard_by_decl = (_hard_lists(premise_text, examples, k=args.hard_k, query_text=query_text,
                                cache=out_dir / "hard_negatives.json")
                    if args.hard_k else {})
    n_no_hard = sum(1 for v in hard_by_decl.values() if not v)

    # `batch_golden.npz` FIRST, before the two long legs. It is S8's committed artifact — every
    # property this module has is a property of an ARRAY, and an array is the one thing a test can
    # compare exactly — but the reason it is built HERE is cheaper than that: it exercises the whole
    # assembly path over eight examples in a second, so a wiring error surfaces now instead of 25
    # minutes into a histogram. S8b's `names=` argument reached `gold_slot_histogram` and
    # `ScmdDataset` and not this call, and the run that found it had already done both long legs.
    from scmd.data.dataset import golden_batch, write_golden
    gpath = repo_root() / "tests" / "fixtures" / "batch_golden.npz"
    gb = golden_batch(reader, pools=pools, slot_tokens=slot_tokens, deps_by_decl=deps_by_decl,
                      hard_by_decl=hard_by_decl, names=name_pool)
    write_golden(gpath, gb)
    print(f"golden batch -> {gpath} ({gpath.stat().st_size / 1024:.0f} KB)",
          file=sys.stderr, flush=True)

    hists = {}
    for progress in (0.0, 1.0):
        h = gold_slot_histogram(examples, pools=pools, slot_tokens=slot_tokens, names=name_pool,
                                vocab_size=reader.manifest.geometry.vocab_size,
                                hard_by_decl=hard_by_decl, progress=progress, seed=args.seed)
        hists[str(progress)] = h.as_dict()

    # PURITY, on the artifact rather than on a fixture: epoch 37 built alone must equal epoch 37
    # built after 0..36. The gate names this and it is the one property a dataloader can silently
    # break by threading a stream through a worker.
    ds = ScmdDataset(reader, pools=pools, slot_tokens=slot_tokens, deps_by_decl=deps_by_decl,
                     names=name_pool,
                     hard_by_decl=hard_by_decl, spec=EpochSpec(args.seed, 37))
    alone = [ds[i].names for i in range(200)]
    for e in range(37):
        d_e = ds.epoch(e)
        [d_e[i] for i in range(20)]
    in_seq = [ds[i].names for i in range(200)]
    pure = alone == in_seq

    rate = _dataloader_rate(ds, batch=args.batch, n=args.throughput_examples,
                            workers=args.workers)


    detail: dict[str, Any] = {
        "host": cfg.name, "n_examples": n, "n_universe": len(premise_text),
        "names": {**name_pool.morphology(), "widened": name_pool.widened,
                  "seed": name_pool.seed, "collisions": len(name_pool.collisions(collision_table))},
        # WHICH BLOCK JUDGED THIS ARTIFACT. S8 and S8b write the same directory over two different
        # corpora, so without this the file is stage-ambiguous on disk and the next reader judges
        # corpus_v2's figures by `[S8]`'s bounds — which is a test failure that describes a path
        # collision rather than a finding.
        "stage": args.stage,
        "seed": args.seed, "which": args.which,
        "hist": hists, "epoch37_pure": pure, "throughput": rate,
        "batch": args.batch, "hard_k": args.hard_k,
        "n_no_query": n_no_query, "n_no_hard": n_no_hard,
        "golden_sha": __import__("scmd.common.ids", fromlist=["x"]).sha256_file(gpath)[:16],
        "wall_s": round(time.time() - t0, 1),
    }
    ms = assemble_measurements(detail, _gate_thresholds(args.stage))
    return _emit(ms, detail, out_dir)


def _name_pool(cfg: Any, tok: Any, *, size: int = 65536, seed: int = 0) -> tuple[Any, set[str]]:
    """The randomised slot-name pool, built against the REAL public name table.

    Every one of the 488,820 names `import Mathlib` makes reachable is banned, premise and ambient
    alike — `[S7b].name_collision_max = 0`, whose universe is corrected to the public total because
    a collision only needs the name to EXIST and the ambient half owns 45.4% of every root name four
    characters or shorter. Built once per pass, ~1.5 s.

    Returns the table beside the pool so the gate can be re-checked against it rather than trusted
    from `build`'s own argument: the same object twice is not a check, and the figure the report
    carries has to be about the pool that shipped.
    """
    from scmd.data.names import NamePool
    from scmd.lean.ambient import NameUniverse

    tsv = Path(cfg.data_root) / "lean" / "env_names_v1.tsv"
    if not tsv.is_file():
        raise SystemExit(
            f"no {tsv}. The name pool is checked against the whole public name table, and a pool "
            "built against nothing would collide silently — run `python -m scmd.lean.cli env-names`.")
    u = NameUniverse.load(tsv)
    table = set(u.modules)
    return NamePool.build(tok, size=size, seed=seed, taken=table), table


def _modules_of(records_path: Path, wanted: set[str]) -> dict[str, str]:
    """`premise -> defining module`, for the `sibling` tier. One pass, no Lean."""
    out: dict[str, str] = {}
    with records_path.open(encoding="utf-8") as fh:
        for line in fh:
            rec = json.loads(line)
            mod = rec.get("module") or ""
            for d in (rec.get("decls") or ()):
                name = d.get("full_name")
                if name in wanted and name not in out:
                    out[name] = d.get("module") or mod
    # A premise with no record still needs a module key or `siblings_of` would drop it silently.
    for n in wanted - set(out):
        out[n] = n.rpartition(".")[0] or "?"
    return out


def _decls_with_deps(deps_path: Path) -> set[str]:
    """Every declaration whose dependency set is non-empty. The BM25 sweep's eligible targets."""
    out: set[str] = set()
    with deps_path.open(encoding="utf-8") as fh:
        for line in fh:
            for r in (json.loads(line).get("decls") or ()):
                if r.get("deps"):
                    out.add(r["full_name"])
    return out


def _target_texts(records_path: Path, wanted: set[str]) -> dict[str, str]:
    """`declaration -> its own rendered statement`, for every TARGET the shard carries.

    THE QUERY IS THE TARGET'S STATEMENT AND NOT A LOOKUP IN THE PREMISE UNIVERSE. The first version
    of this pass took the BM25 query from `premise_text`, which is keyed by the names some dep set
    CITES — so a target no theorem cites had no query, got no `retrieval-hard` negatives, and its
    shortfall was silently redistributed to the easier tiers. Measured: the cache held 66,880 lists
    for 160,654 examples, so **58% of training examples lost the tier entirely** and nothing said
    so. The two populations are different by construction (a target need not be a premise), and the
    rendering is `build.target_text` either way, so `TARGET` and `BASE` stay one language.
    """
    from scmd.data.build import target_text

    out: dict[str, str] = {}
    with records_path.open(encoding="utf-8") as fh:
        for line in fh:
            for d in (json.loads(line).get("decls") or ()):
                name = d.get("full_name")
                if name in wanted and name not in out:
                    out[name] = target_text(d)
    return out


def _hard_lists(premise_text: dict[str, str], examples: list[dict[str, Any]],
                *, k: int, query_text: dict[str, str] | None = None,
                cache: Path | None = None) -> dict[str, list[str]]:
    """Top-`k` BM25 non-dependencies per target. S7's tier, precomputed ONCE as §7 intends.

    CACHED ON DISK, because that is what "once" means. The lists are a deterministic function of the
    premise universe, the shipped `(k1, b)` and each target's gold set — nothing per epoch and
    nothing per seed — and computing them costs ~30 ms per target, which is 80 minutes over the
    corpus and two thirds of this pass's wall time. The cache key records `k` and the universe size,
    so a cache built for a different tier width or a different corpus is refused rather than reused.
    """
    from scmd.data.bm25 import Bm25Params, build_index, statement_terms

    queries = query_text if query_text is not None else premise_text
    key = {"k": k, "n_docs": len(premise_text), "k1": 20.0, "b": 1.0, "basis": "target_text_v2"}
    if cache is not None and cache.is_file():
        try:
            doc = json.loads(cache.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            doc = {}
        if doc.get("key") == key:
            have = doc.get("lists", {})
            # EVERY example must be present, not merely enough of them. A cache built over a
            # different (smaller) target set is exactly what hid the missing-query defect.
            if have and all(ex["decl"] in have for ex in examples):
                print(f"hard lists: reusing {cache} ({len(have)} targets)",
                      file=sys.stderr, flush=True)
                return {ex["decl"]: have[ex["decl"]] for ex in examples}

    ix = build_index(premise_text, params=Bm25Params(k1=key["k1"], b=key["b"]))
    out: dict[str, list[str]] = {}
    for i, ex in enumerate(examples):
        decl = ex["decl"]
        text = queries.get(decl)
        if text is None:
            # A target with no rendered statement cannot be queried. Counted, never skipped
            # silently: an empty list here is a slot the `retrieval-hard` tier cannot fill.
            out[decl] = []
            continue
        q = statement_terms(text)
        out[decl] = [n for n, _s in ix.top(q, k, exclude=[decl, *ex["deps"]])]
        if i and i % 20000 == 0:
            print(f"hard lists: {i}/{len(examples)}", file=sys.stderr, flush=True)
    if cache is not None:
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps({"key": key, "lists": out}), encoding="utf-8")
        print(f"hard lists: wrote {cache} ({cache.stat().st_size / 1e6:.0f} MB)",
              file=sys.stderr, flush=True)
    return out


def _dataloader_rate(ds: Any, *, batch: int, n: int, workers: int = 6) -> dict[str, Any]:
    """Examples/s, single-process AND through a real `DataLoader` with `workers` workers.

    THE GATE NAMES A CONFIGURATION AND THE MEASUREMENT HAS TO MATCH IT. `dataloader_ex_per_s_min`
    is "3x the pilot's measured 235.8 ex/s, so data is never the limit" and the plan's clause is
    "dataloader >= 3x 235.8 ex/s WITH 6 WORKERS". Reporting the single-process rate against that
    threshold is the WR-27 mistake in a new place: a number compared to a bound defined for a
    different configuration, where nothing would have changed had the number come back at half.
    So both are measured, the six-worker one is what the gate judges, and the single-process one is
    reported beside it as the per-worker figure it is.

    Falls back to single-process-only where torch is absent — the Lean-only hosts have no torch and
    the rest of this pass must still run there. The fallback is RECORDED, so a report cannot claim a
    six-worker figure it never took.
    """
    from scmd.data.dataset import collate

    n = min(n, len(ds))
    t0 = time.perf_counter()
    done = 0
    while done < n:
        chunk = [ds[i] for i in range(done, min(n, done + batch))]
        collate(chunk, pad_id=0)
        done += len(chunk)
    el = time.perf_counter() - t0
    single = round(done / el, 1) if el else 0.0

    out: dict[str, Any] = {"single_process": single, "workers": workers, "batch": batch,
                           "n": done, "multiproc": None, "why": ""}
    try:
        import torch  # noqa: F401
        from torch.utils.data import DataLoader
    except Exception as exc:  # noqa: BLE001
        out["why"] = f"no torch on this host ({type(exc).__name__}); six-worker figure not taken"
        return out

    from scmd.data.dataset import collate as _c

    loader = DataLoader(ds.torch_dataset(), batch_size=batch, num_workers=workers,
                        collate_fn=lambda b: _c(b, pad_id=0), shuffle=False,
                        persistent_workers=False)
    seen, t0 = 0, time.perf_counter()
    for b in loader:
        seen += len(b["decls"])
        if seen >= n:
            break
    el = time.perf_counter() - t0
    out["multiproc"] = round(seen / el, 1) if el else 0.0
    out["n_multiproc"] = seen
    return out


def _mix(h: dict[str, Any]) -> dict[str, float]:
    """Realised tier mixture over the DISTRACTOR slots — `gold` is not part of the mixture."""
    m = {t: v for t, v in h["tier_mix"].items() if t != "gold"}
    tot = sum(m.values()) or 1.0
    return {t: round(v / tot, 4) for t, v in sorted(m.items())}


def _mix_dev(h: dict[str, Any]) -> float:
    """Max |realised - nominal| at the curriculum endpoint, over `DISTRACTOR_TIERS`."""
    from scmd.common.schemas import CURRICULUM_END, DISTRACTOR_TIERS

    got = _mix(h)
    return round(max(abs(got.get(t, 0.0) - float(w))
                     for t, w in zip(DISTRACTOR_TIERS, CURRICULUM_END)), 4)


def _achv_dev(h: dict[str, Any]) -> float:
    """Max |realised - achievable|, over `DISTRACTOR_TIERS`. The sampler's own error.

    Falls back to `_mix_dev` when the pass carried no supply figures — an artifact written before
    the draw recorded them is judged by the only comparison it can support, rather than silently
    scoring 0.0 and passing a gate it never measured.
    """
    from scmd.common.schemas import DISTRACTOR_TIERS

    achievable = h.get("achievable_mix")
    if not achievable:
        return _mix_dev(h)
    got = _mix(h)
    return round(max(abs(got.get(t, 0.0) - float(achievable.get(t, 0.0)))
                     for t in DISTRACTOR_TIERS), 4)


def _sigma(n: int, p: float = 0.25) -> float:
    """One binomial sigma at `p` over `n` draws. So a deviation can be stated in sigmas of ITS OWN
    sample rather than of the one a threshold was written for."""
    return (p * (1.0 - p) / n) ** 0.5 if n else 0.0


def assemble_measurements(detail: dict[str, Any], gate: dict[str, Any]) -> list[dict[str, Any]]:
    from scmd.common.schemas import CURRICULUM_END, CURRICULUM_START, DISTRACTOR_TIERS

    h0, h1 = detail["hist"]["0.0"], detail["hist"]["1.0"]
    on = f" [{detail['host']}]" if detail.get("host") else ""
    #: `None` when the stage's own block does not gate the mixture — `[S8]` did not, `[S8b]` does.
    #: Read from the gate rather than from the stage name, so the row is gated exactly where a
    #: threshold was pre-registered for it and report-only everywhere else.
    mix_max = (float(gate["mixture_realised_maxdev"])
               if "mixture_realised_maxdev" in gate else None)
    #: The two rows P4's entry ADDED rather than moved (GAP-M2-011, GAP-M2-012). Both isolate the
    #: sampler from the corpus, and both carry the SAME 0.0041 the corpus-facing rows carry — the
    #: point is which quantity the budget is spent on, not how much of it there is.
    drawn_max = float(gate["k_drawn_maxdev"]) if "k_drawn_maxdev" in gate else None
    achv_max = (float(gate["mixture_vs_achievable_maxdev"])
                if "mixture_vs_achievable_maxdev" in gate else None)

    def row(key, measured, target, tol, source, ok=None):
        return {"key": key, "measured": measured, "target": target, "tol": tol, "source": source,
                "verdict": "pass" if (ok is None or ok) else "fail"}

    chi_max = float(gate["slot_chi2_max"])
    worst_k = max(h1["chi2"], key=lambda k: h1["chi2"][k]) if h1["chi2"] else "0"
    worst = float(h1["chi2"].get(worst_k, 0.0))
    kdev = float(h1["k_freq_maxdev"])
    kdev_max = float(gate["k_freq_maxdev"])
    dev_max = float(gate["slot_obs_over_exp_maxdev"])
    obs_dev = max((float(v) for v in h1["obs_over_exp_maxdev"].values()), default=0.0)
    tp = detail["throughput"]
    rate_min = float(gate["dataloader_ex_per_s_min"])
    have_mp = tp.get("multiproc") is not None
    rate = float(tp["multiproc"]) if have_mp else float(tp["single_process"])
    return [
        row("assemble.slot_chi2", round(worst, 4), chi_max, "<=",
            f"worst chi-square over K in {{8,16,32,64}}{on} is K={worst_k}, seeded at "
            f"{detail['seed']} over {detail['n_examples']} examples at the END of the curriculum. "
            f"df = K-1, and the threshold is chi2 < {chi_max} at p = 0.001 for df = 63. §7.1 makes "
            "slot uniformity mandatory: the named failure is the pointer head learning a position "
            f"prior. All K: {h1['chi2']}",
            worst <= chi_max),
        row("assemble.slot_obs_over_exp_maxdev", round(obs_dev, 4), dev_max, "<=",
            f"max |observed/expected - 1| over every slot at every K: {h1['obs_over_exp_maxdev']}. "
            "The chi-square can pass on a distribution with one badly-off slot; this cannot",
            obs_dev <= dev_max),
        row("assemble.k_freq_maxdev", round(kdev, 6), kdev_max, "<=",
            f"max |P(K=c) - 1/4| over {{8,16,32,64}} in {detail['n_examples']} REALISED arities: "
            f"{h1['k_freq']}. §7.1 varies K per example so the model generalises across BASE sizes "
            f"rather than overfitting one arity. "
            f"THE DEVIATION IS NOT THE SAMPLER. `choose_k` alone gives "
            f"{h1['k_drawn_maxdev']} ({h1['k_drawn_maxdev'] / _sigma(detail['n_examples']):.2f} "
            f"sigma) over the same draws; the realised figure is "
            f"{kdev / _sigma(detail['n_examples']):.2f} sigma because §3's sufficiency guarantee "
            f"RAISES K for the {h1['n_k_raised']} examples whose gold set does not fit the draw — "
            "an example with 9 dependencies cannot have K=8, so K=8 runs a deficit and K=16 a "
            "surplus. That is a fact about mathlib's dependency tail, not about the draw, and "
            "truncating instead would make §3's guarantee false. "
            f"Drawn: {h1['k_drawn_freq']}. "
            f"The bound {kdev_max} is `gates.toml`'s 3 sigma at p=0.25 for n=100,000 and this pass "
            f"drew {detail['n_examples']}, where one sigma is {_sigma(detail['n_examples']):.6f} — "
            "the pre-registered bound decides, but passing a bound computed for a smaller sample is "
            "a weaker statement than 'within 3 sigma' and the two are not the same claim",
            kdev <= kdev_max),
        row("assemble.k_drawn_maxdev", h1["k_drawn_maxdev"],
            drawn_max if drawn_max is not None else "—",
            "<=" if drawn_max is not None else "report-only",
            f"the same deviation over what `choose_k` DREW, before the sufficiency correction: "
            f"{h1['k_drawn_freq']}. This is the number that measures the sampler, and it is the one "
            "a bias in `random.choice` or in the seed derivation would move. "
            + ("GATED at P4's entry (GAP-M2-011). The bound is NOT a new number and NOT a wider "
               f"one: it is {drawn_max}, the same 3 sigma at p=0.25 that `k_freq_maxdev` carries, "
               "now also applied to the quantity §7.1's `K ~ U{8,16,32,64}` is actually a claim "
               "about. The realised row is left gated at its own bound and left RED — widening a "
               "bar that fired, or swapping the gated row for this one, is the move WR-20 refuses, "
               "and neither is needed to state the finding. Two rows, two questions: is the "
               "sampler uniform (here) and does the corpus let the model see a uniform arity "
               "(there, and it does not)"
               if drawn_max is not None else
               "Report-only: this stage's block carries no `k_drawn_maxdev`"),
            drawn_max is None or float(h1["k_drawn_maxdev"]) <= drawn_max),
        row("assemble.dataloader_ex_per_s", rate, rate_min, ">=",
            (f"a real `DataLoader` with {tp['workers']} workers at batch {tp['batch']}{on}, over "
             f"{tp.get('n_multiproc', 0)} examples. Single-process on the same host is "
             f"{tp['single_process']} ex/s, which is the per-worker figure. The gate is {rate_min} "
             "= 3x the pilot's measured 235.8 ex/s, so data is never the limit"
             if have_mp else
             f"SINGLE-PROCESS ONLY at batch {tp['batch']}{on} — {tp['why']}. The gate names a "
             f"6-worker configuration and this is not it, so the comparison below is against a "
             "bound defined for a different setup and the figure is a LOWER bound on what the "
             "gate asks about"),
            rate >= rate_min),
        row("assemble.dataloader_single_process", tp["single_process"], "—", "report-only",
            "assembly + collate in one process, which is what each of the six workers runs. Kept "
            "beside the fleet figure because scaling is the claim: if the two are not ~6x apart, "
            "the workers are contending on something rather than assembling"),
        row("assemble.epoch37_pure", detail["epoch37_pure"], True, "==",
            "epoch 37 built ALONE against epoch 37 built after epochs 0..36, over 200 examples: "
            "identical slot contents. §7.2's data-ceiling argument and §9's ablations both need an "
            "epoch to be reproducible from its NUMBER rather than from a replayed stream",
            bool(detail["epoch37_pure"])),
        row("assemble.batch_golden_sha", detail["golden_sha"], "—", "report-only",
            "sha256 of `tests/fixtures/batch_golden.npz`, assembled at the pinned "
            "`(seed=0, epoch=7)` over eight fixed indices. Epoch 7 rather than 0 because epoch 0 "
            "is the curriculum's start, where the near-miss weight is 0.00 and the mixture "
            "exercises three tiers instead of four"),
        row("assemble.retrieval_hard_coverage",
            round(1.0 - detail["n_no_hard"] / detail["n_examples"], 6)
            if detail["n_examples"] else 0.0, "—", "report-only",
            f"targets with a non-empty BM25 hard-negative list: "
            f"{detail['n_examples'] - detail['n_no_hard']} of {detail['n_examples']}. "
            f"{detail['n_no_query']} have no rendered statement to query by at all. THIS ROW EXISTS "
            "BECAUSE IT WAS ONCE 0.42 WITHOUT ANYONE KNOWING: the query was taken from the PREMISE "
            "universe, keyed by the names some dep set cites, so a target no theorem cites had no "
            "query, drew no hard negatives, and its shortfall was redistributed to the easier tiers "
            "in silence. A tier that is absent for most of the corpus is not a tier, and the "
            "realised mixture below is the only place it would have shown"),
        row("assemble.tier_mix_maxdev", _mix_dev(h1), mix_max if mix_max is not None else "—",
            "<=" if mix_max is not None else "report-only",
            f"max |realised - nominal| over {len(DISTRACTOR_TIERS)} tiers at the END of the "
            f"curriculum, nominal {tuple(CURRICULUM_END)}. Realised: {_mix(h1)}. "
            + ("GATED at [S8b].mixture_realised_maxdev. Two things had to change before this could "
               "be a bar rather than a note. The near-miss tier is WITHDRAWN — it asked for 30% of "
               "~60 slots from a bank supplying 1.776 per example, so GAP-M2-005's 0.2618 measured "
               "a construction, not a sampler. And `tier_counts` now allocates its integer "
               "remainder STOCHASTICALLY off the example's own rng: largest-remainder is "
               "deterministic and biased toward the smallest weight at small K (at n=5 the exact "
               "split (0.5, 1.25, 3.25) hands the leftover to `random` every time), which over the "
               "real arity mix is maxdev 0.0033 against a 0.0041 bound — a gate measuring its own "
               "rounding rule. E[realised] = nominal now holds exactly, so a firing here means a "
               "POOL could not supply the mixture, which is a fact about mathlib"
               if mix_max is not None else
               "Report-only: this stage's gate block carries no `mixture_realised_maxdev`"),
            mix_max is None or _mix_dev(h1) <= mix_max),
        row("names.collision_count", int(detail["names"]["collisions"]),
            int(gate.get("name_collision_max", 0)), "<=",
            f"randomised slot names colliding with the 488,820-name PUBLIC table — premise and "
            f"ambient alike, since a collision only needs the name to EXIST. Pool of "
            f"{detail['names']['n']} at seed {detail['names']['seed']}. A collision is legal and "
            "SILENT under a hypothesis binder (it shadows the global, with no warning and no "
            "ambiguity even under `open`) and a hard redeclaration error under the minted fork, so "
            "zero is a memorisation bound in one arm and a legality bound in the other — and "
            "nothing in Lean will ever report one, which is why it is counted against a name table",
            int(detail["names"]["collisions"]) <= int(gate.get("name_collision_max", 0))),
        row("names.suffixed_frac", detail["names"]["suffixed_frac"],
            float(gate.get("names_suffixed_frac", 0.0735)),
            f"+/- {gate.get('names_suffixed_frac_tol', 0.010)}",
            "the generated suffix rate against mathlib's CITED last components (7.35%, [m] over "
            "110,181). GAP-M2-003 measured the withdrawn bank at 82.9% — a free classifier for the "
            "fake slot. Every name is generated now, so that version is unexpressible; what the "
            "band carries is §9's argument, that the inverted ablation pair must differ in "
            "MEMORABILITY alone or R1's number means neither arm. Shape is drawn before words are "
            "chosen, because the collision filter is itself a morphology filter: short names are "
            "mathlib constants and get rejected, which skewed a first pool to 0.0938 / 2.281",
            abs(detail["names"]["suffixed_frac"] - float(gate.get("names_suffixed_frac", 0.0735)))
            <= float(gate.get("names_suffixed_frac_tol", 0.010))),
        row("names.underscores_mean", detail["names"]["underscores_mean"],
            float(gate.get("names_underscores_mean", 1.888)),
            f"+/- {gate.get('names_underscores_mean_tol', 0.20)}",
            f"mean underscores in a generated name against the cited population's 1.888. "
            f"{detail['names']['widened']} of the pool's draws had to widen by one word: there are "
            "only 245 single words in the vocabulary and most ARE mathlib constants, so the cited "
            "population's 18.28% one-word share is not reachable by any collision-free generator. "
            "Counted rather than absorbed, so a future drift long has a cause",
            abs(detail["names"]["underscores_mean"]
                - float(gate.get("names_underscores_mean", 1.888)))
            <= float(gate.get("names_underscores_mean_tol", 0.20))),
        row("names.tokens_mean", detail["names"]["tokens_mean"], "—", "report-only",
            f"mean tokens per generated name at ms16k, max {detail['names']['tokens_max']} against "
            f"the NAME_LP budget. The mathlib name it replaces costs 7.193 mean — so the slot "
            "surface is SHORTER for the name and the Lp ladder was measured with the budget, not "
            "with the mathlib figure"),
        row("assemble.mixture_vs_achievable_maxdev", _achv_dev(h1),
            achv_max if achv_max is not None else "—",
            "<=" if achv_max is not None else "report-only",
            f"max |realised - ACHIEVABLE| over the distractor tiers at the curriculum end. "
            f"Achievable: {h1.get('achievable_mix')}, realised: {_mix(h1)}, nominal "
            f"{tuple(CURRICULUM_END)}. "
            + ("ADDED at P4's entry, not substituted (GAP-M2-012). The row above compares the "
               "realised mixture against §7.1's endpoint and so asks two questions at once: does "
               "the sampler ask for the right mixture, and can mathlib answer? The second is "
               "measured and the answer is no — the `sibling` tier's supply ceiling is 0.203288 "
               "as shipped against a demand of 0.250196, and the widest legal reading of \"same "
               "file / same namespace\" reaches only 0.233219, so no correct implementation can "
               "satisfy that bound. This row caps each tier at what its own pools offered, moves "
               "the deficit hardest-first exactly as `_redistribute` moves it, and asks whether "
               "the sampler delivered it. A firing HERE is ours. The row above stays gated, stays "
               "RED, and stays the record that the corpus cannot supply §7.1's mixture at K=64 — "
               "which is a §5.2 question about `K_MAX` and the endpoint, not a gate to widen. "
               "Supply is measured in the draw itself, not re-derived: `_take` returns the "
               "eligible count it already computed"
               if achv_max is not None else
               "Report-only: this stage's block carries no `mixture_vs_achievable_maxdev`"),
            achv_max is None or _achv_dev(h1) <= achv_max),
        row("assemble.tier_supply_ceiling", json.dumps(h1.get("achievable_mix") or {}), "—",
            "report-only",
            f"the mixture the corpus ALLOWS, over {sum((h1.get('want_by_tier') or {}).values())} "
            f"distractor slots asked for. Per tier, asked vs suppliable: "
            f"{ {t: [ (h1.get('want_by_tier') or {}).get(t), (h1.get('ceiling_by_tier') or {}).get(t) ] for t in DISTRACTOR_TIERS} }. "
            "`min(want, eligible)` summed over the corpus, eligible measured at the moment of each "
            "draw and therefore net of the harder tiers banned before it — so this is what the "
            "pools could really have given, not an upper bound computed in isolation. "
            "`tools/measure/sibling_supply.py` re-derives the same quantity independently"),
        row("assemble.tier_mix_start", json.dumps(h0["tier_mix"]), "—", "report-only",
            f"realised tier mixture at progress 0.0, against §7.1's nominal "
            f"{tuple(CURRICULUM_START)} over the distractor slots. `gold` is the true dependencies "
            "and is not part of the mixture"),
        row("assemble.tier_mix_end", json.dumps(h1["tier_mix"]), "—", "report-only",
            f"the same at progress 1.0, nominal {tuple(CURRICULUM_END)}. `sibling` is the tier "
            "that can run short — a thin module supplies nothing, which is why `siblings_of` falls "
            "back to the namespace — and `TierDraw.shortfall` records what moved. A shortfall is "
            "redistributed to the harder tiers rather than padded with `random`, so a gap here is "
            "the corpus and not the sampler"),
    ]


def _emit(ms: list[dict[str, Any]], detail: dict[str, Any], out_dir: str | Path) -> int:
    """Print, write `measurements.json` + `SUMMARY.json`, and exit non-zero on a failed gate."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    for m in ms:
        print(f"  {m['verdict'].upper():4s} {m['key']:32s} {str(m['measured'])[:40]:>40s} "
              f"{m['tol']} {m['target']}")
    (out / "measurements.json").write_text(json.dumps(ms, indent=2, sort_keys=True) + "\n",
                                           encoding="utf-8")
    (out / "SUMMARY.json").write_text(
        json.dumps({"measurements": ms, "detail": detail}, indent=2, sort_keys=True) + "\n",
        encoding="utf-8")
    print(f"wrote {out / 'measurements.json'} and {out / 'SUMMARY.json'}")
    return 1 if any(m["verdict"] == "fail" for m in ms) else 0


def cmd_spans_audit(args: argparse.Namespace) -> int:
    """`[S25]`'s audit: the sixth array from bytes, the v2 identity, the re-derivation, the mask.

    Four groups, and each has its own honesty rule:

      * FROM BYTES (always): well-formedness is recomputed from the arrays, never trusted from a
        manifest; the build's own counters (`spans_exact_frac`, the two zero-tolerance counts) are
        read from `manifest.extra["tactic_spans"]`, where the build attested them.
      * `--against`: the five legacy arrays sha-equal to corpus_v2's committed manifest,
        name-for-name, and `n_examples` matches — simultaneously the compatibility story and the
        corpus-scale proof that the `gold_labels` refactor changed no byte of any label.
      * `--records`/`--deps`: a seeded sample re-run through `build_examples` with the SAME inputs
        the build used; ids AND span pairs byte-compared against the shard, plus the per-span text
        roundtrip on pointer-free spans — `spans_rederive_frac`'s pre-registered definition
        includes both, so one mismatch of either kind fails the row.
      * The mask rows: `[S10]`'s bound over REAL corpus spans through the REAL path —
        `ScmdDataset -> collate -> batch_spans -> corrupt(p_tac = 1.0)` — 100 seeded batches on
        CPU (the S16 seam lesson: where a module has a synthetic and a real source, one check must
        cross the seam with the real one).

    Rows the pass cannot take (no `--against`, no inputs) are SKIPPED with a loud NOT MEASURED —
    the report stays INCOMPLETE, the honest state.
    """
    import hashlib as _hashlib
    import random

    from scmd.data.build import build_examples, BuildStats
    from scmd.data.shard import CORE_ARRAYS, ShardReader
    from scmd.lean.corpus import ARTIFACT_DIRS
    from scmd.tok.align import _map_boundary, _occurrence_cuts, dep_occurrences
    from scmd.tok.corpus import (antichain, deps_carry_uncertainty, iter_blocks, load_deps,
                                 load_uncertain, proof_offset)

    cfg = load_host_config(args.host or None)
    g = _gate_thresholds("S25")
    reader = ShardReader(args.shard)
    if not reader.has_spans:
        raise SystemExit(f"{args.shard} carries no spans arrays — nothing for [S25] to audit; "
                         "rebuild with the S25 builder first")
    ms: list[dict[str, Any]] = []
    detail: dict[str, Any] = {"shard": str(args.shard), "host": cfg.name,
                              "n_examples": len(reader)}

    def row(key, measured, target, tol, source, ok=None):
        ms.append({"key": key, "measured": measured, "target": target, "tol": tol,
                   "source": source, "verdict": "pass" if (ok is None or ok) else "fail"})

    # ── from bytes: well-formedness + presence ───────────────────────────────────────────────────
    t0 = time.time()
    n_with = 0
    n_pairs = 0
    bad_pairs = 0
    for i in range(len(reader)):
        ex = reader.example(i)
        spans = ex["spans"] or []
        n_with += bool(spans)
        n_pairs += len(spans)
        prev = -1
        for s, e in spans:
            if not (0 <= s < e <= len(ex["proof"])) or s < prev:
                bad_pairs += 1
            prev = s
    detail["wellformed_wall_s"] = round(time.time() - t0, 1)
    detail["n_with_spans_from_bytes"] = n_with
    detail["n_pairs_from_bytes"] = n_pairs
    if bad_pairs:
        row("shard.spans_wellformed", False, True, "==",
            f"{bad_pairs} malformed pairs recomputed from the arrays [{cfg.name}]", False)
    extra = dict(reader.manifest.extra.get("tactic_spans") or {})
    if extra.get("n_with_spans") != n_with or extra.get("n_spans") != n_pairs:
        row("shard.spans_wellformed", False, True, "==",
            f"manifest extra {extra.get('n_with_spans')}/{extra.get('n_spans')} against bytes "
            f"{n_with}/{n_pairs}", False)
    present = round(n_with / len(reader), 6) if len(reader) else 0.0
    row("shard.spans_present_frac", present, None, "report-only",
        f"{n_with}/{len(reader)} emitted examples carry >= 1 span; recomputed from bytes "
        f"[{cfg.name}]")
    n_exact = int(extra.get("n_spans_exact", -1))
    exact_frac = round(n_exact / n_pairs, 6) if n_pairs and n_exact >= 0 else 1.0
    want = float(g["spans_exact_frac_min"])
    row("shard.spans_exact_frac", exact_frac, want, ">=",
        f"{n_exact}/{n_pairs} spans boundary-exact (build stats, manifest.extra) [{cfg.name}]",
        exact_frac >= want)
    bio = int(extra.get("n_span_boundary_in_occurrence", -1))
    row("shard.span_boundary_in_occurrence_count", bio,
        float(g["span_boundary_in_occurrence_count_max"]), "<=",
        "build stats, manifest.extra — a non-zero count is a defect to diagnose",
        0 <= bio <= float(g["span_boundary_in_occurrence_count_max"]))
    nerr = int(extra.get("n_span_map_error", -1))
    row("shard.span_map_error_count", nerr, float(g["span_map_error_count_max"]), "<=",
        "build stats, manifest.extra", 0 <= nerr <= float(g["span_map_error_count_max"]))
    row("shard.spans_present_by_source", json.dumps(extra.get("spans_by_source") or {}),
        None, "report-only", "per-library [with-spans, emitted] from the build stats")

    # ── the five-array identity against corpus_v2 ────────────────────────────────────────────────
    if args.against:
        want_man = json.loads(Path(args.against).read_text(encoding="utf-8"))
        names = sorted(f"{k}.{ext}" for k in CORE_ARRAYS for ext in ("u16", "off"))
        mism = []
        for name in names:
            theirs = (want_man.get("array_sha") or {}).get(name)
            ours = reader.manifest.array_sha.get(name)
            if not theirs or theirs != ours:
                mism.append(name)
        same_n = int(want_man.get("n_examples", -1)) == len(reader)
        ok = not mism and same_n
        row("shard.v2_array_identity", ok, bool(g["v2_array_identity"]), "==",
            f"eight files vs {args.against}: mismatches {mism or 'none'}, n_examples "
            f"{'match' if same_n else 'DIFFER'}", ok == bool(g["v2_array_identity"]))
    else:
        print("NOT MEASURED: shard.v2_array_identity needs --against <corpus_v2 manifest>")

    # ── the same-inputs control (the S15 gold-oracle methodology) ────────────────────────────────
    # `v2_array_identity` above compares against corpus_v2's COMMITTED manifest, as [S25]
    # pre-registered — but corpus_v2's inputs may have evolved on disk since its build
    # (`corpus_id` does not fold them for the frozen vector), and then the row conflates two
    # causes. The control separates them: a build at the REFACTOR'S PARENT on the same current
    # inputs. A delta the control REPRODUCES is latent input evolution; a delta it does not is
    # the refactor — exactly how the S15 gold-oracle draw drift was attributed.
    if args.control:
        ctrl = json.loads(Path(args.control).read_text(encoding="utf-8"))
        names = sorted(f"{k}.{ext}" for k in CORE_ARRAYS for ext in ("u16", "off"))
        mism = [n for n in names
                if (ctrl.get("array_sha") or {}).get(n) != reader.manifest.array_sha.get(n)]
        same_n = int(ctrl.get("n_examples", -1)) == len(reader)
        ok = not mism and same_n
        row("shard.v2_array_identity_ctrl", ok, True, "==",
            f"five arrays vs the same-inputs control at the refactor's parent "
            f"({Path(args.control).parent.name}): mismatches {mism or 'none'}, n_examples "
            f"{'match' if same_n else 'DIFFER'}", ok)

    # ── the seeded re-derivation + the mask rows (both need the build inputs) ────────────────────
    records = Path(args.records) if args.records else \
        Path(cfg.corpus_root) / ARTIFACT_DIRS["extract"] / "records.jsonl"
    deps_path = Path(args.deps) if args.deps else \
        Path(cfg.corpus_root) / ARTIFACT_DIRS["deps"] / "deps.jsonl"
    if not (records.is_file() and deps_path.is_file()):
        print(f"NOT MEASURED: shard.spans_rederive_frac, noise.tactic_atomic_frac_corpus, "
              f"obj.span_covered_frac_mean need {records} and {deps_path}")
        return _emit(ms, detail, Path(args.out) if args.out
                     else Path(cfg.data_root) / "data" / "s25_v1")

    t0 = time.time()
    deps_by_name = load_deps(deps_path)
    types, _cited = premise_universe(records, deps_path)
    uncertain = load_uncertain(deps_path) if deps_carry_uncertainty(deps_path) else {}
    bank: dict[str, str] = {}
    bank_path = Path(args.hypo_bank) if args.hypo_bank else \
        Path(cfg.corpus_root) / ARTIFACT_DIRS["hypo"] / "hypo.jsonl"
    if bank_path.is_file():
        from scmd.lean.hypo import load_bank
        bank = {n: r.hyp_type for n, r in load_bank(bank_path).items()}
    if args.pure:
        from scmd.tok.pure import PureTokenizer
        tok = PureTokenizer.from_artifact(args.which)
    else:
        from scmd.tok.hf import LeanTokenizer
        tok = LeanTokenizer.from_artifact(args.which)
    geom = reader.manifest.geometry
    print(f"inputs loaded in {time.time() - t0:.0f}s", file=sys.stderr, flush=True)

    rng = random.Random(args.seed)
    idx = {d: i for i, d in enumerate(reader.decls)}
    sample = set(rng.sample(sorted(reader.decls), min(args.sample, len(reader))))
    blocks = [d for d in iter_blocks(records) if d["full_name"] in sample]
    st = BuildStats()
    st.deps_carry_uncertain = bool(uncertain)
    n_cmp = n_ok = n_text_ok = n_text = 0
    mism_examples: list[str] = []
    from scmd.tok.pure import PureTokenizer as _PT
    pure_dec = _PT.from_artifact(args.which)
    for ex in build_examples(iter(blocks), deps_by_name=deps_by_name, types=types, tokenizer=tok,
                             geom=geom, stats=st, hyp_types=bank or None, pos_of=None,
                             uncertain_by_name=uncertain or None):
        got = reader.example(idx[ex.decl])
        n_cmp += 1
        same = (list(got["proof"]) == [int(t) for t in ex.proof]
                and (got["spans"] or []) == [(int(a), int(b)) for a, b in ex.spans])
        if same:
            # The text roundtrip, on pointer-free spans: the decoded token slice must be the very
            # characters the span covers in the canonical codec string (one leading Metaspace
            # space allowed — `_content_start`'s documented absorption).
            decl_rec = next(d for d in blocks if d["full_name"] == ex.decl)
            proof = decl_rec["proof_source"]
            spans_raw = decl_rec.get("spans") or ()
            base = proof_offset(decl_rec)
            used = ({c for sp in spans_raw for c in (sp.get("used_constants") or ())}
                    if spans_raw else None)
            occ = dep_occurrences(proof, list(ex.deps), used_constants=used,
                                  stmt_source=decl_rec.get("stmt_source") or "",
                                  uncertain=(uncertain or {}).get(ex.decl)).occurrences
            slots = {d_: i_ for i_, d_ in enumerate(ex.deps)}
            _canon, enc, pm, _cuts, applied = _occurrence_cuts(proof, occ, slots, list(ex.deps))
            chain = sorted((dict(sp, char_start=int(sp["char_start"]) - base,
                                 char_end=int(sp["char_end"]) - base)
                            for sp in antichain(list(spans_raw))),
                           key=lambda c: c["char_start"])
            V = geom.vocab_size
            for sp, (a, b) in zip(chain, sorted(ex.spans)):
                if any(int(t) >= V for t in ex.proof[a:b]):
                    continue
                cs_c, bio_s = _map_boundary(int(sp["char_start"]), applied, list(ex.deps), "start")
                ce_c, bio_e = _map_boundary(int(sp["char_end"]), applied, list(ex.deps), "end")
                if bio_s or bio_e:
                    continue
                n_text += 1
                got_text = pure_dec.decode_codec([int(t) for t in ex.proof[a:b]])
                want_text = enc[pm.to_codec(cs_c):pm.to_codec(ce_c)]
                if got_text in (want_text, " " + want_text) or want_text in got_text:
                    n_text_ok += 1
        else:
            if len(mism_examples) < 10:
                mism_examples.append(ex.decl)
        n_ok += same
    rederive = round(min(n_ok / n_cmp if n_cmp else 0.0,
                         n_text_ok / n_text if n_text else 1.0), 6)
    detail["rederive"] = {"n_compared": n_cmp, "n_identical": n_ok, "n_text_checked": n_text,
                          "n_text_ok": n_text_ok, "mismatches": mism_examples,
                          "sample": args.sample, "seed": args.seed,
                          "wall_s": round(time.time() - t0, 1)}
    want_rd = float(g["spans_rederive_frac"])
    row("shard.spans_rederive_frac", rederive, want_rd, "==",
        f"{n_ok}/{n_cmp} sampled rows byte-identical (ids AND pairs) + {n_text_ok}/{n_text} "
        f"pointer-free spans text-roundtripped, seed {args.seed} [{cfg.name}]",
        rederive == want_rd)

    # ── the mask rows: the REAL path, 100 seeded batches, CPU ────────────────────────────────────
    from scmd.data.dataset import EpochSpec, ScmdDataset, build_slot_tokens, collate
    from scmd.data.distractors import PremisePools
    from scmd.data.premise import SOURCE, premise_rest
    from scmd.model.noise import corrupt, tactic_atomic_frac
    from scmd.model.objective import batch_spans
    import numpy as np
    import torch

    t0 = time.time()
    premise_rests = {n: premise_rest(n, pp, style=SOURCE, stmt_source=src)
                     for n, (pp, src) in types.items()}
    module_of = _modules_of(records, set(premise_rests) | set(reader.decls))
    pools = PremisePools.build(module_of, drawable=set(premise_rests))
    slot_tokens = build_slot_tokens(premise_rests, tok)
    name_pool, _table = _name_pool(cfg, tok, seed=args.seed)
    ds = ScmdDataset(reader, pools=pools, slot_tokens=slot_tokens, deps_by_decl=deps_by_name,
                     names=name_pool, spec=EpochSpec(args.seed, 0))
    rng2 = random.Random(args.seed)
    worst = 1.0
    covered: list[float] = []
    n_batches = 0
    for _ in range(args.mask_batches):
        rows_ = [ds[i] for i in rng2.sample(range(len(ds)), 16)]
        batch = collate(rows_, pad_id=0)
        if "spans" not in batch:
            row("noise.tactic_atomic_frac_corpus", 0.0, float(g["tactic_atomic_frac_corpus"]),
                ">=", "collate shipped no spans key — the capability chain is broken", False)
            break
        spans_t = batch_spans(batch["spans"])
        y0 = torch.from_numpy(np.ascontiguousarray(batch["proof"])).long()
        real = torch.from_numpy(batch["proof_mask"])
        t = torch.full((y0.shape[0],), 0.5)
        gen = torch.Generator().manual_seed(args.seed + n_batches)
        out = corrupt(y0, t=t, spans=spans_t, p_tac=1.0, generator=gen)
        frac = tactic_atomic_frac(out.masked, spans_t)
        worst = min(worst, float(frac))
        # Covered = masked REAL positions inside a tactic span / all masked real positions —
        # `corrupt` has no pad concept (the objective's loss mask does), so the pad columns are
        # excluded here rather than diluting a report row.
        masked_real = (out.masked & real)
        n_masked = int(masked_real.sum().item())
        in_span = 0
        for b, sl in enumerate(spans_t):
            for s in sl:
                in_span += int(masked_real[b, s.start:s.end].sum().item())
        covered.append(in_span / n_masked if n_masked else 0.0)
        n_batches += 1
    else:
        want_at = float(g["tactic_atomic_frac_corpus"])
        row("noise.tactic_atomic_frac_corpus", worst, want_at, ">=",
            f"WORST over {n_batches} seeded 16-row batches through ScmdDataset -> collate -> "
            f"batch_spans -> corrupt(p_tac=1.0), CPU [{cfg.name}]", worst >= want_at)
        row("obj.span_covered_frac_mean", round(sum(covered) / len(covered), 6) if covered
            else 0.0, None, "report-only",
            "masked positions inside a tactic span / all masked, mean over the same batches")
    detail["mask_wall_s"] = round(time.time() - t0, 1)

    return _emit(ms, detail, Path(args.out) if args.out
                 else Path(cfg.data_root) / "data" / "s25_v1")


def _unbuilt_modules(mod_file: Mapping[str, str], sources: Sequence[Any]) -> frozenset[str]:
    """Modules with no compiled `.olean` in their own source's workspace — GAP-M2-023 option (a).

    THE SAME ONE-LINE RULE `scmd.lean.cli.unbuilt_modules` APPLIES, restated here rather than
    imported: that module is a CLI whose import pulls argparse and the whole Lean surface into a
    build that may be running `--pure`, and the rule is a path join. Duplicated deliberately, and
    pinned against the original by `test_the_two_olean_rules_agree`.

    Filesystem only, one stat per module — 13,588 of them on corpus_v3, which is nothing beside the
    three streaming passes over a 1.4 GB `records.jsonl` that surround it.
    """
    from pathlib import Path as _P

    from scmd.data.splits import owning_source
    lib_of = {s.name: _P(s.package_root) / ".lake" / "build" / "lib" / "lean" for s in sources}
    # A SOURCE WITH NO BUILD TREE AT ALL IS NOT JUDGED, and the distinction is the whole soundness
    # of the screen. This asks "which modules of a built workspace were left out of the build" —
    # a question about a partial build. A workspace with no `.lake/build/lib/lean` is not evidence
    # that its modules are unbuilt; it is evidence that this instrument cannot see, and answering
    # "all of them" would delete the source silently, which is the failure mode the whole phase is
    # organised against. A source that genuinely has no build IS a real condition and it is already
    # named, by `config/sources/v3-exclusions.json`'s `unbuildable_library` — with a reason, in a
    # committed file, where a reader meets it.
    judged = {n: lib for n, lib in lib_of.items() if lib.is_dir() and any(lib.rglob("*.olean"))}
    out: set[str] = set()
    for module, file in mod_file.items():
        if not module:
            continue
        try:
            src = owning_source(file, sources).name
        except Exception:                       # noqa: BLE001 — an unattributable file is not ours
            continue
        lib = judged.get(src)
        if lib is not None and not (lib / (module.replace(".", "/") + ".olean")).is_file():
            out.add(module)
    return frozenset(out)


def _source_resolver(sources: Sequence[Any]) -> "Callable[[str], str]":
    """`file path -> owning source name`, memoised by path.

    Every per-source row the BUILD emits needs this and none of them had it: a block carries no
    `library` key (that is a record-level field, and `iter_blocks` yields the declarations inside a
    record), so `decl.get("library") or "mathlib"` answered `"mathlib"` for every block of every
    corpus. `owning_source` is the one definition of which source a file belongs to, and the
    memo makes it one dict lookup per block -- 13,588 distinct files behind 278,622 blocks.
    """
    from scmd.data.splits import owning_source
    memo: dict[str, str] = {}

    def of(file: str) -> str:
        hit = memo.get(file)
        if hit is None:
            try:
                hit = owning_source(file, sources).name
            except Exception:            # noqa: BLE001 — an unattributable file is not a source
                hit = "?"
            memo[file] = hit
        return hit
    return of


def _own_name_tables(names_dir: str, sources: Sequence[Any]) -> dict[str, frozenset[str]]:
    """`source -> the names its own `env-names` dump carries` — GAP-M2-023's disclosure row.

    ABSENT RATHER THAN DEFAULTED when no directory is given, and the build does NOT refuse. The
    row this feeds is in `[S21].required_measurements`, so a freeze that omits it cannot go green —
    `test_a_declared_measurement_that_was_never_taken_blocks_green` holds the STAGE incomplete, and
    that is where this project already puts the enforcement. Putting a second copy of it in the
    build would only mean a multi-source corpus could not be built at all without the tables, which
    every seam test and every throwaway probe would then have to manufacture. What is refused is a
    directory NAMED and missing, on the `--hypo-bank` rule: an explicit path that does not exist is
    a typo, not a choice.

    Sources with no table are SKIPPED rather than counted at zero: an excluded source has no table
    by design, and treating its absence as total loss would put the minimum at 0.0 for a source
    that emits nothing anyway.
    """
    from pathlib import Path as _P
    if not names_dir:
        print("no --names-dir: building WITHOUT shard.own_name_coverage_min, which "
              "[S21].required_measurements declares — this build cannot emit a green [S21]",
              file=sys.stderr, flush=True)
        return {}
    root = _P(names_dir)
    if not root.is_dir():
        raise SystemExit(f"missing input: {root} (--names-dir named it)")
    tables: dict[str, frozenset[str]] = {}
    for s in sources:
        f = root / f"env_names_v1.{s.name}.tsv"
        if not f.is_file():
            continue
        with open(f, encoding="utf-8", errors="replace") as fh:
            tables[s.name] = frozenset(
                n for n in (line.split("\t", 1)[0].strip() for line in fh) if n)
    if not tables:
        raise SystemExit(f"{root} holds no env_names_v1.<source>.tsv for any configured source")

    print(f"own-name tables: {len(tables)} source(s), "
          f"{sum(len(v) for v in tables.values())} names", file=sys.stderr, flush=True)
    return tables


def cmd_build(args: argparse.Namespace) -> int:
    """The once-only corpus build. Shards, splits, and every S6 gate that reads them."""
    from scmd.data.ablate import ABLATIONS
    from scmd.data.build import (SHARD_SUBDIR, BUILD_DIR, BuildStats, build_config_of,
                                 build_examples, build_manifest, corpus_input_shas,
                                 sufficiency_violations, target_text, write_splits)
    from scmd.data.shard import ShardGeometry, ShardReader, write_shard
    from scmd.data.splits import (assert_no_leakage, attribute_sources, classify_sorry,
                                 owning_source, sorry_bearing_proof,
                                  cross_source_duplicates, examples_per_source, file_split_multi,
                                  near_duplicate_pairs, novel_premise_violations,
                                  novel_premises_split, temporal_split_multi,
                              temporal_split_per_source, force_holdout)
    from scmd.lean.corpus import ARTIFACT_DIRS
    from scmd.tok.artifacts import ARTIFACTS, tokenizer_id
    from scmd.tok.corpus import (declaration_positions, deps_carry_uncertainty, deps_union_by_name,
                                 iter_blocks, load_deps, load_deps_by_module, load_uncertain)

    cfg = load_host_config(args.host or None)
    corpus = Path(cfg.corpus_root)
    records = Path(args.records) if args.records else \
        corpus / ARTIFACT_DIRS["extract"] / "records.jsonl"
    deps_path = Path(args.deps) if args.deps else corpus / ARTIFACT_DIRS["deps"] / "deps.jsonl"
    for p in (records, deps_path):
        if not p.is_file():
            raise SystemExit(f"missing input: {p}")
    out_dir = Path(args.out) if args.out else Path(cfg.data_root) / SHARD_SUBDIR / BUILD_DIR

    t0 = time.time()
    # `--deps-by-module` (corpus_v5c): BASE comes from the row's OWN record, keyed (module, name).
    # The name-level consumers below (splits, novel premises) read the union over same-named
    # declarations, the conservative reading (`scmd.tok.corpus.deps_union_by_name`).
    deps_by_module = bool(getattr(args, "deps_by_module", False))
    deps_by_key = load_deps_by_module(deps_path) if deps_by_module else None
    deps_by_name = deps_union_by_name(deps_by_key) if deps_by_key is not None else load_deps(deps_path)
    types, _cited = premise_universe(records, deps_path)
    print(f"deps {len(deps_by_name)} declarations, {len(types)} renderable premises",
          file=sys.stderr, flush=True)

    # The don't-rewrite-an-uncertain-resolution rule, wired to the artifact. Until [S15] the ORACLE
    # passed `uncertain=` and this builder did not, which inverts what
    # `[S15].oracle_uses_the_corpus_filter_configuration` asserts: an oracle STRONGER than the
    # corpus makes `eval.gold_oracle_pass1` an upper bound on the corpus's rate rather than a lower
    # one. Reported either way — an extraction that predates the field cannot express the rule, and
    # that is a fact about the artifact the build must state rather than absorb.
    # The boundary guard (corpus_v5c, 2026-09-25). A deps file resolved under a NARROWER premise
    # boundary than this build declares makes every citation of the missing libraries ambient —
    # present in the proof, absent from BASE, learned as spelled-out vocabulary. That happened to
    # canon_v9 and nothing could see it. A stamped file that disagrees is refused; an unstamped
    # (legacy) one is built with a warning, because only a stamp is evidence.
    from scmd.tok.corpus import deps_premise_prefixes
    stamps = deps_premise_prefixes(deps_path)
    want = tuple(sorted(cfg.lean.premise_prefixes))
    if stamps and stamps != {want}:
        raise SystemExit(f"REFUSED: {deps_path} was resolved under premise boundary "
                         f"{sorted(stamps)}, and this build declares {list(want)}. Re-resolve "
                         "(or patch with tools/corpus/deps_patch.py) under the build's boundary.")
    if not stamps and not getattr(args, "ambient", ""):
        print(f"WARNING: {deps_path} carries no premise_prefixes stamp; its resolution boundary "
              f"is unknown (this build declares {list(want)}). Audit it with "
              "tools/corpus/deps_reresolve.py --arms.", file=sys.stderr, flush=True)
    carries = deps_carry_uncertainty(deps_path)
    uncertain_by_name = load_uncertain(deps_path) if carries else {}
    if carries:
        print(f"deps carry ambiguous/unconfirmed: {len(uncertain_by_name)} declarations with an "
              f"uncertain resolution", file=sys.stderr, flush=True)
    else:
        print(f"WARNING: {deps_path} predates the ambiguous/unconfirmed name lists — building "
              f"WITHOUT the don't-rewrite-an-uncertain-resolution rule the oracle path applies. "
              f"Re-run `resolve-deps` to close the configuration gap.", file=sys.stderr, flush=True)

    # GAP-M2-001's join: consult the hypothesis bank as well as S2's records before dropping a
    # block. An EXPLICIT --hypo-bank that does not exist is a hard error; the default location is
    # consulted when present and reported either way, so a build without the bank says so instead
    # of silently producing the smaller corpus.
    bank: dict[str, str] = {}
    bank_sha = ""
    bank_path = Path(args.hypo_bank) if args.hypo_bank else \
        corpus / ARTIFACT_DIRS["hypo"] / "hypo.jsonl"
    if not args.no_hypo_bank:
        if args.hypo_bank and not bank_path.is_file():
            raise SystemExit(f"missing input: {bank_path} (--hypo-bank named it explicitly)")
        if bank_path.is_file():
            import hashlib
            from scmd.lean.hypo import load_bank
            bank = {n: r.hyp_type for n, r in load_bank(bank_path).items()}
            bank_sha = hashlib.sha256(bank_path.read_bytes()).hexdigest()
            print(f"hypo bank {bank_path}: {len(bank)} verified binder types "
                  f"(sha256 {bank_sha[:16]})", file=sys.stderr, flush=True)
        else:
            print(f"no hypo bank at {bank_path} — building WITHOUT the GAP-M2-001 join",
                  file=sys.stderr, flush=True)

    if args.pure:
        from scmd.tok.pure import PureTokenizer
        tok = PureTokenizer.from_artifact(args.which)
    else:
        from scmd.tok.hf import LeanTokenizer
        tok = LeanTokenizer.from_artifact(args.which)
    # THE GEOMETRY IS A BUILD PARAMETER (2026-09-20, the v5a/v5b rolling release). Every flag
    # defaults to the frozen constant, so a build that passes none produces the geometry every
    # earlier corpus was built at and `corpus_id` does not move — `build_config` already folds the
    # geometry, so a WIDE build gets its own id by construction rather than by remembering to.
    # The point of a wide build is that the narrow one is recoverable from it: the drops that
    # depend on geometry are exactly `lt` / `ly` / `k_max`, and `lp` truncates a premise's REST by
    # PREFIX (`build.py`'s `toks[:lp - name_lp]`), so filtering a wide shard to a narrower geometry
    # reproduces the narrow shard's rows exactly. `tools/corpus/v5_filter.py` does it and
    # `tests/unit/test_data_geometry_filter.py` asserts the equality against a real narrow build.
    geom = ShardGeometry(vocab_size=ARTIFACTS[args.which].vocab_size,
                         **{k: v for k, v in (("lt", args.lt), ("ly", args.ly), ("lp", args.lp),
                                              ("k_max", args.k_max), ("name_lp", args.name_lp))
                            if v})
    # The corpus's INPUTS enter its identity. `bank_sha` is recomputed here through the shared
    # helper rather than reusing the one hashed above, so the manifest records the same three
    # digests `shard_identity` will re-hash at run start from the one definition.
    shas = corpus_input_shas(records=records, deps=deps_path,
                             hyp_bank=bank_path if bank else None)   # `bank_path` == hypo_bank_path
    print(f"corpus inputs: records {shas['records_sha'][:16]} deps {shas['deps_sha'][:16]}"
          + (f" bank {shas['hyp_bank_sha'][:16]}" if "hyp_bank_sha" in shas else " (no bank)"),
          file=sys.stderr, flush=True)
    sig_suffix_of = None
    sig_channel = None
    if args.sig:
        import hashlib as _hashlib
        from scmd.data.premise import load_sig_suffixes
        sig_path = Path(args.sigkeys) if args.sigkeys else sigkeys_path_for(corpus, args.sig)
        if not sig_path.is_file():
            raise SystemExit(f"--sig {args.sig} needs {sig_path}; run `make sigkeys-export` first")
        sig_suffix_of = load_sig_suffixes(sig_path, family=args.sig)
        sig_channel = {"format": "sig_suffix_v1", "family": args.sig,
                       "sigkeys_sha": _hashlib.sha256(sig_path.read_bytes()).hexdigest()}
        print(f"sig channel: family {args.sig}, {len(sig_suffix_of)} suffixes from {sig_path} "
              f"(sha256 {sig_channel['sigkeys_sha'][:16]})", file=sys.stderr, flush=True)
    # corpus_v5c's keep list: a stratified mini build, folded by the sha of its bytes.
    keep_names: frozenset[str] | None = None
    only_names_sha = ""
    if getattr(args, "only_names", ""):
        kp = Path(args.only_names)
        if not kp.is_file():
            raise SystemExit(f"missing --only-names {kp}")
        import hashlib as _hl
        only_names_sha = _hl.sha256(kp.read_bytes()).hexdigest()
        keep_names = frozenset(x for x in kp.read_text(encoding="utf-8").split("\n") if x)
        print(f"keep list: {len(keep_names)} names from {kp} (sha256 {only_names_sha[:16]})",
              file=sys.stderr, flush=True)
    require_deps_record = bool(getattr(args, "require_deps_record", False))
    # pointer rules v3: the elaborator's references (`tools/corpus/ilean_occurrences.py`). The rule
    # and its input travel together — one without the other is refused, never defaulted.
    pointer_rules = getattr(args, "pointer_rules", "v1")
    resolved_refs = None
    ref_flags = None
    resolved_refs_sha = ""
    if getattr(args, "resolved_refs", ""):
        if pointer_rules != "v3":
            raise SystemExit("--resolved-refs is read only by --pointer-rules v3")
        rp = Path(args.resolved_refs)
        if not rp.is_file():
            raise SystemExit(f"missing --resolved-refs {rp}")
        import hashlib as _hl
        from scmd.tok.corpus import load_resolved_ref_flags, load_resolved_refs
        resolved_refs_sha = _hl.sha256(rp.read_bytes()).hexdigest()
        resolved_refs = load_resolved_refs(rp)
        ref_flags = load_resolved_ref_flags(rp)       # classification only (C7), never a label
        print(f"resolved references: {len(resolved_refs)} declarations from {rp} "
              f"(sha256 {resolved_refs_sha[:16]})", file=sys.stderr, flush=True)
    elif pointer_rules == "v3":
        raise SystemExit("--pointer-rules v3 needs --resolved-refs (occurrences.jsonl)")
    refuse_tactic_args = bool(getattr(args, "refuse_unrecorded_tactic_args", False))
    if refuse_tactic_args and resolved_refs is None:
        raise SystemExit("--refuse-unrecorded-tactic-args reads the references in --resolved-refs")
    # corpus_v5c ruling 2: pointers in the TARGET, from the same references' statement half.
    target_refs = None
    target_pointers = bool(getattr(args, "target_pointers", False))
    if target_pointers:
        if resolved_refs is None:
            raise SystemExit("--target-pointers reads the statement references in --resolved-refs")
        from scmd.tok.corpus import load_target_refs
        target_refs = load_target_refs(Path(args.resolved_refs))
    # corpus_v5c's declared ambient list (maintainer ruling 5, 2026-09-26): the boundary is `** minus
    # A`, so the deps file must say it was built against THIS A and THESE references — an unstamped
    # or mismatched deps file is REFUSED here, never warned (Article 5; scmd.data.ilean_deps).
    ambient_sha = ""
    ambient_names: frozenset[str] = frozenset()
    if getattr(args, "ambient", ""):
        from scmd.data import ilean_deps
        ap_ = Path(args.ambient)
        if not ap_.is_file():
            raise SystemExit(f"missing --ambient {ap_}")
        _amb, ambient_sha = ilean_deps.load_ambient(ap_)
        ambient_names = frozenset(_amb)
        # Article 2 (test_article2_declared_ambient_is_one_token): a declared-ambient constant is one
        # the model must WRITE, so it must be one token of THIS build's tokenizer — refused, never
        # warned, before anything is read.
        bad_tok = ilean_deps.ambient_token_problems(_amb, tok.encode)
        if bad_tok:
            raise SystemExit(f"REFUSED: the declared ambient list {ap_} has {len(bad_tok)} member(s) "
                             f"that are not one {args.which} token (Article 2): "
                             + "; ".join(bad_tok[:10]))
        try:
            st_ = ilean_deps.check_stamp(deps_path, ambient_sha=ambient_sha,
                                         occurrences_sha=resolved_refs_sha or None)
        except ValueError as exc:
            raise SystemExit(f"REFUSED: {exc}") from None
        print(f"declared ambient: {len(_amb)} constants (sha256 {ambient_sha[:16]}); deps stamp "
              f"{st_['rule']} / {st_['boundary']} @ {st_['code_rev'][:12]}", file=sys.stderr,
              flush=True)
    cfgd = build_config_of(geom, hyp_bank_sha=shas.get("hyp_bank_sha", ""),
                           deps_sha=shas["deps_sha"], records_sha=shas["records_sha"],
                           sig_channel=sig_channel, require_deps_record=require_deps_record,
                           only_names_sha=only_names_sha, pointer_rules=pointer_rules,
                           resolved_refs_sha=resolved_refs_sha, ambient_sha=ambient_sha,
                           target_pointers=target_pointers, deps_by_module=deps_by_module,
                           refuse_unrecorded_tactic_args=refuse_tactic_args)
    # The ordered `(name, revision)` list this corpus is drawn from. With one mathlib source this
    # encodes exactly as the single-library form did, so `9831f3a0501bc66a` does not move — asserted
    # by `[S20].legacy_corpus_v2_id` rather than argued. The ambient version is COMPUTED from the
    # premise boundary (`ambient_version_of`): 1 for the corpus_v1/v2 boundary, 2 for any widening,
    # because the `AMBIENT_VERSION` constant is load-bearing for `AMBIENT_V1.digest` and can never
    # flip. Together these are the exactly-two inputs that move `corpus_id` for a two-source build.
    from scmd.lean.ambient import ambient_version_of
    src_pairs = [(s.name, s.rev) for s in cfg.lean.sources] or None
    man = build_manifest(tokenizer_id=tokenizer_id(args.which), mathlib_rev=cfg.lean.mathlib_rev,
                         repl_commit=cfg.lean.repl_commit, geom=geom, split="all", seed=args.seed,
                         repl_binary_sha256=getattr(cfg.lean, "repl_binary_sha256", None),
                         build_config=cfgd, sources=src_pairs,
                         ambient_version=ambient_version_of(cfg.lean.premise_prefixes))

    st = BuildStats()
    # S7c's position census, turned into a filter. One extra streaming pass over records.jsonl
    # (~700 MB) for `full_name -> (module, char_start)`: a dep is position-impossible when it IS
    # the target or when it is declared at or below the target IN THE TARGET'S OWN MODULE, and
    # neither can have been in scope when the proof elaborated.
    pos_of = declaration_positions(records)
    print(f"positions: {len(pos_of)} declarations", file=sys.stderr, flush=True)

    # `[S21].emitted_sorry_count_max = 0`, applied by the BUILDER for the first time at S21e. The
    # bound is pre-registered and its rationale is a training claim, not a hygiene one — a `sorry`
    # proof teaches the token — but no drop path ever enforced it, and the corpus_v3 probe emitted
    # 450 `sorry`-bearing declarations while the row that judges them sat in `required_measurements`.
    #
    # OUTSIDE the multi-source branch below, deliberately: this is a correctness rule about a proof
    # and has nothing to do with how many libraries the corpus draws from. Measured no-op on
    # corpus_v2 (mathlib and batteries contribute zero `sorry`-bearing blocks), and `corpus_id`
    # cannot move on a drop screen in any case — it hashes the INPUT digests, not the arrays.
    #
    # By NAME, because `emitted_sorry` below OR-s over every block of an emitted name.
    sorry_names = frozenset(d["full_name"] for d in iter_blocks(records)
                            if sorry_bearing_proof(d.get("proof_source") or ""))
    print(f"sorry screen: {len(sorry_names)} declaration(s) whose proof is `sorry`; their blocks "
          f"are dropped ([S21].emitted_sorry_count_max = 0)", file=sys.stderr, flush=True)

    # `[S21].dup_resolution = "mathlib_wins"`, resolved BEFORE the build because the losing block
    # must never be emitted. One more streaming pass, in `declaration_positions`' shape — and the
    # map it produces holds only the names MORE THAN ONE SOURCE declares (39 over the 34 sources
    # extracted by 2026-08-15), not all 295k, so the build's hot path looks nothing up.
    keep_files: dict[str, frozenset[str]] = {}
    unbuilt: frozenset[str] = frozenset()
    own_names: dict[str, frozenset[str]] | None = None
    if len(cfg.lean.sources) > 1:
        files_all: dict[str, set[str]] = {}
        # GAP-M2-023 option (a)'s input, gathered in the pass that was already streaming records:
        # one FILE per module is enough to attribute it, and the olean test is a stat.
        mod_file: dict[str, str] = {}
        for d in iter_blocks(records):
            files_all.setdefault(d["full_name"], set()).add(d["file"])
            mod_file.setdefault(str(d.get("module") or ""), d["file"])
        unbuilt = _unbuilt_modules(mod_file, cfg.lean.sources)
        print(f"unbuilt modules: {len(unbuilt)} of {len(mod_file)} carry no .olean in their own "
              f"source's workspace; their blocks are dropped (GAP-M2-023 option (a))",
              file=sys.stderr, flush=True)
        own_names = _own_name_tables(args.names_dir, cfg.lean.sources) or None
        owner_all, multi_all = attribute_sources(files_all, cfg.lean.sources)
        for n in multi_all:
            keep_files[n] = frozenset(f for f in files_all[n]
                                      if owning_source(f, cfg.lean.sources).name == owner_all[n])
        print(f"dup resolution: {len(keep_files)} name(s) declared by more than one source; "
              f"mathlib_wins keeps {sum(len(v) for v in keep_files.values())} block(s)",
              file=sys.stderr, flush=True)

    # The gold-oracle screen's drop list (GAP-RUNS-009 option (e)). An INPUT, produced by a REPL
    # pass; this builder verifies nothing, which is what keeps M2 free of M1. Absence is fine and
    # means the screen was not run — `[S32]` is where NOT running it becomes a refusal.
    drop_names: frozenset[str] = frozenset()
    if getattr(args, "drop_list", ""):
        dp = Path(args.drop_list)
        if not dp.is_file():
            raise SystemExit(f"missing --drop-list {dp}")
        doc = json.loads(dp.read_text(encoding="utf-8"))
        drop_names = frozenset(doc["drop"] if isinstance(doc, dict) else doc)
        print(f"gold-oracle screen: {len(drop_names)} names on the drop list ({dp})",
              file=sys.stderr, flush=True)

    # `with_ord=True`: every emitted row carries the declaration ordinal it was built from, so a
    # sidecar can join the shard back to `records.jsonl` EXACTLY rather than by name. `islice`
    # takes a prefix, and a prefix of an ordinal-stamped stream is still correctly stamped.
    blocks = iter_blocks(records, with_ord=True)
    if args.limit:
        import itertools
        blocks = itertools.islice(blocks, args.limit)
    # `--deps-by-module`: remember each ordinal's (module, name) as the blocks stream past, so the
    # sufficiency re-read below joins a shard row to its OWN record through `prov`.
    key_of_ord: dict[int, tuple[str, str]] = {}
    if deps_by_key is not None:
        def _keyed(it):
            for d in it:
                if d.get("_decl_ord") is not None:
                    key_of_ord[int(d["_decl_ord"])] = (str(d.get("module") or ""), d["full_name"])
                yield d
        blocks = _keyed(blocks)
    st.deps_carry_uncertain = carries
    man = write_shard(out_dir, build_examples(
        blocks, deps_by_name=deps_by_name, types=types, tokenizer=tok, geom=geom, stats=st,
        hyp_types=bank or None, pos_of=pos_of, uncertain_by_name=uncertain_by_name or None,
        keep_files=keep_files or None, unbuilt=unbuilt or None,
        sorry_names=sorry_names or None, own_names=own_names,
        source_of=_source_resolver(cfg.lean.sources),
        sig_suffix_of=sig_suffix_of,
        # corpus_v4's two screens, INERT unless asked for. `[S32]` is what turns them on; every
        # build before it is byte-identical, which is why they are flags and not behaviour.
        refuse_unk=args.refuse_unk, drop_names=drop_names or None,
        require_deps_record=require_deps_record, keep_names=keep_names,
        pointer_rules=pointer_rules, resolved_refs=resolved_refs, target_refs=target_refs,
        deps_by_key=deps_by_key, ambient_names=ambient_names, ref_flags=ref_flags,
        refuse_unrecorded_tactic_args=refuse_tactic_args,
        # every constant any `.ilean` reference names: what a tactic argument must meet to count
        referenced_constants=(frozenset(c for m in resolved_refs.values() for c in m.values())
                              if refuse_tactic_args and resolved_refs is not None else None),
        on_progress=lambda m: print(m, file=sys.stderr, flush=True)), manifest=man, geom=geom)
    print(f"position-impossible: {st.n_self_cite} self-citing + {st.n_below_target} below-target "
          f"blocks dropped, {st.n_position_impossible_deps} deps", file=sys.stderr, flush=True)
    print(f"uncertain resolutions: {st.n_uncertain_left_as_written} occurrences left as written "
          f"over {st.n_uncertain_decls} declarations "
          f"(artifact carries the field: {st.deps_carry_uncertain})", file=sys.stderr, flush=True)
    if args.sig and st.n_sig_slots:
        cov = 1.0 - st.n_sig_missing / st.n_sig_slots
        kept = (st.n_sig_tokens_kept / st.n_sig_tokens_total) if st.n_sig_tokens_total else 0.0
        print(f"sig channel: coverage {cov:.4f} over {st.n_sig_slots} rendered slots, "
              f"kept {st.n_sig_tokens_kept}/{st.n_sig_tokens_total} sig tokens "
              f"({kept:.4f}) after pad-fill truncation", file=sys.stderr, flush=True)
    print(f"\nshard: {man.n_examples} examples, corpus_id {man.corpus_id[:16]}", flush=True)

    # S25: the build's own span accounting rides the manifest's additive `extra`, beside the two
    # counters `write_shard` streamed, so `spans-audit` reads attested bytes rather than a log
    # line. Rewriting the manifest here cannot move an id — `corpus_id` was computed before the
    # arrays existed — and `array_sha` is carried over unchanged.
    if target_pointers:
        # Readers need no flag to handle them (every consumer treats an id >= V the same wherever it
        # sits), but a person reading the manifest should not have to infer it from `labels`.
        man.extra["target_pointers"] = {"n_pointers": st.n_target_pointers,
                                        "n_refused_no_source": st.n_target_no_source,
                                        "n_label_error": st.n_target_label_error,
                                        "n_ref_unslotted": st.n_target_ref_unslotted}
    man.extra["tactic_spans"].update({
        "n_spans_exact": st.n_spans_exact,
        "n_span_boundary_in_occurrence": st.n_span_boundary_in_occurrence,
        "n_span_map_error": st.n_span_map_error,
        "spans_by_source": st.spans_by_source})
    (out_dir / "manifest.json").write_text(
        json.dumps(man.as_dict(), indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"spans: {st.n_with_spans}/{st.n_emitted} examples carry >= 1 "
          f"({st.n_spans_total} spans, {st.n_spans_exact} exact, "
          f"{st.n_span_boundary_in_occurrence} boundary-in-occurrence, "
          f"{st.n_span_map_error} map errors)", flush=True)

    # THE BUILD READS BACK THE SHARD IT JUST WROTE, so the geometry cannot be foreign: it is
    # `geom`, three hundred lines up, and `assert_current` compares against the checkout's frozen
    # CONSTANTS rather than against what this build was asked for. With the geometry a build
    # parameter (the v5a/v5b rolling release) that guard refuses the build's own output — v5b at
    # `lp = 256` died here after writing every array. The guard stays exactly as it is for every
    # consumer that ASSEMBLES at the constants; this call site knows the geometry because it chose
    # it, and asserts that rather than re-deriving it.
    reader = ShardReader(out_dir, check_geometry=False)
    if reader.manifest.geometry != geom:
        raise SystemExit(f"read-back geometry {reader.manifest.geometry} is not the one this build "
                         f"used ({geom}) — the shard on disk is not what was just written")
    suff = sufficiency_violations(reader, deps_by_name, deps_by_key=deps_by_key,
                                  key_of_ord=key_of_ord if deps_by_key is not None else None)

    # The splits, over the DECLARATIONS that were emitted. A split of ids that are not in the shard
    # would be a partition of nothing.
    emitted = set(reader.decls)
    decl_files: dict[str, str] = {}
    statements: dict[str, str] = {}
    pp_statements: dict[str, str] = {}
    # EVERY file a name was parsed from, not the first. `decl_files` is first-wins because the
    # splits need one path per declaration; attribution needs the SET, because collapsing it is
    # exactly how a mathlib/Carleson collision becomes invisible and gets credited to one library.
    files_of_decl: dict[str, set[str]] = {}
    # Over every emitted block rather than the first per name, and OR-ed across them: the direction
    # of safety on `[S21].emitted_sorry_count_max = 0` is to over-report.
    sorry_of_decl: dict[str, dict[str, bool]] = {}
    for d in iter_blocks(records):
        name = d["full_name"]
        if name not in emitted:
            continue
        # The SAME predicate the build applied. Without it a resolved collision still charges
        # its pair: this loop filters on `name in emitted`, and the loser's NAME is emitted
        # (from the winner's block), so the loser's FILE would rejoin the set here.
        if name in keep_files and d["file"] not in keep_files[name]:
            continue
        files_of_decl.setdefault(name, set()).add(d["file"])
        v = classify_sorry(d.get("proof_source") or "")
        if v.bearing:
            prev = sorry_of_decl.get(name, {"atom": False, "literal": False})
            sorry_of_decl[name] = {"atom": prev["atom"] or v.atom,
                                   "literal": prev["literal"] or v.literal}
        if name not in decl_files:
            decl_files[name] = d["file"]
            # The SOURCE signature, not `pp_type`: the elaborator's form opens every statement
            # with the same instance-binder preamble, which for a long CategoryTheory signature is
            # most of the tokens and makes unrelated theorems look alike. Measured both ways.
            statements[name] = target_text(d)
            pp_statements[name] = (d.get("pp_type") or "")
    # PER-SOURCE, not one shuffle over the concatenation. `file_split_multi` runs `seed0_split`
    # inside each source and unions the holdouts, so mathlib's 408 files are chosen from mathlib's
    # own 8,169 whatever else is present — a global shuffle would renumber them and `[S20]`'s
    # `holdout_file_count` would go red for a reason having nothing to do with mathlib.
    # `temporal_split_multi` dates each source in ITS OWN git repo and cuts globally; the scalar
    # version relativised by string prefix, so a file outside the one root was silently undated,
    # sorted oldest, and landed in TRAIN. `novel_premises_split` needs neither — it reads dep names
    # and no path at all, the only one of the three already library-agnostic.
    srcs = cfg.lean.sources
    temporal_cut: dict[str, Any] | None = None
    if getattr(args, "temporal_rule", "anchor_date") == "per_source":
        # `[S43.thresholds].temporal_cut_rule` — corpus_v5's rule; every pre-v5 build keeps the
        # anchor date (the flag defaults to it, so corpus_v2/v3 rebuild byte-identically).
        lo, hi = getattr(args, "temporal_band", (0.03, 0.12))
        temporal, temporal_cut = temporal_split_per_source(decl_files, srcs, band=(lo, hi))
    else:
        temporal = temporal_split_multi(decl_files, srcs)
    splits = [file_split_multi(decl_files, srcs), temporal,
              novel_premises_split({d: deps_by_name.get(d, ()) for d in emitted})]
    forced_holdout: dict[str, Any] | None = None
    if getattr(args, "hold_out_names", ""):
        # [S43]: the frozen eval populations are test-side in every split, by construction of THIS
        # corpus rather than inherited from corpus_v2's — the construction that did not carry.
        fx = json.loads(Path(args.hold_out_names).read_text(encoding="utf-8"))
        pops = fx.get("populations", fx)
        names = [n for k, v in pops.items() if k != "train400"
                 for n in (v.get("names") if isinstance(v, dict) else v)]
        splits, forced_holdout = force_holdout(splits, names)
        print(f"forced hold-out: {forced_holdout['n_present']} of {forced_holdout['n_requested']} "
              f"frozen eval names present, moved per split {forced_holdout['moved_per_split']}, "
              f"{forced_holdout['n_absent']} absent from this corpus")
    assert_no_leakage(splits)
    doc = write_splits(out_dir, splits)
    nd = near_duplicate_pairs(splits[0], statements, threshold=args.near_dup_threshold)
    # The same check on the ELABORATOR's rendering, reported beside it. The basis was changed from
    # `pp_type` to the source signature after `pp_type` missed the gate, so both numbers are shown
    # and the reason is stated independently of which one passes: `pp_type` opens every statement in
    # a namespace with the same instance-binder preamble, and for a long CategoryTheory signature
    # that preamble is most of the tokens. The source rendering is also the text the shard actually
    # carries, so it is what a model could memorise.
    nd_pp = near_duplicate_pairs(splits[0], pp_statements, threshold=args.near_dup_threshold)
    # A10: THE OTHER TWO SPLITS, report-only. `near_dup_frac` reads `splits[0]` — the FILE split —
    # and `[S21]` gates that one, so what it measures is deliberately not changed here: moving a
    # gated row's population is a threshold decision, not a repair. What was missing is that the
    # other two holdouts were never checked at all, and on corpus_v3 they are 79.08% of the
    # held-out population (`doc/corpus-review-2026-08-19.md` §4.5). A `temporal` twin is the
    # likelier one, too: a lemma restated after the cut is exactly what that split is for.
    nd_by_split = {name: near_duplicate_pairs(sp, statements,
                                              threshold=args.near_dup_threshold).as_dict()
                   for name, sp in (("temporal", splits[1]), ("novel_premises", splits[2]))}
    nv = novel_premise_violations(splits[2], deps_by_name)

    # `[S21]`'s four cross-source rows. Attribution first, because both counts read it: the owner
    # map resolves a multi-library name by the block's own pre-registered `dup_resolution`, and the
    # collision map it returns beside it is the numerator of the gate that certifies the map exact.
    owner, multi_source = attribute_sources(files_of_decl, srcs)
    per_source = examples_per_source(reader.decls, owner)
    xdup = cross_source_duplicates(reader.decls, owner, multi_source, statements,
                                   threshold=args.near_dup_threshold,
                                   method=getattr(args, "cross_source_method", "rare_dense"))
    print(f"cross-source: {xdup.count} duplicate pairs over {xdup.n_sources} sources "
          f"({xdup.n_name_collision_pairs} by name + {xdup.n_statement_pairs} by statement; "
          f"statement half ran: {xdup.statement_half_ran}, {xdup.n_statements_read} statements, "
          f"{xdup.wall_s:.1f}s)", file=sys.stderr, flush=True)
    n_sorry_atom = sum(1 for v in sorry_of_decl.values() if v["atom"])
    print(f"emitted sorry: {len(sorry_of_decl)} declarations ({n_sorry_atom} seen by the atom "
          f"lexer, {len(sorry_of_decl) - n_sorry_atom} by the raw-word scan only)",
          file=sys.stderr, flush=True)

    # Which block judges this build — derived from the CORPUS, not defaulted. The measured
    # `xdup.n_sources` (libraries contributing at least one emitted row) is the fact that decides:
    # more than one and the two `[S21]` correctness rows have a pre-registered bound that must be
    # evaluated, so the block is `[S21]`; exactly one and the build is the world `[S6]`/`[S8b]`
    # were written for, and their rows stay byte-identical to what `make shards` produced before
    # this flag existed. An EXPLICIT single-source stage on a multi-source corpus is refused
    # outright: under `[S6]` the rows fall to report-only and a corpus with cross-library
    # duplicates or a `sorry`-bearing proof renders GREEN with `cross_library_dup_count_max = 0`
    # never evaluated. `[S21]` on a single-source corpus is allowed — its bounds still evaluate,
    # over quantities that are trivially clean — so a dry run of the v3 block needs no second host.
    stage = args.stage or ("S21" if xdup.n_sources > 1 else "S6")
    if args.stage in ("S6", "S8b") and xdup.n_sources > 1:
        raise SystemExit(
            f"--stage {args.stage} refused: this corpus draws emitted rows from "
            f"{xdup.n_sources} sources, and [{args.stage}] pre-registers no bound for "
            f"shard.cross_library_dup_count or shard.emitted_sorry_count — judging a "
            f"multi-source corpus by a single-source block turns both correctness rows "
            f"report-only and a contaminated corpus renders GREEN. Use --stage S21 (or omit "
            f"--stage; the block is derived from the build).")
    print(f"stage: {stage}" + ("" if args.stage else
          f" (derived: {xdup.n_sources} contributing source(s))"), file=sys.stderr, flush=True)

    detail: dict[str, Any] = {
        "host": cfg.name, "out": str(out_dir), "which": args.which,
        "corpus_id": man.corpus_id, "tokenizer_id": man.tokenizer_id,
        "hypo_bank": str(bank_path) if bank else "", "hypo_bank_sha": bank_sha,
        "n_bank_names": len(bank),
        # The three input digests that now enter `corpus_id`, recorded beside it so a published id
        # is re-derivable from the report rather than only from `$data_root`. corpus_v2's
        # `hyp_bank_sha` was NOT recorded anywhere committed, which is why its id could not be
        # re-derived from the repo at all.
        "corpus_input_shas": shas,
        "n_examples": man.n_examples, "build": st.as_dict(),
        "splits": doc["splits"], "sufficiency_violations": suff[:20],
        # [S43]'s two specifications, recorded by the build that applied them (absent on every
        # pre-v5 build, so their emitters render nothing rather than a default).
        **({"temporal_cut": temporal_cut} if temporal_cut else {}),
        **({"forced_holdout": forced_holdout} if forced_holdout else {}),
        **({"eval_source_pin": {"rule": "per_source",
                                "pins": {s.name: s.rev for s in srcs}}}
           if temporal_cut else {}),
        "n_sufficiency_violations": len(suff), "near_dup": nd.as_dict(),
        "near_dup_pptype": nd_pp.as_dict(), "near_dup_by_split": nd_by_split,
        "novel_premise_violations": nv[:20], "ablations": list(ABLATIONS),
        "sources": [s.name for s in srcs],
        # The right-hand side of `[S21]`'s accounting identity, carried in `detail` so the
        # emitter reads a measured build rather than re-opening config at report time.
        "source_exclusions": source_exclusions(),
        "examples_per_source": per_source,
        "cross_source": xdup.as_dict(),
        "emitted_sorry": {
            "count": len(sorry_of_decl), "atom_count": n_sorry_atom,
            "decls": {k: sorry_of_decl[k] for k in sorted(sorry_of_decl)[:20]},
        },
        "array_sha": man.array_sha, "wall_s": round(time.time() - t0, 1),
    }
    ms = build_measurements(detail, _build_gate(stage))
    print(json.dumps({k: v for k, v in detail.items() if k != "array_sha"},
                     indent=2, sort_keys=True))
    for m in ms:
        print(f"  {m['verdict'].upper():4s} {m['key']:32s} {m['measured']!s:>12s} "
              f"{m['tol']} {m['target']}")
    (out_dir / "measurements.json").write_text(json.dumps(ms, indent=2, sort_keys=True) + "\n",
                                               encoding="utf-8")
    (out_dir / "SUMMARY.json").write_text(
        json.dumps({"measurements": ms, "detail": detail}, indent=2, sort_keys=True) + "\n",
        encoding="utf-8")
    print(f"wrote {out_dir / 'measurements.json'} and {out_dir / 'SUMMARY.json'}")
    return 1 if any(m["verdict"] == "fail" for m in ms) else 0


def _frac(n: int, d: int) -> str:
    """`n/d` as a percentage string, or `n/a` when the denominator is zero."""
    return f"{100.0 * n / d:.2f}%" if d else "n/a"


def build_measurements(detail: dict[str, Any], gate: dict[str, Any]) -> list[dict[str, Any]]:
    from scmd.common.schemas import CURRICULUM_END, K_MAX, LP as geom_lp
    from scmd.data.build import DROP_COUNTERS

    b = detail["build"]
    on = f" [{detail['host']}]" if detail.get("host") else ""
    nv_want = float(gate["novel_premises_test_frac"])
    nv_tol = float(gate["novel_premises_test_frac_tol"])

    def row(key, measured, target, tol, source, ok=None):
        return {"key": key, "measured": measured, "target": target, "tol": tol, "source": source,
                "verdict": "pass" if (ok is None or ok) else "fail"}

    n_viol = int(detail["n_sufficiency_violations"])
    suff = 1.0 if detail["n_examples"] and not n_viol else 0.0
    # WAS `sum(1 for s in detail["splits"].values() if False)` — the literal 0 wearing a
    # comprehension. `assert_no_leakage` does raise during the build, so the value was never wrong;
    # it was unreachable, which is a different property and not the one a `do_not_proceed_if` row
    # should have. Now read from `Split.as_dict`'s `n_overlap`, i.e. from the partition itself.
    #
    # BE PRECISE ABOUT WHAT THAT BUYS, because the first draft of this comment overstated it.
    # `assert_no_leakage` still runs one line before `write_splits`, so on THIS code path the value
    # is still always 0 — the row cannot yet fire. What changed is that it is now DERIVED from the
    # split objects rather than asserted by a literal: a reordering, an early return, or a second
    # caller that writes splits without the assert now produces a truthful row instead of a
    # confident zero. That is a smaller claim than "the row can be non-zero", and it is the true one.
    leak = sum(int(s.get("n_overlap", 0)) for s in detail["splits"].values())
    nd = detail["near_dup"]
    want_nd = float(gate["near_dup_frac_max"])
    rows = [
        # THE BREAKDOWN IS GENERATED FROM `DROP_COUNTERS`, NOT HAND-WRITTEN, and that is WR-48 and
        # WR-122 closed structurally rather than for a third time. Both were the same defect: a
        # screen was added, its counter reached `n_dropped`, and nobody updated this string — so the
        # itemisation summed to 2,998 of a stated 4,093 (WR-48) and then to 19,452 of a stated
        # 21,489 (WR-122, corpus_v3, where the 597 `sorry`-bearing blocks a zero-tolerance gate is
        # satisfied BY appeared zero times in the committed report). `n_dropped` sums over the same
        # list, so the total and the breakdown cannot diverge, and a new screen that forgets to
        # register here changes neither rather than only one.
        row("shard.n_examples", detail["n_examples"], "—", "report-only",
            f"emitted of {b['n_blocks']} parsed blocks{on}. Dropped {b['n_dropped']}: "
            + ", ".join(f"{b.get(field, 0)} {phrase}" for field, phrase in DROP_COUNTERS)),
        row("shard.position_impossible_dep_count", 0,
            int(gate.get("position_impossible_dep_count", 0)), "<= ",
            f"deps that cannot precede their target and SHIP as slots. Zero by construction: the "
            f"filter drops the block whole, so the count in the corpus is the target. What was "
            f"filtered: {b.get('n_self_cite', 0)} self-citing blocks + "
            f"{b.get('n_below_target', 0)} citing an own-module premise declared at or below them, "
            f"{b.get('n_position_impossible_deps', 0)} deps in all. Both are S3 resolver defects — "
            "the resolver reads a module's names as ONE scope — found by S7c's slot_closure.py "
            "while it was measuring something else",
            True),
        row("shard.sufficiency_frac", suff, float(gate["sufficiency_frac"]), ">=",
            f"every gold dependency present as a slot, re-read from the SHARD rather than from the "
            f"builder's memory. {n_viol} violation(s); an example whose deps cannot all be "
            "presented is not emitted at all, which is the only honest route to 1.0",
            suff >= float(gate["sufficiency_frac"])),
        row("shard.leakage_count", leak, int(gate["leakage_count_max"]), "<=",
            "declarations on both sides of any of the three splits. `assert_no_leakage` raises "
            "during the build, so a non-zero value here cannot be reached — the number exists so "
            "the report states it rather than implying it",
            leak <= int(gate["leakage_count_max"])),
        row("shard.near_dup_frac", nd["frac"], want_nd, "<=",
            f"{nd['n_near_dup']} of {nd['n_test']} file-split test declarations have a training "
            f"near-twin (normalised-statement Jaccard >= 0.9). Offenders listed in SUMMARY.json",
            nd["frac"] <= want_nd),
        row("shard.near_dup_frac_pptype", detail["near_dup_pptype"]["frac"], "—", "report-only",
            f"the same check on the ELABORATOR's `pp_type` instead of the source signature: "
            f"{detail['near_dup_pptype']['n_near_dup']} of {detail['near_dup_pptype']['n_test']}. "
            "`pp_type` opens every statement in a namespace with the same instance-binder preamble, "
            "which for a long signature is most of the tokens — so unrelated theorems in one "
            "namespace score alike. The basis was changed after `pp_type` missed the gate, so both "
            "are reported; the source rendering is also the text the shard actually carries"),
        *[row(f"shard.near_dup_frac_{k}", v["frac"], "—", "report-only",
              f"the SAME check on the `{k}` holdout, which nothing checked before A10: "
              f"{v['n_near_dup']} of {v['n_test']} test declarations have a training near-twin. "
              f"`shard.near_dup_frac` above reads the FILE split only, and `[S21]` gates that one, "
              f"so its population is unchanged here — but the two holdouts reported on this line "
              f"are 79.08% of corpus_v3's held-out rows, and a `temporal` twin is the likelier "
              f"kind: a lemma restated after the cut is what that split exists to catch")
          for k, v in sorted(detail.get("near_dup_by_split", {}).items())],
        # ── the two emission classes that shipped unmeasured, now build OUTPUTS (A4/A6) ──────────
        # REPORT-ONLY here, deliberately. A bound on either is a proposal in
        # `doc/corpus-quality-criteria.md` (P4 and P2) and pre-registration is a maintainer act;
        # emitting the number is not. What this closes is that corpus_v3 shipped 14.2533% unpointed
        # and 6,376 `<unk>` under a green build, because nothing counted either.
        # ── [S32]'s two, and they replace a size gate rather than joining it ────────────────────
        # `yield_vs_v2` asks "is this corpus bigger". corpus_v4 drops linglib by maintainer
        # decision and is EXPECTED to be smaller than corpus_v3, so that question has no answer it
        # can pass. What a size gate was a proxy for is how much USABLE corpus there is, and these
        # two measure it directly. Report-only until `[S32]` is pre-registered.
        row("shard.solvable_rows", b.get("n_solvable", 0), "—", "report-only",
            f"emitted rows carrying at least one gold dependency{on} — the rows that test "
            f"SELECTION at all, out of {b.get('n_emitted', 0)}. Their complement is `zero_gold`, "
            "half of which is legitimate (a goal that needs no premise, which a prover must learn) "
            "and half of which is GAP-RUNS-009's no-deps-record class: unsolvable by construction, "
            "because the gold proof cites premises the extraction never recorded"),
        row("shard.zero_gold_frac", b.get("zero_gold_frac", 0.0), "—", "report-only",
            f"the complement as a rate{on}. corpus_v2 0.315014, corpus_v3 0.298699 — and neither "
            "was gated, so the class grew and shrank unremarked. `[S32]` bounds it because the "
            "deps_v4 repair is what moves it, and a repair nobody measures is a repair nobody can "
            "show worked"),
        row("shard.unpointed_gold_frac", b.get("unpointed_gold_frac", 0.0), "—", "report-only",
            f"{b.get('n_unpointed_gold_slots', 0)} of {b.get('n_gold_slots', 0)} gold slots are "
            f"pointed at by no `vocab_size + slot` label{on}, so the example PRESENTS the premise "
            "and supervises nothing on it while still counting as `has_gold` in every eval "
            "stratum. corpus_v2 shipped 0.045975 and corpus_v3 0.142533 — a 3.1x regression no "
            "gate, counter or test saw (GAP-M4-002). Its largest single cause, `align.py`'s binder "
            "demotion, was repaired at S32; this row is what makes the next one visible without an "
            "audit"),
        row("shard.unk_row_count", b.get("n_unk_rows", 0), "—", "report-only",
            f"emitted rows carrying at least one `<unk>`{on}: {b.get('n_unk_in_proof', 0)} in a "
            f"PROOF, {b.get('n_unk_in_target', 0)} in a target, {b.get('n_unk_in_premise', 0)} in "
            "a premise slot. The proof count is the one that matters — a gold proof containing a "
            "character the tokenizer cannot represent is not recoverable from its own encoding and "
            "can never verify. corpus_v2 shipped 0 in 21,240,825 tokens; corpus_v3 shipped 6,376, "
            "818 of them inside proofs, because `[S4].unk_rate_max = 0.0` is scoped to a mathlib "
            "population by `scmd/tok/cli.py` and no gate read it for a 79-source corpus"),
        row("shard.novel_premise_violations", len(detail["novel_premise_violations"]), 0, "== 0",
            "test theorems in the novel_premises split whose premises are ALL seen in training — "
            "the split's own property, checked against the final partition",
            not detail["novel_premise_violations"]),
        # WR-28. Two defects in one row. `detail` has no `lp` key — the build's dict and the
        # f2-gate's dict were not written against each other — so the committed S6 report reads
        # "cut at Lp=.". And the counter is per CITATION, not per premise: `build_examples`
        # memoises the untruncated token list and rebinds a local, so a premise over `Lp` is
        # counted again at every dep set that names it. The number is truncated slot WRITES, and
        # the "7.2%" it was printed beside was a hand-typed `1 - premise.under_lp_frac` over
        # DISTINCT premises — a different denominator from a different row. Both are stated now,
        # each against the population it is a fraction of.
        row("shard.premise_truncated", b["n_premise_truncated"], "—", "report-only",
            f"premise slot WRITES cut at Lp={detail.get('lp', geom_lp)}, over "
            f"{b['n_deps_total']} dep-set memberships "
            f"({_frac(b['n_premise_truncated'], b['n_deps_total'])}). Per CITATION, not per "
            "premise: a premise over Lp is counted again at every example that names it. The "
            "distinct-premise figure is `premise.under_lp_frac` (0.928 fitting at Lp=64, so 7.2% "
            "not fitting) and the citation-weighted one is `premise.under_lp_weighted_ms16k` "
            "(0.965, so 3.5%) — three populations, three numbers, and only this one is a count"),
        row("shard.holdout_file_count", detail["splits"]["file"]["n_test"], "—", "report-only",
            f"declarations in the file split's holdout, from {gate['holdout_file_count']} files — "
            "the tokenizer's own seed-0 partition, called rather than reimplemented"),
        # WR-27. These two carried `target=0.05, tol="~"` and passed FIVE arguments to `row`, so the
        # verdict defaulted to `pass` and nothing compared anything: the temporal figure is 0.0304,
        # 39% below the number it was displayed against, and rendered green. The plan's criterion is
        # "temporal + novel_premises ~5%", and the two splits are built on DIFFERENT denominators —
        # temporal holds out 5% of FILES (360 of 7,204 = 4.997%, which is 3.04% of declarations),
        # novel_premises targets 5% of DECLARATIONS. So the first is report-only with its own basis
        # stated, and only the second can be judged against 0.05 — which `[S6.thresholds]` now
        # pre-registers instead of the emitter carrying it as a literal.
        row("shard.temporal_test_frac", detail["splits"]["temporal"]["test_frac"], "—",
            "report-only",
            f"{detail['splits']['temporal']['basis']}. REPORT-ONLY, and the denominator is why: the "
            "split holds out 5% of FILES and this is the fraction of DECLARATIONS that lands in "
            "them, which is lower because newer files are smaller. The plan's ~5% is met on the "
            "file basis stated above; judging it here would compare a criterion against a "
            "population it was never about"),
        row("shard.novel_premises_test_frac", detail["splits"]["novel_premises"]["test_frac"],
            nv_want, f"+/- {nv_tol}",
            f"{detail['splits']['novel_premises']['basis']}. This split IS constructed on "
            "declarations, so the plan's ~5% is judged here, against a bound `[S6.thresholds]` "
            "pre-registers rather than a literal in the emitter",
            abs(float(detail["splits"]["novel_premises"]["test_frac"]) - nv_want) <= nv_tol),
        row("shard.corpus_id", detail["corpus_id"][:16], "—", "report-only",
            "content-addressed identity: mathlib rev, REPL commit, ambient version, tokenizer_id "
            "and the build config. What makes '§9's two arms saw the same data' checkable"),
    ]
    rows += _cross_source_rows(detail, gate, row, on)
    rows += _freeze_spec_rows(detail, gate, row, on)
    return rows


def _freeze_spec_rows(detail: dict[str, Any], gate: dict[str, Any],
                      row: Any, on: str) -> list[dict[str, Any]]:
    """`[S43]`'s two specifications with no default — emitted only by a build that applied them.

    `shard.temporal_cut` fails when a source is neither cut inside the band nor declared
    unavailable (by construction that cannot happen, so the row's verdict is the rule's own
    consistency check), and when the judging block names a rule this build did not apply.
    `shard.eval_source_pin` fails when a source's pin is empty or the rule is not the block's.
    """
    out: list[dict[str, Any]] = []
    tc = detail.get("temporal_cut")
    if tc:
        want_rule = gate.get("temporal_cut_rule", "per_source")
        statuses = {k: v["status"] for k, v in tc["per_source"].items()}
        ok = tc["rule"] == want_rule and all(v in ("cut", "unavailable", "absent")
                                              for v in statuses.values())
        lo, hi = gate.get("temporal_cut_holdout_frac_lo", tc["band"][0]), \
            gate.get("temporal_cut_holdout_frac_hi", tc["band"][1])
        ok = ok and [float(lo), float(hi)] == [float(x) for x in tc["band"]]
        out.append(row("shard.temporal_cut",
                       {"rule": tc["rule"], "band": tc["band"], "per_source": statuses,
                        "held_files": tc["held_files"], "n_files": tc["n_files"]},
                       f"rule {want_rule}, band [{lo}, {hi}]", "exact",
                       "; ".join(f"{k}: {v['status']}"
                                 + (f" at {v['cut_stamp']} ({v['held_files']}/{v['n_files']} files)"
                                    if v["status"] == "cut" else f" — {v.get('reason', '')}")
                                 for k, v in tc["per_source"].items()) + on, ok))
    fh = detail.get("forced_holdout")
    if fh:
        out.append(row("shard.forced_holdout", {k: fh[k] for k in ("n_requested", "n_present",
                                                                  "n_absent", "moved_per_split")},
                       "every present frozen eval name test-side in every split", "exact",
                       "[S43] frozen_eval_population_leak_max = 0, enforced at the split; the absent "
                       "names are targets this corpus cannot score" + on,
                       fh["n_present"] + fh["n_absent"] == fh["n_requested"]))
    ep = detail.get("eval_source_pin")
    if ep:
        want_rule = gate.get("eval_source_pin_rule", "per_source")
        ok = ep["rule"] == want_rule and all(bool(v) for v in ep["pins"].values())
        out.append(row("shard.eval_source_pin", ep, f"rule {want_rule}, every source pinned", "exact",
                       "verification is PER SOURCE, in the environment the target's own library "
                       "pins ([S43] specification 2); a single pin for both directions is refused"
                       + on, ok))
    return out


def _cross_source_rows(detail: dict[str, Any], gate: dict[str, Any],
                       row: Any, on: str) -> list[dict[str, Any]]:
    """`[S21]`'s four rows, emitted only by a build that measured them.

    Absent rather than defaulted, exactly as `[S16]`'s emitter does it: a build whose `detail`
    predates these quantities must render INCOMPLETE, never a green row over a zero nobody counted.
    The two correctness rows are GATED whenever the judging block declares their bound and
    report-only when it does not — `[S6]` and `[S8b]` pre-register neither, and inventing a bound
    for them here would be this emitter deciding a threshold `gates.toml` is the authority on.
    """
    out: list[dict[str, Any]] = []
    if "cross_source" in detail:
        x = detail["cross_source"]
        want = gate.get("cross_library_dup_frac_max")
        partition = ("The two extra-row counts PARTITION the "
                     f"{x['n_rows'] - x['n_names']} rows that repeat a name: "
                     f"{x['n_cross_source_extra_rows']} of a name several libraries declare, "
                     f"{x['n_intra_source_extra_rows']} of a name only one does — mathlib's own "
                     "`decls.txt` carries 9 of the latter and gating them at 0 would fail on "
                     "mathlib alone, which is why the unit is CROSS-source pairs")
        halves = (f"{x['n_name_collision_pairs']} source-pairs over names two libraries both "
                  f"declare + {x['n_statement_pairs']} cross-source statement near-duplicates "
                  f"(Jaccard >= 0.9) under DIFFERENT names, which is what upstreaming renames "
                  f"produce and no name check sees. Statement half ran: "
                  f"{x['statement_half_ran']} over {x['n_statements_read']} statements in "
                  f"{x['wall_s']}s ({x['n_dense_indexed']} indexed declarations too lexically "
                  f"common to block on, compared exhaustively). Resolution "
                  f"{x['dup_resolution']!r}{on}")
        # The COUNT is report-only in every block since 2026-08-18, and the FRACTION is what `[S21]`
        # gates. Both ship: a fraction alone can hide a large absolute number behind a large corpus,
        # which is the failure `near_dup_frac` avoids only because `n_test` is small.
        out.append(row("shard.cross_library_dup_count", x["count"], "—", "report-only",
                       f"{halves}. REPORT-ONLY since S21e — the gated row is "
                       f"`shard.cross_library_dup_frac`, and this is its absolute size. "
                       f"{partition}"))
        # ABSENT RATHER THAN DEFAULTED, and scoped to this ROW rather than to the block: a `detail`
        # written before `n_dup_decls` existed must not produce a green 0.0 here, and must equally
        # not cost the six rows below it, which it did measure.
        frac_why = (f"{x.get('n_dup_decls')} of {x['n_names']} emitted declarations are in at least one "
                    f"cross-source duplicate, by either half. A ROW fraction, mirroring "
                    f"`near_dup_frac` = `n_near_dup / n_test`: pairs over rows would not be a "
                    f"fraction of anything, since one name in six libraries is 15 pairs and 6 rows "
                    f"and only the second is bounded by the corpus. The NAME half reads 0 by "
                    f"construction here — `mathlib_wins` drops the loser's block in "
                    f"`build_examples` before it can be emitted — so what this bounds in practice "
                    f"is the STATEMENT half, for which there is no drop path in any module{on}")
        if "n_dup_decls" not in x:
            pass
        elif want is None:
            out.append(row("shard.cross_library_dup_frac", x["frac"], "—", "report-only",
                           f"{frac_why}. REPORT-ONLY here: only `[S21]` pre-registers a bound."))
        else:
            out.append(row("shard.cross_library_dup_frac", x["frac"], float(want), "<=",
                           frac_why, x["frac"] <= float(want)))
        # `shard.yield_vs_v2` — `[S21]`'s yield rule, pre-registration table row 22 (written as row
        # 17 on 2026-08-11, before any sweep; renumbered at the 2026-08-16 reconciliation). The
        # baseline and the bar are both pinned in `[S21.thresholds]`; nothing here chooses either.
        # GATED only when the judging block declares `yield_refuse_below` AND the build draws rows
        # from more than one library: a single-source build is corpus_v2 or a re-derivation of it,
        # and judging corpus_v2 against corpus_v2 would fail every legacy rebuild at 1.000000. A row
        # count is a property of the artifact, not a model score, so measuring it against v2 is not
        # the cross-`ambient_version` comparison `[S21]` forbids.
        v2_base = int(gate.get("yield_baseline_examples", 192836))
        yield_ratio = round(detail["n_examples"] / v2_base, 6) if v2_base else 0.0
        yield_bar = gate.get("yield_refuse_below")
        yield_applies = yield_bar is not None and int(x["n_sources"]) > 1
        out.append(row(
            "shard.yield_vs_v2", yield_ratio,
            float(yield_bar) if yield_applies else "—", ">=" if yield_applies else "report-only",
            f"{detail['n_examples']} emitted against corpus_v2's {v2_base} "
            f"(`[S21.thresholds].yield_baseline_examples`){on}. "
            + (f"GATED: `yield_refuse_below` = {float(yield_bar)} refuses the freeze below it, and "
               f"the ladder's bands are {gate.get('yield_ladder')}. The rule was pre-registered "
               f"before the sweep (table row 22), so this number selects a rung rather than a rung "
               f"being chosen to fit it."
               if yield_applies else
               f"REPORT-ONLY: {'the judging block pins no `yield_refuse_below`' if yield_bar is None else 'this build draws rows from one library'}, so it is corpus_v2 or a "
               f"re-derivation of it and the rule does not apply — judging corpus_v2 against itself "
               f"would fail every legacy rebuild at 1.000000."),
            (not yield_applies) or yield_ratio >= float(yield_bar)))
        configured = list(detail.get("sources", ()))
        # Only exclusions for sources THIS build configured. A two-source pilot does not owe an
        # accounting for the 77 it never enumerated.
        excl = {n: r for n, r in (detail.get("source_exclusions") or {}).items()
                if n in set(configured)}
        basis = (f"libraries contributing at least one emitted row, of {len(configured)} configured "
                 f"({', '.join(configured) or 'none'}){on}")
        if not gate.get("source_accounting"):
            out.append(row("shard.source_count", x["n_sources"], "—", "report-only",
                           f"{basis}. Report-only: only `[S21]` pre-registers the accounting "
                           "identity, and inventing one here would be this emitter deciding a rule "
                           "`gates.toml` is the authority on"))
        else:
            per_src = set(detail.get("examples_per_source", {}))
            missing = sorted(set(configured) - set(excl) - per_src)
            #: The libraries the rule actually requires to emit — every configured source that is
            #: NOT excluded and DID emit. `x["n_sources"]` cannot serve here: it counts owners of
            #: emitted rows, so an excluded source that emitted inflates it by exactly as much as a
            #: required source that vanished deflates it.
            required_emitters = (per_src & set(configured)) - set(excl)
            emitting_excluded = sorted(per_src & set(excl))
            out.append(row(
                "shard.source_count", x["n_sources"], f"{len(configured)} - {len(excl)} excluded",
                "==",
                f"{basis}. THE ACCOUNTING IDENTITY, `[S21]`: every configured source either "
                f"contributes >= 1 emitted example or is named in "
                f"`config/sources/v3-exclusions.json` with a reason, and "
                f"`shard.source_count + |exclusions|` equals the configured count. "
                f"{x['n_sources']} + {len(excl)} vs {len(configured)}"
                + (f". UNACCOUNTED: {', '.join(missing)}" if missing else "")
                + (f". EXCLUDED YET EMITTING: {', '.join(emitting_excluded)}"
                   if emitting_excluded else "")
                + ". This bounds no SIZE and cannot be met by choosing which sources to keep — "
                "both branches are green and a corpus may legitimately shrink. What it forbids is "
                "a source vanishing silently, which `cmd_selfcheck`'s one `Path(...).is_dir()` "
                "cannot see (WR-103). THE VERDICT IS BOTH CLAUSES, not the sum alone: `n_sources` "
                "counts every library owning an emitted row INCLUDING an excluded one, so a source "
                "that vanished and a source excluded-but-emitting CANCEL in the arithmetic. "
                "Measured on the 2026-08-18 probe, exactly that: `game` emitted nothing and "
                "`manual` — excluded `not_a_proof_corpus` — emitted one row, 67 + 12 = 79 balanced, "
                "and the row would have read PASS while printing UNACCOUNTED: game in its own "
                "reason. The identity now compares the REQUIRED emitters",
                not missing and len(required_emitters) + len(excl) == len(configured)))
        out.append(row("shard.cross_source_dropped_rows",
                       int((detail.get("build") or {}).get("n_cross_source_loser", 0)),
                       "—", "report-only",
                       f"blocks NOT emitted because another library owns the name under "
                       f"`dup_resolution = {x['dup_resolution']!r}`. This is the resolution "
                       f"EXECUTED, and it is reported because a screen that deletes rows from a "
                       f"gated count and reports nothing is the WR-92 shape — these rows come out "
                       f"of `shard.n_examples`. It is also why "
                       f"`shard.cross_library_dup_count`'s NAME half now reads 0 by construction: "
                       f"the resolution removes the pair rather than the gate tolerating it. The "
                       f"statement half (different names, Jaccard >= 0.9) has no name to resolve "
                       f"by and can still fail{on}"))
        out.append(row("sources.excluded_count", len(excl), "—", "report-only",
                       f"configured sources expected to contribute nothing, with reasons: "
                       f"{'; '.join(f'{n}={r}' for n, r in sorted(excl.items())) or 'none'}. "
                       f"Report-only and listed in `required_measurements`, following `[S19]`'s "
                       f"`sources.excluded_generated_bytes` doctrine: the exclusion is AUDITABLE "
                       f"rather than a number that quietly shrank{on}"))
    cov = (detail.get("build") or {}).get("own_name_by_source") or {}
    if cov:
        # GAP-M2-023's option (c). REPORT-ONLY and it is meant to be: option (a) removed the cause
        # this measures the residue of, and no bound for the residue was pre-registered, so putting
        # one here would be this emitter deciding a threshold `gates.toml` is the authority on.
        rates = {s: (v[0] / v[1] if v[1] else 1.0) for s, v in cov.items()}
        worst = min(rates, key=lambda s: rates[s])
        drops = (detail.get("build") or {}).get("n_unbuilt_module", 0)
        out.append(row(
            "shard.own_name_coverage_min", round(rates[worst], 6), "—", "report-only",
            f"the lowest per-source fraction of EMITTED declaration names that appear in that "
            f"source's OWN `env-names` table, over {len(rates)} source(s): {worst} at "
            f"{rates[worst]:.4f} ({cov[worst][0]} of {cov[worst][1]}). GAP-M2-023, DISCLOSED "
            f"rather than gated. The dominant cause — a module with no `.olean`, whose names "
            f"cannot be in the table at all — was removed from this build by option (a), which "
            f"dropped {drops} block(s); what is left is the part that repair is blind to, and the "
            f"entry names a source it cannot explain (`flt`: 0 unbuilt modules, 243 missing "
            f"names). Where this is below 1.0 the shard carries rows whose gold premises were "
            f"resolved against a table that did not hold them, and `sufficiency_frac` cannot see "
            f"it, because it is checked against the same truncated `deps.jsonl`. Sources with no "
            f"table are skipped, never counted at zero{on}"))
    if "examples_per_source" in detail:
        per = detail["examples_per_source"]
        total = sum(per.values())
        out.append(row("shard.examples_per_source", ";".join(f"{k}={per[k]}" for k in sorted(per)),
                       "—", "report-only",
                       f"emitted ROWS per library, counted positionally over `decls.txt` because "
                       f"9 names repeat in mathlib alone and `{{name: index}}` is always wrong "
                       f"here. Sums to {total} of {detail['n_examples']} — a COMPLETENESS check "
                       f"(every row attributed), not evidence any row went to the right library: "
                       f"the shard records no per-row provenance, so attribution is per NAME and "
                       f"is exact exactly when `shard.cross_library_dup_count` is 0{on}"))
    if "emitted_sorry" in detail:
        s = detail["emitted_sorry"]
        want_s = gate.get("emitted_sorry_count_max")
        src = (f"emitted declarations whose proof source contains `sorry`. The count is the UNION "
               f"of two detectors and {s['atom_count']} of them are seen by the atom lexer. The "
               f"raw whole-word scan runs unconditionally beside the lexer as defence-in-depth: a "
               f"lexer defect under-reports on a zero-tolerance correctness gate (GAP-M1-007's "
               f"char-literal desync was exactly that class, on exactly the tactic and parser "
               f"files corpus_v3 adds), while the raw scan cannot under-report whatever the "
               f"lexer's state machine does. A gap between the two rows is comment and "
               f"string-literal text — or the next lexer defect, made visible{on}")
        if want_s is None:
            out.append(row("shard.emitted_sorry_count", s["count"], "—", "report-only",
                           f"{src}. REPORT-ONLY here: only `[S21]` pre-registers a bound"))
        else:
            out.append(row("shard.emitted_sorry_count", s["count"], int(want_s), "<=", src,
                           s["count"] <= int(want_s)))
        out.append(row("shard.emitted_sorry_atom_count", s["atom_count"], "—", "report-only",
                       "the precise half of the row above — `sorry` as an identifier the atom "
                       "lexer saw, strings and comments already excluded. Below the gated count by "
                       "the number of proofs mentioning the word in prose only; any further "
                       "divergence is the raw scan catching a lexer defect (GAP-M1-007's class), "
                       "which is what keeps this row worth reporting beside the union"))
    return out


def build_parser() -> argparse.ArgumentParser:
    """The CLI's parser, separate from `main` so its DEFAULTS are testable.

    They are worth testing. `--hard-k`'s default silently capped the `retrieval_hard` tier when the
    curriculum endpoint moved 0.35 -> 0.65, and a default is exactly the kind of thing no
    integration run exercises deliberately — every run just uses it.
    """
    ap = argparse.ArgumentParser(prog="python -m scmd.data.cli", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", default="")
    ap.add_argument("--pure", action="store_true", help="use PureTokenizer instead of tokenizers")
    sub = ap.add_subparsers(dest="cmd", required=True)

    f2 = sub.add_parser("f2-gate", help="premise.under_lp_frac — GAP-F2-001's gate")
    f2.add_argument("--records", default="")
    f2.add_argument("--deps", default="")
    f2.add_argument("--lp", type=int, default=LP)
    f2.add_argument("--which", default="",
                    help="comma-separated tokenizer artifacts to curve Lp against; default is "
                         "TRAINABLE (ms32k,ms16k). `premise.under_lp_frac` counts TOKENS, so it is "
                         "a statement about ONE artifact — a corpus built with ms16kv4 must be "
                         "measured with ms16kv4 or the row describes a budget the corpus does not "
                         "have")
    f2.add_argument("--bank", default="",
                    help="S7b hypo bank dir — turns on [S8b]'s MIXED-population ladder")
    f2.add_argument("--name-lp", type=int, default=8,
                    help="tokens reserved for the randomised slot name (schemas.NAME_LP)")
    f2.add_argument("--out", default="")
    f2.set_defaults(func=cmd_f2_gate)

    hg = sub.add_parser("hyp-gate", help="S7b: hypothesis-bank coverage and the Lp it implies")
    hg.add_argument("--deps", default="")
    hg.add_argument("--bank", default="", help="the dir holding hypo.jsonl (`corpus-path hypo`)")
    hg.add_argument("--records", default="", help="S2 records.jsonl, to compare against SOURCE")
    hg.add_argument("--joint", default="", help="the JSON `lean.cli hypo-joint --write` produced")
    hg.add_argument("--out", default="")
    hg.set_defaults(func=cmd_hyp_gate)

    bd = sub.add_parser("build", help="the once-only corpus build: shards, splits, S6's gates")
    bd.add_argument("--records", default="")
    bd.add_argument("--deps", default="")
    bd.add_argument("--which", default="ms16k", help="tokenizer artifact (the pilot's, §8.2)")
    bd.add_argument("--refuse-unk", action="store_true",
                    help="REFUSE any row whose emitted arrays carry an <unk> (proposal P2). Off by "
                         "default: corpus_v1/v2/v3 were built without it and must stay rebuildable. "
                         "A proof carrying a character the tokenizer cannot represent is not "
                         "recoverable from its own encoding and can never verify, which is why this "
                         "is the one criterion `doc/corpus-quality-criteria.md` makes a refusal "
                         "rather than a cap")
    bd.add_argument("--drop-list", default="",
                    help="JSON drop list from the gold-oracle screen (GAP-RUNS-009 option (e)): "
                         "declarations whose own gold proof the verifier could not justify against "
                         "their own BASE. An INPUT — the build verifies nothing itself")
    bd.add_argument("--require-deps-record", action="store_true",
                    help="DROP a block whose name has no deps.jsonl record instead of emitting it "
                         "with an empty BASE (corpus_v5c). Off by default: every published corpus "
                         "was built without it and must stay rebuildable")
    bd.add_argument("--cross-source-method", choices=("rare_dense", "prefix"), default="rare_dense",
                    help="how the cross-source statement half searches (same pairs either way; "
                         "`scmd.data.splits.cross_source_duplicates`). prefix filtering replaces the "
                         "30 h rare/dense search corpus_v5b paid; a measurement, not corpus identity")
    bd.add_argument("--refuse-unrecorded-tactic-args", action="store_true",
                    help="refuse a row whose proof names a constant only inside an aesop/grind "
                         "argument that no .ilean reference records (maintainer, 2026-09-28); needs "
                         "--resolved-refs; folds into corpus_id")
    bd.add_argument("--deps-by-module", action="store_true",
                    help="look a row's deps up by (module, full_name) instead of by name, where the "
                         "last record read wins (corpus_v5c: 512 names are declared in several FLT "
                         "environments with different deps); folds deps_by_module into corpus_id")
    bd.add_argument("--target-pointers", action="store_true",
                    help="label the TARGET too: every constant the statement names becomes a pointer "
                         "to its slot (corpus_v5c ruling 2); needs --resolved-refs; folds "
                         "labels = dep_indexed_<rules>t into corpus_id")
    bd.add_argument("--ambient", default="",
                    help="declared ambient list A (exact-name JSON, e.g. config/sources/v5c-ambient"
                         ".json): the deps file must carry a matching deps_stamp or the build is "
                         "REFUSED; A's sha folds into corpus_id")
    bd.add_argument("--resolved-refs", default="",
                    help="occurrences.jsonl from tools/corpus/ilean_occurrences.py — the elaborator's "
                         "per-occurrence resolution; read only by --pointer-rules v3, sha folded "
                         "into corpus_id")
    bd.add_argument("--pointer-rules", default="v1", choices=("v1", "v2", "v3"),
                    help="label rules (scmd.tok.align.POINTER_RULES). v2 also points `@_root_.X` "
                         "and field notation on a constant (`foo.mp`), which v1 leaves spelled out; "
                         "folded into corpus_id as labels = dep_indexed_v2. Default v1: every "
                         "published corpus rebuilds label for label")
    bd.add_argument("--only-names", default="",
                    help="newline-separated keep list: build only these declarations (a stratified "
                         "mini build; `--limit` takes a one-source prefix on v5). Folded into "
                         "corpus_id by sha256")
    bd.add_argument("--seed", type=int, default=0)
    bd.add_argument("--limit", type=int, default=0, help="stop after N parsed blocks")
    bd.add_argument("--near-dup-threshold", type=float, default=0.9)
    # 0 means "the frozen constant" for each of these, so the flag's absence and its default are
    # the same build — a geometry passed explicitly at its constant value is also byte-identical.
    bd.add_argument("--lt", type=int, default=0, help="target budget (default: the frozen LT)")
    bd.add_argument("--ly", type=int, default=0, help="proof budget (default: the frozen LY)")
    bd.add_argument("--lp", type=int, default=0, help="per-premise slot width (default: LP)")
    bd.add_argument("--k-max", type=int, default=0, help="max |deps| (default: K_MAX)")
    bd.add_argument("--name-lp", type=int, default=0, help="slot name reserve (default: NAME_LP)")
    bd.add_argument("--temporal-rule", choices=("anchor_date", "per_source"), default="anchor_date",
                    help="[S43]: `per_source` cuts every source on its own calendar and declares a "
                         "source whose cut cannot land in --temporal-band UNAVAILABLE (corpus_v5); "
                         "`anchor_date` is the mathlib-calendar rule every earlier corpus used")
    bd.add_argument("--temporal-band", type=float, nargs=2, default=(0.03, 0.12),
                    metavar=("LO", "HI"))
    bd.add_argument("--hold-out-names", default="",
                    help="[S43]: a populations fixture (tests/fixtures/eval_populations.json); every "
                         "name in it except train400's is forced test-side in every split")
    bd.add_argument("--out", default="")
    bd.add_argument("--hypo-bank", default="",
                    help="S7b's hypo.jsonl (GAP-M2-001's join); default: the standard location "
                         "under corpus_root, consulted when present")
    bd.add_argument("--no-hypo-bank", action="store_true",
                    help="build without the bank even where one exists (the pre-join S6 corpus)")
    # Which block's thresholds judge this build, in `--stage`'s `assemble` sense. DERIVED, not
    # defaulted: with the flag absent, `cmd_build` reads the measured `xdup.n_sources` — more than
    # one library contributing an emitted row selects `[S21]`, else `[S6]`, so `make shards` and
    # every S6/S8b re-derivation (single-source by construction) keep producing exactly the rows
    # they produced before the flag existed. An EXPLICIT S6/S8b is refused on a multi-source build:
    # under those blocks the two `[S21]` correctness rows fall to report-only, and a corpus with
    # cross-library duplicates or a `sorry`-bearing proof would render GREEN with
    # `cross_library_dup_count_max = 0` never evaluated — the silent-green hazard the derivation
    # exists to remove.
    bd.add_argument("--names-dir", default="",
                    help="dir holding env_names_v1.<source>.tsv — GAP-M2-023's disclosure row. "
                         "REQUIRED for a multi-source build; there is no default because the "
                         "tables are not under corpus_root and every v3 pass passes them by path")
    bd.add_argument("--stage", default=None, choices=("S6", "S8b", "S21"))
    bd.add_argument("--sig", default="", choices=("", "d8", "tele", "cdepth", "cdepthground", "cdepthrand"),
                    help="S30: append the signature-key channel to every premise slot's REST "
                         "(family per scmd.data.premise.SIG_FAMILIES). Changes corpus_id. "
                         "every `cdepth*` family reads the sibling bank sigkeys_cdepth_v1, not sigkeys_v1.")
    bd.add_argument("--sigkeys", default="",
                    help="sigkeys.jsonl path (default: the sigkeys corpus artifact). Its sha "
                         "folds into corpus_id when --sig is set.")
    bd.set_defaults(func=cmd_build)

    sa = sub.add_parser("spans-audit", help="[S25]: the sixth array audited — bytes, identity, "
                                            "re-derivation, and the mask rows")
    sa.add_argument("--shard", required=True, help="the spans-bearing shard dir (e.g. corpus_v2s)")
    sa.add_argument("--against", default="",
                    help="corpus_v2's manifest.json — turns on the five-array identity row")
    sa.add_argument("--control", default="",
                    help="manifest of a same-inputs build at the refactor's PARENT — separates "
                         "input evolution from refactor drift (the S15 control methodology)")
    sa.add_argument("--records", default="")
    sa.add_argument("--deps", default="")
    sa.add_argument("--hypo-bank", default="")
    sa.add_argument("--which", default="ms16k", help="tokenizer artifact the shard was built with")
    sa.add_argument("--sample", type=int, default=2000, help="re-derivation sample size")
    sa.add_argument("--seed", type=int, default=0)
    sa.add_argument("--mask-batches", type=int, default=100,
                    help="seeded 16-row batches for the corrupt(p_tac=1.0) rows")
    sa.add_argument("--out", default="", help="output dir (default $data_root/data/s25_v1)")
    sa.set_defaults(func=cmd_spans_audit)

    bm = sub.add_parser("bm25", help="S7: the k1/b sweep, the gap, and the exclusion gate")
    bm.add_argument("--records", default="")
    bm.add_argument("--deps", default="")
    bm.add_argument("--queries", type=int, default=2000, help="targets for the gap and the gate")
    bm.add_argument("--sweep-queries", type=int, default=500, help="targets per grid cell")
    bm.add_argument("--bruteforce-queries", type=int, default=100)
    bm.add_argument("--hard-k", type=int, default=16, help="hard negatives drawn per target")
    bm.add_argument("--seed", type=int, default=0)
    bm.add_argument("--out", default="")
    bm.set_defaults(func=cmd_bm25)

    nm = sub.add_parser("nearmiss", help="S7: the three-sidedly verified near-miss bank")
    nm.add_argument("--records", default="")
    nm.add_argument("--deps", default="")
    nm.add_argument("--env-names", default="")
    nm.add_argument("-w", "--workers", type=int, default=8)
    nm.add_argument("--limit", type=int, default=0, help="stop after N chunks")
    nm.add_argument("--chunk", type=int, default=0, help="premises per chunk (0 = BANK_CHUNK)")
    nm.add_argument("--max-per-op", type=int, default=2)
    nm.add_argument("--top-cited", type=int, default=0,
                    help="restrict to the N most-cited premises (0 = every cited theorem)")
    nm.add_argument("--no-resume", action="store_true")
    nm.add_argument("--out", default="")
    nm.set_defaults(func=cmd_nearmiss)

    gh = sub.add_parser("goldhyp", help="S7b: GAP-M2-008 — gold proofs against hypothesis-style "
                                        "targets")
    gh.add_argument("--records", default="")
    gh.add_argument("--deps", default="")
    gh.add_argument("--bank", default="", help="hypo.jsonl (default: the corpus artifact)")
    gh.add_argument("--fixture", action="store_true",
                    help="the 200-row gold-oracle fixture — the shakeout run")
    gh.add_argument("--sample", type=int, default=0,
                    help="stratified sample of ~N targets (0 = the full pass)")
    gh.add_argument("--seed", type=int, default=0)
    gh.add_argument("-w", "--workers", type=int, default=8)
    gh.add_argument("--limit", type=int, default=0, help="stop after N chunks")
    gh.add_argument("--chunk", type=int, default=0, help="targets per chunk (0 = GOLDHYP_CHUNK)")
    gh.add_argument("--no-control", action="store_true",
                    help="sample mode: skip the real-names control arm")
    gh.add_argument("--control", action="store_true",
                    help="full mode: run the control arm anyway (sample-tier by default)")
    gh.add_argument("--no-resume", action="store_true")
    gh.add_argument("--verbose", action="store_true")
    gh.add_argument("--out", default="")
    gh.set_defaults(func=cmd_goldhyp)

    asm = sub.add_parser("assemble", help="S8: slot uniformity, the K draw, dataloader throughput")
    asm.add_argument("--records", default="")
    asm.add_argument("--deps", default="")
    asm.add_argument("--which", default="ms16k", help="tokenizer artifact (the pilot's, §8.2)")
    asm.add_argument("--examples", type=int, default=20000)
    asm.add_argument("--throughput-examples", type=int, default=4000)
    # K_MAX, not a hand-picked depth: the `retrieval_hard` tier draws only from this list, and its
    # endpoint weight is 0.65, so at K_MAX=64 it can ask for 42. 24 was sized for the four-tier
    # endpoint's 0.35 and silently capped the tier when the weight moved (measured: realised
    # retrieval_hard 0.5196 against 0.65, maxdev 0.1304, node1 corpus_v2).
    asm.add_argument("--hard-k", type=int, default=K_MAX,
                     help=f"BM25 negatives cached per target (default K_MAX={K_MAX}; must cover "
                          "the curriculum endpoint's demand)")
    asm.add_argument("--batch", type=int, default=64)
    asm.add_argument("-w", "--workers", type=int, default=6,
                     help="DataLoader workers — the gate names 6")
    asm.add_argument("--seed", type=int, default=0)
    asm.add_argument("--out", default="")
    # Which block's thresholds judge this pass. S8 gates uniformity, the K draw and throughput;
    # S8b gates all three again on corpus_v2 AND adds `mixture_realised_maxdev`, which S8
    # deliberately did not carry. Naming the stage rather than hardcoding it is what lets one pass
    # be judged by the block that was pre-registered for it.
    asm.add_argument("--stage", required=True, choices=("S8", "S8b"))
    asm.set_defaults(func=cmd_assemble)

    dp = sub.add_parser("data-path", help="resolve a pass directory (the Makefile uses this)")
    dp.add_argument("key", choices=sorted(MEASURE_DIRS) + list(SHARD_KEYS))
    dp.add_argument("--file", default="")
    dp.set_defaults(func=cmd_data_path)

    return ap


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
