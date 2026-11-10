"""A6's training source (X-083 phase 2, WP-E3): a v6 DV view, served per load as `DvExample`s.

WHAT THIS IS
────────────
`V5eSource`'s A6 twin. A v6 view stores PRE-ASSEMBLY streams; A6 does not assemble them into a D7
arm's ids (no η, no pointer ids, no core rows: rulings R5/R6) but SERIALISES each load in D8's order
and NUMBERS it (`scmd.data.view.allocate.DvSerializer.example` — the data half's contract,
`scmd.data.view.dv_example.DvExample`), and the model half's thin adapter (`scmd.train.dv.collate_dv`)
turns served examples into the batch `scmd.model.dv` reads. This module is only the seam:

  * PURE IN `(seed, epoch, row)`. `example(row)` is `DvSerializer.example(row, seed=run seed,
    epoch=bound epoch, capacity=|D|)`: the plan is the `none` arm's (R5; `allocate.assembler_for`, the
    same construction `cli2 dv-dump` and `tools/measure/dv_capacity.py` measured), the geometry cut
    is the view spec's, R13's stubs are on (`q5 = "stub"`). Nothing draws from a global RNG, so the
    epoch/position/resume semantics are `V5eSource`'s exactly: `set_epoch` binds the epoch, the
    index stream owns the order, and a resumed run serves the same examples (`[S11]`, tested across a
    new process).
  * REFUSALS ARE COUNTED, NEVER SILENTLY DROPPED. An example the producer refuses at load
    (`dynamic_capacity`, `unlinked_local`, …: an `Allocation` with reasons) is SKIPPED — the same
    skip at the same `(seed, epoch, row)` every time, so the stream's index digest still determines
    what trained — and counted in `stats` (`refused`, `refused:<reason>`), which every checkpoint
    event carries. A micro-batch whose every example was refused yields `{DV_EMPTY: n}`, which
    `DvObjective` scores as an empty micro-batch (`Trainer.run_step`'s `_empty_micro`: added, never
    backward-ed).
  * THE RUN CONTRACT (`dv_contract`), before the lease: a DV tier reads a DV view only (the spec's
    `[dv]` table) and a non-DV tier never reads one (`scmd.train.v5e.contract`); `dynamic_size` is the
    view's pinned `|D|` (`[dv] capacity`) AND the measurement record's
    (`config/views/dv_capacity.json`); R13's stubs and R14's coupling are on; the tokenizer is the
    view's artifact, re-derived (`repo_cst2k_id`) and a DYNAMIC-LOCALS card (`cst2k_v6dv`: R15, A6's
    own tokenizer); `V`, `Lt`, `Ly`, `Lp` are the model's; no index pool, no core rows, no role
    table. `k_max` and the view's audited H are not A6's (an entry count is the example's, `≤ k ≤
    |D|`), and are recorded, not compared.
  * K-BUCKETING and LENGTH-BUCKETING keep their v5e meaning. `final_k` keys the bucketed stream on
    the example's ENTRY count rounded up to a power of two (the encoder's `K` axis is the batch's
    largest entry count, `collate_dv`), and `len_bucket` cuts the proof canvas to the batch's own
    power-of-two bucket (never a sampling batch's: that would leak the gold length).
"""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Any, Mapping, Sequence

from scmd.train.v5e import (Load, V5eError, VIEW_FORMAT, check_view_id, cst2k_artifact_dir,
                            read_manifest, repo_cst2k_id, train_universe, view_code_check, view_spec)

#: Where R7's |D| measurement is recorded (provisional until re-measured on A6's own view).
CAPACITY_RECORD = "config/views/dv_capacity.json"
#: `final_k`'s smallest bucket (the v5e view's smallest K bucket).
K_BUCKET_MIN = 16
#: `len_bucket`'s smallest proof canvas (`V5eSource._bucket`'s).
LY_BUCKET_MIN = 16


class DvSourceError(V5eError):
    """An A6 view and a run disagree. A `V5eError`, so `run.py` re-raises it as a `RunError`."""


# ══ the run contract ═════════════════════════════════════════════════════════════════════════════
def is_dv_view(manifest: Mapping[str, Any]) -> bool:
    """Is this v6 view A6's? Decided by its spec's `[dv]` table and nothing else."""
    try:
        return view_spec(manifest).dv is not None
    except Exception:  # noqa: BLE001 - a manifest without a readable spec is not A6's
        return False


def capacity_record(root: str | Path | None = None) -> dict[str, Any] | None:
    """`config/views/dv_capacity.json` (R7's measurement record), or None when absent."""
    from scmd.common.paths import repo_root

    p = Path(root or repo_root()) / CAPACITY_RECORD
    if not p.is_file():
        return None
    return json.loads(p.read_text(encoding="utf-8"))


def artifact_is_dynamic(artifact: str | Path | None) -> bool:
    """Is the cst2k artifact a view names A6's dynamic-locals tokenizer (its card's
    `rule.dynamic_locals`, R15)? False for an absent artifact."""
    from scmd.data.view.allocate import _is_dynamic

    return _is_dynamic(str(cst2k_artifact_dir(artifact)))


def dv_contract(manifest: Mapping[str, Any], model_cfg: Any, *, tokenizer_key: str,
                tier_label: str = "", capacity_doc: Mapping[str, Any] | None = None
                ) -> tuple[dict[str, Any], list[str]]:
    """`(info, problems)`: everything A6's view and a DV model tier must agree on (module docstring).
    Empty `problems` means the contract holds. Pure: reads the manifest, the config, this repo's cst2k
    card and the capacity record (`capacity_doc`, default `config/views/dv_capacity.json`)."""
    problems: list[str] = []
    tok = manifest.get("tokenizer") or {}
    spec = view_spec(manifest)
    v_shard = int(tok.get("vocab_size") or 0)
    v_tok = int(model_cfg.vocab_size)
    info: dict[str, Any] = {
        "format": manifest.get("format"), "view_stage": manifest.get("stage"),
        "view_id": (manifest.get("view") or {}).get("view_id"),
        "database_id": (manifest.get("view") or {}).get("database_id"),
        "shard_tokenizer": tok.get("name"), "shard_tokenizer_id": str(tok.get("tokenizer_id", ""))[:16],
        "shard_tokenizer_stage": tok.get("stage"), "shard_vocab_size": v_shard,
        "model_vocab_size": v_tok, "model_v_out": int(model_cfg.v_out), "model_n_core": 0,
        "arm": "none (R5: the core takes D-ids; A6's plan is the none arm's)",
        "dv": True, "model_dynamic_size": int(getattr(model_cfg, "dynamic_size", 0)),
    }
    if not getattr(model_cfg, "dv", False):
        problems.append(f"model tier {tier_label!r} is not a DV tier: dv_contract is A6's")
        return info, problems
    dvt = spec.dv
    if dvt is None:
        problems.append(f"model tier {tier_label!r} is a DV tier (A6) and the view has no [dv] table: "
                        "A6 trains on its OWN view (`config/views/v6a-ml-cst2k-dv-encode.toml`: "
                        "cst2k_v6dv, V-1/V-2 links, the sidecar, [dv]); a v6 view's locals are named "
                        "rows a DV model never reads")
        return info, problems
    cap = int(dvt["capacity"])
    info.update(view_dv_capacity=cap, view_dv_stubs=bool(dvt["stubs"]),
                view_dv_couple_decl_uses=bool(dvt["couple_decl_uses"]))
    if cap != int(model_cfg.dynamic_size):
        problems.append(f"the view pins |D| = {cap} ([dv] capacity) and model tier {tier_label!r} has "
                        f"dynamic_size = {model_cfg.dynamic_size}: D7 refuses k > |D| at collate, so the "
                        "two are one number (R7)")
    rec = capacity_doc if capacity_doc is not None else capacity_record()
    if rec is not None:
        info["capacity_record"] = {"dynamic_size": rec.get("dynamic_size"), "status": rec.get("status")}
        if int(rec.get("dynamic_size") or 0) != cap:
            problems.append(f"{CAPACITY_RECORD} records |D| = {rec.get('dynamic_size')} and the view "
                            f"pins {cap}: R7's measurement and the view disagree (re-measure, then move "
                            "both in one commit)")
    if not dvt["stubs"]:
        problems.append("the view's [dv] stubs = false: R13 (named-but-unshown constants are stub "
                        "entries) is the only Q5 the model half implements; under `refuse` 99.997% "
                        "of loads are refused")
    if not dvt["couple_decl_uses"]:
        problems.append("the view's [dv] couple_decl_uses = false: R14 couples each proof declaration "
                        "with its uses at draw time, and DvObjective implements nothing else")
    if int(getattr(model_cfg, "index_pool", 0)) or int(getattr(model_cfg, "n_core", 0)):
        problems.append(f"model tier {tier_label!r} carries an index pool or core rows: A6 has neither")
    if tokenizer_key != "cst2k" or tok.get("name") != "cst2k":
        problems.append(f"data.tokenizer = {tokenizer_key!r} and the view was encoded by "
                        f"{tok.get('name')!r}: A6 trains on cst2k_v6dv only")
    else:
        art = spec.tokenizer_artifact
        info["run_tokenizer_artifact"] = str(cst2k_artifact_dir(art))
        try:
            want = repo_cst2k_id(art)
        except V5eError as exc:
            problems.append(f"A6's tokenizer: {exc} (fit it: "
                            "`doc/v6-view-build-2026-10-19/pipelines/dv_pipeline.sh`)")
            want = None
        if want is not None:
            info["run_tokenizer_id"] = want[:16]
            if str(tok.get("tokenizer_id", "")) != want:
                problems.append(f"the view was encoded with cst2k {str(tok.get('tokenizer_id'))[:16]} "
                                f"and this repo's {cst2k_artifact_dir(art)} is {want[:16]}")
            if not artifact_is_dynamic(art):
                problems.append(f"{cst2k_artifact_dir(art)} is not a dynamic-locals cst2k (its card has "
                                "no rule.dynamic_locals): A6's tokenizer drops the static local rows "
                                "(R15), and a DV model reads a local only through its binder")
    if not 0 < v_shard <= v_tok:
        problems.append(f"the view's tokenizer has V = {v_shard} and model tier {tier_label!r} "
                        f"V_tok = {v_tok}: the view's ids must sit inside the model's vocabulary")
    elif manifest.get("stage") == "encode" and v_shard != v_tok:
        problems.append(f"an encode-stage view's V ({v_shard}) must be the model's V_tok ({v_tok})")
    self_id = tok.get("self_id")
    if self_id is None or not 0 <= int(self_id) < max(v_shard, 1):
        problems.append(f"the view's ⟨self⟩ id {self_id!r} is not a token of its own vocabulary")
    for key, want_v in (("lt", spec.lt), ("ly", spec.ly), ("lp", spec.lp)):
        got = int(getattr(model_cfg, key))
        info[f"view_{key}"] = int(want_v)
        if got != int(want_v):
            problems.append(f"model tier {tier_label!r} has {key} = {got} and the view was built at "
                            f"{key} = {want_v}")
    info["view_k_max_not_used"] = int(spec.k_max)
    info["view_index_pool_not_used"] = int(spec.index_pool)
    if int(getattr(model_cfg, "n_roles", 0)):
        problems.append(f"model tier {tier_label!r} has n_roles = {model_cfg.n_roles}: the A6 "
                        "contract (`scmd-dv-example/1`) carries no per-entry row kind")
    return info, problems


# ══ the source ═══════════════════════════════════════════════════════════════════════════════════
def _pow2(n: int, lo: int, hi: int | None = None) -> int:
    w = lo
    while w < n:
        w *= 2
    return w if hi is None else min(w, hi)


#: the per-entry-token keys of an A6 batch and their padding value (`collate_dv`'s)
_ENTRY_TOKEN_KEYS = (("premise", 0), ("p_kind", 0), ("p_decl", False), ("p_entry", -1), ("p_first", -1))


def _pad_entry_axis(out: dict[str, Any], lp: int) -> dict[str, Any]:
    """Pad every per-entry-token tensor to the model's `Lp` (a tier WITHOUT `slot_pack`: its slot
    pass reads exactly `Lp` positions per entry; `collate_dv` pads to the batch's widest entry, which
    a packed tier reads as is). Padding only: `premise_len` is untouched, so nothing new is real."""
    import torch

    w = int(out["premise"].shape[2])
    if w >= lp:
        return out
    out = dict(out)
    for key, fill in _ENTRY_TOKEN_KEYS:
        t = out[key]
        pad = torch.full((*t.shape[:2], lp - w), fill, dtype=t.dtype)
        out[key] = torch.cat([t, pad], dim=2)
    return out


class DvSource:
    """Index list -> one collated A6 batch on the device. Pure in `(seed, epoch, row)`."""

    #: read by `build_runner`, the in-loop eval and the draw CLI: this source serves A6 batches
    is_dv = True

    def __init__(self, shard: Any, serializer: Any, *, model_cfg: Any, seed: int,
                 universe: Sequence[int] | None = None, device: str = "cpu",
                 k_bucket: bool = False, len_bucket: bool = False,
                 info: Mapping[str, Any] | None = None, splits_doc: Mapping[str, Any] | None = None,
                 split_names: Sequence[str] = ()) -> None:
        self.shard = shard
        self.ser = serializer
        self.cfg = model_cfg
        self.seed = int(seed)
        self.device = device
        self.capacity = int(model_cfg.dynamic_size)
        self.k_bucket = bool(k_bucket)
        self.len_bucket = bool(len_bucket)
        self.universe = None if universe is None else tuple(int(i) for i in universe)
        self.n_examples = len(shard) if self.universe is None else len(self.universe)
        self.ds = Load(self.seed, 0)
        self.info = dict(info or {})
        self.splits_doc = splits_doc
        self.split_names = tuple(split_names)
        self.stats: Counter = Counter()
        self.shapes: list[tuple[int, int]] = []
        self.canvases: list[tuple[int, list[tuple[int, int, int, int]]]] = []
        #: never set on an A6 source (the WP-H control is a v5e assembler ablation); kept so a caller
        #: reading `V5eSource`'s field reads this one alike
        self.ablation: str | None = None
        self.hard_drop: dict[str, Any] = {"n_dropped": 0, "view": "an A6 view has no BM25 cache: "
                                          "distractors are the view's own draw (`draw` in its spec)"}

    # ── epochs (V5eSource's) ─────────────────────────────────────────────────────────────────────
    def set_epoch(self, epoch: int) -> None:
        self.ds = Load(self.seed, int(epoch))

    def set_heldout_epoch(self, epoch: int) -> None:
        self.set_epoch(epoch)

    @property
    def epoch(self) -> int:
        return self.ds.epoch

    # ── rows ─────────────────────────────────────────────────────────────────────────────────────
    def example(self, row: int, *, epoch: int | None = None, seed: Any = None) -> Any:
        """Row `row` at the bound epoch (or `epoch`), the run seed (or `seed`, a draw's load): the
        served `DvExample`, or the refused `Allocation` (`.refused`, `.reasons`).

        One refusal is the TRAINER's, not the producer's (whose code is the frozen view's): a proof
        use of a target declaration of a non-local kind (`scmd.train.dv.target_binder_kind_ok`, WP-M
        V15-04) is read as a refused load, reason `target_binder_kind`, so every consumer —
        `serve`'s counter, R9's real rows, the in-loop eval, the draw path — skips and counts it
        instead of collating a `-inf` gold."""
        from types import SimpleNamespace

        from scmd.train.dv import target_binder_kind_ok

        x = self.ser.example(int(row), seed=self.seed if seed is None else seed,
                             epoch=self.ds.epoch if epoch is None else int(epoch),
                             capacity=self.capacity)
        if not getattr(x, "refused", False) and not target_binder_kind_ok(x):
            return SimpleNamespace(refused=True, reasons=("target_binder_kind",), i=int(row))
        return x

    def final_k(self, epoch: int, row: int) -> int:
        """The K-bucket key: the served example's ENTRY count rounded up to a power of two (at least
        `K_BUCKET_MIN`), the axis `collate_dv` pads the batch's entries to; 0 for a refused load (it
        is skipped at collate, so its bucket only decides which micro-batch skips it)."""
        x = self.example(row, epoch=epoch)
        if getattr(x, "refused", False):
            return 0
        return _pow2(len(x.entries), K_BUCKET_MIN)

    def collate(self, examples: Sequence[Any], *, sampling: bool = False) -> dict[str, Any]:
        """`collate_dv` at the MODEL's static vocabulary and geometry, the `|D|` contract checked.
        With `len_bucket` (never for a SAMPLING batch, whose canvas is the model's `Ly`) the proof
        canvas is the batch's own power-of-two bucket, one position past its longest proof (for the
        `<eos>` terminator)."""
        out, counts = self._collate_pure(examples, sampling=sampling)
        self.stats.update(counts)
        return out

    def _collate_pure(self, examples: Sequence[Any], *,
                      sampling: bool = False) -> tuple[dict[str, Any], Counter]:
        """`collate`'s batch and the `stats` increments it owes, touching no state of the source —
        so a forked worker (`scmd.train.prefetch`) can run it and the parent books the counts."""
        from scmd.train.dv import collate_dv

        c = self.cfg
        counts: Counter = Counter()
        ly = int(c.ly)
        if self.len_bucket and not sampling:
            p_len = max(sum(1 for r in x.rank if r == 2) for x in examples)
            ly = _pow2(min(p_len + 1, int(c.ly)), LY_BUCKET_MIN, int(c.ly))
            counts[f"canvas_ly{ly}"] += 1
        out = collate_dv(examples, v_out=int(c.v_out), ly=ly, lt=int(c.lt), lp=int(c.lp),
                         dynamic_size=self.capacity)
        if not getattr(c, "slot_pack", False):
            out = _pad_entry_axis(out, int(c.lp))
        counts["examples"] += len(examples)
        counts[f"batches_k{_pow2(int(out['premise'].shape[1]), K_BUCKET_MIN)}"] += 1
        counts["stubs"] += sum(1 for x in examples for e in x.entries if e.stub)
        return out, counts

    def serve(self, indices: Sequence[int], *, epoch: int | None = None,
              seed: Any = None) -> tuple[list[Any], Counter]:
        """The served examples of `indices` (in order) and the refusals, by reason, of the rest."""
        served, refused = [], Counter()
        for i in indices:
            x = self.example(int(i), epoch=epoch, seed=seed)
            if getattr(x, "refused", False):
                refused["refused"] += 1
                for r in x.reasons:
                    refused[f"refused:{r}"] += 1
                continue
            served.append(x)
        return served, refused

    def device_batch(self, out: Mapping[str, Any], device: str) -> dict[str, Any]:
        """A collated batch on `device`: every tensor moved, `spans` and `dv_layout` as they are."""
        import torch

        return {k: (v.to(device) if isinstance(v, torch.Tensor) else v) for k, v in out.items()}

    def __call__(self, indices: Sequence[int]) -> dict[str, Any]:
        return self.finish(self.assemble_cpu(indices, epoch=self.ds.epoch))

    # ── the training batch in two halves (`scmd.train.prefetch`) ──────────────────────────────────
    def assemble_cpu(self, indices: Sequence[int], *, epoch: int) -> dict[str, Any]:
        """The CPU half of `__call__` for `indices` at `epoch` and the run seed: the served rows'
        collated batch (or `None` when every row was refused) and every `stats` increment the call
        owes, as data. Pure in `(seed, epoch, indices)` and touching no state of the source, so a
        forked worker computes exactly what the inline call would (`test_train_prefetch.py`)."""
        served, refused = self.serve(indices, epoch=int(epoch))
        if not served:
            return {"n": len(indices), "refused": refused, "out": None, "counts": Counter()}
        out, counts = self._collate_pure(served)
        return {"n": len(indices), "refused": refused, "out": out, "counts": counts}

    def finish(self, a: Mapping[str, Any]) -> dict[str, Any]:
        """The parent half: book `a`'s counts, record the batch's shape and canvases, and move it to
        the device — `__call__`'s side effects, in `__call__`'s order."""
        from scmd.model.objective import DV_EMPTY

        self.stats.update(a["refused"])
        out = a["out"]
        if out is None:
            self.stats["empty_micro_batches"] += 1
            return {DV_EMPTY: int(a["n"])}
        self.stats.update(a["counts"])
        served = int(out["premise"].shape[0])
        dev = self.device_batch(out, self.device)
        self.shapes.append((int(out["premise"].shape[1]), served))
        pl = out["premise_len"]
        self.canvases.append((int(out["proof"].shape[1]), [
            (int(out["target_mask"][i].sum()), int(pl[i].sum()), int((pl[i] ** 2).sum()),
             int((pl[i] > 0).sum())) for i in range(served)]))
        return dev

    def drain_shapes(self) -> list[tuple[int, int]]:
        out, self.shapes = self.shapes, []
        return out

    def drain_canvases(self) -> list[tuple[int, list[tuple[int, int, int, int]]]]:
        out, self.canvases = self.canvases, []
        return out

    def describe(self) -> dict[str, Any]:
        return {**self.info, "n_examples": self.n_examples, "k_bucket": self.k_bucket,
                "len_bucket": self.len_bucket, "split": list(self.split_names),
                "load_seed": self.seed, "dynamic_size": self.capacity,
                "layout": {"V_tok": int(self.cfg.vocab_size), "V_out": int(self.cfg.v_out),
                           "joint": "[V_out | K entries | Lt | Ly | 4 allocate] (scmd.model.dv.DvLayout)"}}

    # ── construction from a host ─────────────────────────────────────────────────────────────────
    @classmethod
    def from_host(cls, cfg: Any, spec: Any, *, device: str = "cpu", tokens: Any = None,
                  k_choices: Sequence[int] | None = None,
                  capacity_doc: Mapping[str, Any] | None = None) -> DvSource:
        """Build the A6 source for `spec` on host `cfg`. Every refusal is a `DvSourceError`.
        `tokens` (`allocate.DvTokens`) defaults to the view's own tokenizer (`allocate.tokens_for`
        on the artifact the view names); a test hands its own."""
        from scmd.data.view.allocate import DvSerializer, assembler_for, role_table, tokens_for
        from scmd.data.view.shard2 import Shard2
        from scmd.model.scmd import TIERS

        if k_choices or getattr(spec, "k_choices", ""):
            raise DvSourceError("data.k_choices draws a pre-v5e arity; an A6 example's entry count "
                                "is its own serialisation's")
        root = Path(cfg.shard_root) / spec.shard
        man = read_manifest(root)
        if man is None or man.get("format") != VIEW_FORMAT:
            raise DvSourceError(f"{root} is not an {VIEW_FORMAT} view")
        check_view_id(getattr(spec, "view_id", ""), man, shard=spec.shard)
        mcfg = TIERS[spec.model_tier]
        info, problems = dv_contract(man, mcfg, tokenizer_key=spec.tokenizer,
                                     tier_label=spec.model_tier, capacity_doc=capacity_doc)
        if problems:
            raise DvSourceError("REFUSED — the A6 view and this run disagree: " + " · ".join(problems))
        vspec = view_spec(man)
        shard = Shard2(root, verify=True)
        universe, doc = train_universe(root, shard, spec.split_names)
        pool = list(universe) if universe is not None else None
        if tokens is None:
            tokens = tokens_for(shard, str(cst2k_artifact_dir(vspec.tokenizer_artifact)))
        ser = DvSerializer(shard, tokens, assembler=assembler_for(shard, pool_rows=pool),
                           geometry=(vspec.lt, vspec.lp, vspec.ly), q5="stub",
                           role_of=role_table(shard))
        info.update(view_code_check(man))
        info["pool_rows"] = "train" if pool is not None else "all"
        info["q5"] = "stub (R13)"
        return cls(shard, ser, model_cfg=mcfg, seed=int(spec.seed), universe=universe, device=device,
                   k_bucket=bool(getattr(spec, "k_bucket", False)),
                   len_bucket=bool(getattr(spec, "len_bucket", False)), info=info, splits_doc=doc,
                   split_names=spec.split_names)


def calibration_rows(source: DvSource, n: int, *, epoch: int = 0, scan: int = 256) -> list[Any]:
    """The first `n` SERVED examples of the source's universe at `epoch`, in universe order — the
    real sample R9's DV solve reads before a run trains (`scmd.train.run.build_runner`). Deterministic:
    a function of the view, the run seed and the epoch; scans at most `scan` rows."""
    rows = list(source.universe) if source.universe is not None else list(range(len(source.shard)))
    out = []
    for i in rows[:scan]:
        x = source.example(i, epoch=epoch)
        if not getattr(x, "refused", False):
            out.append(x)
            if len(out) >= n:
                break
    if not out:
        raise DvSourceError(f"none of the first {min(scan, len(rows))} rows is served at epoch {epoch}: "
                            "R9 has nothing to calibrate on")
    return out


__all__ = ["CAPACITY_RECORD", "DvSource", "DvSourceError", "artifact_is_dynamic", "calibration_rows",
           "capacity_record", "dv_contract", "is_dv_view"]
