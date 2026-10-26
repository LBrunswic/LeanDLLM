"""`[S16].run.pass1_nonzero` — sample a trained checkpoint and let Lean judge the result.

WHAT THIS IS AND IS NOT. `pass1_min = 1e-7`: *"any non-zero proves the pipeline end to end"*. So the
question is whether a checkpoint can produce a proof that verifies — encode, denoise, resolve
pointers to real mathlib names, render, elaborate — not how good the model is. `[S17]`'s campaign
(n=64 over 1,000 theorems, five ablations, three splits) answers that one and costs three orders
more. The probe's shape is pre-registered in `[S16.thresholds]` — `pass1_probe_targets`,
`pass1_probe_draws`, `pass1_probe_split` — and READ from there rather than passed, because a probe
widened until it returns non-zero is not evidence that the pipeline works.

THE TARGETS ARE NOT HELD OUT, AND THE ROW SAYS SO. GAP-RUNS-004: `corpus_v2`'s manifest reads
`split = "all"` and `ShardSource.from_host` builds a dataset over the whole shard, so the smoke
trained on the `file`-split test side too. That is harmless for a pipeline check and fatal for
`[S17]` conditions 1 and 3, and the difference is the whole reason the source string names it.

THE DRAW IS AN INPUT, NOT AN OUTPUT. Regenerating `gold_oracle.jsonl` after an extractor change once
produced 200 declarations sharing ZERO rows with the committed set, and a control build at the
change's parent reproduced the NEW draw — the drift was latent. Every test keyed to declaration
names silently paired nothing. So this pass writes the names it drew, `--names-from` re-draws exactly
a committed list, and the fixture is the pin.

ONE SESSION, CYCLED — NOT A POOL. S15 measured 200 targets → 200 header groups: a `header` is the
file cut AT the declaration, so two targets in one file have different headers by construction and no
grouping merges them. The `EnvCache` therefore amortises WITHIN a target (one header environment,
then `n` draws against it) and never across. Pooling would also reintroduce the failure the S15 close
paid for: a verification worker RETAINS every header environment it elaborates, and 16 of them killed
node1 at `anon-rss 8.3 GB`.
"""

from __future__ import annotations

import sys

import json
from pathlib import Path
from typing import Any, Mapping, Sequence

#: Targets per forward pass. `EvalHarness.run` draws `n` sequential trajectories over the WHOLE
#: batch, and 200 targets x 64 slots x 80 tokens of encoder is not a batch that fits. Sized to the
#: `EnvCache` LRU it will be verified against rather than to the card, since the REPL is the budget.
CHUNK: int = 16


def probe_targets(decls: Sequence[str], assignment: Mapping[str, Mapping[str, str]], *,
                  split: str, n: int, seed: int = 0, side: str = "test",
                  names_from: Sequence[str] | None = None) -> list[int]:
    """Shard ROW indices to probe. `names_from` pins the draw; otherwise it is seeded and recorded.

    Returns rows, not names, because `decls.txt` repeats nine names over corpus_v2 and a name is
    therefore not a key. When `names_from` is given, each name is resolved to its FIRST occurrence
    and a name that is no longer in the shard is an error rather than a silent drop — that is the
    whole point of pinning it.
    """
    from scmd.data.splits import split_indices

    if names_from is not None:
        first: dict[str, int] = {}
        for i, d in enumerate(decls):
            first.setdefault(d, i)
        missing = [nm for nm in names_from if nm not in first]
        if missing:
            raise ValueError(
                f"{len(missing)} pinned probe target(s) are not in this shard, e.g. {missing[:3]}. "
                "A draw that silently shrinks is the gold-oracle failure again: re-extract with "
                "`--names-from` against the shard the fixture was cut from, or re-pin deliberately.")
        return [first[nm] for nm in names_from]

    from scmd.common.rng import python_random

    pool = list(split_indices(decls, assignment, side=side, splits=(split,)))
    if len(pool) < n:
        raise ValueError(f"split {split!r} has {len(pool)} {side} rows, fewer than the "
                         f"pre-registered {n}. Widening the draw needs a commit that says why.")
    rng = python_random(seed)
    return sorted(rng.sample(pool, n))


#: Tiers that are geometrically INDISTINGUISHABLE from another tier by construction, and therefore
#: must be DECLARED rather than inferred. `micro_null` is `micro_dual` with its split disabled —
#: `null_channel` is a config flag, not a tensor, so its state_dict is shape-for-shape identical and
#: no key read off the bytes can ever separate the two. `tier_of_checkpoint` returning `None` here
#: is the designed answer rather than a failure: `load_eval_model` then keeps the caller's
#: declaration, and the run's own `config_resolved` in its checkpoint meta is what says which it is.
#: A tier belongs on this list only if the ambiguity is a property of the WEIGHTS; anything that
#: could be told apart and is not is the 2026-08-22 collision returning.
#: BOTH NAMES, and the second is the honest cost of having the control at all. Excluding only
#: `micro_null` from the lookup would leave its key matching `micro_dual` uniquely, so a NULL
#: checkpoint would be recovered as a DUAL one — shapes identical, model builds, arm silently scored
#: as the thing it is the control for. That is precisely the confound this control exists to remove,
#: arriving through the back door. So the pair is ambiguous TOGETHER: `tier_of_checkpoint` answers
#: `None` for both and the caller's declaration stands, which is what the run's own
#: `config_resolved` records anyway.
#: [S43h] (2026-10-13) adds the second such pair: `pilot_v5e_leancore_shown` is `pilot_v5e_leancore`
#: with `core_shown`, a forward-pass switch with no tensor of its own, so the two are shape-for-shape
#: identical. Left out, a shown run's weights would read as the hidden-core tier and
#: `load_eval_model` would OVERRIDE the declared `pilot_v5e_leancore_shown` — the arm scored as the
#: thing it is compared against. Both names, for the reason the first pair gives.
UNDECIDABLE_FROM_WEIGHTS: frozenset[str] = frozenset({"micro_dual", "micro_null",
                                                      "pilot_v5e_leancore",
                                                      "pilot_v5e_leancore_shown",
                                                      # [S43h] arm 3: none's model under its own name
                                                      "pilot_v5e", "pilot_v5e_deep"})


def tier_key(cfg: Any) -> tuple:
    """The config side of `tier_of_checkpoint`'s geometry key — ONE definition, used by both.

    It used to be written twice, once here and once in the test that asserts the key is unique
    across the registry, and the second copy is the one a new field is forgotten in: the test would
    then keep passing on a key that no longer matches the one inference uses, which is precisely the
    state the 2026-08-22 collision was found in. The test now imports this.
    """
    # The first component is the TIED TABLE'S ROW COUNT, which is what `tier_of_checkpoint` reads
    # off `encoder.emb.weight`: `vocab_size` for every pre-v5e tier, and `V_tok + n_core` for a
    # corpus v5e arm — the three D7 arms share `vocab_size` and differ in their core rows alone, so
    # keying on `vocab_size` would make them collide (and miss every core arm's real weights).
    return (cfg.vocab_size + getattr(cfg, "n_core", 0), cfg.d, cfg.n_enc, cfg.n_dec,
            max(cfg.lt, cfg.lp), cfg.ly, cfg.encoder_kind != "set",
            cfg.sig_vocab if cfg.sig_bag else 0, 2 * cfg.d if cfg.dual_key else cfg.d,
            bool(getattr(cfg, "ptr_gate", False)),
            # The tree component is the tree MODE, not `n_cons`: under D25 a registered tree tier
            # carries no constructor count (it is the sidecar's, supplied at build), so keying on
            # it would make every tree tier read as its flat base. The mode is (tree, PE, ancestor
            # bias) — the three things the bytes do show (`tier_of_checkpoint`).
            _tree_mode(cfg)) + _dv_mode(cfg) + _mgraph_mode(cfg)


def _mgraph_mode(cfg: Any) -> tuple:
    """V-C3a (`ScmdConfig.slot_graph`): `(mode,)` with the block, `()` without — so every tier
    registered before it keys exactly as it did. The bytes show it as `model/mgraph.q.weight`, and
    the mode as `model/mgraph.edge.weight`, which only the arm builds (the twin has no edge table):
    `pilot_v6_mgraph` and its twin are `pilot_v6` in every other component."""
    mode = getattr(cfg, "slot_graph", "none")
    return () if mode == "none" else (str(mode),)


def _dv_mode(cfg: Any) -> tuple:
    """A6 (`ScmdConfig.dv`): `(True,)` on a DV tier, `()` otherwise — so every pre-A6 tier's key is
    the tuple it always was. The bytes show it as `model/dv.kind.weight` (`tier_of_checkpoint`):
    `pilot_v6_dv` has `pilot_v5e`'s vocabulary, widths and positional tables, and nothing else
    would separate them."""
    return (True,) if getattr(cfg, "dv", False) else ()


def _tree_mode(cfg: Any) -> tuple:
    if not getattr(cfg, "tree", False):
        return ()
    return (True, str(cfg.tree_pe), bool(cfg.anc_bias))


def tier_of_checkpoint(tensors: Any) -> str | None:
    """The `TIERS` key whose geometry matches these weights, or `None` if nothing does.

    WHY THIS EXISTS. A checkpoint does not record its own architecture. `ckpt.meta.config_resolved`
    carries `arm`, `tier` (the RUN tier) and every `[optim]` value, and **not `model_tier`** — so a
    caller that knows the run id still cannot tell what SHAPE the weights are, and every eval path
    took the shape from a config file instead. That is fine while `model_tier` is a property of the
    config, and wrong the moment a sweep varies it per arm with `--set`: `tools/sweep.py`'s `arch`
    batch trained `micro_l5` (d = 304) and `tools/measure/heldout_loss.py` then built `micro`
    (d = 256) from the same `configs/micro.toml` and died in `load_state_dict`. Found 2026-08-19,
    one arm in. GAP-RUNS-021.

    THE KEY IS EIGHT-DIMENSIONAL AND THE FIRST FOUR ARE NOT ENOUGH. `(vocab_size, d, n_enc, n_dec)`
    is the obvious key and it COLLIDES: `SMALL` and `PERM` are both `(2048, 48, 2, 2)` and differ
    only in their sequence lengths, so a `PERM` checkpoint would have read as `SMALL`. Adding the two
    positional tables — `encoder.pos_enc` has `max(lt, lp)` rows and `pos_dec` has `ly` — separated
    all eight tiers that existed when this was written.

    THEN THE 2026-08-22 MERGE MADE SIX A COLLISION AGAIN, AND NOT BY ACCIDENT. S30's channel arms are
    `replace(PILOT|MICRO|SMALL|PERM, encoder_kind="gnn_mp", sig_bag=True, …)` — IDENTICAL geometry to
    their base, deliberately, because that is what makes them a controlled comparison. So the six-key
    became 8-way ambiguous across the merged 16-tier registry and `hits[0] if len(hits) == 1` started
    returning `None` for `pilot`, `micro`, `small` and `perm` themselves. Neither branch was broken
    alone; the merge broke them, and NOTHING WARNED — both files auto-merged without a marker.

    THE FIX IS THIS DOCSTRING'S OWN RULE APPLIED ONCE MORE: read the channels off the weights. A
    `gnn_mp` checkpoint carries `model/refiner.*`; a `sig_bag` one carries `model/sigbag.emb.weight`
    whose row count IS `sig_vocab`. Those are structural facts about the state dict, not declarations,
    so the key stays a property of the bytes. `test_the_geometry_key_really_is_unique_across_the_registry`
    asserts the uniqueness precondition rather than assuming it, and is what caught both collisions.

    An unrecognised geometry returns `None`, never a nearest match: `load_eval_model` keeps the
    caller's declaration when this is silent, so a guess here would replace a loud shape error with a
    quiet wrong model. The shape is READ rather than declared, which is the same rule this module
    already applies to `arm` two lines below its own load.
    """
    import re

    from scmd.model.scmd import TIERS

    keys = [k[len("model/"):] for k in tensors if k.startswith("model/")]
    emb = tensors.get("model/encoder.emb.weight")
    if emb is None or not keys:
        return None
    pos_e, pos_d = tensors.get("model/encoder.pos_enc.weight"), tensors.get("model/pos_dec.weight")
    if pos_e is None or pos_d is None:
        return None
    sig = tensors.get("model/sigbag.emb.weight")
    # THE NINTH COMPONENT, AND IT IS THE SAME LESSON A THIRD TIME. A `dual_key` arm is identical to
    # its base in all eight fields above — same vocabulary, same width, same layer counts, same
    # positional tables, no refiner, no sig bag — because the readout is the only thing that moved.
    # Without this the arm and its base collide and `hits[0] if len(hits) == 1` starts returning
    # `None` for `pilot` ITSELF. What discriminates them on the bytes is the pointer key's width,
    # which is also the exact thing a wrong-width `load_state_dict` trips on.
    ptr_k = tensors.get("model/ptr.ptr_k.weight")
    seen = (int(emb.shape[0]), int(emb.shape[1]),
            len({int(m.group(1)) for k in keys if (m := re.match(r"encoder\.layers\.(\d+)\.", k))}),
            len({int(m.group(1)) for k in keys if (m := re.match(r"dec\.(\d+)\.", k))}),
            int(pos_e.shape[0]), int(pos_d.shape[0]),
            any(k.startswith("refiner.") for k in keys),
            0 if sig is None else int(sig.shape[0]),
            int(ptr_k.shape[1]) if ptr_k is not None else int(emb.shape[1]),
            # THE TENTH, the same lesson a fourth time: RV-07(c)'s gated arm is its base plus one
            # `d -> 1` linear, so the bytes tell them apart only by that tensor's presence.
            "model/ptr.gate.weight" in tensors,
            # THE ELEVENTH, a fifth time: a code-tree tier (`ScmdConfig.tree`) is its v5e base plus
            # the `tree_*` tables, every shared shape identical by D15's design. What the bytes
            # show is the MODE: `tree_cons` (every tree model), `tree_depth` (the struct PE only,
            # so its absence is `"preorder"`) and `tree_anc` (the ancestor bias). `n_cons` is NOT
            # in the key — D25 makes it the sidecar's, and `load_eval_model` reads it separately
            # (`scmd.model.scmd.tree_shapes_of`).
            (True, "struct" if "model/tree_depth.weight" in tensors else "preorder",
             "model/tree_anc" in tensors)
            if "model/tree_cons.weight" in tensors else ()) + (
            (True,) if "model/dv.kind.weight" in tensors else ()) + (
            # THE V-C3a COMPONENT (WP-S2): the slot-graph block is its v6 base plus `mgraph.*`; the
            # arm carries the edge table, the graph-blind twin does not (`_mgraph_mode`).
            (("mention_bias" if "model/mgraph.edge.weight" in tensors else "attend"),)
            if "model/mgraph.q.weight" in tensors else ())
    hits = [n for n, c in TIERS.items() if tier_key(c) == seen]
    return hits[0] if len(hits) == 1 else None


def tree_shapes(tensors: Any, vocab: Any = None) -> dict[str, int]:
    """D25: a code-tree checkpoint's `n_cons` / `n_slots`, read off its own `tree_cons` /
    `tree_slot` tables (`n_slots + 1` rows), as `build` overrides. `{}` for a checkpoint with no
    tree tables, so a flat load is untouched. A `tree_pe = "preorder"` model has no slot table; its
    `n_slots` is then the sidecar vocabulary's when one is given (it shapes nothing in that model)."""
    cons = tensors.get("model/tree_cons.weight") if hasattr(tensors, "get") else None
    if cons is None:
        return {}
    out = {"n_cons": int(cons.shape[0])}
    slot = tensors.get("model/tree_slot.weight")
    if slot is not None:
        out["n_slots"] = int(slot.shape[0]) - 1
    elif vocab is not None:
        out["n_slots"] = int(vocab.n_slots)
    return out


def load_eval_model(cfg: Any, run_id: str, *, model_tier: str, device: str = "cuda",
                    step: int | None = None, tree_vocab: Any = None) -> Any:
    """`(model, ema, meta)` from a run's checkpoint, ready to sample under EMA weights.

    §8.1 evaluates the EMA weights, so the caller must sample inside `ema.average_parameters(model)`
    — this returns the pieces rather than the context manager because the harness needs the model
    object for several chunks and re-entering per chunk would restore and re-average each time.

    `ema_decay` comes from the meta and is not defaulted: `restore` refuses a drifted decay, and
    passing today's default against a checkpoint written under another would raise for a reason that
    reads like corruption.

    `step=None` takes the newest VALID checkpoint, which is what every gated caller wants — a gate
    reports the run's current state and choosing a step for it would be choosing a result. A named
    step is validated the same way rather than merely loaded: `validate` is what distinguishes a
    complete checkpoint from one a kill caught mid-write, and skipping it for the naming convenience
    would make a hand-picked step the one path that can read a torn file.
    """
    from scmd.model.scmd import build as build_model
    from scmd.train import ckpt as ckpt_mod
    from scmd.train.ema import Ema
    from scmd.train.run import RunPaths

    ckpt_dir = RunPaths(cfg.run_dir(run_id)).ckpt
    if step is None:
        stem = ckpt_mod.latest_valid(ckpt_dir)
    else:
        stem = ckpt_mod.stem_for(ckpt_dir, int(step))
        if not ckpt_mod.is_valid(stem):
            have = [int(p.stem.split("_")[-1]) for p in ckpt_mod.list_checkpoints(ckpt_dir)]
            raise FileNotFoundError(
                f"no valid checkpoint at step {step} for run {run_id!r}; {len(have)} available"
                + (f" ({min(have)}…{max(have)})" if have else ""))
    if stem is None:
        raise FileNotFoundError(
            f"no valid checkpoint for run {run_id!r} under {cfg.run_dir(run_id) / 'ckpt'}. The row "
            "is DROPPED rather than defaulted, which renders the stage INCOMPLETE.")
    loaded = ckpt_mod.load(stem, map_location=device)
    arm = str(loaded.meta.config_resolved.get("arm", "scmd"))
    # The SHAPE comes from the checkpoint too, for the same reason `arm` does. `model_tier` stays the
    # caller's declaration and is honoured whenever the weights agree with it or cannot be read; it
    # is overridden only when the weights say something else, and then loudly. See
    # `tier_of_checkpoint` for what this repairs.
    seen = tier_of_checkpoint(loaded.tensors)
    if seen is not None and seen != model_tier:
        print(f"load_eval_model: run {run_id!r} declares model_tier {model_tier!r} but its weights "
              f"are {seen!r} — using the checkpoint. A config cannot know the shape of a run whose "
              f"tier was overridden per-arm (GAP-RUNS-021).", file=sys.stderr)
        model_tier = seen
    # D25: a tree tier's constructor and slot tables are the CHECKPOINT's size, not the registry's
    # placeholder. `tree_overrides` reads them off the checkpoint's own tables and refuses a sidecar
    # vocabulary that disagrees BEFORE build; the post-build check is the sampler's, and also refuses
    # a tree vocabulary handed to a model that built flat (a tier that resolved to a flat one).
    model = build_model(model_tier, causal=(arm == "ar"),
                        **tree_overrides(loaded.tensors, model_tier, tree_vocab)).to(device)
    if tree_vocab is not None:
        model.cfg.require_tree_vocab(n_cons=tree_vocab.n_cons, n_slots=tree_vocab.n_slots)
    ema = Ema(model, decay=float(loaded.meta.ema_decay))
    ckpt_mod.restore(loaded, model=model, ema=ema, optimizer=None, rng=False)
    model.eval()
    return model, ema, loaded.meta


def tree_overrides(tensors: Any, model_tier: str, tree_vocab: Any = None) -> dict[str, int]:
    """D25 at a checkpoint load: a tree tier is rebuilt at the CHECKPOINT's own `n_cons` /
    `n_slots` (`scmd.model.scmd.tree_shapes_of`), never at a registered constant, and those shapes
    are checked against the sidecar's `TreeVocab` when the caller passes one — a checkpoint trained
    on another vocabulary reads every constructor and slot id at an unrelated row with nothing
    raised. `{}` for a flat tier.

    A `tree_pe = "preorder"` checkpoint has no slot table, so its `n_slots` cannot be read off the
    bytes: the vocab supplies it, and without one the load is refused rather than guessed."""
    from scmd.model.scmd import TIERS, tree_shapes_of

    if not getattr(TIERS.get(model_tier), "tree", False):
        return {}
    shapes = tree_shapes_of(tensors, prefix="model/")
    if not shapes:
        raise ValueError(f"model tier {model_tier!r} is a tree tier and the checkpoint has no "
                         "`tree_cons` table: it is not a tree checkpoint")
    if tree_vocab is not None:
        want = {"n_cons": int(tree_vocab.n_cons), "n_slots": int(tree_vocab.n_slots)}
        bad = {k: (v, want[k]) for k, v in shapes.items() if v != want[k]}
        if bad:
            raise ValueError(f"the checkpoint's tree tables {bad} (checkpoint, vocab) are not the "
                             "sidecar's TreeVocab: it was trained on another vocabulary (D25)")
        shapes = {**want, **shapes}
    if "n_slots" not in shapes:
        raise ValueError(f"model tier {model_tier!r}'s checkpoint has no slot table (tree_pe = "
                         "'preorder'), so n_slots must come from the sidecar: pass tree_vocab=")
    return shapes


def contexts_for(decls: Sequence[str], *, records: Path, mathlib_root: Path,
                 subdirs: Sequence[str] = ("Mathlib",), sources: Sequence[Any] = ()) -> dict[str, Any]:
    """`full_name -> the Lean context `lean_verifier` needs`, for an arbitrary set of declarations.

    Seven of the eight keys are in S2's `records.jsonl`; `header` is not, and is built by
    `prepare_targets` — `declaration_context(src, char_start, prefix_source)`, the file cut at the
    declaration.

    **The decl-level `"file"` in `records.jsonl` is ABSOLUTE** (`Decl.to_json` writes
    `str(self.file)` and `corpus_files` yields absolute paths) while `prepare_targets` does
    `Path(mathlib_root) / r["file"]`. Joining an absolute path onto a root discards the root, so on
    this host it happens to work and on any other it silently reads the wrong tree — or nothing.
    `scmd/lean/fixtures.py` relativises for exactly this reason; so does this.

    **AND THE RECORDS MAY COME FROM ANOTHER HOST**, which is the case `relative_to` alone cannot
    cover. `records.jsonl` is 707 MB and is copied rather than rebuilt, so a laptop reading node1's
    extraction sees `/data/scmd/lean/library-v4.31.0/.lake/packages/mathlib/Mathlib/...` against a
    local root of `/home/maxbrain/LeanAI/library/.lake/packages/mathlib`. `relative_to` raises, and
    the original fallback kept the ABSOLUTE path — which then won the join and sent the reader at
    node1's tree, i.e. exactly the failure the paragraph above describes, through the branch written
    to prevent it. The recovery is the module path: everything from the last `Mathlib` component on,
    which is what `corpus.py` and `fixtures.py` already treat as the portable name. A path with no
    `Mathlib` component is refused rather than passed through, because there is nothing to recover
    and a silent absolute is how this went wrong the first time.

    `subdirs` is the set of module-tree roots to try, one per configured source. It defaults to
    `("Mathlib",)`, so a caller that passes nothing gets exactly the previous behaviour; a corpus_v3
    caller passes every source's `subdir` and a `Batteries/…` record is recovered instead of
    raising. **Eval itself stays at mathlib `fabf563a`** (`[S21].eval_source_pin`), so this widening
    is for records the smoke path may be handed, not a change to what is verified.
    """
    from scmd.lean.corpus import prepare_targets
    from scmd.tok.corpus import iter_blocks

    want = set(decls)
    rows: list[dict[str, Any]] = []
    for d in iter_blocks(records):
        if d.get("full_name") not in want:
            continue
        f = Path(str(d.get("file", "")))
        try:
            rel: Path = f.relative_to(mathlib_root)
        except ValueError:
            # Cross-host recovery: an absolute path from another host is relativised at the LAST
            # occurrence of a known package's module-tree root, never joined as-is — a foreign
            # absolute path wins the join and reads that host's tree. `subdirs` carries one anchor
            # per configured source, so a second library's record is recovered the same way rather
            # than hard-raising; with no sources it is `("Mathlib",)`, which is what it has always
            # been and why this stays inert.
            parts = f.parts
            hit = next((a for a in subdirs if a in parts), None)
            if hit is None:
                want = " or ".join(f"`{s}`" for s in subdirs)
                raise ValueError(
                    f"{d.get('full_name')}: record file {f} is neither under this host's mathlib "
                    f"({mathlib_root}) nor recoverable as a module path — no {want} "
                    "component. Refused rather than joined: an absolute path from another host "
                    "wins the join and reads that host's tree.") from None
            rel = Path(*parts[len(parts) - 1 - parts[::-1].index(hit):])
        rows.append({**d, "file": str(rel)})
    prepared = prepare_targets(rows, mathlib_root, sources=sources)
    keys = ("full_name", "source_name", "module", "stmt_source", "header", "prefix_source",
            "opens", "value_sep")
    # **A KEY PRESENT WITH VALUE `None` DEFEATS EVERY `.get(key, default)` DOWNSTREAM**, and
    # `lean_verifier` is built out of those: `ctx.get("value_sep", " := ")`,
    # `ctx.get("prefix_source", "")`, `ctx.get("opens", ())`. S2's committed `records.jsonl`
    # PREDATES the `value_sep` field (it landed at S3) — NOT, as an earlier edition of this
    # comment claimed, because `Decl.to_json` emits it conditionally; it emits it UNCONDITIONALLY,
    # so a re-extracted records file carries the field on every row and the recovery in
    # `prepare_targets` silently stops firing. So `{k: r.get(k) for k in keys}` wrote
    # `value_sep: None` on nearly every target and `Target` was built with no separator at all.
    #
    # It cost the whole of `[S16].run.pass1_nonzero`. The gold control that found it fed the GOLD
    # PROOF through this path and got 0 of 42 verified, on targets whose rendered source is
    # byte-identical to gold and which S15's oracle verifies at 1.000000 — so the committed 0/800
    # measured this defect and not the model. CLAUDE.md flags the field: "the separator is not
    # always `:=` — it is `=>` for equation-compiler alternatives and structure fields, `<|` for a
    # piped value."
    #
    # Absent keys are OMITTED so the destructuring defaults apply. A `None` that a `.get` default
    # cannot see is worse than a missing key, because it looks like data.
    return {r["full_name"]: {k: r[k] for k in keys if r.get(k) is not None} for r in prepared}


def pass1_payload(result: Any, *, n_targets: int, split: str, n_draws: int, repl_rev: str,
                  names: Sequence[str], held_out: bool, run_id: str,
                  mathlib_rev: str = "") -> dict[str, Any]:
    """The JSON `scmd.report.s16` reads through `--pass1-from`. Seven keys, plus provenance.

    `mathlib_rev` ADDED 2026-08-22. The payload recorded `repl_rev` and nothing about the
    LIBRARY, while `tests/fixtures/ambient_baseline.json` records `mathlib_rev` and no
    `repl_rev` — so two measurements over the SAME 200 pinned targets could not be asked
    whether a name resolves to the same declaration in both. Set identity by NAME held and
    was all either side needed; identity by REFERENT was unanswerable from the artifacts.
    Defaulted rather than required so every existing caller keeps working and an unset value
    is visibly empty rather than silently wrong.
    """
    cands = [c for t in result.targets for c in t.candidates]
    n_ver = sum(1 for c in cands if c.verified)
    # WHY A ZERO IS OTHERWISE UN-ACTIONABLE. `pass1_min = 1e-7` asks one bit, and at 20 epochs the
    # honest expectation is that the bit is 0 — at which point "the model cannot prove anything yet",
    # "the renderer emits something Lean will not parse" and "the verifier never ran" are
    # indistinguishable and have completely different remedies. The breakdown separates them, and it
    # is the same reason `[S16]` pre-registers a train-side control beside the gated figure.
    status: dict[str, int] = {}
    for c in cands:
        v = getattr(c, "verdict", None)
        status[str(getattr(v, "status", "none"))] = status.get(
            str(getattr(v, "status", "none")), 0) + 1
    return {
        "pass_at_1": float(result.pass_at_k(1)),
        "n_verified": int(n_ver),
        "n_candidates": int(result.n_candidates),
        "n_targets": int(n_targets),
        "split": split,
        "n_draws": int(n_draws),
        "repl_rev": repl_rev,
        "mathlib_rev": mathlib_rev,
        "run_id": run_id,
        # The caveat rides WITH the number, not beside it. GAP-RUNS-004.
        "held_out": bool(held_out),
        "targets": list(names),
        # `[S17.thresholds].pass1_payload_per_target_counts`. `(n, c)` PER TARGET, because pass@k for
        # every k <= n is a function of exactly this and of nothing else the payload keeps — and
        # without it a campaign that paid for n draws publishes one point of the curve it computed.
        # A list of pairs rather than a dict keyed by decl: `decls` repeat in the shard (9 duplicate
        # names over corpus_v2), so a name-keyed map would silently merge two targets into one.
        "per_target": [
            [str(getattr(t, "decl", "")), len(t.candidates),
             sum(1 for c in t.candidates if c.verified)]
            for t in result.targets],
        "breakdown": {
            "status": dict(sorted(status.items())),
            "render_errors": sum(1 for c in cands if getattr(c, "render_error", False)),
            "inadmissible": sum(1 for c in cands if getattr(c, "inadmissible", False)),
            "correct_but_inadmissible": sum(
                1 for c in cands if getattr(c, "correct_but_inadmissible", False)),
        },
        # **THE STRATUM C1 IS ABOUT.** 31.50% of `corpus_v2` carries ZERO gold slots — 60,746 of
        # 192,836 rows where every one of the K slots is a distractor (GAP-RUNS-006) — and C1 is
        # "proving becomes SELECTION and arrangement over a finite presented set". On those rows
        # there is nothing to select, so an aggregate pass@1 averages the claim's own regime
        # together with a third of targets that do not pose the question. This is a DISAGGREGATION
        # of the gated figure, never a replacement: `pass_at_1` above is unchanged, both strata are
        # reported whichever way they fall, and neither can turn a verdict.
        #
        # It is not cosmetic — the gold CONTROL already splits 0.8413 (zero-gold) against 0.9489
        # (has-gold) **[m]**, so even the harness ceiling differs by 10.8 points between them, and
        # an aggregate compares a model against a moving ceiling.
        "strata": _strata(result),
        # A COUNT NAMES NO TARGET, AND THE GOLD CONTROL IS WHERE THAT BITES. `breakdown.status`
        # said `{error: 2, inadmissible: 24, incorrect: 20}` over gold proofs — 23 of 200 targets
        # failing a control whose correct answer is 1.0 — and nothing in the artifact said WHICH
        # 23 or why, so the residual could only be characterised by re-running the whole 18-minute
        # pass with a scratch script. `failures` carries one row per non-verifying candidate:
        # enough to grep a class out of a committed file, capped so a genuinely-zero model run
        # (800 failures) does not turn the payload into a transcript.
        "failures": _failure_rows(result),
    }


#: per-failure rows kept in the payload. A 0/800 needs a handful of examples, not 800 of them; the
#: cap is on ROWS and the counts above are exact, so a truncated list can never be read as a total.
FAILURE_ROWS = 64

#: The two strata, keyed on `|gold_deps|`. `has_gold` is the population C1's claim is about.
STRATA: tuple[str, str] = ("zero_gold", "has_gold")


def _strata(result: Any) -> dict[str, dict[str, Any]]:
    """pass@1 split by whether `BASE` contains ANY gold premise. Report-only, both sides always.

    `pass_at_1` here is `n_verified / n_candidates` within the stratum, which is what the whole-set
    figure is too at `k = 1` — the Codex estimator at `k = 1` is `c/n` per target, and the mean of
    `c/n` over equal-sized draws is the pooled rate. So the two strata recombine into the headline
    exactly, weighted by candidate count, and a reader can check that they do.
    """
    out: dict[str, dict[str, Any]] = {
        k: {"n_targets": 0, "n_candidates": 0, "n_verified": 0, "pass_at_1": None} for k in STRATA}
    for t in result.targets:
        # An empty `gold_deps` IS the stratum: `specs_from_assembled` fills it from the shard row's
        # `slot_of`, so "no gold slot" and "no gold dep" are the same fact seen from two sides.
        s = out["has_gold" if tuple(getattr(t, "gold_deps", ()) or ()) else "zero_gold"]
        s["n_targets"] += 1
        s["n_candidates"] += len(t.candidates)
        s["n_verified"] += sum(1 for c in t.candidates if c.verified)
    for s in out.values():
        if s["n_candidates"]:
            s["pass_at_1"] = s["n_verified"] / s["n_candidates"]
    return out


def _failure_rows(result: Any, limit: int = FAILURE_ROWS) -> list[dict[str, Any]]:
    """One row per non-verifying candidate, most-diagnostic fields first, truncated at `limit`."""
    rows: list[dict[str, Any]] = []
    for t in result.targets:
        for c in t.candidates:
            if c.verified:
                continue
            v = getattr(c, "verdict", None)
            errs = tuple(getattr(v, "errors", ()) or ())
            rows.append({
                "decl": str(getattr(t, "decl", "")),
                "index": int(getattr(c, "index", -1)),
                "status": str(getattr(v, "status", "")),
                "admissible": bool(getattr(v, "admissible", False)),
                "correct": bool(getattr(v, "correct", False)),
                # `outside_base` is the whole content of an admissibility rejection: the names the
                # proof cited that `BASE ∪ A` does not contain. Empty on a stage-1 DEFERRAL, which
                # is a different failure wearing the same status.
                "outside_base": list(getattr(v, "outside_base", ()) or ())[:8],
                "render_error": str(getattr(c, "render_error", "") or ""),
                "error": errs[0][:400] if errs else "",
            })
            if len(rows) >= limit:
                return rows
    return rows


def structural_row(ids: Sequence[int], *, vocab_size: int,
                   resolved_at: Sequence[int] | None = None,
                   argmax_was_pad: Sequence[bool] | None = None) -> dict[str, Any]:
    """What a decoded block looks like STRUCTURALLY, from the ids alone. No Lean, no tokenizer.

    Extracted from `candidate_rows` so the Lean-free variant screen
    (`tools/measure/sampler_screen.py`) computes these columns with THE SAME CODE the scored path
    uses. Two implementations of `live_after_first_pad` that disagreed by one edge case would make
    the cheap stage's verdict untransferable to the expensive one, which is the whole architecture
    of the funnel.

    THE CORPUS WRITES NO `<eos>`, so `render_proof` does not CUT at a terminator — it DROPS
    `<pad>`/`<mask>` wherever they fall. A live token after the first pad is therefore concatenated
    into the proof rather than truncated away, and the only way to see that from an artifact is to
    keep both the ids and the rendered string.

    `resolved_at` AND `argmax_was_pad` ARE WHAT SEPARATE GAP-M3-005's TWO PRODUCERS, and their
    absence is why the pilot's 194 spliced draws are a union rather than a measurement. That entry
    says so itself: the dump "carries `first_pad` and `live_after_first_pad` but no per-position
    argmax, so the 194 is the union of both". The two producers are

      (a) a DRAWN `<pad>` committed where the position's own argmax was content — temperature-only,
          and the one a `pad_draw_policy` repairs; and
      (b) the unrankable fallback and the post-loop fill padding a position that sits BEFORE content
          committed at an earlier step — temperature-FREE, present at `T = 0`, and untouched by any
          policy in `PAD_DRAW_POLICIES`.

    With `argmax_was_pad` the split is `pad_interior_against_argmax` against
    `pad_interior_with_argmax`; with `resolved_at` the ORDER is recoverable, so "committed late into
    a gap" and "committed early and then surrounded" stop being the same row. Both are optional
    because the committed `--dump-candidates` JSONL predates them and must stay byte-identical when
    they are absent.
    """
    from scmd.common.schemas import MASK_ID, PAD_ID

    ids = [int(i) for i in ids]
    pads = [i for i, x in enumerate(ids) if x == PAD_ID]
    first_pad = pads[0] if pads else -1
    live = [i for i, x in enumerate(ids) if x not in (PAD_ID, MASK_ID)]
    ptr = [x - vocab_size for x in ids if x >= vocab_size]
    last_live = live[-1] if live else -1
    row: dict[str, Any] = {
        "n_ids": len(ids),
        "n_live": len(live),
        "first_pad": first_pad,
        # The stray-token check, as a boolean rather than as an invitation to recompute it.
        "live_after_first_pad": bool(first_pad >= 0 and any(i > first_pad for i in live)),
        "ptr_slots": ptr,
        "n_ptr": len(ptr),
    }
    #: `<pad>` strictly INSIDE the live region — the positions `render_proof` deletes without trace.
    #: `live_after_first_pad` is the same fact from the other side; this counts them.
    interior = [i for i in pads if 0 <= i < last_live]
    row["n_pad_interior"] = len(interior)
    #: P17: present ONLY when the block holds an `<eos>`, so every artifact written before the
    #: terminator existed stays byte-identical. `content_after_eos` counts live tokens past the first
    #: `<eos>` — what `render_proof` cuts, and the termination guard's quantity.
    from scmd.common.schemas import EOS_ID

    if EOS_ID in ids:
        first_eos = ids.index(EOS_ID)
        row["first_eos"] = first_eos
        row["n_eos"] = sum(1 for x in ids if x == EOS_ID)
        row["content_after_eos"] = sum(1 for i in live if i > first_eos and ids[i] != EOS_ID)
    if argmax_was_pad is not None:
        was = [bool(x) for x in argmax_was_pad]
        row["pad_interior_against_argmax"] = sum(1 for i in interior if i < len(was) and not was[i])
        row["pad_interior_with_argmax"] = sum(1 for i in interior if i < len(was) and was[i])
        #: THE WHOLE BLOCK, not just the interior — `Sampled.pad_against_argmax` per candidate.
        #: The interior count says how much damage was done to the RENDERED proof; this one says
        #: how often the RULE fired, including in the tail where a committed pad changes the
        #: trajectory without changing the rendered text. The coupling check needs the second: a
        #: candidate is expected to stay bitwise identical under a pad-draw variant exactly when
        #: the rule never fired on it anywhere, and keying that on the interior count predicted
        #: eight unchanged candidates where four moved.
        row["n_pad_against_argmax"] = sum(
            1 for i, t in enumerate(ids) if t == PAD_ID and i < len(was) and not was[i])
    if resolved_at is not None:
        steps = [int(s) for s in resolved_at]
        row["resolved_at"] = steps
        #: the step each INTERIOR pad was committed at, so "late into a gap" and "early and then
        #: surrounded" are distinguishable rather than both reading as one splice.
        row["pad_interior_steps"] = [steps[i] for i in interior if i < len(steps)]
    return row


def candidate_rows(result: Any, specs: Sequence[Any], assembled: Sequence[Any], tokenizer: Any,
                   *, vocab_size: int) -> list[dict[str, Any]]:
    """One row per candidate, WITH THE PROOF TEXT — what `_failure_rows` structurally cannot give.

    `_failure_rows` answers "which candidates failed and roughly why" in 64 rows. It cannot answer
    "what did the model actually write", for three separate reasons: it drops `Candidate.source`, it
    `continue`s past every VERIFIED candidate, and it truncates in target order rather than sampling
    — so on an 800-candidate probe its 64 rows all come from the first few targets and not one of
    them is a success. A pass@1 whose successes were never looked at is a number with no evidence
    under it, and this is the function that puts the evidence there.

    Diagnostic only, and deliberately not part of `pass1_payload`: the gated JSON keeps its shape, so
    nothing here can move a gated row. `specs` and `assembled` are POSITIONAL against
    `result.targets`, the same rule `EvalHarness.run` states for `specs` against the batch — a join
    by `decl` would be an opportunity for them to disagree, and the shard has 9 duplicate names.
    """
    from scmd.tok.render import render_proof

    if not (len(result.targets) == len(specs) == len(assembled)):
        raise ValueError(f"{len(result.targets)} targets, {len(specs)} specs, "
                         f"{len(assembled)} assembled — these are positional")
    rows: list[dict[str, Any]] = []
    for t, sp, a in zip(result.targets, specs, assembled, strict=True):
        base = tuple(sp.base_names)
        try:
            gold_src = render_proof(list(a.proof), base, vocab_size, tokenizer=tokenizer)
        except Exception as exc:                                    # noqa: BLE001
            gold_src = f"<gold render failed: {exc}>"
        for c in t.candidates:
            v = getattr(c, "verdict", None)
            ids = [int(i) for i in getattr(c, "ids", ())]
            st = structural_row(ids, vocab_size=vocab_size,
                                resolved_at=(getattr(c, "resolved_at", ()) or None),
                                argmax_was_pad=(getattr(c, "argmax_was_pad", ()) or None))
            src = str(getattr(c, "source", "") or "")
            rows.append({
                "decl": str(getattr(t, "decl", "")),
                "draw": int(getattr(c, "index", -1)),
                "source": src,
                "gold_proof": gold_src,
                "verified": bool(getattr(c, "verified", False)),
                "admissible": bool(getattr(v, "admissible", False)),
                "correct": bool(getattr(v, "correct", False)),
                "status": str(getattr(v, "status", "")),
                "decided_at": str(getattr(v, "decided_at", "")),
                "outside_base": list(getattr(v, "outside_base", ()) or ()),
                "n_sorries": int(getattr(v, "n_sorries", 0)),
                "axioms_ok": bool(getattr(v, "axioms_ok", True)),
                "errors": [str(e)[:600] for e in (getattr(v, "errors", ()) or ())],
                "render_error": str(getattr(c, "render_error", "") or ""),
                **st,
                # Which BASE names the rendered source actually names. `n_ptr` counts pointers the
                # model EMITTED; this counts names that SURVIVED into the proof — they differ when a
                # pointer renders a name the surrounding text also spells.
                "cites_base": sorted({n for n in base if n and n in src}),
                "gold_deps": list(sp.gold_deps),
                "n_gold": len(sp.gold_deps),
                "k": len(base),
                "ids": ids,
            })
    return rows


__all__ = ["CHUNK", "FAILURE_ROWS", "STRATA", "candidate_rows", "contexts_for", "load_eval_model",
           "pass1_payload", "probe_targets", "structural_row", "tree_overrides", "tree_shapes"]
