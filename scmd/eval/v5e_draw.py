"""`[S43f]`'s draws: N proofs per target from one checkpoint's EMA weights, decoded to Lean text.

THE SHAPE. One target is one assembled example, the SAME load for every draw and every arm:
`assemble(row, seed=load_seed, epoch=load_epoch)` with `load_seed = 20261004`, epoch 0. The arm moves
which constants are core tokens rather than slots (D7), and nothing else; the slot order, the
distractor draw and π are the load's. The example is collated once at the model's geometry and
replicated across the batch; `ConfidenceSampler` draws at `temperature` with a generator seeded per
TARGET (`target_seed(draw_seed, key)`), so a target's draws do not depend on which other targets
share the job or on the order they are drawn in. They DO depend on `batch` (the generator is
consumed per batch shape), which is why `batch` is part of `DrawConfig` and of every manifest: a
re-draw at another batch size is another draw, not a reproduction. Each sampled id sequence is
decoded by the view's own decoder (`V5eSource.decode`, `decode2.decode_proof`): pointers, core tokens
and `⟨self⟩` become NAMES here and only here — the model never sees one (design §7).

WHAT IS RECORDED PER DRAW: the target key, its view row and constant, the draw index, the decoded
text and its sha, or the decode error (a candidate that does not decode is a FAILURE in scoring and
is never sent to Lean), and the emitted counts (real positions, pointers, core tokens). A TREE draw
(`scmd.model.tree_sample.TreeSampler`, code-tree training) records its tree and status instead of a
text (`tree_record`): the flat branch is untouched, and a flat sampler's records are bitwise what
they were (`tests/unit/test_eval_v5e_draw_tree.py` pins them). Per JOB
(`manifest.json`): the checkpoint (run, step, epochs completed), EMA, the arm, the model tier, the
view (view_id, database_id), the population sha, the sampler, the seeds, the host and the card
(GAP-M7-008: every [S43f] draw must come from ONE host and card, and this is where that is read).

THE GPU. A pilot draw runs on node1's RTX 4090 and nowhere else. This module takes a device and
never chooses one; the CLI refuses CUDA on a host that is not node1.

THE POINTER-EMISSION STOP CLAUSE (`pointer_emission`): on held-out rows, through the run's own
objective (`MdlmObjective`, the corruption R9's in-loop monitor reads), the share of REAL proof
positions (gold neither tail nor `<eos>`) whose joint argmax is a pointer, over the share whose gold
is a pointer. A model that has stopped citing premises reads near 0; `[S43f]` stops the arms below
`pointer_emission_ratio_epoch16_min` = 0.5 at the epoch-16 checkpoint.
"""
from __future__ import annotations

import hashlib
import json
import platform
import socket
import time
from collections import Counter
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping, Sequence

DRAW_STEPS = 32           # [S17].denoise_steps, the last pre-registered reverse-process length
DRAW_TEMPERATURE = 0.7    # `EvalProtocol`'s default; n = 64 at temperature 0 would be one draw
LOAD_SEED = 20261004      # the eval load: one assembly per target, the same for every arm
LOAD_EPOCH = 0
FORMAT = "scmd-v5e-draws/1"


class DrawError(ValueError):
    pass


@dataclass(frozen=True)
class DrawConfig:
    n: int = 64
    steps: int = DRAW_STEPS
    temperature: float = DRAW_TEMPERATURE
    batch: int = 64
    draw_seed: int = 1
    load_seed: int = LOAD_SEED
    load_epoch: int = LOAD_EPOCH
    #: X-063: `"off"` (every [S43f] draw) or `"l1"`, the view decoder's hole grammar as a sampler
    #: constraint (`scmd.model.syntax`). Recorded in `as_dict` only when not `"off"`, so an off
    #: job's manifest is the shape every existing [S43f] manifest has.
    syntax: str = "off"
    #: X-064: on CUDA out-of-memory, re-draw the WHOLE target at half the batch (fresh generator,
    #: same seed), down to 1; the batch a target was drawn at is recorded per draw (`batch`).
    #: Deterministic per (target, card): the encoder's memory is a function of the example's shape
    #: (K, Lp) and the batch. Off (every [S43f] draw) keeps the manifest shape and the records.
    oom_halve: bool = False
    #: Stage B (M4, STAGE-B-SCOPE §2.5): each flat draw also records its canvas's structure
    #: (`id_fields`): `ids` (the canvas cut after its first `<eos>`), `n_pad_interior` (on `ids`),
    #: the batch's `steps_taken`, and — only when an `<eos>` exists — `first_eos`, `n_eos`,
    #: `content_after_eos` and `eos_step`. Off (every earlier draw), a record is exactly what it was.
    record_ids: bool = False
    #: Stage B G-B2 (STAGE-B-SCOPE §3): the PROOF CANVAS the sampler draws on (it reads its length
    #: off `batch["proof"]`). Every earlier draw is on the model's full `Ly`, deliberately, so the
    #: gold's length is never leaked (`V5eSource._bucket(keep_proof=True)`). `canvas_ly` (0 = the
    #: model's Ly) fixes it; `canvas_policy` chooses it per draw instead (`canvas_of`): `"oracle"`
    #: is the gold's training bucket — a diagnostic upper bound that LEAKS the length — and
    #: `"mix"` a fixed schedule over `CANVAS_MIX`. Under a one-take-per-step sampler a policy
    #: canvas runs each batch at `steps = its canvas` (`_sampler_at`). Both recorded only when set.
    canvas_ly: int = 0
    canvas_policy: str = "fixed"
    #: Stage B V-B1: the assembler's distractor draw for this job (`presentation.DISTRACTOR_DRAWS`:
    #: `U`, `H_match`, `H_top`, or the eval-side `share`); None is the view's own draw (`F`), every
    #: earlier job. The text controls are assembled the same way (`_assemble`).
    distractor_draw: str | None = None
    #: Stage B V-B2: the presented slot count by plan surgery (`presentation.cap_plan` /
    #: `fill_plan`): `k_cap` keeps all gold, then distractors, then context, up to N; `k_fill` adds
    #: F-draws up to N. 0 is off (every earlier job); at most one of them.
    k_cap: int = 0
    k_fill: int = 0
    #: Stage B V-B3: how a slot longer than `Lp` is cut (`presentation.SLOT_CUTS`): `prefix` is
    #: `collate_v5e`'s cut (every earlier job); `whole_segment` keeps whole segments up to `Lp`;
    #: `own_only` keeps the own statement (`presentation.recut`).
    slot_cut: str = "prefix"

    def __post_init__(self) -> None:
        from scmd.model.syntax import MODES
        if self.syntax not in MODES:
            raise DrawError(f"syntax must be one of {MODES}, got {self.syntax!r}")
        if int(self.canvas_ly) < 0:
            raise DrawError(f"canvas_ly must be >= 0 (0 = the model's Ly), got {self.canvas_ly}")
        if self.canvas_policy not in CANVAS_POLICIES:
            raise DrawError(f"canvas_policy must be one of {CANVAS_POLICIES}, got {self.canvas_policy!r}")
        if self.canvas_ly and self.canvas_policy != "fixed":
            raise DrawError(f"canvas_ly = {self.canvas_ly} with canvas_policy {self.canvas_policy!r}: "
                            "a policy chooses the canvas per draw, so a fixed one is refused beside it")
        if int(self.k_cap) < 0 or int(self.k_fill) < 0:
            raise DrawError(f"k_cap / k_fill must be >= 0 (0 = off), got {self.k_cap} / {self.k_fill}")
        if self.k_cap and self.k_fill:
            raise DrawError(f"k_cap = {self.k_cap} with k_fill = {self.k_fill}: one surgery at a time")
        from scmd.eval.presentation import DISTRACTOR_DRAWS, SLOT_CUTS
        if self.slot_cut not in SLOT_CUTS:
            raise DrawError(f"slot_cut must be one of {SLOT_CUTS}, got {self.slot_cut!r}")
        if self.distractor_draw is not None and self.distractor_draw not in DISTRACTOR_DRAWS:
            raise DrawError(f"distractor_draw must be one of {DISTRACTOR_DRAWS} (None = the view's own "
                            f"draw), got {self.distractor_draw!r}")

    def as_dict(self) -> dict[str, Any]:
        """The manifest's `draw` block. Every knob added after [S43f] is recorded only when it is
        not its default, so a job drawn without it has the manifest every earlier job has."""
        d = asdict(self)
        if d["syntax"] == "off":
            del d["syntax"]
        for k, off in _OFF.items():
            if d[k] == off:
                del d[k]
        return d


#: `DrawConfig` fields that appear in `as_dict` only when set (their off values).
_OFF: dict[str, Any] = {"oom_halve": False, "record_ids": False, "canvas_ly": 0,
                        "canvas_policy": "fixed", "distractor_draw": None, "k_cap": 0, "k_fill": 0,
                        "slot_cut": "prefix"}

#: G-B2's canvas policies (`DrawConfig.canvas_policy`).
CANVAS_POLICIES = ("fixed", "oracle", "mix")
#: `"mix"`'s schedule: draw `j` of `n` takes `CANVAS_MIX[j * len(CANVAS_MIX) // n]` (contiguous
#: blocks, each clipped to the model's Ly), the same for every target.
CANVAS_MIX = (32, 64, 128, 512)
#: the smallest training bucket of the proof canvas (`V5eSource._bucket`'s `_pow2(…, 16, Ly)`)
CANVAS_MIN = 16


def _pow2(n: int, lo: int, hi: int) -> int:
    """`V5eSource._pow2`: the smallest `lo · 2^k >= n`, capped at `hi` — the training bucket rule."""
    w = lo
    while w < n:
        w *= 2
    return min(w, hi)


def canvas_of(cfg: DrawConfig, a: Any, j: int, ly: int) -> int | None:
    """Draw `j`'s proof canvas, or None for the model's full `ly` (every draw before Stage B).
    `fixed`: `canvas_ly` (None when 0). `oracle`: the gold's training bucket,
    `pow2(min(len(gold) + 1, Ly))` in `[CANVAS_MIN, Ly]` — `V5eSource._bucket`'s rule with the one
    position it keeps for `<eos>`; it LEAKS the length and is a diagnostic upper bound, never an
    arm to promote. `mix`: `CANVAS_MIX`'s block for `j` (`n = cfg.n`), clipped to `ly`."""
    if cfg.canvas_policy == "oracle":
        return _pow2(min(len(a.proof) + 1, int(ly)), CANVAS_MIN, int(ly))
    if cfg.canvas_policy == "mix":
        return min(int(CANVAS_MIX[int(j) * len(CANVAS_MIX) // int(cfg.n)]), int(ly))
    return int(cfg.canvas_ly) or None


def _sampler_at(sampler: Any, canvas: int | None, cfg: DrawConfig, cache: dict) -> Any:
    """The sampler a batch on `canvas` draws with. Under a policy canvas (`oracle`/`mix`) and a
    one-take-per-step `ConfidenceSampler` (l1seq), the step budget is the canvas — l1seq's
    `steps == Ly` rule, per canvas (the CLI requires `--steps` to name the model's Ly, the largest);
    every other sampler, and every fixed canvas, is drawn as given."""
    if cfg.canvas_policy == "fixed" or canvas is None:
        return sampler
    from scmd.model.sample import ConfidenceSampler

    sc = getattr(sampler, "cfg", None)
    if not isinstance(sampler, ConfidenceSampler) or int(getattr(sc, "max_take_per_step", 0)) != 1:
        return sampler
    if canvas not in cache:
        cache[canvas] = ConfidenceSampler(replace(sc, steps=int(canvas)), policy=sampler.policy)
    return cache[canvas]


def id_fields(ids: Sequence[int], resolved_at: Sequence[int], steps_taken: int, *,
              v_out: int) -> dict[str, Any]:
    """`DrawConfig.record_ids`'s fields for one canvas, by `scmd.eval.smoke.structural_row`'s
    definitions (one definition for the smoke dump and the draw record).

    `ids` is the canvas cut after its first `<eos>` (inclusive), or the whole canvas when there is
    none — the region every consumer decodes. `n_pad_interior` (`<pad>` strictly inside the live
    region: what the decoder deletes without trace, a splice) is counted ON `ids`, so it is
    recomputable from the record and a position right of the first `<eos>` never counts: no
    consumer reads one, and under `compact` a done row's positions there are committed from a
    constant stand-in rather than the model (and under early exit, pad-filled without a model call;
    `SamplerConfig.early_exit` / `compact`). Present only when the canvas holds an `<eos>`:
    `first_eos`, `n_eos` and `content_after_eos` — by definition read on the FULL canvas, right of
    the first `<eos>`, so a MODEL quantity only for a draw run without `compact` — and `eos_step`,
    the step the first `<eos>` was committed at (`Sampled.resolved_at`). `steps_taken` is the
    batch's."""
    from scmd.eval.smoke import structural_row

    ids = [int(x) for x in ids]
    row = structural_row(ids, vocab_size=int(v_out))
    out: dict[str, Any] = {"steps_taken": int(steps_taken)}
    if "first_eos" in row:
        f = int(row["first_eos"])
        out.update(first_eos=f, n_eos=int(row["n_eos"]),
                   content_after_eos=int(row["content_after_eos"]), eos_step=int(resolved_at[f]))
        ids = ids[:f + 1]
        row = structural_row(ids, vocab_size=int(v_out))
    out["n_pad_interior"] = int(row["n_pad_interior"])
    out["ids"] = ids
    return out


def view_grammar(tok: Any, layout: Any, slot_consts: Sequence[int], core: Sequence[Any]) -> Any:
    """X-063: `scmd.model.syntax.ViewGrammar` for one assembled example — every output id's class
    as `decode2.decode_proof` reads it, through `scmd.tok.cst.decode.ids_to_symbols`:
      * `<pad>` transparent (dropped), `<eos>` the end, `<mask>` and every other special BAD;
      * `⟨self⟩`, a local's row (key class `LOCAL`), a core id whose constant the arm has, and a
        pointer to one of the example's REAL slots are NAMES; any other core or pointer id is BAD
        (`decode_proof.named` raises on it);
      * every other id in `[0, V)` is a TEMPLATE whose arity is its merge view's count of `P`.
    A tokenizer without a merge view (the stand-in) has no holes: its non-special ids are arity 0."""
    from scmd.common.schemas import EOS_ID, PAD_ID
    from scmd.model.syntax import BAD, EOS, NAME, TEMPLATE, TRANSPARENT, ViewGrammar

    V, v_out = int(layout.vocab_size), int(layout.v_out)
    n = v_out + len(slot_consts)
    kind = [BAD] * n
    arity = [0] * n
    self_id = getattr(tok, "self_id", None)
    alpha = getattr(tok, "alphabet", None)
    view = getattr(tok, "token_view", None)
    n_special = int(alpha.n_special) if alpha is not None else 8
    if alpha is not None:
        from scmd.tok.cst.encode import NAME_CHAR
        from scmd.tok.cst.symbols import LOCAL
    for x in range(V):
        if x < n_special:
            kind[x] = TRANSPARENT if x == PAD_ID else EOS if x == EOS_ID else BAD
        elif x == self_id:
            kind[x] = NAME
        elif alpha is not None and x < len(alpha) and alpha.keys[x][0] == LOCAL:
            kind[x] = NAME
        else:
            kind[x] = TEMPLATE
            arity[x] = view[x].count(NAME_CHAR) if view is not None else 0
    for j in range(v_out - V):
        kind[V + j] = NAME if j < len(core) and core[j] is not None else BAD
    for j in range(len(slot_consts)):
        kind[v_out + j] = NAME
    return ViewGrammar.of(kind, arity)


def target_seed(draw_seed: int, key: str) -> int:
    h = hashlib.blake2b(f"{int(draw_seed)}\0{key}".encode("utf-8"), digest_size=8).digest()
    return int.from_bytes(h, "big") & ((1 << 63) - 1)


def proof_sha(text: str) -> str:
    from scmd.lean.v5e_verify import proof_sha as _ps
    return _ps(text)


def view_tokenizer(shard: Any) -> tuple[Any, str]:
    """The tokenizer the view was encoded with, and where it was found:
    `scmd.data.tree.leafcat.view_tokenizer` (D27: the ONE resolver training's `TreeSource` also
    calls), its refusal re-raised as `DrawError`. The manifest names the artifact by ABSOLUTE path
    (a build's worktree, which may be gone); when that path is missing, this repo's cst2k card is
    used IF its re-derived `tokenizer_id` is the one the view was encoded with, refused otherwise."""
    from scmd.data.tree.leafcat import LeafCatError
    from scmd.data.tree.leafcat import view_tokenizer as _view_tokenizer

    try:
        return _view_tokenizer(shard)
    except LeafCatError as exc:
        raise DrawError(str(exc)) from exc


# ══ the population on a source ═══════════════════════════════════════════════════════════════════
def rows_for(shard: Any, splits_doc: Mapping[str, Any], keys: Sequence[str]) -> list[tuple[str, int]]:
    """`(key, view row)` for each population key, in the given order. REFUSES a key the view does
    not have and a row train-side in every split (a target the arms trained on)."""
    consts = shard.consts
    names = [str(consts[int(c)]["name"]) for c in shard.const.tolist()]
    dup = Counter(names)
    index: dict[str, int] = {}
    for i, (c, nm) in enumerate(zip(shard.const.tolist(), names)):
        key = nm if dup[nm] == 1 else f"{nm}@{consts[int(c)]['module']}"
        index[key] = i
    side = splits_doc["assignment_by_id"]
    out, missing, trained = [], [], []
    for k in keys:
        if k not in index:
            missing.append(k)
            continue
        i = index[k]
        if all(v == "train" for v in side[str(int(shard.const[i]))].values()):
            trained.append(k)
        out.append((k, i))
    if missing:
        raise DrawError(f"{len(missing)} population keys are not rows of this view, e.g. {missing[:3]}: "
                        "the population was drawn on another view")
    if trained:
        raise DrawError(f"{len(trained)} population keys are TRAIN-side in every split of this view, "
                        f"e.g. {trained[:3]}: scoring them would score the training set")
    return out


# ══ the draws ════════════════════════════════════════════════════════════════════════════════════
def _batch_on(src: Any, a: Any, b: int, device: str, canvas: int | None = None) -> dict[str, Any]:
    # `sampling=True`: the proof canvas stays at the model's full `Ly` under length bucketing, so
    # the draw's canvas never carries the gold proof's length (`V5eSource._bucket`).
    out = src.collate([a] * b, sampling=True)
    if canvas is not None:
        # G-B2: the sampler reads its canvas off `proof`; only padding is cut (a sampling batch's
        # proof is all `<pad>` with the mask off, the gold withheld), and the spans with it
        ly = int(out["proof"].shape[1])
        if not 1 <= int(canvas) <= ly:
            raise DrawError(f"canvas {canvas} is outside [1, {ly}] (the collated proof canvas)")
        out = dict(out)
        out["proof"], out["proof_mask"] = out["proof"][:, :canvas], out["proof_mask"][:, :canvas]
        out["spans"] = [[(s_, e) for s_, e in sp if e <= canvas] for sp in out["spans"]]
    return src.device_batch(out, device)


def bare_resolvers(layer: Any) -> Callable[[int], Any]:
    """`const -> decode2.bare_resolver` for that constant's declaration scope, built as the view's
    gold oracle builds it (`oracle2.row_namespaces` over the database's text row): a name the
    decoder would write `_root_.N` is written `N` when `N` resolves to itself there. Without it a
    model proof that cites, say, `rfl` decodes to `intro _root_.rfl` and fails for the decoder's
    sake (view a45193d). Cached per constant; `None` for a constant with no `ok` text row."""
    from scmd.data.view.decode2 import bare_resolver
    from scmd.data.view.oracle2 import row_namespaces

    rows: dict[int, Any] = {}
    names: dict[str, int] | None = None
    cache: dict[int, Any] = {}

    def of(c: int) -> Any:
        nonlocal names
        c = int(c)
        if c not in cache:
            if not rows:
                rows.update({int(t["c"]): t for t in layer.db.text_rows() if t["status"] == "ok"})
            if names is None:
                names = layer.by_display()
            t = rows.get(c)
            cache[c] = None if t is None else bare_resolver(names.__contains__,
                                                            row_namespaces(layer, t))
        return cache[c]
    return of


def _assemble(src: Any, row: int, cfg: DrawConfig) -> tuple[Any, dict[str, Any] | None]:
    """The example a draw (or a text control) of `row` sees, and the presentation `info` its records
    carry (None with no presentation knob set: the call every earlier draw made, unchanged)."""
    from scmd.eval import presentation

    if not presentation.is_on(cfg):
        return src.asm.assemble(int(row), seed=cfg.load_seed, epoch=cfg.load_epoch), None
    return presentation.assemble(src, row, cfg)


def draw_target(model: Any, src: Any, key: str, row: int, cfg: DrawConfig, *, sampler: Any,
                tok: Any, name_parts: Callable[[int], tuple], device: str,
                bare_of: Callable[[int], Any] | None = None) -> list[dict[str, Any]]:
    """`cfg.n` draws for one target, each a record (see the module docstring)."""
    import torch

    from scmd.common.schemas import PAD_ID
    from scmd.tok.render import split_at_eos

    a, pinfo = _assemble(src, row, cfg)
    bare = bare_of(a.const_id) if bare_of else None
    lay = src.layout
    extra: dict[str, Any] = {}
    if cfg.syntax == "l1" or getattr(sampler, "leaf_cats", None) is not None:
        # the flat l1 constraint, or a render-safe TreeSampler's escape grammar (the same table)
        extra["grammar"] = view_grammar(tok, lay, a.slot_consts, src.asm.arm.core).to(device)
    if cfg.oom_halve:
        bsz = int(cfg.batch)
        while True:
            try:
                recs = draw_target(model, src, key, row, replace(cfg, batch=bsz, oom_halve=False),
                                   sampler=sampler, tok=tok, name_parts=name_parts, device=device,
                                   bare_of=bare_of)
                break
            except torch.OutOfMemoryError:
                if bsz <= 1:
                    raise
                torch.cuda.empty_cache()
                bsz //= 2
        for r in recs:
            r["batch"] = bsz
        return recs
    gen = torch.Generator(device=torch.device(device))
    gen.manual_seed(target_seed(cfg.draw_seed, key))
    recs: list[dict[str, Any]] = []
    # G-B2: each draw's canvas (None = the model's Ly, every earlier draw); a batch never spans
    # two canvases, so under `mix` the batches break where the schedule moves
    ly = int(src.cfg.ly) if cfg.canvas_policy != "fixed" else 0
    canv = [canvas_of(cfg, a, jj, ly) for jj in range(cfg.n)]
    smp_cache: dict = {}
    j = 0
    while j < cfg.n:
        b = min(cfg.batch, cfg.n - j)
        cv = canv[j]
        if cfg.canvas_policy == "mix":
            b = next((k - j for k in range(j + 1, j + b) if canv[k] != cv), b)
        batch = _batch_on(src, a, b, device) if cv is None else _batch_on(src, a, b, device, cv)
        smp = _sampler_at(sampler, cv, cfg, smp_cache)
        # Code-tree training: a `TreeSampler` draws row i from (target seed, draw index j + i) —
        # its counter-based RNG (D19) — so the draw index rides along. The flat call is untouched.
        call = ({**extra, "draw_index": list(range(j, j + b))} if getattr(sampler, "is_tree", False)
                else extra)
        with torch.no_grad():
            res = smp.sample(model, batch, generator=gen, **call)
        if getattr(res, "trees", None) is not None:
            for tr in res.trees:
                recs.append(tree_record(tr, key=key, row=row, c=a.const_id, draw=j, layout=lay,
                                        slot_consts=a.slot_consts, core=src.asm.arm.core,
                                        load=(cfg.load_seed, cfg.load_epoch)))
                j += 1
            continue
        resolved = res.resolved_at.tolist() if cfg.record_ids else None
        for bi, ids in enumerate(res.y.tolist()):
            real = [x for x in split_at_eos(ids) if x != PAD_ID]
            rec = {"target": key, "row": int(row), "c": int(a.const_id), "draw": j,
                   "n_real": len(real), "n_ptr": sum(1 for x in real if x >= lay.v_out),
                   "n_core": sum(1 for x in real if lay.vocab_size <= x < lay.v_out),
                   "text": None, "proof_sha": None, "decode_error": None}
            if resolved is not None:
                rec.update(id_fields(ids, resolved[bi], res.steps_taken, v_out=lay.v_out))
            if cfg.canvas_policy != "fixed":
                rec["canvas"] = int(cv)
            if pinfo is not None:
                rec.update(pinfo)
            try:
                d = src.decode(ids, a, tok=tok, name_parts=name_parts, bare=bare)
                rec["text"] = d.text
                rec["proof_sha"] = proof_sha(d.text)
            except Exception as e:  # noqa: BLE001 — an undecodable draw is a failure, recorded
                rec["decode_error"] = f"{type(e).__name__}: {str(e)[:200]}"
            recs.append(rec)
            j += 1
    return recs


# ══ A6: the dynamic-vocabulary draw (X-083, WP-E3) ═══════════════════════════════════════════════
def dv_entity_ids(tok: Any) -> list[int]:
    """The A6 tokenizer's ENTITY PLACEHOLDER ids (`cst2k_v6dv`: a local is one of its kind rows; key
    class `LOCAL`) — static ids that are BAD at a proof position, since an A6 entity is a declaration
    pointer or an ALLOCATE column, never a static row (`dv_sample.dv_grammar(entity_ids=)`). Empty for
    a tokenizer without an alphabet (the stand-in)."""
    alpha = getattr(tok, "alphabet", None)
    if alpha is None:
        return []
    from scmd.tok.cst.symbols import LOCAL
    return [x for x in range(int(alpha.n_special), len(alpha)) if alpha.keys[x][0] == LOCAL]


def dv_static_grammar(tok: Any, v_out: int) -> Any:
    """The l1 grammar over A6's static columns `[0, V_out)` (`view_grammar` with no slot and no core:
    A6's V_out is V_tok, R5), which `DvSampler` maps onto the joint columns (`dv_grammar`)."""
    from types import SimpleNamespace
    return view_grammar(tok, SimpleNamespace(vocab_size=int(v_out), v_out=int(v_out)), [], [])


def dv_stmt_names(example: Any, links: Sequence[Sequence[int]],
                  names_by_binder: Mapping[int, str]) -> dict[int, str]:
    """D-id -> the STATEMENT binder's name in the header (R1: the release's served text names), for
    `decode2.decode_proof_dv(stmt_names=)`. `links` are the target's binder links as the view stores
    them (`[first, last, binder_idx, is_binder]` over the target stream — `stmt_links` for a print
    target, `stmt_term_links` for a term one); `names_by_binder` the database row's `stmt_locals`
    (`binder_idx -> name`). A binder whose name the row does not carry (a term target's inner
    binder) is left to the decoder's fresh name."""
    t0 = next((p for p, r in enumerate(example.rank) if r == 1), len(example.rank))
    t1 = next((p for p, r in enumerate(example.rank) if r == 2), len(example.rank))
    out: dict[int, str] = {}
    for first, _last, idx, isb in links:
        p = t0 + int(first)
        if not isb or not t0 <= p < t1 or int(idx) not in names_by_binder:
            continue
        d = int(example.dyn[p])
        if d >= 0 and example.is_decl[p]:
            out[d] = str(names_by_binder[int(idx)])
    return out


def dv_stmt_names_of(layer: Any, shard: Any) -> Callable[[int, Any], dict[int, str]]:
    """`(row, example) -> dv_stmt_names(...)` from the database's text row (`stmt_locals`) and the
    view's own target links; `{}` when the release carries no `stmt_locals` for the row."""
    def of(row: int, example: Any) -> dict[int, str]:
        t = layer.db.row_text(int(shard.row[int(row)]))
        names = {int(x[2]): str(x[3]) for x in (t.get("stmt_locals") or ()) if len(x) >= 5 and x[4]}
        if not names:
            return {}
        fam = int(shard.family[int(row)])
        key = "stmt_term_links" if fam == 1 else "stmt_links"
        try:
            links = shard.ex_links(key, int(row)).tolist()
        except Exception:  # noqa: BLE001 - a view without the array has no links to read
            return {}
        return dv_stmt_names(example, links, names)
    return of


def dv_text(cols: Sequence[int], ex: Any, layout: Any, *, tok: Any, c: int,
            name_parts: Callable[[int], tuple], stmt_names: Mapping[int, str] | None,
            bare: Any = None) -> Any:
    """One A6 canvas (joint columns) -> `decode2.DecodedDv`, numbering derived after decoding."""
    from scmd.data.view.decode2 import decode_proof_dv

    return decode_proof_dv(list(cols), example=ex, v_out=int(layout.v_out), k=int(layout.k),
                           lt=int(layout.lt), tok=tok, name_parts=name_parts, target=int(c),
                           stmt_names=stmt_names, bare=bare)


def _dv_example(src: Any, row: int, cfg: DrawConfig) -> Any:
    return src.example(int(row), seed=cfg.load_seed, epoch=cfg.load_epoch)


def draw_target_dv(model: Any, src: Any, key: str, row: int, cfg: DrawConfig, *, sampler: Any,
                   tok: Any, name_parts: Callable[[int], tuple], device: str,
                   bare_of: Callable[[int], Any] | None = None,
                   stmt_names_of: Callable[[int, Any], Mapping[int, str]] | None = None
                   ) -> list[dict[str, Any]]:
    """`cfg.n` A6 draws for one target (`draw_target`'s record shape, plus `n_alloc`): the target's
    example at the eval load (`DvSource.example(row, seed=load_seed, epoch=load_epoch)`), replicated
    across the batch, drawn by `DvSampler` on the model's full `Ly` canvas, each canvas decoded by
    `decode2.decode_proof_dv` (pointers -> names, ALLOCATE -> fresh canonical names, statement binders
    -> the header's names). A target the producer REFUSES at that load cannot be drawn: each of its
    `n` records is a decode FAILURE (`dv_refused: …`), never a dropped draw."""
    import torch

    from scmd.common.schemas import PAD_ID
    from scmd.model.dv import DvLayout
    from scmd.tok.render import split_at_eos

    c = int(src.shard.const[int(row)])
    ex = _dv_example(src, row, cfg)
    if getattr(ex, "refused", False):
        why = "dv_refused: " + ",".join(ex.reasons)
        return [{"target": key, "row": int(row), "c": c, "draw": j, "n_real": 0, "n_ptr": 0,
                 "n_core": 0, "n_alloc": 0, "text": None, "proof_sha": None, "decode_error": why}
                for j in range(cfg.n)]
    bare = bare_of(c) if bare_of else None
    names = dict(stmt_names_of(int(row), ex)) if stmt_names_of else None
    extra: dict[str, Any] = {}
    if cfg.syntax == "l1":
        extra = {"grammar": dv_static_grammar(tok, int(src.cfg.v_out)),
                 "entity_ids": dv_entity_ids(tok)}
    gen = torch.Generator(device=torch.device(device))
    gen.manual_seed(target_seed(cfg.draw_seed, key))
    recs: list[dict[str, Any]] = []
    j = 0
    while j < cfg.n:
        b = min(cfg.batch, cfg.n - j)
        batch = src.device_batch(src.collate([ex] * b, sampling=True), device)
        lay = DvLayout(*batch["dv_layout"])
        with torch.no_grad():
            res = sampler.sample(model, batch, generator=gen, **extra)
        for cols in res.y.tolist():
            real = [x for x in split_at_eos(cols) if x != PAD_ID]
            rec = {"target": key, "row": int(row), "c": c, "draw": j, "n_real": len(real),
                   "n_ptr": sum(1 for x in real if lay.entry_base <= x < lay.alloc_base),
                   "n_core": 0, "n_alloc": sum(1 for x in real if x >= lay.alloc_base),
                   "text": None, "proof_sha": None, "decode_error": None}
            try:
                d = dv_text(cols, ex, lay, tok=tok, c=c, name_parts=name_parts, stmt_names=names,
                            bare=bare)
                rec["text"] = d.text
                rec["proof_sha"] = proof_sha(d.text)
            except Exception as e:  # noqa: BLE001 — an undecodable draw is a failure, recorded
                rec["decode_error"] = f"{type(e).__name__}: {str(e)[:200]}"
            recs.append(rec)
            j += 1
    return recs


def gold_text_dv(src: Any, row: int, cfg: DrawConfig, *, tok: Any, name_parts: Callable[[int], tuple],
                 bare_of: Callable[[int], Any] | None = None,
                 stmt_names_of: Callable[[int, Any], Mapping[int, str]] | None = None) -> str:
    """The row's GOLD proof at the eval load, decoded exactly as an A6 draw is (the positive
    control): the example's own joint columns (`collate_dv`'s `proof`), through `dv_text`."""
    from scmd.model.dv import DvLayout

    ex = _dv_example(src, row, cfg)
    if getattr(ex, "refused", False):
        raise DrawError("dv_refused: " + ",".join(ex.reasons))
    c = int(src.shard.const[int(row)])
    b = src.collate([ex], sampling=True)
    return dv_text(b["proof"][0].tolist(), ex, DvLayout(*b["dv_layout"]), tok=tok, c=c,
                   name_parts=name_parts,
                   stmt_names=dict(stmt_names_of(int(row), ex)) if stmt_names_of else None,
                   bare=bare_of(c) if bare_of else None).text


def corrupted_gold_dv(src: Any, row: int, cfg: DrawConfig, k: int, *, tok: Any,
                      name_parts: Callable[[int], tuple], bare_of: Callable[[int], Any] | None = None,
                      stmt_names_of: Callable[[int, Any], Mapping[int, str]] | None = None) -> list[str]:
    """`corrupted_gold`'s negative control under A6: every ENTRY pointer the gold proof writes is
    moved to another of the example's NON-STUB entries (a stub has no statement: moving onto one
    changes nothing the model could have read), seeded as `corrupted_gold`. `[]` when the gold
    points at no entry or the example shows fewer than two statement entries (no near miss)."""
    import random

    from scmd.model.dv import DvLayout

    ex = _dv_example(src, row, cfg)
    if getattr(ex, "refused", False):
        raise DrawError("dv_refused: " + ",".join(ex.reasons))
    c = int(src.shard.const[int(row)])
    b = src.collate([ex], sampling=True)
    lay = DvLayout(*b["dv_layout"])
    gold = b["proof"][0].tolist()
    real = [j for j, e in enumerate(ex.entries) if not e.stub]
    if len(real) < 2 or not any(lay.entry_base + j in gold for j in real):
        return []
    names = dict(stmt_names_of(int(row), ex)) if stmt_names_of else None
    bare = bare_of(c) if bare_of else None
    out = []
    for v in range(int(k)):
        rng = random.Random(target_seed(cfg.draw_seed, f"corrupt:{row}:{v}"))
        cols = list(gold)
        for i, x in enumerate(cols):
            j = x - lay.entry_base
            if j in real:
                cols[i] = lay.entry_base + rng.choice([s for s in real if s != j])
        out.append(dv_text(cols, ex, lay, tok=tok, c=c, name_parts=name_parts, stmt_names=names,
                           bare=bare).text)
    return out


def tree_record(tr: Mapping[str, Any], *, key: str, row: int, c: int, draw: int,
                layout: Any, slot_consts: Sequence[int] | None = None,
                core: Sequence[Any] | None = None,
                load: tuple[int, int] | None = None) -> dict[str, Any]:
    """One TREE draw's record (`scmd.model.tree_sample.TreeSampled.trees[i]`;
    proposal-sampler-eval §1 "Plug-in"). Nothing is decoded here: a tree becomes Lean text through
    the renderer and `tree_print` (D20), a later pass, so `text` and `proof_sha` are null and the
    tree itself, with its sha, is the candidate. `n_real` is the node count; `n_ptr` / `n_core` count
    the leaves on a pointer / core row, as the flat record counts positions. A draw that did not
    finish (`step_cap`, or a bug status) carries its status as `decode_error` — a FAILURE in scoring,
    exactly as an undecodable flat draw is. `tree_steps` is the decoder calls the draw took.

    SELF-SUFFICIENT FOR NAMING (stage-2 review): the record carries what `tree_names` needs to name
    every constant leaf without re-assembling the example — `slot_consts` (pointer `V_out + j`'s
    constant), `core_consts` (the constant of every core row the tree USES, `{str(id): const}`; the
    full core map is the arm's, `core_sha256` in the manifest) and `load` (`[load_seed, load_epoch]`,
    the assembly the draw was made at). A re-assembly at another epoch draws other slots; with these
    on the record, the printer never has to guess (`tree_names` checks a re-assembly against them)."""
    from scmd.model.tree_sample import tree_sha

    t = tr["tree"]
    leaves = [x for x, kd in zip(t["leaf_val"], t["leaf_kind"]) if kd]
    status = str(tr["status"])
    naming: dict[str, Any] = {}
    if slot_consts is not None:
        V, v_out = int(layout.vocab_size), int(layout.v_out)
        from scmd.data.tree.types import LEAF_CONST
        used = sorted({int(x) for x, kd in zip(t["leaf_val"], t["leaf_kind"])
                       if kd == LEAF_CONST and V <= x < v_out})
        naming = {"slot_consts": [int(x) for x in slot_consts],
                  "core_consts": {str(x): (None if core is None or core[x - V] is None
                                           else int(core[x - V])) for x in used},
                  "load": None if load is None else [int(load[0]), int(load[1])]}
    return {**naming, "target": key, "row": int(row), "c": int(c), "draw": int(draw),
            "n_real": int(tr["n_nodes"]),
            "n_ptr": sum(1 for x in leaves if x >= layout.v_out),
            "n_core": sum(1 for x in leaves if layout.vocab_size <= x < layout.v_out),
            "tree_status": status, "tree_sha": tree_sha(t),
            "tree": {k: [int(x) for x in v] for k, v in t.items()},
            "tree_steps": int(tr["n_steps"]), "text": None, "proof_sha": None,
            "decode_error": None if status == "ok" else status}


def tree_names(rec: Mapping[str, Any], *, layout: Any, self_id: int,
               name_parts: Callable[[int], tuple], bare: Callable[[str], bool] | None = None,
               manifest: Mapping[str, Any] | None = None, reassembled: Any = None) -> Any:
    """The `render.NameResolver` of one TREE draw record, from the RECORD (`tree_record`'s
    `slot_consts` / `core_consts` / `load`), never from a fresh assembly. REFUSES (`DrawError`):
    a record without them (written before the record carried them: re-draw it); a record whose
    `load` disagrees with the job manifest's `draw.load_seed` / `load_epoch`; and, when the caller
    re-assembled the example (`reassembled`, an `assemble2` example), one whose constant or slots
    differ from the record's — the wrong-epoch re-assembly the stage-2 review found possible."""
    from scmd.data.tree.render import NameResolver

    missing = [k for k in ("slot_consts", "core_consts", "load") if k not in rec]
    if missing:
        raise DrawError(f"tree draw {rec.get('target')!r}#{rec.get('draw')}: the record has no "
                        f"{missing}; it cannot name its pointers on its own (re-draw it)")
    if manifest is not None and rec.get("load") is not None:
        d = manifest.get("draw") or {}
        want = [int(d.get("load_seed", -1)), int(d.get("load_epoch", -1))]
        if [int(x) for x in rec["load"]] != want:
            raise DrawError(f"tree draw {rec.get('target')!r}#{rec.get('draw')}: drawn at load "
                            f"{rec['load']}, the manifest says {want}")
    if reassembled is not None:
        got = (int(reassembled.const_id), [int(x) for x in reassembled.slot_consts])
        if got != (int(rec["c"]), [int(x) for x in rec["slot_consts"]]):
            raise DrawError(f"tree draw {rec.get('target')!r}#{rec.get('draw')}: re-assembled "
                            f"constant/slots {got[0]}/{got[1][:4]}… differ from the record's "
                            f"{rec['c']}/{list(rec['slot_consts'])[:4]}… (another load or epoch)")
    V, v_out = int(layout.vocab_size), int(layout.v_out)
    core: list[int | None] = [None] * (v_out - V)
    for x, cst in (rec.get("core_consts") or {}).items():
        core[int(x) - V] = None if cst is None else int(cst)
    return NameResolver(vocab_size=V, v_out=v_out, self_id=int(self_id), core=core,
                        slot_consts=[int(x) for x in rec["slot_consts"]], target=int(rec["c"]),
                        name_parts=name_parts, bare=bare)


def gold_text(src: Any, row: int, cfg: DrawConfig, *, tok: Any,
              name_parts: Callable[[int], tuple],
              bare_of: Callable[[int], Any] | None = None) -> str:
    """The row's GOLD proof at the eval load, decoded exactly as a draw is: the positive control
    (a gold proof the verifier does not accept is a fault of the decode or of the verifier).
    Assembled under the job's presentation knobs (`_assemble`), as its draws are."""
    a, _ = _assemble(src, row, cfg)
    bare = bare_of(a.const_id) if bare_of else None
    return src.decode(a.proof, a, tok=tok, name_parts=name_parts, bare=bare).text


def corrupted_gold(src: Any, row: int, cfg: DrawConfig, k: int, *, tok: Any,
                   name_parts: Callable[[int], tuple],
                   bare_of: Callable[[int], Any] | None = None) -> list[str]:
    """`k` NEAR MISSES of the row's gold proof: each pointer the gold writes is moved to another of
    the example's slots, uniformly, seeded by `(draw_seed, row, variant)`. The negative control the
    gold is the positive one for, and a realistic candidate for timing the verifier: the text is a
    Lean proof of the right shape that cites the wrong premises.

    A gold that writes NO pointer, or a row with fewer than two slots, has nothing to move: its
    "near miss" would be the gold itself, which verifies, and reads as the control failing (the
    2026-10-07 dry run's one accepted corruption, `Composition.reverse_ones`, gold `by ext1; simp`).
    Such a row returns `[]` — excluded from the negative control, never scored as a near miss."""
    import random

    a, _ = _assemble(src, row, cfg)
    bare = bare_of(a.const_id) if bare_of else None
    lay = src.layout
    k_real = len(a.slot_consts)
    if k_real < 2 or not any(lay.v_out <= x < lay.v_out + k_real for x in a.proof):
        return []
    out = []
    for v in range(int(k)):
        rng = random.Random(target_seed(cfg.draw_seed, f"corrupt:{row}:{v}"))
        ids = list(a.proof)
        for i, x in enumerate(ids):
            if lay.v_out <= x < lay.v_out + k_real and k_real > 1:
                j = x - lay.v_out
                ids[i] = lay.v_out + rng.choice([s for s in range(k_real) if s != j])
        out.append(src.decode(ids, a, tok=tok, name_parts=name_parts, bare=bare).text)
    return out


def device_identity(device: str) -> dict[str, Any]:
    """The host and card a draw ran on, as GAP-M7-008 needs it: two cards are two machines."""
    import torch

    ident = {"host": socket.gethostname(), "device": str(device), "torch": torch.__version__,
             "platform": platform.platform()}
    if str(device).startswith("cuda"):
        d = torch.device(device)
        idx = d.index if d.index is not None else torch.cuda.current_device()
        ident.update({"card": torch.cuda.get_device_name(idx), "card_index": int(idx),
                      "cuda": torch.version.cuda})
    else:
        ident.update({"card": "cpu", "card_index": None, "cuda": None})
    return ident


def draw_identity(ident: Mapping[str, Any]) -> str:
    """The one string `[S43f]`'s `draw_host` row compares across every draw of every arm."""
    return f"{ident.get('host')}|{ident.get('device')}|{ident.get('card')}"


def run_draws(model: Any, ema: Any, src: Any, targets: Sequence[tuple[str, int]], cfg: DrawConfig, *,
              sampler: Any, tok: Any, name_parts: Callable[[int], tuple], device: str,
              out: str | Path, manifest: Mapping[str, Any],
              progress: Callable[[str], None] | None = None,
              bare_of: Callable[[int], Any] | None = None,
              stmt_names_of: Callable[[int, Any], Mapping[int, str]] | None = None) -> dict[str, Any]:
    """Every target's draws under EMA weights to `out/draws.jsonl`, and `out/manifest.json`. Write-once:
    an existing `draws.jsonl` is refused (GAP-M7-005's rule for a pass@k payload)."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    f = out / "draws.jsonl"
    if f.exists():
        raise DrawError(f"{f} exists; a draw is write-once — name a new directory for a re-take")
    t0 = time.time()
    n_dec = n_real = n_ptr = 0
    #: a TREE job's per-draw statuses (`tree_record`); empty for a flat job, whose manifest is then
    #: exactly what it always was. `illegal` / `canvas_overflow` are the sampler's bug states, and a
    #: non-zero count refuses the job's reading (workload §4), so the job says it without a re-read.
    tree_statuses: Counter = Counter()
    n_dv_refused = 0
    with ema.average_parameters(model), open(f, "w", encoding="utf-8") as fh:
        for i, (key, row) in enumerate(targets):
            if getattr(src, "is_dv", False):
                # A6 (WP-E3): the source serialises the target's load; DvSampler + decode_proof_dv
                recs = draw_target_dv(model, src, key, row, cfg, sampler=sampler, tok=tok,
                                      name_parts=name_parts, device=device, bare_of=bare_of,
                                      stmt_names_of=stmt_names_of)
            else:
                recs = draw_target(model, src, key, row, cfg, sampler=sampler, tok=tok,
                                   name_parts=name_parts, device=device, bare_of=bare_of)
            n_dv_refused += bool(recs) and str(recs[0].get("decode_error") or "").startswith("dv_refused")
            for r in recs:
                fh.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")
                n_dec += r["decode_error"] is not None
                n_real += r["n_real"]
                n_ptr += r["n_ptr"]
                if "tree_status" in r:
                    tree_statuses[r["tree_status"]] += 1
            if progress:
                progress(f"  {i + 1}/{len(targets)} targets drawn ({time.time() - t0:.0f}s)")
    wall = time.time() - t0
    man = {"format": FORMAT, **dict(manifest), "draw": cfg.as_dict(), "n_targets": len(targets),
           "n_candidates": len(targets) * cfg.n, "decode_errors": n_dec,
           "emitted_pointer_share": (n_ptr / n_real) if n_real else None,
           "identity": device_identity(device), "wall_s": round(wall, 1),
           "s_per_candidate": round(wall / max(1, len(targets) * cfg.n), 4),
           "draws_sha256": hashlib.sha256(f.read_bytes()).hexdigest()}
    if tree_statuses:
        man["tree_statuses"] = dict(sorted(tree_statuses.items()))
    if getattr(src, "is_dv", False):
        # A6: targets the producer refused at the eval load (each of their draws is a failure)
        man["dv_refused_targets"] = n_dv_refused
    man["draw_identity"] = draw_identity(man["identity"])
    (out / "manifest.json").write_text(json.dumps(man, indent=1, sort_keys=True) + "\n",
                                       encoding="utf-8")
    return man


def read_draws(path: str | Path) -> Iterable[dict[str, Any]]:
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                yield json.loads(line)


# ══ the stop clause ══════════════════════════════════════════════════════════════════════════════
def _ar_scored_positions(model: Any, obj: Any, batch: Mapping[str, Any], v_out: int) -> tuple[Any, Any]:
    """`(flat logits, classes)` over the positions an `ArObjective` SCORES, teacher-forced: position
    `i` reads `[<proof>, y_0 … y_{i-1}]` of the objective's target (`with_eos` under `natural`) and
    predicts `y_i` — the same shift and the same gather as `ArObjective.terms`, so the pointer
    counted here is the one the AR loss trains. No corruption: an AR arm has no `t` and no mask."""
    import torch

    from scmd.model.objective import _gather_masked, encode_batch, position_classes

    y0 = obj.target(batch)
    scored = obj.scored(batch)
    bos = torch.full((y0.shape[0], 1), obj.bos_id, dtype=y0.dtype, device=y0.device)
    y_in = torch.cat([bos, y0[:, :-1]], dim=1)
    logits = model.decode(encode_batch(model, batch), y_in)
    flat, _gold = _gather_masked(logits, y0, scored)
    classes = position_classes(y0, batch.get("proof_mask"), v_out,
                               eos_id=obj.eos_id).reshape(-1)[scored.reshape(-1)]
    return flat, classes


def pointer_emission(model: Any, ema: Any, src: Any, rows: Sequence[int], *, seed: int = LOAD_SEED,
                     micro: int = 16, load_seed: int = LOAD_SEED, load_epoch: int = LOAD_EPOCH,
                     device: str = "cpu", ar_scoring: str = "all") -> dict[str, Any]:
    """Predicted pointer share over gold pointer share on REAL held-out proof positions (EMA).

    A bidirectional (diffusion) checkpoint is scored under `MdlmObjective(p_tac=0)`'s corruption at
    `seed`, on its masked positions. A CAUSAL checkpoint (`run.arm = "ar"`, X-074) is scored
    TEACHER-FORCED under `ArObjective(scoring=ar_scoring)` on every position it scores — the
    X-074 fix (WP-C, 2026-10-19): `score_positions` refuses a causal model, so `v5e-ptr` could not
    read an AR arm's epoch-16 stop clause at all. The two paths count the same thing (joint argmax
    over `V_out` on real positions, over gold pointers) and `rule`/`arm_path` say which ran."""
    import torch

    from scmd.model.heads import output_vocab
    from scmd.model.objective import CLASS_CONTENT, CLASS_POINTER, ArObjective, MdlmObjective

    causal = bool(getattr(model.cfg, "causal", False))
    obj = ArObjective(scoring=str(ar_scoring)) if causal else MdlmObjective(p_tac=0.0, seed=int(seed))
    v_out = int(output_vocab(model.cfg))
    pred = gold = real = 0
    with ema.average_parameters(model), torch.no_grad():
        for lo in range(0, len(rows), micro):
            batch_rows = rows[lo:lo + micro]
            assembled = [src.asm.assemble(int(r), seed=load_seed, epoch=load_epoch) for r in batch_rows]
            out = src.collate(assembled)
            b = src.device_batch(out, device)
            if causal:
                flat, classes = _ar_scored_positions(model, obj, b, v_out)
            else:
                s = obj.score_positions(model, b)
                flat, classes = s.flat, s.classes
            is_real = (classes == CLASS_CONTENT) | (classes == CLASS_POINTER)
            arg = flat.argmax(-1)
            pred += int(((arg >= v_out) & is_real).sum())
            gold += int(((classes == CLASS_POINTER) & is_real).sum())
            real += int(is_real.sum())
    pred_share = pred / real if real else None
    gold_share = gold / real if real else None
    ratio = (pred / gold) if gold else None
    rule = (f"ArObjective(scoring={ar_scoring!r}) teacher-forced, every scored position; real = gold "
            "class content or pointer; ratio = #(real with joint argmax >= V_out) / #(real with gold "
            "pointer); EMA weights" if causal else
            "MdlmObjective(p_tac=0) corruption; real = gold class content or pointer; "
            "ratio = #(masked real with joint argmax >= V_out) / #(masked real with gold "
            "pointer); EMA weights")
    return {"n_rows": len(rows), "n_real_masked": real, "n_pred_pointer": pred,
            "n_gold_pointer": gold, "pred_share": pred_share, "gold_share": gold_share,
            "ratio": ratio, "corruption_seed": int(seed), "load_seed": load_seed,
            "load_epoch": load_epoch, "v_out": v_out,
            "arm_path": "ar_teacher_forced" if causal else "mdlm_corruption",
            **({"ar_scoring": str(ar_scoring)} if causal else {}),
            "rule": rule}


__all__ = ["view_grammar", "corrupted_gold_dv", "draw_target_dv", "dv_entity_ids", "dv_static_grammar",
           "dv_stmt_names", "dv_stmt_names_of", "dv_text", "gold_text_dv", "DRAW_STEPS", "DRAW_TEMPERATURE", "DrawConfig", "DrawError", "FORMAT", "LOAD_EPOCH",
           "LOAD_SEED", "device_identity", "draw_identity", "draw_target", "gold_text",
           "pointer_emission", "proof_sha", "read_draws", "rows_for", "run_draws", "target_seed",
           "tree_names", "tree_record"]
__all__ += ["CANVAS_MIX", "CANVAS_POLICIES", "canvas_of", "id_fields"]
