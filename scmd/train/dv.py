"""A6's collate: served `DvExample`s -> the batch `scmd.model.dv` reads (X-083 phase 2).

THE ADAPTER, KEPT THIN ON PURPOSE. The data half's contract is `scmd.data.view.dv_example.DvExample`
(`scmd-dv-example/1`, WP-E2-data). This module reads it by FIELD NAME only — `tok`, `dyn`,
`is_decl`, `decl_of`, `kind`, `rank`, `entries` (`start`, `end`, `stub`), `anchors` (`source`,
`entry`), `proof_spans`, `couple`, `k` — and imports nothing of the view, so the integrator swaps the
model package's stand-in (`tests/unit/_dv_standin.py`) for the real producer without touching this
file, and `import scmd.train.dv` stays cheap.

What it writes is `scmd.model.dv`'s batch (that module's docstring is the schema):

  * each shown entry becomes one slot (`premise[b, j]`, its head at offset 0), R13's stubs included
    (`entry_stub`); per entity occurrence its kind, its is-declaration flag, the entry declaring it
    (a constant) and the offset of its first occurrence in its own stream (identity, P-5);
  * the target the same way;
  * the proof in A6's JOINT columns (`scmd.model.dv.DvLayout`, `[V_out | K | Lt | Ly | 4]`): a
    syntax token is its id, a declaration is ALLOCATE of its kind, a use is a POINTER at its
    declaration (an entry's head, a target binder, an earlier proof binder) — which is where the
    D-id NUMBER disappears (R6: it never reaches the model; `allocate` re-derives it after decoding);
  * `couple_of` (R14) from `DvExample.couple`, checked against the pointers it implies.

Refusals, all on the CPU before anything reaches a device: `k > dynamic_size` (D7's
`dynamic_capacity`, never a cut), an entry or a stream wider than its geometry (the producer cuts
BEFORE numbering, `DvSerializer`), a syntax token outside the static vocabulary, and a use whose
declaration is not where A6 can point (an entry body's local named from another stream).
"""
from __future__ import annotations

from typing import Any, Sequence

#: `scmd.data.view.dv_example`'s ranks and kind codes, as literals (no import of the view).
RANK_ENTRY, RANK_TARGET, RANK_PROOF = 0, 1, 2
CONSTANT_KINDS = (3, 4)
PAD_ID = 0          # `scmd.common.schemas.PAD_ID`
N_DV_KINDS = 4


class DvCollateError(ValueError):
    """An example the A6 batch cannot carry (module docstring)."""


def _run(rank: Sequence[int], r: int) -> tuple[int, int]:
    ps = [p for p, x in enumerate(rank) if x == r]
    if not ps:
        return len(rank), len(rank)
    if ps[-1] - ps[0] + 1 != len(ps):
        raise DvCollateError(f"rank {r} is not one contiguous run (D8 SegOrder)")
    return ps[0], ps[-1] + 1


def _stream(ex: Any, a: int, b: int, entry_of: Sequence[int]) -> dict[str, list[int]]:
    """One encoder stream `[a, b)`: per offset the static id, kind, declaration flag, declaring
    entry (a constant) and first in-stream occurrence of its entity."""
    out: dict[str, list[int]] = {"tok": [], "kind": [], "decl": [], "entry": [], "first": []}
    first: dict[int, int] = {}
    for off, p in enumerate(range(a, b)):
        kd, d = int(ex.kind[p]), int(ex.dyn[p])
        if kd == 0:
            out["tok"].append(int(ex.tok[p]))
            out["kind"].append(0)
            out["decl"].append(0)
            out["entry"].append(-1)
            out["first"].append(-1)
            continue
        out["tok"].append(PAD_ID)
        out["kind"].append(kd)
        out["decl"].append(int(bool(ex.is_decl[p])))
        out["entry"].append(int(entry_of[d]) if kd in CONSTANT_KINDS else -1)
        out["first"].append(first.setdefault(d, off))
    return out


def target_binder_kind_ok(ex: Any) -> bool:
    """WP-M V15-04: every proof use of a TARGET declaration names a declaration of a LOCAL kind (term,
    hyp — `scmd.model.dv.LOCAL_KIND_CODES`), the only target positions `dv_encode` admits as a target
    pointer. Any other kind (a dynamic `xa` local is of kind constant) would be a `-inf` gold column —
    an infinite loss at the first step. `collate_dv` refuses such an example by name and
    `scmd.train.dv_source.DvSource.example` reads its load as refused (`target_binder_kind`), counted."""
    from scmd.model.dv import LOCAL_KIND_CODES

    for p, r in enumerate(ex.rank):
        if r != RANK_PROOF or int(ex.kind[p]) == 0 or ex.is_decl[p]:
            continue
        dp = int(ex.decl_of[p])
        if int(ex.rank[dp]) == RANK_TARGET and int(ex.kind[dp]) not in LOCAL_KIND_CODES:
            return False
    return True


def collate_dv(examples: Sequence[Any], *, v_out: int, ly: int | None = None,
               lt: int | None = None, lp: int | None = None,
               dynamic_size: int) -> dict[str, Any]:
    """`DvExample`s -> one A6 batch (torch tensors). `ly` pads every proof to the decoder's block
    (the `<pad>` tail is scored, §6); `lt` / `lp` are geometry CAPS (refused, never cut — the
    producer cuts before numbering). `v_out` is the model's static vocabulary (`ScmdConfig.v_out`).
    `dynamic_size` is `|D|` and REQUIRED (WP-M V15-03): D7's refusal of `k > |D|` is the capacity
    contract, so no caller may collate without stating it (`ScmdConfig.dynamic_size`)."""
    import torch

    from scmd.model.dv import LOCAL_KIND_CODES

    if not examples:
        raise DvCollateError("an empty batch")
    rows = []
    for ex in examples:
        if int(ex.k) > int(dynamic_size):
            raise DvCollateError(f"example {getattr(ex, 'i', '?')}: k = {ex.k} > |D| = "
                                 f"{dynamic_size} (D7: dynamic_capacity is a refusal, never a cut)")
        t0, t1 = _run(ex.rank, RANK_TARGET)
        p0, p1 = _run(ex.rank, RANK_PROOF)
        entry_of = [int(a.entry) if a.source in ("entry", "stub") else -1 for a in ex.anchors]
        ents = [_stream(ex, e.start, e.end, entry_of) for e in ex.entries]
        rows.append((ex, t0, t1, p0, p1, ents, _stream(ex, t0, t1, entry_of)))
    k = max(len(r[5]) for r in rows)
    w_p = max([len(s["tok"]) for r in rows for s in r[5]] + [1])
    w_t = max(r[2] - r[1] for r in rows)
    w_y = max(r[4] - r[3] for r in rows)
    if lp is not None and w_p > lp:
        raise DvCollateError(f"an entry is {w_p} wide, Lp is {lp}: the producer cuts before numbering")
    if lt is not None and w_t > lt:
        raise DvCollateError(f"a target is {w_t} wide, Lt is {lt}")
    if ly is not None and w_y > ly:
        raise DvCollateError(f"a proof is {w_y} long, Ly is {ly}")
    w_t, w_y = max(w_t, 1), (ly if ly is not None else max(w_y, 1))
    b = len(rows)
    entry_base, target_base = v_out, v_out + k
    proof_base = target_base + w_t
    alloc_base = proof_base + w_y

    def z(*shape: int, fill: int = 0, dtype: Any = torch.long) -> Any:
        return torch.full(shape, fill, dtype=dtype)

    out = {"premise": z(b, k, w_p, fill=PAD_ID), "premise_len": z(b, k),
           "premise_mask": z(b, k, dtype=torch.bool), "entry_stub": z(b, k, dtype=torch.bool),
           "p_kind": z(b, k, w_p), "p_decl": z(b, k, w_p, dtype=torch.bool),
           "p_entry": z(b, k, w_p, fill=-1), "p_first": z(b, k, w_p, fill=-1),
           "target": z(b, w_t, fill=PAD_ID), "target_mask": z(b, w_t, dtype=torch.bool),
           "t_kind": z(b, w_t), "t_decl": z(b, w_t, dtype=torch.bool),
           "t_entry": z(b, w_t, fill=-1), "t_first": z(b, w_t, fill=-1),
           "proof": z(b, w_y, fill=PAD_ID), "proof_mask": z(b, w_y, dtype=torch.bool),
           "couple_of": z(b, w_y, fill=-1)}
    spans: list[list[tuple[int, int]]] = []
    for r, (ex, t0, t1, p0, p1, ents, tgt) in enumerate(rows):
        for j, (e, s) in enumerate(zip(ex.entries, ents)):
            n = len(s["tok"])
            if n < 1 or int(ex.dyn[e.start]) != int(e.head_dyn) or not ex.is_decl[e.start]:
                raise DvCollateError(f"entry {j} does not begin with its head's declaration (DV2)")
            out["premise"][r, j, :n] = torch.tensor(s["tok"])
            out["premise_len"][r, j] = n
            out["premise_mask"][r, j] = True
            out["entry_stub"][r, j] = bool(e.stub)
            out["p_kind"][r, j, :n] = torch.tensor(s["kind"])
            out["p_decl"][r, j, :n] = torch.tensor(s["decl"], dtype=torch.bool)
            out["p_entry"][r, j, :n] = torch.tensor(s["entry"])
            out["p_first"][r, j, :n] = torch.tensor(s["first"])
        n = t1 - t0
        if n:
            out["target"][r, :n] = torch.tensor(tgt["tok"])
            out["target_mask"][r, :n] = True
            out["t_kind"][r, :n] = torch.tensor(tgt["kind"])
            out["t_decl"][r, :n] = torch.tensor(tgt["decl"], dtype=torch.bool)
            out["t_entry"][r, :n] = torch.tensor(tgt["entry"])
            out["t_first"][r, :n] = torch.tensor(tgt["first"])
        head_entry = {int(e.start): j for j, e in enumerate(ex.entries)}
        cols: list[int] = []
        implied: dict[int, int] = {}
        for off, p in enumerate(range(p0, p1)):
            kd = int(ex.kind[p])
            if kd == 0:
                x = int(ex.tok[p])
                if not 0 <= x < v_out:
                    raise DvCollateError(f"proof syntax token {x} at {p} is outside V_out = {v_out}")
                cols.append(x)
            elif ex.is_decl[p]:
                cols.append(alloc_base + kd - 1)
            else:
                dp = int(ex.decl_of[p])
                rk = int(ex.rank[dp])
                if rk == RANK_ENTRY:
                    if dp not in head_entry:
                        raise DvCollateError(f"proof use at {p} names a local of an entry body "
                                             f"(declared at {dp}): not a declaration A6 points at")
                    cols.append(entry_base + head_entry[dp])
                elif rk == RANK_TARGET:
                    if int(ex.kind[dp]) not in LOCAL_KIND_CODES:
                        raise DvCollateError(
                            f"example {getattr(ex, 'i', '?')}: the proof use at {p} names a target "
                            f"declaration (at {dp}) of kind {int(ex.kind[dp])}: a target pointer names a "
                            f"statement binder of a LOCAL kind {LOCAL_KIND_CODES} (term, hyp), and any "
                            "other is a -inf gold column (WP-M V15-04; the source refuses the load, "
                            "`target_binder_kind`)")
                    cols.append(target_base + dp - t0)
                else:
                    cols.append(proof_base + dp - p0)
                    implied[off] = dp - p0
        if cols:
            out["proof"][r, :len(cols)] = torch.tensor(cols)
            out["proof_mask"][r, :len(cols)] = True
        given: dict[int, int] = {}
        for dp, uses in getattr(ex, "couple", ()):
            for u in uses:
                given[int(u) - p0] = int(dp) - p0
        if given != implied:
            raise DvCollateError(f"example {getattr(ex, 'i', '?')}: `couple` disagrees with the proof "
                                 f"pointers it implies ({len(given)} vs {len(implied)} uses)")
        for u, dp in implied.items():
            out["couple_of"][r, u] = dp
        spans.append([(max(int(a), p0) - p0, min(int(bb), p1) - p0)
                      for a, bb in getattr(ex, "proof_spans", ()) if min(int(bb), p1) > max(int(a), p0)])
    out["spans"] = spans
    out["dv_layout"] = (int(v_out), int(k), int(w_t), int(w_y))
    return out


__all__ = ["DvCollateError", "collate_dv", "target_binder_kind_ok"]
