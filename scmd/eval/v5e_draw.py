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
    #: WP-S1: on the flat, AR and A6 (DV) paths; an A6 record adds `ptr_consts` (`dv_id_fields`).
    record_ids: bool = False
    #: perf/draw-speed (Leo's ruling 2026-11-02: bf16 is the default for new reads, after a control):
    #: `"bf16"` runs `sampler.sample` under `torch.autocast("cuda", bfloat16)` — the encoder, the
    #: shared-memory K/V projection and every decoder step, which is 4.1-4.6x faster on an RTX 4090
    #: (hyperlolipop, pilot_v6 geometry); the sampler's own arithmetic stays fp32 (`ConfidenceSampler`
    #: upcasts the logits). A DIFFERENT SAMPLE, not a faster replication: `v5e_cli` records it in the
    #: manifest's `sampler` block so the scorer never pairs it with an fp32 arm. `"fp32"` is every
    #: earlier draw, and is recorded nowhere.
    precision: str = "fp32"

    def __post_init__(self) -> None:
        from scmd.model.syntax import MODES
        if self.syntax not in MODES:
            raise DrawError(f"syntax must be one of {MODES}, got {self.syntax!r}")
        if self.precision not in PRECISIONS:
            raise DrawError(f"precision must be one of {PRECISIONS}, got {self.precision!r}")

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
_OFF: dict[str, Any] = {"oom_halve": False, "record_ids": False, "precision": "fp32"}
#: `DrawConfig.precision`'s values.
PRECISIONS: tuple[str, ...] = ("fp32", "bf16")


def precision_context(precision: str, device: str) -> Any:
    """The autocast region a draw batch runs in: nothing for `"fp32"`; `bf16` autocast on CUDA for
    `"bf16"`, refused anywhere else (a CPU bf16 draw would be a third sampler nobody measured).
    Entered once per batch, so autocast's cast cache never outlives the EMA swap around the job."""
    import contextlib

    import torch

    if precision == "fp32":
        return contextlib.nullcontext()
    if not str(device).startswith("cuda"):
        raise DrawError(f"precision {precision!r} is a CUDA draw; device is {device!r}")
    return torch.autocast(device_type="cuda", dtype=torch.bfloat16)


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


def dv_id_fields(cols: Sequence[int], resolved_at: Sequence[int], steps_taken: int, *, ex: Any,
                 layout: Any) -> dict[str, Any]:
    """`DrawConfig.record_ids`'s fields for one A6 canvas (WP-S1, the measurement contract's M4):
    `id_fields` on the joint columns (`<eos>`, `<pad>` and `<mask>` are static ids below `V_out`, so
    the flat definitions read A6's canvas unchanged; `resolved_at` / `steps_taken` are `DvSampled`'s),
    plus `ptr_consts` — the constant each ENTRY pointer in `ids` resolves to, in canvas order: entry
    `j` (`V_out + j`) is `ex.entity_const[ex.entries[j].head_dyn]`, `None` for an index past the
    example's entries. Computed HERE because the scorer reads records and never re-serves the example,
    so it could not map an entry id to a constant. A binder pointer (target / proof block) names a
    local and an ALLOCATE a fresh declaration — neither is a premise citation, so neither is in it
    (`n_ptr` still counts binder pointers, as it always has). A stub entry is a constant too (R13:
    named, not shown); its pointer is a citation of that constant."""
    out = id_fields(cols, resolved_at, steps_taken, v_out=int(layout.v_out))
    lo, hi = int(layout.entry_base), int(layout.target_base)
    consts = [int(ex.entity_const[e.head_dyn]) for e in ex.entries]
    out["ptr_consts"] = [consts[x - lo] if x - lo < len(consts) else None
                         for x in out["ids"] if lo <= x < hi]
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
def _batch_on(src: Any, a: Any, b: int, device: str) -> dict[str, Any]:
    # `sampling=True`: the proof canvas stays at the model's full `Ly` under length bucketing, so
    # the draw's canvas never carries the gold proof's length (`V5eSource._bucket`).
    out = src.collate([a] * b, sampling=True)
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


def draw_target(model: Any, src: Any, key: str, row: int, cfg: DrawConfig, *, sampler: Any,
                tok: Any, name_parts: Callable[[int], tuple], device: str,
                bare_of: Callable[[int], Any] | None = None) -> list[dict[str, Any]]:
    """`cfg.n` draws for one target, each a record (see the module docstring)."""
    import torch

    from scmd.common.schemas import PAD_ID
    from scmd.tok.render import split_at_eos

    a = src.asm.assemble(int(row), seed=cfg.load_seed, epoch=cfg.load_epoch)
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
    j = 0
    while j < cfg.n:
        b = min(cfg.batch, cfg.n - j)
        batch = _batch_on(src, a, b, device)
        # Code-tree training: a `TreeSampler` draws row i from (target seed, draw index j + i) —
        # its counter-based RNG (D19) — so the draw index rides along. The flat call is untouched.
        call = ({**extra, "draw_index": list(range(j, j + b))} if getattr(sampler, "is_tree", False)
                else extra)
        with torch.no_grad(), precision_context(cfg.precision, device):
            res = sampler.sample(model, batch, generator=gen, **call)
        if getattr(res, "trees", None) is not None:
            for tr in res.trees:
                recs.append(tree_record(tr, key=key, row=row, c=a.const_id, draw=j, layout=lay,
                                        slot_consts=a.slot_consts, core=src.asm.arm.core,
                                        load=(cfg.load_seed, cfg.load_epoch)))
                j += 1
            continue
        resolved = res.resolved_at.tolist() if cfg.record_ids else None
        # The step cap (`SamplerConfig.abort_after_step`): an aborted row is a COUNTED FAILURE, never
        # decoded or sent to Lean (`text` None, as a tree `step_cap` is), and says so. `done_step` is
        # recorded on the non-default jobs only (bf16 or capped, with `record_ids`), so every fp32
        # uncapped record stays the bytes it was; it is what makes a read re-cappable at any P' later.
        ab = getattr(res, "aborted", None)
        ab = ab.tolist() if ab is not None else None
        ds = getattr(res, "done_step", None)
        ds = (ds.tolist() if ds is not None and cfg.record_ids
              and (ab is not None or cfg.precision != "fp32") else None)
        for bi, ids in enumerate(res.y.tolist()):
            real = [x for x in split_at_eos(ids) if x != PAD_ID]
            rec = {"target": key, "row": int(row), "c": int(a.const_id), "draw": j,
                   "n_real": len(real), "n_ptr": sum(1 for x in real if x >= lay.v_out),
                   "n_core": sum(1 for x in real if lay.vocab_size <= x < lay.v_out),
                   "text": None, "proof_sha": None, "decode_error": None,
                   **base_fields(a.const_id, a.slot_consts, src.asm.arm.core, layout=lay, used=real,
                                 load=(cfg.load_seed, cfg.load_epoch))}
            if resolved is not None:
                rec.update(id_fields(ids, resolved[bi], res.steps_taken, v_out=lay.v_out))
            if ds is not None:
                rec["done_step"] = int(ds[bi]) if int(ds[bi]) >= 0 else None
            if ab is not None and ab[bi]:
                rec["aborted"] = True
                rec["decode_error"] = f"aborted_at_step_{int(res.steps_taken)}"
                recs.append(rec)
                j += 1
                continue
            try:
                d = src.decode(ids, a, tok=tok, name_parts=name_parts, bare=bare)
                rec["text"] = d.text
                rec["proof_sha"] = proof_sha(d.text)
            except OSError:
                # a missing or unreadable release file is a broken HOST, not an undecodable draw: as a
                # recorded failure it would read as the model failing (2026-10-31, a release copied
                # without text/modules/ returned every gold control as `decode_error`, exit 0)
                raise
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


def dv_base_fields(ex: Any, c: int, *, load: tuple[int, int]) -> dict[str, Any]:
    """What an A6 draw record carries about the BASE it was drawn under (S50 #20; WP-P6), in
    `base_fields`' shape, so `v5e-verify --citations on` reads it as it reads a flat record's:
      * `slot_consts` — the constant of every SHOWN entry that carries a statement, in entry order: the
        slots (gold, distractor, replacement), context/closure rows and their `%eqn`/`%ctor`
        companions — A6's presented set (R5: the `none` arm's plan, every constant an entry);
      * `stub_consts` — R13's stubs, recorded and NOT in the BASE. A stub is a constant a shown
        statement or the target NAMES and no entry shows (one token, no statement); A0's BASE does not
        admit a constant a slot's statement merely names either, so excluding stubs is A0's rule on
        A6's presentation. Widening it is a ruling's, and the record carries what it would read;
      * `core_consts` `{}` — A6 has no core rows (R5); the job manifest's `core` is `[]`. The
        release's ambient constants are the verifier's (`v5e_cli.release_ambient`), as for every arm;
      * `load` and `base` (`v5e_verify.base_digest` of target, `slot_consts`, no core).
    `ex` is the served `DvExample` at the eval load (a refused load has none: `dv_record_base`)."""
    from scmd.lean.v5e_verify import base_digest

    shown = [int(ex.entity_const[e.head_dyn]) for e in ex.entries if not e.stub]
    stubs = [int(ex.entity_const[e.head_dyn]) for e in ex.entries if e.stub]
    return {"slot_consts": shown, "core_consts": {}, "load": [int(load[0]), int(load[1])],
            "base": base_digest(int(c), shown, []), "stub_consts": stubs}


def dv_record_base(src: Any, row: int, cfg: DrawConfig) -> dict[str, Any]:
    """`dv_base_fields` of the row's example at the eval load, or `{}` when the producer refuses the
    load (no example, so no BASE: such a target's records carry no text and are never verified). The
    A6 controls (`v5e-draw --gold` / `--gold-corrupt` on an A6 config) read their BASE here."""
    ex = _dv_example(src, row, cfg)
    if getattr(ex, "refused", False):
        return {}
    return dv_base_fields(ex, int(src.shard.const[int(row)]), load=(cfg.load_seed, cfg.load_epoch))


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
    `n` records is a decode FAILURE (`dv_refused: …`), never a dropped draw — with no canvas, so
    `cfg.record_ids` adds nothing to it. Otherwise `cfg.record_ids` adds `dv_id_fields` (WP-S1)."""
    import torch

    if cfg.precision != "fp32":
        raise DrawError(f"precision {cfg.precision!r} is defined for the flat ConfidenceSampler draw "
                        "only; an A6 (DV) draw is fp32")
    if cfg.oom_halve:
        # `draw_target`'s rule, for A6 (2026-11-14: its [S50] 1x headline is drawn at batch 32, fp32, on a
        # 16 GB card): on CUDA out-of-memory the WHOLE target is re-drawn at half the batch (a fresh
        # generator, the same seed), down to 1, and each record carries the batch it was drawn at.
        bsz = int(cfg.batch)
        while True:
            try:
                recs = draw_target_dv(model, src, key, row, replace(cfg, batch=bsz, oom_halve=False),
                                      sampler=sampler, tok=tok, name_parts=name_parts, device=device,
                                      bare_of=bare_of, stmt_names_of=stmt_names_of)
                break
            except torch.OutOfMemoryError:
                if bsz <= 1:
                    raise
                torch.cuda.empty_cache()
                bsz //= 2
        for r in recs:
            r["batch"] = bsz
        return recs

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
    # S50 #20 (WP-P6): the BASE the draw was shown, as every flat record carries it
    bf = dv_base_fields(ex, c, load=(cfg.load_seed, cfg.load_epoch))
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
        resolved = res.resolved_at.tolist() if cfg.record_ids else None
        for bi, cols in enumerate(res.y.tolist()):
            real = [x for x in split_at_eos(cols) if x != PAD_ID]
            rec = {"target": key, "row": int(row), "c": c, "draw": j, "n_real": len(real),
                   "n_ptr": sum(1 for x in real if lay.entry_base <= x < lay.alloc_base),
                   "n_core": 0, "n_alloc": sum(1 for x in real if x >= lay.alloc_base),
                   "text": None, "proof_sha": None, "decode_error": None, **bf}
            if resolved is not None:
                # WP-S1 (M4): the canvas and its entry pointers' constants (`dv_id_fields`)
                rec.update(dv_id_fields(cols, resolved[bi], res.steps_taken, ex=ex, layout=lay))
            try:
                d = dv_text(cols, ex, lay, tok=tok, c=c, name_parts=name_parts, stmt_names=names,
                            bare=bare)
                rec["text"] = d.text
                rec["proof_sha"] = proof_sha(d.text)
            except OSError:
                raise                   # a broken host, never a recorded draw failure (draw_target's note)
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


#: The keys `base_fields` adds to a flat draw record (S50 #20). Everything else in the record is
#: what it was (`test_eval_v5e_draw_tree.py` pins the rest bitwise).
BASE_FIELDS: tuple[str, ...] = ("slot_consts", "core_consts", "load", "base")


def base_fields(c: int, slot_consts: Sequence[int], core: Sequence[Any] | None, *, layout: Any,
                used: Iterable[int] = (), load: tuple[int, int] | None = None) -> dict[str, Any]:
    """What a FLAT draw record carries about the BASE it was drawn under (S50 #20), as a tree
    record does (`tree_record`): `slot_consts` (pointer `V_out + j`'s constant), `core_consts` (the
    constant of every core row the draw USES, `{str(id): const}`; the arm's whole core is the job
    manifest's `core`), `load` and `base` — `v5e_verify.base_digest` of (target, slots, the arm's
    whole core), the verdict key's third part. The verifier's citation check reads these."""
    from scmd.lean.v5e_verify import base_digest

    V, v_out = int(layout.vocab_size), int(layout.v_out)
    core = list(core or ())
    ids = sorted({int(x) for x in used if V <= int(x) < v_out})
    return {"slot_consts": [int(x) for x in slot_consts],
            "core_consts": {str(x): (None if x - V >= len(core) or core[x - V] is None
                                     else int(core[x - V])) for x in ids},
            "load": None if load is None else [int(load[0]), int(load[1])],
            "base": base_digest(int(c), slot_consts, core)}


def core_list(src: Any) -> list[int | None]:
    """The arm's whole core, in core-id order (`V_tok + j` is entry j), for the job manifest."""
    arm = getattr(getattr(src, "asm", None), "arm", None)
    return [None if x is None else int(x) for x in (getattr(arm, "core", None) or ())]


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
    on the record, the printer never has to guess (`tree_names` checks a re-assembly against them).
    With them comes `base` (`v5e_verify.base_digest` of the target, the slots and the arm's whole
    `core`, the digest `base_fields` writes on a flat record and `BaseResolver` re-derives): the
    printer copies it through, and the scorer's `verdict_of` answers the draw under its own BASE."""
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
        from scmd.lean.v5e_verify import base_digest
        naming = {"slot_consts": [int(x) for x in slot_consts],
                  "core_consts": {str(x): (None if core is None or core[x - V] is None
                                           else int(core[x - V])) for x in used},
                  "load": None if load is None else [int(load[0]), int(load[1])],
                  # S50 round 8: the BASE digest, exactly `base_fields`' (target, slots, the arm's
                  # whole core), so the scorer looks a tree draw up under its own BASE (`verdict_of`)
                  "base": base_digest(int(c), slot_consts, core or ())}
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
    (a gold proof the verifier does not accept is a fault of the decode or of the verifier)."""
    a = src.asm.assemble(int(row), seed=cfg.load_seed, epoch=cfg.load_epoch)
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

    a = src.asm.assemble(int(row), seed=cfg.load_seed, epoch=cfg.load_epoch)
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
    # WHICH host config the draw ran under (`SCMD_HOST`): a rented card's hostname is a container id,
    # so its config name and role are what admitted it (`v5e_cli.role_admission`), and its admission
    # record rides with the draw (the maintainer, 2026-11-01). Absent on draws written before then.
    from scmd.common.paths import load_host_config

    cfg = load_host_config()
    ident.update({"host_config": cfg.name, "host_role": cfg.role})
    if cfg.role == "rented-gpu":
        from scmd.eval import admission

        ident["admission"] = admission.load(cfg.data_root)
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
    #: the step cap's aborted draws (`SamplerConfig.abort_after_step`): counted failures, kept OUT of
    #: `decode_errors` (they were never decoded) and recorded as `n_aborted` on a capped job only
    n_aborted = 0
    capped = bool(getattr(getattr(sampler, "cfg", None), "abort_after_step", 0))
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
                n_aborted += bool(r.get("aborted"))
                n_dec += r["decode_error"] is not None and not r.get("aborted")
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
           "draws_sha256": write_sha256_sidecar(f)}
    # S50 #20: the arm's whole core (what a citation may name besides the slots and the target); A6
    # has none (R5: every constant is an entry, carried in each record's `slot_consts`; WP-P6)
    man["core"] = [] if getattr(src, "is_dv", False) else core_list(src)
    if tree_statuses:
        man["tree_statuses"] = dict(sorted(tree_statuses.items()))
    if getattr(src, "is_dv", False):
        # A6: targets the producer refused at the eval load (each of their draws is a failure)
        man["dv_refused_targets"] = n_dv_refused
    if capped:
        man["n_aborted"] = n_aborted
    man["draw_identity"] = draw_identity(man["identity"])
    (out / "manifest.json").write_text(json.dumps(man, indent=1, sort_keys=True) + "\n",
                                       encoding="utf-8")
    write_sha256_sidecar(out / "manifest.json")
    return man


def write_sha256_sidecar(path: str | Path) -> str:
    """`<path>.sha256` (`sha256sum` format), written by the file's writer: `v5e_verify`'s."""
    from scmd.lean.v5e_verify import write_sha256_sidecar as _w
    return _w(path)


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


#: The fields `v5e-score`'s stop-clause row reads off a `v5e-ptr` record (`v5e_score`'s `ptr16`), on
#: every path — flat, AR and A6 — so a record any of them writes is read alike; the CLI adds `arm`,
#: `seed`, `run_tier` and the checkpoint block (whose `epochs_completed` selects the epoch-16 file).
POINTER_EMISSION_FIELDS: tuple[str, ...] = ("n_rows", "n_real_masked", "n_pred_pointer",
                                            "n_gold_pointer", "pred_share", "gold_share", "ratio",
                                            "corruption_seed", "load_seed", "load_epoch", "v_out",
                                            "arm_path", "rule")


def pointer_emission(model: Any, ema: Any, src: Any, rows: Sequence[int], *, seed: int = LOAD_SEED,
                     micro: int = 16, load_seed: int = LOAD_SEED, load_epoch: int = LOAD_EPOCH,
                     device: str = "cpu", ar_scoring: str = "all") -> dict[str, Any]:
    """Predicted pointer share over gold pointer share on REAL held-out proof positions (EMA).

    A bidirectional (diffusion) checkpoint is scored under `MdlmObjective(p_tac=0)`'s corruption at
    `seed`, on its masked positions. A CAUSAL checkpoint (`run.arm = "ar"`, X-074) is scored
    TEACHER-FORCED under `ArObjective(scoring=ar_scoring)` on every position it scores — the
    X-074 fix (WP-C, 2026-10-19): `score_positions` refuses a causal model, so `v5e-ptr` could not
    read an AR arm's epoch-16 stop clause at all. The two paths count the same thing (joint argmax
    over `V_out` on real positions, over gold pointers) and `rule`/`arm_path` say which ran.

    An A6 checkpoint (`dv=True`) on an A6 source takes the third path, `_pointer_emission_dv`; a DV
    model on a flat source, or a flat model on a DV source, is REFUSED (neither batch fits the other
    model)."""
    import torch

    from scmd.model.heads import output_vocab
    from scmd.model.objective import CLASS_CONTENT, CLASS_POINTER, ArObjective, MdlmObjective

    dv_model = bool(getattr(model.cfg, "dv", False))
    dv_src = bool(getattr(src, "is_dv", False))
    if dv_model != dv_src:
        raise DrawError(f"v5e-ptr: a {'DV' if dv_model else 'non-DV'} model on a "
                        f"{'DV (A6)' if dv_src else 'non-DV'} source — an A6 checkpoint is read on "
                        "A6's view through DvSource, and every other checkpoint on its own view")
    if dv_model:
        return _pointer_emission_dv(model, ema, src, rows, seed=seed, micro=micro,
                                    load_seed=load_seed, load_epoch=load_epoch, device=device)
    # A CODE-TREE checkpoint (A4) is read through its `TreeSource`, never the flat path: the flat
    # corruption scores the tree model on the view's TEXT positions at the flat V_out, which is not
    # its output space. That reading is what [S50]'s first pre-read recorded for A4 (2026-11-03:
    # ratio 0.000345, with gold share and position count identical to A0's) while A4's 1x tree draws
    # emitted pointer leaves at 0.13-0.17 of nodes. Refused both ways, as the DV mismatch is.
    tree_model = bool(getattr(model.cfg, "tree", False))
    tree_src = bool(getattr(src, "is_tree", False))
    if tree_model != tree_src:
        raise DrawError(f"v5e-ptr: a {'TREE' if tree_model else 'flat'} model on a "
                        f"{'tree' if tree_src else 'flat'} source — a code-tree checkpoint is read "
                        "through its TreeSource (`v5e-ptr --tree-sidecar`), and a flat one through "
                        "its view")
    if tree_model:
        return _pointer_emission_tree(model, ema, src, rows, seed=seed, micro=micro,
                                      load_seed=load_seed, load_epoch=load_epoch, device=device)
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


def _pointer_emission_tree(model: Any, ema: Any, src: Any, rows: Sequence[int], *, seed: int,
                           micro: int, load_seed: int, load_epoch: int,
                           device: str) -> dict[str, Any]:
    """`pointer_emission` on a CODE-TREE checkpoint (2026-11-03), through its `TreeSource`.

    Each held-out row is assembled at the eval load (`load_seed`, `load_epoch`, as the flat path) and
    collated with its state drawn under `canvas.state_rng(seed, load_epoch, row)` — a pure function of
    the row, so the micro-batching cannot move it. The arm's own tree objective scores it under EMA
    (`TreeMdlmObjective(policy)`, or `TreeArObjective` for the TreeAr control) with
    `illegal_gold="unmask"` (held-out scoring, D10), and its R9 counts are summed: `ptr_pred_n` /
    `ptr_gold_n` over the scored holes AFTER the legality mask (D18 — the unmasked argmax is ~5x
    wrong in tree mode). That is the pointer-emission ratio training logs for a tree run, on the
    stop clause's held-out rows; pointers are the ids in `[V_out, V_out + K)` of the tree output
    space. `n_real_masked` carries the scored-hole count so the scorer's row reads one field for
    every path; `rule` and `arm_path` say which ran."""
    import torch

    from scmd.model.tree_objective import TreeArObjective, TreeMdlmObjective

    lay = src.layout
    if src.ar:
        obj = TreeArObjective(layout=lay, tables=src.tables, illegal_gold="unmask")
    else:
        obj = TreeMdlmObjective(layout=lay, tables=src.tables, policy=src.policy, seed=int(seed),
                                illegal_gold="unmask")
    pred = gold = scored = 0
    with ema.average_parameters(model), torch.no_grad():
        for lo in range(0, len(rows), micro):
            loads = [src.asm.assemble(int(r), seed=load_seed, epoch=load_epoch)
                     for r in rows[lo:lo + micro]]
            b = src.device_batch(src.collate(loads, epoch=load_epoch, seed=int(seed)), device)
            t = obj.terms(model, b)
            if t.ptr_pred_n is None or t.ptr_gold_n is None:
                raise DrawError("v5e-ptr: the tree objective returned no R9 counts — an objective "
                                "that never counted would read as R9 firing")
            pred += int(t.ptr_pred_n)
            gold += int(t.ptr_gold_n)
            scored += int(t.n_masked)
    path = "tree_ar_teacher_forced" if src.ar else "tree_frontier_holes"
    rule = (f"{'TreeArObjective (full gold canvas, pre-order, causal)' if src.ar else f'TreeMdlmObjective(policy={src.policy!r}) state at state_rng(seed, load_epoch, row)'}"
            "; scored holes after the legality mask (D18), illegal_gold='unmask'; ratio = "
            "#(scored holes whose masked argmax is a pointer id in [V_out, V_out+K)) / #(scored holes "
            "whose gold is a pointer); EMA weights")
    return {"n_rows": len(rows), "n_real_masked": scored, "n_scored_holes": scored,
            "n_pred_pointer": pred, "n_gold_pointer": gold,
            "pred_share": pred / scored if scored else None,
            "gold_share": gold / scored if scored else None,
            "ratio": (pred / gold) if gold else None, "corruption_seed": int(seed),
            "load_seed": load_seed, "load_epoch": load_epoch, "v_out": int(lay.v_out),
            "tree_policy": str(src.policy), "arm_path": path, "rule": rule}


def _pointer_emission_dv(model: Any, ema: Any, src: Any, rows: Sequence[int], *, seed: int,
                         micro: int, load_seed: int, load_epoch: int, device: str) -> dict[str, Any]:
    """`pointer_emission` on an A6 checkpoint (WP-P4): each micro-batch's rows SERVED at the eval load
    (`src.serve(rows, seed=load_seed, epoch=load_epoch)` — a refused load is COUNTED by reason, never
    silently dropped), collated by `src.collate`, and scored under `DvObjective(p_tac=0)`'s coupled
    corruption at `seed` (`score_positions`, R14's draw, so D6 holds on the canvas the model reads).

    A POINTER is a pointer AT A DECLARATION (`DvLayout.is_pointer`: an entry, a statement binder, a
    proof binder), the class `dv_position_classes` calls CLASS_POINTER; an ALLOCATE is content (a
    declaration the proof writes), exactly as the in-loop eval classes it. `ratio` = #(masked real
    positions whose joint argmax is a pointer) / #(masked real positions whose gold is one) — the
    flat rule over A6's columns. `by_class` splits both counts by the DV block (`entry` | `binder`
    = target or proof): the binder pointers are learnt first and the entry (content) pointer can sit
    at chance underneath a healthy pooled ratio (GAP-M3-006, R21), so the stop clause's reader can
    see the entry pointer on its own. A predicted pointer is attributed to the block it points INTO."""
    from collections import Counter

    import torch

    from scmd.model.dv import DvLayout
    from scmd.model.objective import CLASS_CONTENT, CLASS_POINTER, DvObjective

    if bool(getattr(model.cfg, "causal", False)):
        raise DrawError("v5e-ptr: a causal DV model does not exist (dv=True refuses causal)")
    obj = DvObjective(p_tac=0.0, seed=int(seed))
    v_out = int(model.cfg.v_out)
    pred = gold = real = served_n = 0
    by = {k: Counter() for k in ("entry", "binder")}
    refused: Counter = Counter()
    with ema.average_parameters(model), torch.no_grad():
        for lo in range(0, len(rows), micro):
            served, ref = src.serve([int(r) for r in rows[lo:lo + micro]], epoch=int(load_epoch),
                                    seed=load_seed)
            refused.update(ref)
            if not served:
                continue
            served_n += len(served)
            b = src.device_batch(src.collate(served), device)
            s = obj.score_positions(model, b)
            lay = DvLayout(*b["dv_layout"])
            is_real = (s.classes == CLASS_CONTENT) | (s.classes == CLASS_POINTER)
            arg = s.flat.argmax(-1)
            p_ptr = lay.is_pointer(arg) & is_real
            g_ptr = (s.classes == CLASS_POINTER) & is_real
            pred += int(p_ptr.sum())
            gold += int(g_ptr.sum())
            real += int(is_real.sum())
            pc, gc = lay.classes(arg), lay.classes(s.gold)
            for key, pk, gk in (("entry", pc["entry"], gc["entry"]),
                                ("binder", pc["target"] | pc["proof"], gc["target"] | gc["proof"])):
                by[key]["pred"] += int((p_ptr & pk).sum())
                by[key]["gold"] += int((g_ptr & gk).sum())

    def share(n: int) -> float | None:
        return n / real if real else None

    by_class = {k: {"n_pred_pointer": c["pred"], "n_gold_pointer": c["gold"],
                    "pred_share": share(c["pred"]), "gold_share": share(c["gold"]),
                    "ratio": (c["pred"] / c["gold"]) if c["gold"] else None}
                for k, c in by.items()}
    rule = ("DvObjective(p_tac=0) coupled corruption (R14) at the eval load; real = gold class content "
            "or pointer; a pointer is a pointer AT A DECLARATION (entry, statement binder, proof "
            "binder; DvLayout.is_pointer — an ALLOCATE is content); ratio = #(masked real with joint "
            "argmax a pointer) / #(masked real with gold pointer); by_class splits both by the DV "
            "block (entry | binder = target or proof); refused loads counted, not scored; EMA weights")
    return {"n_rows": len(rows), "n_rows_served": served_n,
            "n_rows_refused": int(refused.get("refused", 0)), "refused": dict(sorted(refused.items())),
            "n_real_masked": real, "n_pred_pointer": pred, "n_gold_pointer": gold,
            "pred_share": share(pred), "gold_share": share(gold),
            "ratio": (pred / gold) if gold else None, "by_class": by_class,
            "corruption_seed": int(seed), "load_seed": load_seed, "load_epoch": load_epoch,
            "v_out": v_out, "arm_path": "dv_corruption", "rule": rule}


__all__ = ["BASE_FIELDS", "POINTER_EMISSION_FIELDS", "base_fields", "core_list", "write_sha256_sidecar", "view_grammar", "corrupted_gold_dv", "draw_target_dv", "dv_base_fields", "dv_entity_ids", "dv_record_base",
           "dv_static_grammar",
           "dv_stmt_names", "dv_stmt_names_of", "dv_text", "gold_text_dv", "DRAW_STEPS", "DRAW_TEMPERATURE", "DrawConfig", "DrawError", "FORMAT", "LOAD_EPOCH",
           "LOAD_SEED", "device_identity", "draw_identity", "draw_target", "gold_text",
           "pointer_emission", "proof_sha", "read_draws", "rows_for", "run_draws", "target_seed",
           "tree_names", "tree_record"]
__all__ += ["dv_id_fields", "id_fields"]
