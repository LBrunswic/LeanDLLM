"""THE MEASUREMENT CONTRACT on the v6 read path (WP-S1; scmd-science-audit-2026-10-24 §3.1). PURE.

WHY. The science audit found held-out pass@32 mostly measures SHORT, VERBATIM template recall: 0.000
on golds of >= 24 tokens, ~65% of the headline the gold text reproduced, and non-termination — the
dominant long-proof failure — never measured. So every v6b read reports, beside the decision it was
pre-registered with (unchanged here):

  M1  pass@32 by gold-length bucket (1-7, 8-15, 16-23, >=24, and 8+) x novelty (twin / non-twin under
      D0 and NEAR1, `scmd.eval.strata`'s definitions, stated), and NON-GOLD pass@32 (an accepted draw
      whose whitespace-stripped text equals the decoded gold counts as a failure);
  M2  the second sampler (C1: `--schedule-domain eligible --steps 32`) scored for robustness;
  M3  distinct initialisation per seed, and a run-level-variance rule (`decide_runlevel`, a seed x
      target bootstrap) usable once >= 2 seeds exist — inert, and saying so, with one;
  M4  canvas-fill / non-termination, `<eos>` emission, the length ratio to gold, pointer loops, and
      decoder-side pointer recall and precision against the gold's citations, by length bucket,
      read off the draws' raw ids (`v5e-draw --record-ids`);
  M6  a refreshed floor (grind, cat_disch, fun_prop, lia) as a second, report-only complement;
  and a module-cluster bootstrap (`cluster_gain`) for the module-held-out slices init / std /
  ns_euler, whose targets are clustered by module (n_clusters is reported: ns_euler has 15).

`decision_targets` is the ONE seam into the decision: the identity while the stanza's
`decision_stratum` is "all" (the pre-registered rule, byte for byte), the complement's 8+-token
targets under "8+" (the maintainer's one-line change at signing). Nothing else here decides.

N/A IS DISCLOSED, NEVER SKIPPED. A quantity a job cannot carry reads a string `"n/a: <why>"`: a tree
draw has no canvas (`NA_NO_CANVAS`), a job drawn without `--record-ids` has no ids (the n_real >=
496 proxy stands in for non-termination on the full 512 canvas, labelled `proxy_nreal>=496`, and
pointer metrics are n/a), pass@32 needs more than 32 draws, an A6 length ratio needs A6's own strata.

THE READING LOGIC IS THE SCIENCE SCORER'S (`/data/scmd/scratch/v6/science/stageb-scorer/
stageb_score.py`, which reproduces [S43f]'s (n, c) and bootstrap exactly), ported without its v5e
pins (R477 / T100 / C881, the Stage-B pre-registration): the strata cells (`BUCKETS` :62,
`LEN_STRATA` :63, `TWIN_STRATA` :64), exact non-termination from `first_eos` (:474-486), canvas-fill
(no `<eos>` before the canvas's last position), the proxy (:44), and pointer recall/precision per
draw averaged over draws then targets (:508-519). The bootstrap is the scorer's
(`v5e_score.bootstrap_means`: 10,000 resamples, `numpy.random.default_rng(20261004)`, percentile).
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Iterable, Mapping, Sequence

import numpy as np

from scmd.eval.passk import pass_at_k

CONTRACT_VERSION = "s1/1"
FORMAT = "scmd-v6-contract/1"
#: M1's length strata (`strata.LEN_STRATA`) and the novelty strata (the science scorer's TWIN_STRATA)
LEN_STRATA: tuple[str, ...] = ("all", "1-7", "8-15", "16-23", ">=24", "8+")
TWIN_STRATA: tuple[str, ...] = ("any", "D0:twin", "D0:non", "NEAR1:twin", "NEAR1:non")
K = 32
#: MAP-GEN's canvas-fill proxy for a job drawn WITHOUT ids on the full 512 canvas (n_real >= 496)
PROXY_NREAL, PROXY_CANVAS = 496, 512
PROXY_MODE = "proxy_nreal>=496"
#: the pointer-loop default (reversible): a pattern of period <= 4 containing a pointer, repeated >= 8
LOOP_PERIOD_MAX, LOOP_REPEATS_MIN = 4, 8
RESAMPLES, BOOT_SEED, CI = 10000, 20261004, 0.95
DECISION_STRATA: tuple[str, ...] = ("all", "8+")
CLUSTER_SLICES: tuple[str, ...] = ("init", "std", "ns_euler")
PAD_ID, MASK_ID, EOS_ID = 0, 1, 6
NA_NO_CANVAS = "n/a: no canvas"
NA_NO_IDS = "n/a: no ids (drawn without --record-ids)"
NA_FEW_DRAWS = f"n/a: pass@{K} needs n > {K}"
KINDS = ("flat", "ar", "dv", "tree")


class ContractError(ValueError):
    """A contract input that cannot mean what it says (named, never defaulted)."""


# ══ strata ═══════════════════════════════════════════════════════════════════════════════════════
def load_strata(path: str | Path, *, names_sha256: str | None = None, view_id: str | None = None,
                slice_key: str | None = None) -> dict[str, Any]:
    """A `v5e-strata` document (`scmd.eval.strata`), REFUSED when it is not one, or when it was
    computed for another population (`names_sha256`), view or slice than the caller reads."""
    from scmd.eval.strata import FORMAT as SFORMAT

    p = Path(path)
    if not p.is_file():
        raise ContractError(f"{p}: no strata (run v5e-strata on the view first)")
    d = json.loads(p.read_text(encoding="utf-8"))
    if d.get("format") != SFORMAT:
        raise ContractError(f"{p}: format {d.get('format')!r}, expected {SFORMAT!r}")
    for what, want, got in (("population names_sha256", names_sha256, d.get("names_sha256")),
                            ("view_id", view_id, d.get("view_id")), ("slice", slice_key, d.get("slice"))):
        if want is not None and got != want:
            raise ContractError(f"{p}: strata of {what} {str(got)[:16]}, the read is {str(want)[:16]}")
    order, tg = list(d.get("order") or []), dict(d.get("targets") or {})
    if len(order) != len(tg) or set(order) != set(tg):
        raise ContractError(f"{p}: `order` and `targets` disagree")
    return d


def in_cell(t: Mapping[str, Any], cell: str) -> bool:
    """Is a strata target in `cell` — `<len>` or `<len>|<def>:<twin|non>` (the science scorer's
    keys: `8+`, `8+|D0:non`, `all|NEAR1:twin`)?"""
    from scmd.eval.strata import in_len

    ls, _, ts = cell.partition("|")
    if not in_len(int(t["gold_len"]), ls):
        return False
    if not ts or ts == "any":
        return True
    d, kind = ts.split(":")
    return bool(t["twin"][d]) == (kind == "twin")


def cells(strata: Mapping[str, Any], keys: Sequence[str]) -> dict[str, list[str]]:
    """`{cell: [target, …]}` in `keys`' order (the bootstrap's target order), every length stratum x
    novelty stratum; an empty cell is kept with an empty list (reported as n_targets 0, never
    dropped silently)."""
    tg = strata["targets"]
    missing = [k for k in keys if k not in tg]
    if missing:
        raise ContractError(f"{len(missing)} scored targets have no strata (e.g. {missing[:3]}): the "
                            "strata were computed for another population")
    out: dict[str, list[str]] = {}
    for ls in LEN_STRATA:
        for ts in TWIN_STRATA:
            key = ls if ts == "any" else f"{ls}|{ts}"
            out[key] = [k for k in keys if in_cell(tg[k], key)]
    return out


def decision_targets(comp: Sequence[str], strata: Mapping[str, Any] | None, gate: Mapping[str, Any]
                     ) -> list[str]:
    """The targets the DECISION reads: `comp` itself while `decision_stratum` is "all" (absent = "all":
    every stanza before the contract), the 8+-token ones under "8+". REFUSED without strata under
    "8+" (the scorer then leaves every arm UNREAD) and for any other value."""
    ds = str(gate.get("decision_stratum") or "all")
    if ds not in DECISION_STRATA:
        raise ContractError(f"decision_stratum {ds!r} is not one of {DECISION_STRATA}")
    if ds == "all":
        return list(comp)
    if strata is None:
        raise ContractError(f"decision_stratum = {ds!r} needs the slice's strata sidecar, which is absent")
    tg = strata["targets"]
    return [t for t in comp if t in tg and in_cell(tg[t], ds)]


# ══ one streaming pass per job ═══════════════════════════════════════════════════════════════════
def nows(s: str) -> str:
    """VER-TWIN's normalisation: every whitespace run removed."""
    return re.sub(r"\s+", "", s)


def pointer_loop(ids: Sequence[int], is_ptr: Callable[[int], bool], *, period_max: int = LOOP_PERIOD_MAX,
                 repeats_min: int = LOOP_REPEATS_MIN) -> bool:
    """A pattern of period <= `period_max` that contains a pointer, repeated >= `repeats_min` times in
    a row (the default this package takes, reversible): `[p, x, p, x, …]` 8 times reads True."""
    a = np.asarray([int(x) for x in ids], dtype=np.int64)
    n = len(a)
    if n < repeats_min:
        return False
    ptr = np.fromiter((is_ptr(int(x)) for x in a), dtype=bool, count=n)
    if not ptr.any():
        return False
    for p in range(1, period_max + 1):
        need = p * (repeats_min - 1)           # positions i with a[i] == a[i + p], in a row
        if n - p < need:
            continue
        eq = np.concatenate([[False], a[p:] == a[:-p], [False]])
        d = np.diff(eq.astype(np.int8))
        starts, ends = np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]
        for s, e in zip(starts.tolist(), ends.tolist()):
            if e - s >= need and ptr[s:e + p].any():
                return True
    return False


@dataclass
class TargetStats:
    """One target's draws in one job, as the contract reads them."""

    n: int = 0
    c: int = 0
    c_nongold: int = 0
    dec_err: int = 0
    with_ids: int = 0
    nonterm: int = 0          # exact: no <eos> (or aborted by the step cap); proxy: n_real >= 496
    canvas_fill: int = 0      # exact: no <eos> before the canvas's last position (never an aborted draw)
    aborted: int = 0          # the step cap's aborted draws (`SamplerConfig.abort_after_step`)
    eos: int = 0              # draws holding an <eos> (exact only)
    loops: int = 0
    rec_sum: float = 0.0
    rec_n: int = 0
    prec_sum: float = 0.0
    prec_n: int = 0
    bad_ptr: int = 0
    n_real: list[int] = field(default_factory=list)
    term: list[bool] = field(default_factory=list)
    nptr: list[int] = field(default_factory=list)
    acc_n_real: list[int] = field(default_factory=list)


@dataclass
class JobStats:
    """`job_stats`'s result: per-target stats and how each M4 quantity could be read."""

    kind: str
    per_target: dict[str, TargetStats]
    nonterm_mode: str          # "exact" | PROXY_MODE | NA_*
    ptr_mode: str              # "exact_ids" | "ptr_consts" | "tree_leaves" | NA_*
    canvas: int | None
    nongold: str               # "read" | "n/a: …"
    loop_mode: str = "exact"   # "exact" | NA_*
    problems: list[str] = field(default_factory=list)
    #: drawn under the step cap (the manifest's `sampler.abort_after_step`): M4 then reports `aborted`
    capped: bool = False


def job_kind(manifest: Mapping[str, Any]) -> str:
    """`flat` (ConfidenceSampler), `ar` (ArSampler), `dv` (DvSampler) or `tree` (TreeSampler), from the
    job manifest's sampler entry; an unknown class is REFUSED."""
    cls = str((manifest.get("sampler") or {}).get("class") or "")
    kind = {"ConfidenceSampler": "flat", "ArSampler": "ar", "DvSampler": "dv", "TreeSampler": "tree"}.get(cls)
    if kind is None:
        raise ContractError(f"sampler class {cls!r}: the contract reads ConfidenceSampler, ArSampler, "
                            "DvSampler and TreeSampler jobs")
    return kind


def job_stats(records: Iterable[Mapping[str, Any]], *, verdict: Callable[[Mapping[str, Any]], str],
              targets: Mapping[str, Mapping[str, Any]], kind: str, canvas: int | None,
              vocab_size: int | None, core: Sequence[Any] = (),
              gold_texts: Mapping[str, str | None] | None = None,
              slot_lists: Mapping[str, Sequence[int]] | None = None,
              keep: Iterable[str] | None = None, capped: bool = False) -> JobStats:
    """ONE streaming pass over a job's draw records. `verdict(rec)` is the verdict the scorer gives
    the record (`v5e_score.verdict_of`, base-aware); `targets` the strata's per-target facts (gold
    citations; only targets in it — or in `keep` — are read); `kind` `job_kind`'s; `canvas` the proof
    canvas the draws were drawn on (the model's Ly; None for a tree); `vocab_size` V and `core` the
    arm's whole core (the manifest's), so pointer id `V + len(core) + j` is slot j and core id `V + i`
    is `core[i]`; `gold_texts` the decoded gold per target (None, or a target missing from it: the
    non-gold count is n/a). `slot_lists` overrides a record's `slot_consts` for records drawn before
    S50 #20 (a validation of the Stage-B smoke only).

    THE STEP CAP (`capped`, perf/draw-speed). A record with `aborted` is a draw the sampler stopped
    at the cap, unfinished: a FAILED draw (never decoded, never verified), NON-TERMINATED (even when
    an `<eos>` was already committed with holes left of it), never `canvas_fill` (the canvas did not
    fill; the cap stopped it) and never a `decode_error`. M4 reports it as its own rate, `aborted`, on
    a capped job — so `nonterm` there is "aborted, or no `<eos>`", and `canvas_fill` is near 0 by
    construction rather than a model fact."""
    if kind not in KINDS:
        raise ContractError(f"kind {kind!r} is not one of {KINDS}")
    want = set(keep) if keep is not None else set(targets)
    pt: dict[str, TargetStats] = {}
    v_out = None if vocab_size is None else int(vocab_size) + len(core)
    gold_nows = {k: nows(v) for k, v in (gold_texts or {}).items() if v is not None}
    seen_ids = seen_no_ids = seen_cited = 0
    seen_draw: dict[str, set] = {}
    problems: list[str] = []
    for r in records:
        t = r.get("target")
        if t not in want:
            continue
        s = pt.setdefault(t, TargetStats())
        di = int(r["draw"])
        if di in seen_draw.setdefault(t, set()):
            raise ContractError(f"target {t!r} draw {di} appears twice")
        seen_draw[t].add(di)
        s.n += 1
        nr = int(r.get("n_real") or 0)
        s.n_real.append(nr)
        s.nptr.append(int(r.get("n_ptr") or 0))
        ids = r.get("ids")
        term = None
        aborted = bool(r.get("aborted"))
        s.aborted += aborted
        if kind != "tree":
            if ids is not None:
                seen_ids += 1
                s.with_ids += 1
                eos = r.get("first_eos") is not None and not aborted
                term = eos
                s.eos += eos
                s.nonterm += not eos
                cv = int(r["canvas"]) if "canvas" in r else (int(canvas) if canvas else None)
                last = eos and cv is not None and int(r["first_eos"]) >= cv - 1
                s.canvas_fill += ((not eos) or bool(last)) and not aborted
            else:
                seen_no_ids += 1
                term = nr < PROXY_NREAL
                s.nonterm += nr >= PROXY_NREAL
                s.canvas_fill += nr >= PROXY_NREAL
        s.term.append(bool(term) if term is not None else True)
        cited = _cited(r, kind, v_out, vocab_size, core, slot_lists, s)
        if cited is not None:
            seen_cited += 1
            gold = set(int(x) for x in targets[t].get("gold_citations") or ())
            if gold:
                s.rec_sum += len(cited & gold) / len(gold)
                s.rec_n += 1
            if cited:
                s.prec_sum += len(cited & gold) / len(cited)
                s.prec_n += 1
        if ids is not None and kind != "tree" and v_out is not None:
            region = ids[:-1] if (ids and int(ids[-1]) == EOS_ID) else ids
            s.loops += pointer_loop(region, lambda x: x >= v_out)
        txt = r.get("text")
        if aborted:
            continue                       # a failed draw, counted in `aborted`, not a decode error
        if r.get("decode_error") is not None or txt is None:
            s.dec_err += 1
            continue
        if verdict(r) == "accepted":
            s.c += 1
            s.acc_n_real.append(nr)
            if t in gold_nows and nows(txt) != gold_nows[t]:
                s.c_nongold += 1
    for t, s in pt.items():
        if sorted(seen_draw[t]) != list(range(len(seen_draw[t]))):
            problems.append(f"target {t!r}: draw indices are not 0..n-1")
    if kind == "tree":
        nonterm_mode = NA_NO_CANVAS
    elif seen_ids and seen_no_ids:
        problems.append(f"only {seen_ids} of {seen_ids + seen_no_ids} draws carry --record-ids fields")
        nonterm_mode = "n/a: mixed ids"
    elif seen_ids:
        nonterm_mode = "exact"
    elif canvas == PROXY_CANVAS:
        nonterm_mode = PROXY_MODE
    else:
        nonterm_mode = f"n/a: no ids and a {canvas} canvas (the proxy reads the 512 canvas only)"
    n_all = seen_ids + seen_no_ids
    if kind == "tree":
        ptr_mode = ("tree_leaves" if seen_cited and seen_cited == sum(s.n for s in pt.values()) else
                    "n/a: tree records without leaves and slot_consts")
    elif not seen_ids:
        ptr_mode = NA_NO_IDS
    elif seen_no_ids:
        ptr_mode = "n/a: mixed ids"
    elif seen_cited != n_all:
        ptr_mode = ("n/a: records without ptr_consts" if kind == "dv" else
                    "n/a: records without slot_consts (drawn before S50 #20), or no vocab_size")
    else:
        ptr_mode = "ptr_consts" if kind == "dv" else "exact_ids"
    loop_mode = (NA_NO_CANVAS if kind == "tree" else NA_NO_IDS if not seen_ids or seen_no_ids else
                 "exact" if v_out is not None else "n/a: no vocab_size to tell a pointer id")
    missing_gold = sorted(t for t in pt if t not in gold_nows)
    nongold = "read" if not missing_gold else f"n/a: no decoded gold for {len(missing_gold)} targets"
    if missing_gold:
        for t in missing_gold:
            pt[t].c_nongold = -1
    return JobStats(kind=kind, per_target=pt, nonterm_mode=nonterm_mode, ptr_mode=ptr_mode,
                    canvas=None if kind == "tree" else canvas, nongold=nongold, loop_mode=loop_mode,
                    problems=problems, capped=bool(capped))


def _cited(r: Mapping[str, Any], kind: str, v_out: int | None, vocab: int | None, core: Sequence[Any],
           slot_lists: Mapping[str, Sequence[int]] | None, s: TargetStats) -> set[int] | None:
    """The constants one draw cites by pointer (and, for a flat/AR arm, by core row), or None when the
    record cannot say: a DV draw's `ptr_consts`; a flat/AR draw's ids through its `slot_consts`
    (`v5e_draw.base_fields`) and the arm's core; a tree draw's constant leaves the same way."""
    if kind == "dv":
        pc = r.get("ptr_consts")
        if pc is None:
            return None
        out = {int(x) for x in pc if x is not None}
        s.bad_ptr += sum(1 for x in pc if x is None)
        return out
    if v_out is None or vocab is None:
        return None
    slots = r.get("slot_consts")
    if slots is None and slot_lists is not None:
        slots = slot_lists.get(r["target"])
    if slots is None:
        return None
    if kind == "tree":
        tr = r.get("tree")
        if not tr:
            return None
        from scmd.data.tree.types import LEAF_CONST
        stream = [int(x) for x, kd in zip(tr.get("leaf_val") or (), tr.get("leaf_kind") or ())
                  if kd == LEAF_CONST]
    else:
        ids = r.get("ids")
        if ids is None:
            return None
        stream = [int(x) for x in (ids[:-1] if (ids and int(ids[-1]) == EOS_ID) else ids)]
    out = set()
    for x in stream:
        if x >= v_out:
            j = x - v_out
            if j < len(slots):
                out.add(int(slots[j]))
            else:
                s.bad_ptr += 1
        elif x >= vocab:
            i = x - vocab
            if i < len(core) and core[i] is not None:
                out.add(int(core[i]))
    return out


# ══ per-target tables and paired cells ═══════════════════════════════════════════════════════════
def pass_table(js: JobStats, keys: Sequence[str], *, nongold: bool = False, k: int = K
               ) -> dict[str, float | None]:
    """`{target: pass@k}` (None where n <= k, or the non-gold count is unreadable)."""
    out: dict[str, float | None] = {}
    for t in keys:
        s = js.per_target.get(t)
        if s is None or s.n <= k or (nongold and s.c_nongold < 0):
            out[t] = None
            continue
        out[t] = pass_at_k(s.n, s.c_nongold if nongold else s.c, k)
    return out


def _boot(v: Sequence[float], resamples: int, seed: int) -> Any:
    from scmd.eval.v5e_score import bootstrap_means
    return bootstrap_means(v, resamples=resamples, seed=seed)


def paired(arm: Mapping[str, float | None], ref: Mapping[str, float | None], keys: Sequence[str], *,
           resamples: int = RESAMPLES, seed: int = BOOT_SEED, ci: float = CI) -> dict[str, Any] | str:
    """Arm minus reference per target over `keys` (both defined), mean and the scorer's percentile
    interval (`v5e_score.bootstrap_means`), with the counts of targets up and down; n/a when no
    target has both."""
    from scmd.eval.v5e_score import ci_of, p_two_sided

    ts = [t for t in keys if arm.get(t) is not None and ref.get(t) is not None]
    if not ts:
        return "n/a: no target has both values"
    g = np.array([float(arm[t]) - float(ref[t]) for t in ts])
    st = _boot(g, resamples, seed)
    lo, hi = ci_of(st, ci)
    m = float(g.mean())
    return {"n_targets": len(ts), "mean": round(m, 6), "ci95": [round(lo, 6), round(hi, 6)],
            "p": round(p_two_sided(st, m), 6), "arm": round(float(np.mean([arm[t] for t in ts])), 6),
            "ref": round(float(np.mean([ref[t] for t in ts])), 6),
            "targets_pos": int((g > 1e-12).sum()), "targets_neg": int((g < -1e-12).sum())}


def _mean_or_na(vals: Sequence[float | None], why: str = NA_FEW_DRAWS) -> float | str:
    if not vals:
        return "n/a: empty cell"
    if any(v is None for v in vals):
        return why
    return round(float(np.mean(vals)), 6)


# ══ M1 ═══════════════════════════════════════════════════════════════════════════════════════════
def m1_rows(stats: Mapping[str, JobStats], strata: Mapping[str, Any], keys: Sequence[str], *,
            control: str, resamples: int = RESAMPLES, seed: int = BOOT_SEED, ci: float = CI
            ) -> tuple[dict[str, Any], dict[str, Any]]:
    """`(pass32, nongold)`: per cell (length x novelty) every arm's pass@32 over `keys` (the floor's
    complement) and its paired gain over `control`, and the same for NON-GOLD pass@32. `stats` is
    `{arm label: JobStats}` of one seed."""
    cl = cells(strata, keys)
    out = {}
    for which in ("pass32", "nongold"):
        tabs = {a: pass_table(js, keys, nongold=(which == "nongold")) for a, js in stats.items()}
        body: dict[str, Any] = {}
        for cell, ts in cl.items():
            row: dict[str, Any] = {"n_targets": len(ts)}
            for a, tab in tabs.items():
                if which == "nongold" and stats[a].nongold != "read":
                    row[a] = stats[a].nongold
                else:
                    row[a] = _mean_or_na([tab[t] for t in ts])
            if control in tabs and ts:
                row["gain_vs_" + control] = {
                    a: paired(tab, tabs[control], ts, resamples=resamples, seed=seed, ci=ci)
                    for a, tab in tabs.items() if a != control}
            body[cell] = row
        out[which] = {"definition": _definition(strata), "control": control, "cells": body}
    return out["pass32"], out["nongold"]


def _definition(strata: Mapping[str, Any]) -> dict[str, Any]:
    return {"buckets": strata.get("buckets"), "twin_defs": strata.get("twin_defs"),
            "train_rule": strata.get("train_rule"), "n_train": strata.get("n_train"),
            "nongold": "an accepted draw whose whitespace-stripped text equals the decoded gold "
                       "(controls/<slice>/{gold,dv_gold,tree_gold}) counts as a failure (VER-TWIN)",
            "strata": {"names_sha256": strata.get("names_sha256"), "view_id": strata.get("view_id"),
                       "tokenizer_id": strata.get("tokenizer_id")}}


def gain_8plus(stats: Mapping[str, JobStats], strata: Mapping[str, Any], keys: Sequence[str], *,
               control: str, arms: Sequence[str], resamples: int = RESAMPLES, seed: int = BOOT_SEED,
               ci: float = CI) -> dict[str, Any]:
    """M1's PRIMARY as a SHADOW of the decision: each arm's paired pass@32 gain over `control` on the
    complement's 8+-token targets, its bootstrap p and the Holm adjustment over `arms` (the stanza's
    family). Report-only: the decision reads `decision_targets`, never this."""
    from scmd.eval.v5e_score import holm_adjust

    ts = cells(strata, keys)["8+"]
    tabs = {a: pass_table(js, ts) for a, js in stats.items()}
    out: dict[str, Any] = {}
    raw: dict[str, float] = {}
    for a in arms:
        if a == control:
            continue
        if a not in tabs or control not in tabs:
            out[a] = f"n/a: no {'arm' if a not in tabs else 'control'} job"
            continue
        r = paired(tabs[a], tabs[control], ts, resamples=resamples, seed=seed, ci=ci)
        out[a] = r
        if isinstance(r, dict):
            raw[a] = r["p"]
    adj = holm_adjust(raw)
    for a, p in adj.items():
        out[a]["p_holm"] = round(p, 6)
        out[a]["family_size"] = len(raw)
    return out


# ══ M4 ═══════════════════════════════════════════════════════════════════════════════════════════
def m4_rows(stats: Mapping[str, JobStats], strata: Mapping[str, Any], keys: Sequence[str], *,
            gold_len: Mapping[str, Mapping[str, int]] | None = None) -> dict[str, Any]:
    """Per arm, per LENGTH stratum: canvas-fill and non-termination (exact, or the labelled proxy),
    `<eos>` emission, the length ratio to gold (median over draws, over terminating draws, over
    accepted draws), pointer loops, pointers per draw (and per non-terminating draw), and pointer
    recall / precision against the gold's citations. `gold_len[arm]` overrides the strata's gold
    length for an arm drawn on another view (A6: its own strata); an arm whose view has none reads
    the length ratio n/a."""
    tg = strata["targets"]
    out: dict[str, Any] = {}
    for a, js in stats.items():
        per_ls: dict[str, Any] = {}
        glen = gold_len.get(a) if gold_len else None
        for ls in LEN_STRATA:
            ts = [t for t in keys if t in js.per_target and in_cell(tg[t], ls)]
            per_ls[ls] = _m4_cell(js, ts, tg, glen)
        out[a] = {"kind": js.kind, "nonterm_mode": js.nonterm_mode, "ptr_mode": js.ptr_mode,
                  "canvas": js.canvas if js.kind != "tree" else NA_NO_CANVAS,
                  "by_length": per_ls, "problems": js.problems}
    return out


def _m4_cell(js: JobStats, ts: Sequence[str], tg: Mapping[str, Any],
             glen: Mapping[str, int] | None) -> dict[str, Any]:
    pt = js.per_target
    if not ts:
        return {"n_targets": 0}
    n = sum(pt[t].n for t in ts)
    c: dict[str, Any] = {"n_targets": len(ts), "n_draws": n}
    canvas_ok = js.kind != "tree"
    exact = js.nonterm_mode == "exact"
    if not canvas_ok:
        for k in ("canvas_fill", "nonterm", "eos_rate", "len_ratio_median", "len_ratio_median_term",
                  "len_ratio_median_accepted", "loop_rate", "nptr_per_nonterm_draw"):
            c[k] = NA_NO_CANVAS
    else:
        if exact or js.nonterm_mode == PROXY_MODE:
            c["nonterm"] = round(sum(pt[t].nonterm for t in ts) / n, 6)
            c["canvas_fill"] = round(sum(pt[t].canvas_fill for t in ts) / n, 6)
        else:
            c["nonterm"] = c["canvas_fill"] = js.nonterm_mode
        c["eos_rate"] = round(sum(pt[t].eos for t in ts) / n, 6) if exact else NA_NO_IDS
        if glen is None and js.kind == "dv":
            for k in ("len_ratio_median", "len_ratio_median_term", "len_ratio_median_accepted"):
                c[k] = "n/a: no A6-view strata (gold length in A6's columns)"
        else:
            gl = glen or {t: int(tg[t]["gold_len"]) for t in ts}
            ratio = np.concatenate([np.asarray(pt[t].n_real, float) / gl[t] for t in ts])
            term = np.concatenate([np.asarray(pt[t].term, bool) for t in ts])
            c["len_ratio_median"] = round(float(np.median(ratio)), 6)
            c["len_ratio_median_term"] = (
                js.nonterm_mode if not (exact or js.nonterm_mode == PROXY_MODE) else
                round(float(np.median(ratio[term])), 6) if term.any() else "n/a: no terminating draw")
            acc = [np.asarray(pt[t].acc_n_real, float) / gl[t] for t in ts if pt[t].acc_n_real]
            c["len_ratio_median_accepted"] = (round(float(np.median(np.concatenate(acc))), 6) if acc
                                              else "n/a: no accepted draw")
        c["loop_rate"] = (round(sum(pt[t].loops for t in ts) / n, 6) if js.loop_mode == "exact"
                          else js.loop_mode)
        nptr = np.concatenate([np.asarray(pt[t].nptr, float) for t in ts])
        term = np.concatenate([np.asarray(pt[t].term, bool) for t in ts])
        if not (exact or js.nonterm_mode == PROXY_MODE):
            c["nptr_per_nonterm_draw"] = js.nonterm_mode
        else:
            c["nptr_per_nonterm_draw"] = (round(float(nptr[~term].mean()), 6) if (~term).any()
                                          else "n/a: no non-terminating draw")
    nptr = np.concatenate([np.asarray(pt[t].nptr, float) for t in ts])
    c["nptr_per_draw"] = round(float(nptr.mean()), 6)
    if js.ptr_mode.startswith("n/a"):
        c["ptr_recall"] = c["ptr_precision"] = js.ptr_mode
    else:
        rec = [pt[t].rec_sum / pt[t].rec_n for t in ts if pt[t].rec_n]
        prc = [pt[t].prec_sum / pt[t].prec_n for t in ts if pt[t].prec_n]
        c["ptr_recall"] = round(float(np.mean(rec)), 6) if rec else "n/a: no gold citation"
        c["ptr_precision"] = round(float(np.mean(prc)), 6) if prc else "n/a: no cited constant"
        c["ptr_recall_n_targets"], c["ptr_precision_n_targets"] = len(rec), len(prc)
        c["bad_ptr"] = sum(pt[t].bad_ptr for t in ts)
    c["decode_error"] = round(sum(pt[t].dec_err for t in ts) / n, 6)
    if js.capped:
        # the step cap's own category (perf/draw-speed): failed draws, inside `nonterm`, never
        # `decode_error` or `canvas_fill`; recorded on a capped job only, so every other cell keeps
        # the keys it had
        c["aborted"] = round(sum(pt[t].aborted for t in ts) / n, 6)
    return c


# ══ M3 ═══════════════════════════════════════════════════════════════════════════════════════════
def distinct_init_row(jobs: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """M3: per arm, the `init_seed` each seed's job records. `distinct` holds iff no two seeds of an
    arm share one (with one seed per arm it holds VACUOUSLY, and the row says so); `from_run` iff
    every job's `init_seed` is its seed (`run.init_seed_from_run`, the v6 configs' setting)."""
    by: dict[str, dict[int, Any]] = {}
    for j in jobs:
        by.setdefault(str(j["label"]), {})[int(j["seed"])] = j.get("init_seed")
    distinct = all(len(set(v.values())) == len(v) and None not in v.values() for v in by.values())
    from_run = all(v.get(s) == s for v in by.values() for s in v)
    n_seeds = sorted({len(v) for v in by.values()})
    return {"init_seeds": {a: {f"seed{s}": i for s, i in sorted(v.items())} for a, v in sorted(by.items())},
            "distinct": distinct, "init_seed_is_seed": from_run, "seeds_per_arm": n_seeds,
            "vacuous": n_seeds == [1]}


def decide_runlevel(gains: Mapping[int, Mapping[str, float]], keys: Sequence[str], *,
                    resamples: int = RESAMPLES, seed: int = BOOT_SEED, ci: float = CI) -> dict[str, Any]:
    """M3's run-level-variance rule: a SEED x TARGET bootstrap of one arm's paired gain — each resample
    draws the seeds with replacement and, independently, the targets, and averages gain[s][t] over
    both — so the interval carries training variance, which a target-only bootstrap of one seed
    cannot (§1.2(b): about 2x wider). INERT with fewer than two seeds: it reads n/a and says why."""
    from scmd.eval.v5e_score import ci_of, p_two_sided

    seeds = sorted(gains)
    if len(seeds) < 2:
        return {"verdict": "n/a: the run-level rule needs >= 2 seeds", "n_seeds": len(seeds)}
    G = np.array([[float(gains[s][t]) for t in keys] for s in seeds])
    rng = np.random.default_rng(int(seed))
    S, T = G.shape
    st = np.empty(int(resamples))
    for i in range(int(resamples)):
        si = rng.integers(0, S, size=S)
        ti = rng.integers(0, T, size=T)
        st[i] = G[np.ix_(si, ti)].mean()
    m = float(G.mean())
    lo, hi = ci_of(st, ci)
    return {"n_seeds": S, "n_targets": T, "mean": round(m, 6), "ci95": [round(lo, 6), round(hi, 6)],
            "p": round(p_two_sided(st, m), 6), "per_seed": [round(float(x), 6) for x in G.mean(axis=1)],
            "rule": "seed x target bootstrap (seeds and targets resampled independently each draw)"}


# ══ the module-cluster bootstrap ═════════════════════════════════════════════════════════════════
def cluster_gain(gain: Mapping[str, float], module_of: Mapping[str, str], keys: Sequence[str], *,
                 resamples: int = RESAMPLES, seed: int = BOOT_SEED, ci: float = CI) -> dict[str, Any]:
    """The paired gain on a module-held-out slice, bootstrapped by MODULE: each resample draws the
    slice's modules with replacement and averages the gain over every target of the drawn modules
    (the targets of a module are not independent: 98.7-99.9% of a random-row slice's targets had a
    sibling in their module, §1.2(f)). `n_clusters` is reported beside it (ns_euler has 15)."""
    from scmd.eval.v5e_score import ci_of, p_two_sided

    ts = [t for t in keys if t in gain and gain[t] is not None]
    if not ts:
        return {"verdict": "n/a: no target has a gain"}
    mods = sorted({module_of[t] for t in ts})
    idx = {m: i for i, m in enumerate(mods)}
    sums = np.zeros(len(mods))
    cnts = np.zeros(len(mods))
    for t in ts:
        sums[idx[module_of[t]]] += float(gain[t])
        cnts[idx[module_of[t]]] += 1
    rng = np.random.default_rng(int(seed))
    pick = rng.integers(0, len(mods), size=(int(resamples), len(mods)))
    st = sums[pick].sum(axis=1) / cnts[pick].sum(axis=1)
    m = float(sums.sum() / cnts.sum())
    lo, hi = ci_of(st, ci)
    return {"n_targets": len(ts), "n_clusters": len(mods), "mean": round(m, 6),
            "ci95": [round(lo, 6), round(hi, 6)], "p": round(p_two_sided(st, m), 6),
            "rule": "modules resampled with replacement; the mean over every target of the drawn modules"}


__all__ = ["BOOT_SEED", "CLUSTER_SLICES", "CONTRACT_VERSION", "ContractError", "DECISION_STRATA", "FORMAT",
           "JobStats", "K", "KINDS", "LEN_STRATA", "LOOP_PERIOD_MAX", "LOOP_REPEATS_MIN", "NA_FEW_DRAWS",
           "NA_NO_CANVAS", "NA_NO_IDS", "PROXY_MODE", "PROXY_NREAL", "RESAMPLES", "TWIN_STRATA",
           "TargetStats", "cells", "cluster_gain", "decide_runlevel", "decision_targets",
           "distinct_init_row", "gain_8plus", "in_cell", "job_kind", "job_stats", "load_strata",
           "m1_rows", "m4_rows", "nows", "paired", "pass_table", "pointer_loop"]
