"""The code-tree training data path: the v5e view's load plus the `scmd-tree/1` sidecar, collated into
the node canvas the tree decoder reads (`data.source = "tree"`; workload §2, row integration).

WHAT THIS IS
────────────
`scmd.train.v5e.V5eSource`'s tree twin, and a WRAPPER of it rather than a copy: every guard and every
draw the v5e source makes is made here by the v5e source itself — the view identity (`data.view_id`,
CF-34), the tokenizer and geometry contract, the arm's core list, the split keyed by
`assignment_by_id`, the train universe, K-bucketing over the view's buckets, `pool_own` lengths and
the length buckets. `V5eSource.from_host` builds the inner source, and this module adds:

  * the SIDECAR (`data.tree_sidecar`, relative to `data_root` or absolute), loaded through
    `scmd.data.tree.shard.TreeShard`'s own guard — its `view_id`, the view manifest's sha, the view's
    `const.i64` and `proof_holes.i32` shas, the tokenizer id, the splits sha and the evaluation
    populations' shas must all be the ones the sidecar was built on, and `verify=True` re-hashes
    every sidecar file against its manifest (the v5e analogue: `Shard2(root, verify=True)` in
    `V5eSource.from_host`). THE POPULATIONS are those of the committed fixture DRAWN ON THE RUN'S
    VIEW (`population_shas`; WP-M V13-07, R20 / R11): `eval_populations_v5e.json`'s `test1000` for
    the v5e view, an `eval_populations_v6*.json`'s five slices for a v6 view — every one pinned;
  * the VOCABULARY (D25): `n_cons` and `n_slots` are the sidecar's `TreeVocab`'s, never a constant —
    `model_config` supplies them to the registered tree tier and `require_tree_vocab` checks the
    model against them;
  * the LEGALITY tables — D27: the RENDER-SAFE tables the sampler draws under, built by the same
    call (`scmd.model.tree_sample.render_safe_tables`, from the view tokenizer
    `scmd.data.tree.leafcat.view_tokenizer` resolves and the arm's core list): D10's mask with the
    stage-2 id classes over `[0, V_out)` (the core rows `[V, V_out)` and `⟨self⟩` CONST-class, the
    cst2k ids `[N_SPECIAL + 1, V)` TOKEN-class, the specials `[0, N_SPECIAL)` neither; pointers
    CONST-class by construction, `canvas.legal_mask`), narrowed by the per-slot leaf categories and
    with the core rows that name no constant dropped. Only the escape grammar is sampling-time;
  * the BATCH: `collate_tree` over `TreeAssembler` loads, the state seeded by
    `canvas.state_rng(run seed, epoch, view row)`;
  * the OBJECTIVE: `TreeMdlmObjective(policy=objective.tree_policy)`, or `TreeArObjective` for
    `run.arm = "ar"` (the K8 control, `tree_policy = "preorder"`).

WHAT IS NOT HERE. The in-loop held-out eval has no tree path (`scmd.eval.inloop.InLoopEval` scores
flat MDLM batches); `scmd.train.run._build_evaluator` REFUSES `[eval].enabled` on a tree source
rather than silently skipping it. A gate run cannot use a tree source (`RunSpec.check_gate`).
"""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from typing import Any, Final, Mapping, Sequence

#: The keys of a tree batch that go to the device: the encoder half (`collate_v5e`'s, minus the flat
#: proof, which the tree decoder never reads — `encode_tree_batch` stands the canvas in for it), the
#: canvas keys, and the per-example scalars the objective reads.
ENC_KEYS: Final[tuple[str, ...]] = ("target", "target_mask", "premise", "premise_len",
                                    "premise_mask", "premise_role", "slot_handle")

#: The committed population fixtures a tree run's VIEW is matched against (`population_shas`): the
#: v5e one ([S43f]'s `test1000`) and every v6 one (one population per slice, `splits2.population_fixture`).
#: WP-M V13-07: this was one module constant (the v5e file and its `test1000`), so a v6 `TreeSource`
#: refused its own view with a population message before the sidecar's own guard ran. The flat path
#: names its fixture and key by hand (`v5e-draw --population … --population-key …`); a training run
#: has no such flag, and the view decides — exactly one fixture may be drawn on it.
POPULATION_FIXTURES: Final[tuple[str, ...]] = ("tests/fixtures/eval_populations_v5e.json",
                                               "tests/fixtures/eval_populations_v6*.json")


class TreeError(ValueError):
    """A tree run and its sidecar, view or vocabulary disagree. `run.py` re-raises as RunError."""


# ══ the sidecar and its vocabulary ═══════════════════════════════════════════════════════════════
def sidecar_dir(cfg: Any, spec: Any) -> Path:
    """`data.tree_sidecar` resolved: an absolute path as given, a relative one under `data_root`."""
    raw = str(getattr(spec, "tree_sidecar", "") or "")
    if not raw:
        raise TreeError("data.source = 'tree' needs data.tree_sidecar: the scmd-tree/1 sidecar "
                        "built beside the view (`python -m scmd.data.tree.build`)")
    p = Path(raw)
    return p if p.is_absolute() else Path(cfg.data_root) / p


def load_sidecar(cfg: Any, spec: Any, *, view: Any = None, verify: bool = False) -> Any:
    """The `TreeShard`, through its own load guard (`scmd.data.tree.shard`'s module docstring). With
    `view` (the inner source's `Shard2`), the view pins and the population sha are checked too."""
    from scmd.data.tree.shard import SidecarMismatch, TreeShard

    d = sidecar_dir(cfg, spec)
    if not (d / "manifest.json").is_file():
        raise TreeError(f"no scmd-tree/1 sidecar at {d} (data.tree_sidecar = "
                        f"{spec.tree_sidecar!r})")
    shas = sorted(population_shas(view)[1].values()) if view is not None else None
    try:
        return TreeShard(d, view=view, verify=verify, population_sha=shas)
    except (SidecarMismatch, OSError, ValueError) as exc:
        raise TreeError(f"sidecar {d}: {exc}") from exc


def population_fixture_files() -> list[Path]:
    """`POPULATION_FIXTURES` resolved in the repository, in that order (a glob sorted by name)."""
    from scmd.common.paths import repo_root

    root = repo_root()
    out: list[Path] = []
    for pat in POPULATION_FIXTURES:
        out += sorted(root.glob(pat)) if "*" in pat else ([root / pat] if (root / pat).is_file() else [])
    return out


def population_shas(view: Any) -> tuple[str, dict[str, str]]:
    """`(fixture, {key: names_sha256})`: the committed population fixture drawn on `view`, every one
    of its populations (the sidecar must pin each, `TreeShard`). Chosen BY THE VIEW (module comment
    on `POPULATION_FIXTURES`). REFUSED as a `TreeError`: no fixture drawn on the view, two of them
    (which one the run is scored on would be a guess), or one whose populations straddle views (a
    fixture is re-drawn whole, so a part on another view is a stale part)."""
    from scmd.common.paths import repo_root

    vid = str(view.manifest["view"]["view_id"])
    root = repo_root()
    files = population_fixture_files()
    hits: list[tuple[str, dict[str, str]]] = []
    for f in files:
        rel = str(f.relative_to(root)) if f.is_relative_to(root) else str(f)
        pops = json.loads(f.read_text(encoding="utf-8")).get("populations") or {}
        on = {str(k): e for k, e in pops.items() if str(e.get("view_id")) == vid}
        if not on:
            continue
        off = sorted(set(map(str, pops)) - set(on))
        if off:
            raise TreeError(f"{rel}: populations {off} were drawn on another view than the run's "
                            f"{vid[:16]}… while {sorted(on)} were drawn on it — a fixture is re-drawn "
                            "whole, so it is stale")
        hits.append((rel, {k: str(e["names_sha256"]) for k, e in sorted(on.items())}))
    if not hits:
        raise TreeError(f"no committed population fixture was drawn on view {vid[:16]}… (read "
                        f"{[str(f.relative_to(root)) if f.is_relative_to(root) else str(f) for f in files]}): "
                        "the populations a tree sidecar pins are re-derived on the view the run reads "
                        "(`cli2 splits --population-fixture`) and committed before the run")
    if len(hits) > 1:
        raise TreeError(f"{len(hits)} committed population fixtures were drawn on view {vid[:16]}…: "
                        f"{[h[0] for h in hits]}; which one the run is scored on is not the loader's "
                        "to guess")
    return hits[0]


def model_config(model_tier: str, vocab: Any) -> Any:
    """D25: the registered tree tier with the sidecar's `n_cons` / `n_slots` supplied, checked."""
    from scmd.model.scmd import TIERS

    base = TIERS[model_tier]
    if not base.tree:
        raise TreeError(f"model tier {model_tier!r} is not a tree tier (ScmdConfig.tree)")
    mcfg = replace(base, n_cons=int(vocab.n_cons), n_slots=int(vocab.n_slots))
    mcfg.require_tree_vocab(n_cons=vocab.n_cons, n_slots=vocab.n_slots)
    return mcfg


def sidecar_vocab(cfg: Any, spec: Any) -> Any:
    """The sidecar's `TreeVocab` alone (vocab sha and grammar sha checked), before a model exists."""
    return load_sidecar(cfg, spec).vocab


def tree_layout(model_cfg: Any) -> Any:
    from scmd.data.tree.types import TreeLayout

    return TreeLayout(vocab_size=int(model_cfg.vocab_size), n_core=int(model_cfg.n_core),
                      k_max=int(model_cfg.k_max), H=int(model_cfg.index_pool),
                      n_cons=int(model_cfg.n_cons))


def id_classes(layout: Any, *, self_id: int) -> tuple[list[bool], list[bool]]:
    """`(token_class, const_class)` over `[0, V_out)` — the stage-2 ruling on legality's id classes.

    `[0, N_SPECIAL)` (`<pad> <mask> <target> <base> <premise> <proof> <eos> <unk>`) are neither: no
    gold leaf is ever a special. `⟨self⟩` is CONST-class (a global leaf resolves to it for the
    target's own name). `[N_SPECIAL, V)` minus `⟨self⟩` are the cst2k ids, TOKEN-class. The core rows
    `[V, V_out)` are CONST-class (a global leaf resolves to a core constant). Pointers
    `[V_out, V_out + K)` are CONST-class in `canvas.legal_mask` itself.

    ONE implementation: this delegates to `scmd.model.tree_sample.id_classes`, the sampler's, so
    the classes the objective trains under and the ones the sampler grows trees under cannot drift
    (the two copies were identical at the tt2/sampler merge). M5 may import M3; the reverse is not
    allowed, which is why the definition lives on the sampler's side. Its refusal is re-raised as
    `TreeError`, the run's exception.
    """
    from scmd.common.schemas import N_SPECIAL
    from scmd.model.tree_sample import TreeSampleError
    from scmd.model.tree_sample import id_classes as _id_classes

    try:
        return _id_classes(layout, self_id=int(self_id), n_special=N_SPECIAL)
    except TreeSampleError as exc:
        raise TreeError(f"⟨self⟩ id {self_id}: {exc}") from exc


# ══ the source ═══════════════════════════════════════════════════════════════════════════════════
class TreeSource:
    """Index list -> one collated tree batch on the device. Pure in `(seed, epoch, row)`."""

    #: what `scmd.eval.v5e_draw.pointer_emission` dispatches on (as `DvSource.is_dv`): a tree model
    #: is read through this source, and through nothing flat
    is_tree = True

    def __init__(self, inner: Any, tree: Any, *, model_cfg: Any, policy: str, ar: bool,
                 device: str = "cpu", sidecar: str | Path = "") -> None:
        from scmd.data.tree.assemble import TreeAssembler
        from scmd.data.tree.types import POLICIES

        if policy not in POLICIES:
            raise TreeError(f"objective.tree_policy {policy!r} must be one of {POLICIES}")
        if ar != (policy == "preorder"):
            raise TreeError("the TreeAr control (run.arm = 'ar') is the 'preorder' policy and only "
                            f"it; got arm {'ar' if ar else 'scmd'} with tree_policy {policy!r}")
        self.inner = inner
        self.tree = tree
        self.cfg = model_cfg
        self.policy = str(policy)
        self.ar = bool(ar)
        self.device = device
        self.sidecar = str(sidecar)
        self.vocab = tree.vocab
        model_cfg.require_tree_vocab(n_cons=self.vocab.n_cons, n_slots=self.vocab.n_slots)
        self.layout = tree_layout(model_cfg)
        lay = inner.layout
        if (lay.vocab_size, lay.v_out, lay.index_base, lay.overflow_id) != (
                self.layout.vocab_size, self.layout.v_out, self.layout.index_base,
                self.layout.overflow_id):
            raise TreeError(f"the view assembly's id layout {lay} is not the tree layout "
                            f"{self.layout}")
        if self.layout.cons_base != int(model_cfg.cons_base):
            raise TreeError("the tree layout's cons_base is not the model's")
        self.asm = TreeAssembler(inner.asm, tree, strict=True)
        self.self_id = int(inner.asm.self_id)
        # D27: the view tokenizer the leaf categories are read from — the resolver the draw path's
        # `v5e_draw.view_tokenizer` delegates to — and its `⟨self⟩` must be the assembly's
        from scmd.data.tree.leafcat import LeafCatError, view_tokenizer

        try:
            self.tok, self.tok_where = view_tokenizer(inner.shard)
        except LeafCatError as exc:
            raise TreeError(f"the view tokenizer: {exc}") from exc
        if self.tok is None or int(self.tok.self_id) != self.self_id:
            raise TreeError(f"the view tokenizer's ⟨self⟩ "
                            f"{getattr(self.tok, 'self_id', None)} is not the assembly's "
                            f"{self.self_id}")
        self._legality: Any = None
        #: `V5eSource`'s fields, shared: one Counter of what the data path counted, one universe.
        self.stats = inner.stats
        self.universe = inner.universe
        self.n_examples = inner.n_examples
        self.shard = inner.shard
        self.splits_doc = inner.splits_doc
        self.split_names = inner.split_names
        self.hard_drop = inner.hard_drop
        self.info = dict(inner.info)
        self.shapes: list[tuple[int, int]] = []
        self.canvases: list[tuple[int, list[tuple[int, int, int, int]]]] = []

    # ── epochs (the inner source's `Load`, so a caller saving `ds` sees one value) ───────────────
    @property
    def seed(self) -> int:
        return self.inner.seed

    @property
    def ds(self) -> Any:
        return self.inner.ds

    def set_epoch(self, epoch: int) -> None:
        self.inner.set_epoch(epoch)

    def set_heldout_epoch(self, epoch: int) -> None:
        self.inner.set_heldout_epoch(epoch)

    @property
    def epoch(self) -> int:
        return self.inner.epoch

    # ── the legality tables and the objective ────────────────────────────────────────────────────
    @property
    def legality(self) -> Any:
        """D27: the RENDER-SAFE `TreeLegality` on this source's device, built once by
        `scmd.model.tree_sample.render_safe_tables` — the call `scmd.eval.v5e_cli.tree_sampler`
        makes for the sampler — from the view tokenizer and the arm's core list. The loss is
        normalised over exactly the ids the sampler may draw (D14), and a gold the mask forbids is
        refused by the objective (`illegal_gold = "raise"`), never silently lifted."""
        if self._legality is None:
            from scmd.model.tree_sample import TreeSampleError, render_safe_tables

            try:
                self._legality = render_safe_tables(self.vocab, self.layout, self.tok,
                                                    core=list(self.inner.asm.arm.core),
                                                    device=self.device)
            except TreeSampleError as exc:
                raise TreeError(f"the render-safe legality: {exc}") from exc
        return self._legality

    @property
    def tables(self) -> dict[str, Any]:
        """The legality's `canvas.legal_tables` (`legality`, D27) on this source's device."""
        return self.legality.tables

    @property
    def token_class(self) -> tuple[bool, ...]:
        return self.legality.token_class

    @property
    def const_class(self) -> tuple[bool, ...]:
        return self.legality.const_class

    def objective(self, *, seed: int) -> Any:
        """The arm's tree objective: `TreeArObjective` for the AR arm, `TreeMdlmObjective(policy)`
        otherwise. `seed` is the run seed `state_rng` derives from (carried, never drawn from)."""
        from scmd.model.tree_objective import TreeArObjective, TreeMdlmObjective

        if self.ar:
            return TreeArObjective(layout=self.layout, tables=self.tables)
        return TreeMdlmObjective(layout=self.layout, tables=self.tables, policy=self.policy,
                                 seed=int(seed))

    # ── rows ─────────────────────────────────────────────────────────────────────────────────────
    def assemble(self, row: int, *, epoch: int | None = None) -> Any:
        return self.asm.assemble(int(row), seed=self.seed,
                                 epoch=self.epoch if epoch is None else int(epoch))

    def final_k(self, epoch: int, row: int) -> int:
        """The view load's K bucket — the inner source's rule, run on the inner assembly."""
        return self.inner.final_k(epoch, row)

    def collate(self, loads: Sequence[Any], *, epoch: int | None = None,
                seed: int | None = None) -> dict[str, Any]:
        """`collate_tree` at the MODEL's geometry, then the inner source's length buckets on the
        encoder axes (`V5eSource._bucket`; the flat proof axis it also trims is not sent).

        `seed` is the seed each example's state is drawn under (`canvas.state_rng(seed, epoch, i)`);
        None — training — is the run seed, as it always was. An evaluation names its own (`v5e-ptr`'s
        `--corruption-seed`, as the flat path's `MdlmObjective(seed=…)`)."""
        from scmd.data.tree.assemble import collate_tree

        c = self.cfg
        out = collate_tree(loads, layout=self.layout, policy=self.policy,
                           seed=self.seed if seed is None else int(seed),
                           epoch=self.epoch if epoch is None else int(epoch), lt=int(c.lt),
                           ly=int(c.ly), lp=int(c.lp),
                           k=None if self.inner.k_bucket else int(c.k_max),
                           ln_cap=int(c.tree_ln), ar=self.ar,
                           check_layout=self.inner.layout if self.inner.check else None,
                           stats=self.stats)
        cut = {k: int(v) for k, v in out["truncated"].items() if v and k in ("target", "slot")}
        if cut.get("target") and self.inner.refuse_truncation:
            raise TreeError(f"an encode-stage view's batch was cut at collate {cut}")
        self.stats.update({f"truncated_{k}": v for k, v in cut.items()})
        self.stats["examples"] += len(loads)
        self.stats[f"batches_k{int(out['premise'].shape[1])}"] += 1
        if getattr(c, "pool_own", False):
            out["premise_own_len"] = self.inner._own_lengths([a for a, _e, _i in loads],
                                                             out["premise_len"])
        if self.inner.len_bucket:
            out = self.inner._bucket(out)
        return out

    def device_batch(self, out: Mapping[str, Any], device: str) -> dict[str, Any]:
        """The collated batch on `device`: `ENC_KEYS` (+ `premise_own_len`), `TREE_BATCH_KEYS` and
        `TREE_EXTRA_KEYS`. The flat `proof`, `spans` and the diagnostics stay on the host."""
        import torch

        from scmd.data.tree.assemble import TREE_EXTRA_KEYS
        from scmd.data.tree.types import TREE_BATCH_KEYS

        keys = (ENC_KEYS + (("premise_own_len",) if "premise_own_len" in out else ())
                + TREE_BATCH_KEYS + TREE_EXTRA_KEYS)
        return {k: torch.from_numpy(out[k]).to(device) for k in keys}

    def __call__(self, indices: Sequence[int]) -> dict[str, Any]:
        out = self.collate([self.assemble(int(i)) for i in indices])
        dev = self.device_batch(out, self.device)
        self.shapes.append((int(out["premise"].shape[1]), len(indices)))
        pl = out["premise_len"]
        self.canvases.append((int(out["canvas"].shape[1]), [
            (int(out["target_mask"][i].sum()), int(pl[i].sum()), int((pl[i] ** 2).sum()),
             int((pl[i] > 0).sum())) for i in range(len(indices))]))
        return dev

    def drain_shapes(self) -> list[tuple[int, int]]:
        out, self.shapes = self.shapes, []
        return out

    def drain_canvases(self) -> list[tuple[int, list[tuple[int, int, int, int]]]]:
        """Per batch, `(Ln canvas, [(target tokens, Σ slot tokens, Σ slot tokens², real slots)])`:
        `run.real_flops_per_example` prices the decoder at the canvas (`ScmdConfig.tree`)."""
        out, self.canvases = self.canvases, []
        return out

    def describe(self) -> dict[str, Any]:
        m = self.tree.manifest
        return {**self.inner.describe(), "source": "tree", "tree_sidecar": self.sidecar,
                "tree_format": m.get("format"), "tree_vocab_sha": m.get("vocab_sha"),
                "tree_vocab_doc_sha": m.get("vocab_doc_sha"),
                "tree_population_sha": m.get("population_sha"),
                "tree_population_shas": m.get("population_shas"), "n_cons": self.vocab.n_cons,
                "n_slots": self.vocab.n_slots, "tree_policy": self.policy, "tree_ar": self.ar,
                "tree_ln_cap": int(self.cfg.tree_ln), "self_id": self.self_id,
                "id_classes": {"token": int(sum(self.token_class)),
                               "const": int(sum(self.const_class))},
                # D27: the sampler's manifest entry carries the same `leaf_cats` summary
                "render_safe": {**self.legality.summary(), "tokenizer": self.tok_where,
                                "escape_grammar": "sampling only (per example)"}}

    # ── construction from a host ─────────────────────────────────────────────────────────────────
    @classmethod
    def from_host(cls, cfg: Any, spec: Any, *, device: str = "cpu",
                  model_cfg: Any = None) -> TreeSource:
        """Build the tree source for `spec` on host `cfg`. Every refusal is a `TreeError`."""
        from scmd.train import v5e as v5e_mod

        try:
            inner = v5e_mod.V5eSource.from_host(cfg, spec, device=device)
        except v5e_mod.V5eError as exc:
            raise TreeError(str(exc)) from exc
        tree = load_sidecar(cfg, spec, view=inner.shard, verify=True)
        mcfg = model_cfg if model_cfg is not None else model_config(spec.model_tier, tree.vocab)
        return cls(inner, tree, model_cfg=mcfg, policy=str(spec.tree_policy),
                   ar=(spec.arm == "ar"), device=device, sidecar=sidecar_dir(cfg, spec))


def tree_corpus_id(view_id: str, sidecar: str | Path) -> str:
    """The `corpus_id` a tree run on `view_id` with the sidecar at `sidecar` records — THE one
    definition, used by `identity` (what training writes into `TrainConfig.resolved()`, so into every
    checkpoint) and by `check_checkpoint_corpus` (what a draw compares a checkpoint against).

    A tree run's `corpus_id` is NOT its `view_id`: it folds the view with the sidecar manifest's
    sha256 (`identity`'s docstring says why). A consumer that compares a tree checkpoint's
    `corpus_id` to the bare `view_id` therefore refuses every tree checkpoint — the adversarial
    review's blocking finding against `v5e-draw` — and one that skipped the comparison would draw
    with a sidecar the model was never trained on. Recomputing this pins both."""
    from scmd.common.ids import sha256_file, sha256_obj

    m = Path(sidecar) / "manifest.json"
    if not m.is_file():
        raise TreeError(f"no scmd-tree/1 sidecar at {sidecar}")
    return sha256_obj({"view_id": str(view_id), "tree_sidecar_manifest_sha256": sha256_file(m)})


def check_checkpoint_corpus(corpus_id: str | None, *, view_id: str,
                            sidecar: str | Path | None = None) -> str:
    """Refuse a checkpoint not trained on this view — and, for a tree draw (`sidecar` given), not
    trained on THIS sidecar. Returns the `corpus_id` it expected. An unrecorded `corpus_id` (falsy)
    passes, as the flat draw path always let it.

    Flat (`sidecar` None): the checkpoint's `corpus_id` must be the `view_id` (`scmd.train.v5e`'s
    identity). A tree checkpoint drawn without its sidecar is refused with that as the reason.
    Tree: it must be `tree_corpus_id(view_id, sidecar)`. A flat checkpoint drawn as a tree, or a tree
    checkpoint drawn against a rebuilt sidecar (another vocabulary, another aligner) on the same view,
    is refused rather than sampled with tables it never learned."""
    vid = str(view_id)
    if sidecar:
        want = tree_corpus_id(vid, sidecar)
        what = f"view {vid[:16]}… + sidecar {sidecar} (tree corpus_id {want[:16]}…)"
    else:
        want, what = vid, f"view {vid[:16]}…"
    if corpus_id and str(corpus_id) != want:
        hint = ""
        if not sidecar and str(corpus_id) != vid:
            hint = (" — a code-tree checkpoint's corpus_id folds the view with its sidecar "
                    "(scmd.train.tree.tree_corpus_id); draw it with its sidecar")
        elif sidecar and str(corpus_id) == vid:
            hint = " — this is a FLAT checkpoint of the view (corpus_id == view_id)"
        raise TreeError(f"checkpoint trained on corpus_id {str(corpus_id)[:16]}…; this draw is "
                        f"{what}{hint}")
    return want


def identity(cfg: Any, spec: Any, *, gate: bool = False) -> dict[str, Any]:
    """`shard_identity` for a tree run: the v5e view's identity (`scmd.train.v5e.identity`, which
    also refuses a declared `n_examples` that is not the trainable count), plus the sidecar's.

    `corpus_id` folds the `view_id` with the sidecar manifest's sha256, because the batches are a
    function of both and `corpus_id` is what `TrainConfig.resolved()` carries into a checkpoint —
    so resuming into a rebuilt sidecar (another vocabulary, another aligner) on the same view is a
    `ConfigDrift` with a diff rather than a valid-looking run. The two halves are recorded beside it.
    """
    from scmd.common.ids import sha256_file
    from scmd.train import v5e as v5e_mod

    try:
        ident = v5e_mod.identity(cfg, spec, gate=gate)
    except v5e_mod.V5eError as exc:
        raise TreeError(str(exc)) from exc
    d = sidecar_dir(cfg, spec)
    if not (d / "manifest.json").is_file():
        raise TreeError(f"no scmd-tree/1 sidecar at {d}")
    m = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
    if m.get("view_id") != ident["view_id"]:
        raise TreeError(f"sidecar {d} was built on view {str(m.get('view_id'))[:16]}… and the run "
                        f"reads {str(ident['view_id'])[:16]}…")
    side_sha = sha256_file(d / "manifest.json")
    ident.update({"corpus_id": tree_corpus_id(ident["view_id"], d),
                  "tree_sidecar": str(d), "tree_sidecar_manifest_sha256": side_sha,
                  "tree_vocab_sha": m.get("vocab_sha"), "tree_format": m.get("format")})
    return ident


__all__ = ["ENC_KEYS", "POPULATION_FIXTURES", "TreeError", "TreeSource", "check_checkpoint_corpus",
           "id_classes", "identity", "load_sidecar", "model_config", "population_fixture_files",
           "population_shas", "sidecar_dir", "sidecar_vocab", "tree_corpus_id", "tree_layout"]
