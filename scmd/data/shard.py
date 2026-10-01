"""Shard schema v1 — ragged `uint16` arrays on disk plus one JSON manifest.

WHY NOT A DATAFRAME
───────────────────
node1 has numpy and torch and nothing else; pyarrow and duckdb are not going on the training host
for the same reason `tokenizers` is not (§2.2's throughput figures are comparable only while the
environment stays pinned by the project). A memmapped ragged array is three files and a length
index, it opens in microseconds, and a dataloader worker pays no deserialisation at all.

`V + K_MAX <= 32,832 < 65,536`, so every id fits `uint16` — which is the reason the layout is worth
having: 182,250 examples of ~4,600 tokens is 1.7 GB at 2 bytes and 3.3 GB at 4.

THE ONE NON-OBVIOUS CHOICE, AND IT IS LOAD-BEARING
──────────────────────────────────────────────────
A proof label stores `V + j` where `j` indexes **this example's dependency list**, NOT the BASE slot
the premise will occupy. Slots are reshuffled every epoch (§7.1), so slot-indexed labels would mean
re-tokenising 182,250 proofs a hundred times. Dep-indexed labels make the per-epoch relabel one
gather: `slot_of[j]` is drawn once per example per epoch and applied to the label array.

WHAT THE MANIFEST IS FOR
────────────────────────
`Lp`, `Lt`, `Ly`, `K_MAX` and `V` are recorded IN the manifest and checked on open. S6 moved `Lp`
from 32 to 64 without a schema bump, and this is what makes that safe: a reader built for one budget
refuses a shard built for another instead of silently reading 32 tokens of a 64-token slot. The
version number would not have caught it — the format did not change, the geometry did.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Final, Iterator, Sequence, Mapping

from scmd.common.ids import sha256_file
from scmd.common.schemas import (D_MAX, K_MAX, LP, LT, LY, NAME_LP, SHARD_SCHEMA,
                                 VOCAB_SIZES, out_dim)

#: The ragged arrays `write_shard` writes — one `.u16` + one `.off` each, one row per example, so
#: a reader can slice without parsing anything. Until S25 this tuple listed a `dep_index` that was
#: never written and never read (a leftover from a design where the relabel lived on disk); it is
#: corrected in the commit that makes the tuple load-bearing, because `spans` is OPTIONAL — a
#: pre-S25 shard has five arrays, a spans-bearing one has six, and `ShardReader` treats the
#: difference as a capability (`has_spans`), never an error. `prov` is the seventh and follows the
#: same rule with one difference stated in `write_shard`: a PARTIAL `prov` array is refused, because
#: a join that silently covers some rows is worse than no join at all.
ARRAYS: Final[tuple[str, ...]] = ("target", "proof", "premise", "premise_len", "spans", "prov")
#: The arrays every shard has, whatever its vintage — what `write_shard` streams unconditionally.
CORE_ARRAYS: Final[tuple[str, ...]] = ("target", "proof", "premise", "premise_len")
MANIFEST: Final[str] = "manifest.json"


class ShardError(ValueError):
    """A shard cannot be read as written — wrong schema, wrong geometry, or a broken index."""


@dataclass
class ShardGeometry:
    """The sequence budget a shard was built for. Checked on open, never inferred."""

    vocab_size: int
    lp: int = LP
    lt: int = LT
    ly: int = LY
    k_max: int = K_MAX
    d_max: int = D_MAX
    #: The part of `lp` reserved for a slot's randomised name (S8b). The arrays hold each premise's
    #: REST — everything after the name — truncated to `lp - name_lp`, because the name is drawn per
    #: example and cannot be baked in. A reader that ignored this would see slots that fit `lp` and
    #: silently assemble ones that do not.
    name_lp: int = NAME_LP

    def as_dict(self) -> dict[str, Any]:
        return dict(self.__dict__)

    def check(self) -> None:
        if self.vocab_size not in VOCAB_SIZES:
            raise ShardError(f"vocab_size {self.vocab_size} is not one of {VOCAB_SIZES}")
        if out_dim(self.vocab_size, self.k_max) >= 65536:
            raise ShardError(
                f"V + K_MAX = {out_dim(self.vocab_size, self.k_max)} does not fit uint16; the "
                "whole layout depends on that and a silent wrap would train on garbage")
        for name, v in (("lp", self.lp), ("lt", self.lt), ("ly", self.ly), ("k_max", self.k_max)):
            if v <= 0:
                raise ShardError(f"{name} must be positive, got {v}")
        if not 0 < self.name_lp < self.lp:
            raise ShardError(
                f"name_lp {self.name_lp} must leave room inside lp {self.lp}: a slot is "
                "`<name><rest>` and both halves have to fit")

    def assert_current(self) -> None:
        """Refuse a shard built for a different budget than this checkout's.

        The failure this prevents: S6 moved `Lp` 32 -> 64 and the format did not change, so a
        version check would have passed and a reader would have taken 32 tokens of a 64-token slot.
        """
        want = ShardGeometry(vocab_size=self.vocab_size)
        for k in ("lp", "lt", "ly", "k_max", "d_max", "name_lp"):
            if getattr(self, k) != getattr(want, k):
                raise ShardError(
                    f"shard was built with {k}={getattr(self, k)} and this checkout has "
                    f"{getattr(want, k)}. Rebuild the shards or check out the matching commit; "
                    "reading it anyway would silently truncate or over-read every example.")


@dataclass
class Manifest:
    """Everything needed to reproduce a shard, and everything needed to refuse a wrong one."""

    schema: int
    corpus_id: str
    tokenizer_id: str
    geometry: ShardGeometry
    n_examples: int
    split: str
    seed: int
    #: `array name -> sha256`. What `shard_manifest_sha` in a checkpoint ultimately hashes.
    array_sha: dict[str, str] = field(default_factory=dict)
    #: free-form, additive-only — the v1 escape hatch (`scmd.common.schemas`).
    extra: dict[str, Any] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        d = dict(self.__dict__)
        d["geometry"] = self.geometry.as_dict()
        return d

    @classmethod
    def from_dict(cls, d: dict[str, Any]) -> Manifest:
        if int(d.get("schema", -1)) != SHARD_SCHEMA:
            raise ShardError(
                f"shard schema {d.get('schema')} against this reader's {SHARD_SCHEMA}. There is no "
                "best-effort path: a shard from another major is not partially readable.")
        g = dict(d["geometry"])
        return cls(schema=int(d["schema"]), corpus_id=d["corpus_id"],
                   tokenizer_id=d["tokenizer_id"], geometry=ShardGeometry(**g),
                   n_examples=int(d["n_examples"]), split=d["split"], seed=int(d["seed"]),
                   array_sha=dict(d.get("array_sha") or {}), extra=dict(d.get("extra") or {}))


def vocab_contract(shard_dir: str | Path, *, tokenizer_key: str,
                   model_vocab_size: int | None = None,
                   tier_label: str = "",
                   model_target_pointers: bool | None = None) -> tuple[dict[str, Any], list[str]]:
    """GAP-RUNS-016's two comparisons, shared by every entrypoint that opens a shard.

    `scmd.train.run.check_shard_vocab_contract` refuses a TRAINING run on any problem this returns;
    `ShardSource.from_host` enforces it for every consumer (the eval tools included), with the
    forensic relaxations documented there. The strings are the user-facing refusal text, so they
    live here once rather than diverging per caller.

    Returns `(info, problems)`. `problems` empty means the contract holds. Raises `ShardError` for
    a missing or unreadable manifest — the caller decides what that refusal is called.
    """
    from scmd.common.ids import tokenizer_id as _tokenizer_id
    from scmd.tok.artifacts import artifact_path

    mp = Path(shard_dir) / MANIFEST
    if not mp.is_file():
        raise ShardError(f"no {MANIFEST} under {Path(shard_dir)}")
    try:
        man = Manifest.from_dict(json.loads(mp.read_text(encoding="utf-8")))
    except (KeyError, ValueError) as exc:
        raise ShardError(f"unreadable manifest: {exc}") from exc
    run_tok = _tokenizer_id(artifact_path(tokenizer_key))
    problems: list[str] = []
    if man.tokenizer_id != run_tok:
        problems.append(
            f"data.tokenizer = {tokenizer_key!r} ({run_tok[:16]}) is not the tokenizer the shard "
            f"was encoded with ({man.tokenizer_id[:16]}). Every id in the shard, pointer labels "
            f"included, means what THAT tokenizer says; a run reads them as this one says")
    if model_vocab_size is not None and int(man.geometry.vocab_size) != int(model_vocab_size):
        problems.append(
            f"model tier {tier_label!r} has vocab_size {int(model_vocab_size)} and the "
            f"shard's geometry says {int(man.geometry.vocab_size)}: pointer labels are "
            f"`{int(man.geometry.vocab_size)} + slot` in the arrays and the model would read them "
            f"as tokens (or, the other way, read tokens as pointers)")
    shard_tp = bool((man.extra or {}).get("target_pointers"))
    if model_target_pointers is not None and bool(model_target_pointers) != shard_tp:
        problems.append(
            f"model tier {tier_label!r} has target_pointers={bool(model_target_pointers)} and the "
            f"shard's manifest says target_pointers={shard_tp} (corpus_v5c): a model that does not "
            "expect target pointers indexes its vocabulary embedding with them, and one that does "
            "expects ids the shard never wrote")
    info: dict[str, Any] = {"shard_tokenizer_id": man.tokenizer_id[:16],
                            "shard_vocab_size": int(man.geometry.vocab_size),
                            "run_tokenizer_id": run_tok[:16]}
    if model_vocab_size is not None:
        info["model_vocab_size"] = int(model_vocab_size)
    info["shard_target_pointers"] = shard_tp
    return info, problems


@dataclass
class Example:
    """One training instance, before it becomes rows in five arrays.

    `proof` holds `V + j` at a premise position, where `j` indexes `deps` — see the module
    docstring. `premise` is the concatenation of the K rendered premise token sequences, and
    `premise_len` says where each one ends, because they are ragged and padding them to `Lp` on
    disk would cost 64 x Lp uint16 per example whether or not the slots are used.
    """

    decl: str
    target: Sequence[int]
    proof: Sequence[int]
    premises: Sequence[Sequence[int]]
    deps: Sequence[str]
    #: Tactic spans as `[tok_start, tok_end)` pairs over `proof` — the FINAL label sequence, which
    #: is what `noise.corrupt` masks (S25 / GAP-M5-007). Defaulted so every pre-S25 constructor
    #: stays valid; `()` is also the honest value for a term-mode proof, which has no tactics.
    spans: Sequence[tuple[int, int]] = ()
    #: The example's `_decl_ord` — its index among ALL declarations of `records.jsonl` — as a
    #: `(hi, lo)` uint16 pair, because the whole layout is uint16 and 891,497 does not fit in one.
    #: `()` means the build did not carry provenance, which `write_shard` accepts only if NO row
    #: carries it. This is what lets a consumer join a shard row back to the record it came from
    #: EXACTLY: `decls.txt` is not unique, so a name is not a key on this corpus.
    prov: Sequence[int] = ()
    #: A v5d VIEW's gold BASE (plan D-1): each dep's database `const_id` as a `(hi, lo)` uint16
    #: pair, in `deps` order, so `len(gold) == 2 * len(deps)`. None means the build carries no ids
    #: (every pre-view shard). `()` is a carried, empty BASE. `write_shard` takes every row or none,
    #: as it does for `prov`: a BASE half the rows can be joined by id is the name join v5d removes.
    gold: Sequence[int] | None = None

    def check(self, geom: ShardGeometry) -> None:
        if len(self.target) > geom.lt:
            raise ShardError(f"{self.decl}: target is {len(self.target)} tokens, Lt is {geom.lt}")
        if len(self.proof) > geom.ly:
            raise ShardError(f"{self.decl}: proof is {len(self.proof)} tokens, Ly is {geom.ly}")
        prev = -1
        for s, e in self.spans:
            if not (0 <= s < e <= len(self.proof)):
                raise ShardError(f"{self.decl}: span [{s}, {e}) outside a "
                                 f"{len(self.proof)}-token proof")
            if s < prev:
                raise ShardError(f"{self.decl}: spans are not sorted by start ({s} after {prev})")
            prev = s
        if len(self.prov) not in (0, 2):
            raise ShardError(f"{self.decl}: prov is {len(self.prov)} values, expected 0 or a "
                             "(hi, lo) pair")
        for v in self.prov:
            if not (0 <= int(v) < 65536):
                raise ShardError(f"{self.decl}: prov value {v} is not a uint16")
        if self.gold is not None:
            if len(self.gold) != 2 * len(self.deps):
                raise ShardError(f"{self.decl}: gold holds {len(self.gold)} values for "
                                 f"{len(self.deps)} deps, expected one (hi, lo) pair each")
            for v in self.gold:
                if not (0 <= int(v) < 65536):
                    raise ShardError(f"{self.decl}: gold value {v} is not a uint16")
        if len(self.premises) > geom.k_max:
            raise ShardError(f"{self.decl}: {len(self.premises)} premises, K_MAX is {geom.k_max}")
        if len(self.premises) != len(self.deps):
            raise ShardError(f"{self.decl}: {len(self.premises)} rendered vs {len(self.deps)} deps")
        for i, p in enumerate(self.premises):
            # The REST, not the whole slot: the name is prepended per example at assembly, and its
            # budget is `name_lp`. Checking against `lp` here would pass a rest that cannot fit a
            # name beside it — a slot silently truncated one layer down, at every epoch.
            if len(p) > geom.lp - geom.name_lp:
                raise ShardError(f"{self.decl}: premise {i} rest is {len(p)} tokens, and Lp "
                                 f"{geom.lp} minus the name budget {geom.name_lp} is "
                                 f"{geom.lp - geom.name_lp}")
        v = geom.vocab_size
        # The TARGET may carry pointers too (corpus_v5c, ruling 2, 2026-09-26): the same convention
        # and the same two checks. A pre-v5c target has no id >= V, so this is inert for it.
        for part, ids in (("proof", self.proof), ("target", self.target)):
            for j in ids:
                if j >= v + geom.k_max:
                    raise ShardError(f"{self.decl}: {part} id {j} is past V + K_MAX")
                if j >= v and (j - v) >= len(self.deps):
                    raise ShardError(
                        f"{self.decl}: {part} points at dep {j - v} of {len(self.deps)}. Labels "
                        "are DEP-indexed, not slot-indexed — see the module docstring.")


#: What `prov` holds. `decl_ords()` reads only the first: a view's `prov` is a database `const_id`,
#: and joining it to `records.jsonl` as an ordinal would attribute every row to the wrong record.
PROV_DECL_ORD: Final[str] = "decl_ord_u16_pair_v1"
PROV_CONST_ID: Final[str] = "scmdb_const_id_u16_pair_v1"


def write_shard(out_dir: str | Path, examples: Iterator[Example], *, manifest: Manifest,
                geom: ShardGeometry, provenance_format: str = PROV_DECL_ORD) -> Manifest:
    """Stream examples into the six arrays. O(1) memory in the number of examples.

    `spans` is the sixth (S25): `(s, e)` pairs flattened into `spans.u16` — every index is
    `< Ly = 384 < 65536`, so the layout's uint16 argument covers it — with `spans.off` counting
    u16 elements exactly as `premise_len.off` counts lengths. Written UNCONDITIONALLY by this
    builder (a build with zero spans writes a zero-length `.u16`, which the reader's empty-file
    fallback already handles), attested automatically by the `array_sha` glob below, and
    summarised in `manifest.extra["tactic_spans"]` — the documented additive escape hatch.
    `SHARD_SCHEMA` stays 2: the five existing arrays mean exactly what they meant, and a
    spans-less reading of a spans-bearing shard is complete for every consumer at `p_tac = 0`.

    `prov` is the seventh array and takes the same additive escape hatch, with ONE difference: a
    partial `prov` is REFUSED here rather than treated as a capability. `spans` is legitimately
    absent per row (a term proof has no tactics), but a declaration ordinal is present for every
    row or for none — a half-populated join would attribute some rows and silently skip others,
    which is the failure mode the array exists to prevent.
    """
    import numpy as np

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    geom.check()
    buf: dict[str, list[int]] = {k: [] for k in ARRAYS}
    off: dict[str, list[int]] = {k: [0] for k in ARRAYS}
    decls: list[str] = []
    n = 0
    n_with_spans = 0
    n_spans = 0
    n_with_prov = 0
    gold: list[int] = []
    gold_off: list[int] = [0]
    n_with_gold = 0
    for ex in examples:
        ex.check(geom)
        decls.append(ex.decl)
        buf["target"].extend(ex.target)
        buf["proof"].extend(ex.proof)
        for p in ex.premises:
            buf["premise"].extend(p)
            buf["premise_len"].append(len(p))
        for s, e in ex.spans:
            buf["spans"].extend((s, e))
        buf["prov"].extend(int(v) for v in ex.prov)
        n_with_spans += bool(ex.spans)
        n_spans += len(ex.spans)
        n_with_prov += bool(ex.prov)
        if ex.gold is not None:
            gold.extend(int(v) for v in ex.gold)
            n_with_gold += 1
        gold_off.append(len(gold))
        for k in ARRAYS:
            off[k].append(len(buf[k]))
        n += 1
    if n_with_prov and n_with_prov != n:
        raise ShardError(f"{n_with_prov} of {n} examples carry a declaration ordinal. A partial "
                         "provenance array is a defect, not a capability — every row or none.")
    if n_with_gold and n_with_gold != n:
        raise ShardError(f"{n_with_gold} of {n} examples carry a gold id array. A partial BASE-by-id "
                         "array is a defect, not a capability — every row or none.")
    if provenance_format not in (PROV_DECL_ORD, PROV_CONST_ID):
        raise ShardError(f"unknown provenance format {provenance_format!r}")
    for k, arr in buf.items():
        np.asarray(arr, dtype=np.uint16).tofile(out / f"{k}.u16")
        np.asarray(off[k], dtype=np.int64).tofile(out / f"{k}.off")
    if n_with_gold:
        np.asarray(gold, dtype=np.uint16).tofile(out / "gold.u16")
        np.asarray(gold_off, dtype=np.int64).tofile(out / "gold.off")
    (out / "decls.txt").write_text("\n".join(decls) + ("\n" if decls else ""), encoding="utf-8")

    manifest.n_examples = n
    manifest.geometry = geom
    # `corpus_id` was computed in `build_manifest` before this ran, so nothing here can move an
    # id; `extra` is additive by contract and `shard_manifest_sha` (which hashes `array_sha`,
    # `spans.u16` included) is what discriminates span vintages where provenance matters.
    manifest.extra["tactic_spans"] = {"format": "token_pairs_v1", "n_with_spans": n_with_spans,
                                      "n_spans": n_spans}
    if n_with_prov:
        manifest.extra["provenance"] = (
            {"format": PROV_DECL_ORD, "n_with_prov": n_with_prov,
             "source": "records.jsonl declaration ordinal"} if provenance_format == PROV_DECL_ORD else
            {"format": PROV_CONST_ID, "n_with_prov": n_with_prov,
             "source": "the scmdb database's const_id of the target (extra.view.database_id)"})
    if n_with_gold:
        manifest.extra["gold_ids"] = {"format": "scmdb_const_id_u16_pair_v1", "n_with_gold": n_with_gold}
    # ATTESTED OVER `ARRAYS`, NOT OVER A GLOB. The glob this replaces read every `*.u16` in the
    # output directory, and `tools/corpus/shard_metrics.py` writes its sidecar (`metrics.u16`)
    # into that same directory — so a rebuild in place of a shard that already carried a sidecar
    # would have hashed the sidecar into the shard's own attestation, making `verify_arrays`
    # depend on a file no build produces. Unfired, but armed: `corpus_v5_probe` and `geomtest_wide`
    # both carry one today.
    # `gold` only when this build wrote it: a stale `gold.u16` from an earlier build in the same
    # directory must not be attested as this shard's, the sidecar hazard described just above.
    names = [f"{k}.{ext}" for k in (*ARRAYS, *(("gold",) if n_with_gold else ())) for ext in ("u16", "off")]
    manifest.array_sha = {nm: sha256_file(out / nm) for nm in sorted(names)
                          if (out / nm).is_file()}
    (out / MANIFEST).write_text(json.dumps(manifest.as_dict(), indent=2, sort_keys=True) + "\n",
                                encoding="utf-8")
    return manifest


#: The geometry fields a SELECTION may narrow, and what narrowing each one does. `lt`, `ly` and
#: `k_max` are DROPS — `build_examples` skips a block whose target, proof or dep set exceeds them —
#: while `lp` only truncates a slot's REST by prefix. That asymmetry is the whole basis of the v5b
#: release: a shard built wide contains every row a narrower build would emit, so the narrow corpus
#: is a row selection plus a prefix truncation rather than a six-hour rebuild.
GEOMETRY_DROPS: Final[tuple[str, ...]] = ("lt", "ly", "k_max")
GEOMETRY_TRUNCATES: Final[tuple[str, ...]] = ("lp",)


def geometry_selection(cols: Mapping[str, Sequence[int]], geom_from: Mapping[str, int],
                       geom_to: Mapping[str, int]) -> tuple[list[int], dict[str, int], int]:
    """`(kept row indices, drops by reason, rows a narrower lp would truncate)`.

    `cols` is `tools/corpus/shard_metrics.py`'s sidecar — `target_len`, `proof_len`, `n_premises`,
    `max_premise_len` — in `decls.txt` order. ONE definition, called by the tool and asserted by
    `tests/unit/test_data_geometry_filter.py`, because two copies of a rule are two rules.

    Raises on an attempt to WIDEN: a selection can only remove rows, and a shard built at `lt = 128`
    has no record of the blocks that `lt` already dropped, so "select at 384" over it would silently
    return the 128-row set under a 384 label — a number that is wrong in the flattering direction.
    """
    for k in GEOMETRY_DROPS + GEOMETRY_TRUNCATES:
        if int(geom_to[k]) > int(geom_from[k]):
            raise ValueError(
                f"geometry_selection: {k} {geom_to[k]} is wider than the shard's {geom_from[k]}. A "
                "selection can only narrow; build at the wider geometry and select from it.")
    n = len(cols["target_len"])
    keep = [True] * n
    drops: dict[str, int] = {}
    for reason, key, bound in (("over_lt", "target_len", int(geom_to["lt"])),
                               ("over_ly", "proof_len", int(geom_to["ly"])),
                               ("over_kmax", "n_premises", int(geom_to["k_max"]))):
        col, hit = cols[key], 0
        for i in range(n):
            if keep[i] and int(col[i]) > bound:
                keep[i] = False
                hit += 1
        drops[reason] = hit
    budget = int(geom_to["lp"]) - int(geom_to["name_lp"])
    trunc = sum(1 for i in range(n) if keep[i] and int(cols["max_premise_len"][i]) > budget)
    return [i for i in range(n) if keep[i]], drops, trunc


class ShardReader:
    """Memmapped, read-only, geometry-checked."""

    def __init__(self, shard_dir: str | Path, *, check_geometry: bool = True):
        import numpy as np

        self.dir = Path(shard_dir)
        mp = self.dir / MANIFEST
        if not mp.is_file():
            raise ShardError(f"no {MANIFEST} in {self.dir}")
        self.manifest = Manifest.from_dict(json.loads(mp.read_text(encoding="utf-8")))
        if check_geometry:
            self.manifest.geometry.assert_current()
        # `mmap` cannot map a zero-length file, and an empty shard is a real state — a split whose
        # side happens to be empty, or a build that filtered everything. Falling back to an empty
        # array keeps that a readable shard rather than a ValueError from three frames down.
        self._a = {k: (np.memmap(self.dir / f"{k}.u16", dtype=np.uint16, mode="r")
                       if (self.dir / f"{k}.u16").stat().st_size
                       else np.empty(0, dtype=np.uint16))
                   for k in CORE_ARRAYS}
        self._o = {k: np.fromfile(self.dir / f"{k}.off", dtype=np.int64)
                   for k in CORE_ARRAYS}
        # CAPABILITY, not content (S25): a pre-S25 shard has no spans files and reads exactly as
        # it always did — `has_spans = False`, `example()["spans"] = None`, and `collate` then
        # ships no key, so `MdlmObjective`'s `p_tac > 0` refusal stays live for it. A
        # spans-bearing shard whose every row is a term proof still `has_spans = True` with empty
        # lists per row, which `noise.corrupt` handles row-wise.
        self.has_spans = ((self.dir / "spans.u16").is_file()
                          and (self.dir / "spans.off").is_file())
        if self.has_spans:
            self._a["spans"] = (np.memmap(self.dir / "spans.u16", dtype=np.uint16, mode="r")
                                if (self.dir / "spans.u16").stat().st_size
                                else np.empty(0, dtype=np.uint16))
            self._o["spans"] = np.fromfile(self.dir / "spans.off", dtype=np.int64)
        # The same capability shape for `prov`. `write_shard` refuses a PARTIAL provenance array,
        # so `has_prov` is a statement about the whole shard: either every row joins or the shard
        # predates the array and a consumer must fall back to a name join and say that it did.
        # NON-EMPTY, not merely present. `write_shard` streams every array in `ARRAYS`, so a build
        # that carried no ordinals still writes a zero-length `prov.u16` — and a capability that
        # reads True on an empty file would hand every consumer an ordinal-less shard it believed
        # was joinable. The refusal of a PARTIAL array upstream is what makes "non-empty" mean
        # "every row", so the two checks are one rule seen from both ends.
        self.has_prov = ((self.dir / "prov.u16").is_file()
                         and (self.dir / "prov.off").is_file()
                         and (self.dir / "prov.u16").stat().st_size > 0)
        if self.has_prov:
            self._a["prov"] = (np.memmap(self.dir / "prov.u16", dtype=np.uint16, mode="r")
                               if (self.dir / "prov.u16").stat().st_size
                               else np.empty(0, dtype=np.uint16))
            self._o["prov"] = np.fromfile(self.dir / "prov.off", dtype=np.int64)
        # A v5d view's BASE by database id (plan D-1). Present only when the build wrote it, and
        # then for every row (`write_shard` refuses a partial one).
        self.has_gold = (self.dir / "gold.u16").is_file() and (self.dir / "gold.off").is_file()
        if self.has_gold:
            self._a["gold"] = (np.memmap(self.dir / "gold.u16", dtype=np.uint16, mode="r")
                               if (self.dir / "gold.u16").stat().st_size
                               else np.empty(0, dtype=np.uint16))
            self._o["gold"] = np.fromfile(self.dir / "gold.off", dtype=np.int64)
        self.prov_format = ((self.manifest.extra or {}).get("provenance") or {}).get("format", PROV_DECL_ORD)
        self.decls = (self.dir / "decls.txt").read_text(encoding="utf-8").split("\n")[:-1]
        if len(self.decls) != self.manifest.n_examples:
            raise ShardError(f"{len(self.decls)} decl ids against a manifest claiming "
                             f"{self.manifest.n_examples}")

    def __len__(self) -> int:
        return self.manifest.n_examples

    def _slice(self, key: str, i: int):
        return self._a[key][self._o[key][i]:self._o[key][i + 1]]

    def example(self, i: int) -> dict[str, Any]:
        lens = self._slice("premise_len", i)
        prem = self._slice("premise", i)
        out, at = [], 0
        for ln in lens:
            out.append(prem[at:at + int(ln)])
            at += int(ln)
        if self.has_spans:
            flat = self._slice("spans", i)
            spans: list[tuple[int, int]] | None = [(int(flat[j]), int(flat[j + 1]))
                                                   for j in range(0, len(flat), 2)]
        else:
            spans = None
        if self.has_prov:
            pr = self._slice("prov", i)
            decl_ord: int | None = (int(pr[0]) << 16) | int(pr[1]) if len(pr) == 2 else None
        else:
            decl_ord = None
        if self.has_gold:
            g = self._slice("gold", i)
            gold: list[int] | None = [(int(g[j]) << 16) | int(g[j + 1]) for j in range(0, len(g), 2)]
        else:
            gold = None
        # a view's `prov` is a const_id, never an ordinal: it is returned under its own key
        const_id = decl_ord if self.prov_format == PROV_CONST_ID else None
        if const_id is not None:
            decl_ord = None
        return {"decl": self.decls[i], "target": self._slice("target", i),
                "proof": self._slice("proof", i), "premises": out, "spans": spans,
                "decl_ord": decl_ord, "const_id": const_id, "gold": gold}

    def decl_ords(self):
        """Every row's `records.jsonl` declaration ordinal, vectorised — the join key.

        Returns an `int64` array of `len(self)`, or `None` when the shard predates `prov`. Reading
        it row by row through `example()` would be 698,736 Python calls for one numpy gather, which
        is the whole reason the column exists.
        """
        import numpy as np

        if not self.has_prov:
            return None
        if self.prov_format != PROV_DECL_ORD:
            raise ShardError(f"this shard's `prov` holds {self.prov_format}, not records.jsonl "
                             "ordinals: joining it as ordinals would attribute every row to the wrong "
                             "record (read `const_ids()`)")
        flat = np.asarray(self._a["prov"], dtype=np.int64)
        if flat.size != 2 * len(self):
            raise ShardError(f"prov holds {flat.size} values for {len(self)} rows")
        return (flat[0::2] << 16) | flat[1::2]

    def const_ids(self):
        """A v5d view's rows as database `const_id`s (`prov` under `PROV_CONST_ID`), or None."""
        import numpy as np

        if not self.has_prov or self.prov_format != PROV_CONST_ID:
            return None
        flat = np.asarray(self._a["prov"], dtype=np.int64)
        if flat.size != 2 * len(self):
            raise ShardError(f"prov holds {flat.size} values for {len(self)} rows")
        return (flat[0::2] << 16) | flat[1::2]

    def verify_arrays(self) -> list[str]:
        """Re-hash every array against the manifest. The determinism claim, checkable on disk."""
        bad = []
        for name, want in sorted(self.manifest.array_sha.items()):
            got = sha256_file(self.dir / name)
            if got != want:
                bad.append(f"{name}: {got[:12]} against manifest {want[:12]}")
        return bad
