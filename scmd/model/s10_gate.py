"""`[S10]`'s four declared measurements, re-run at call time. The S11 arrangement, for M3.

WHY A SEPARATE MODULE AND NOT MORE OF `cli.py`
──────────────────────────────────────────────
`scmd/model/cli.py` is already S9's measurement pass and is long. These four figures share nothing
with it — no permutation sweep, no throughput harness, no `gpu24` refusal — so they live beside it
rather than inside it, and `cli.py` gains one thin subcommand that calls in here.

THE FIGURES ARE COMPUTED, NEVER QUOTED
──────────────────────────────────────
Same rule `scmd/train/cli.py` states for M5: a command that prints numbers a test once produced
makes the committed report a record of a past pytest run rather than a statement about the shipped
code. Every function below drives `scmd.model.{objective,noise,sample,repair}` directly.

THE ONE MODEL THAT IS DELIBERATELY NOT THE REAL ONE
───────────────────────────────────────────────────
`obj.nelbo_rel_err` runs against `FixedLogits`, a model whose logits do not depend on `y_noisy`.
That is not a shortcut, it is the only class the closed form applies to: with a real model
`E_t E_q [(1/t) Σ_masked c_i]` has no closed form at all, and the identity being checked —

    E_t E_q [ (1/t) · Σ_{i masked} c_i ]  =  Σ_i c_i     for ANY distribution over `t`

— is a property of the OBJECTIVE and the forward process together, not of any weights. The `t` in
the weight cancels the `t` in the masking probability, and that cancellation is the whole content of
MDLM's reduction (`sahoo2024mdlm`). A real model would make the check measure the model instead, and
would have no reference value to measure it against.
"""

from __future__ import annotations

from typing import Any

#: The reduced geometry the four probes run at. Small on purpose: every one of them is about whether
#: an equation holds, and none is about scale. `sample.overfit_loss`'s two deviations from the
#: shipped config are documented at `overfit_loss` below, because they are choices rather than sizes.
V, K, LT, LP, LY = 48, 4, 8, 6, 16
#: A6's `[S10]` under R14 (WP-P4, `s10-gate --dv`): writes here, under these keys, REPORT-ONLY.
S10_DV_DIR = "s10_dv_v1"
DV_S10_KEYS = ("noise.dv_tactic_atomic_frac", "noise.dv_couple_atomic_frac")


def _batch(b: int = 3, *, seed: int = 0, ly: int = LY, k: int = K, v: int = V) -> dict[str, Any]:
    """A batch whose proof CONTAINS a pointer label, which is the half that is easy to omit.

    A proof of pure vocabulary tokens exercises `[vocab ; pointer]` only on its vocabulary side, so a
    broken pointer half would pass every loss check built on one.
    """
    import torch

    g = torch.Generator().manual_seed(seed)
    proof = torch.randint(8, v, (b, ly), generator=g)
    proof[:, 2] = v + torch.randint(0, k, (b,), generator=g)
    return {"target": torch.randint(8, v, (b, LT), generator=g),
            "target_mask": torch.ones(b, LT, dtype=torch.bool),
            "premise": torch.randint(8, v, (b, k, LP), generator=g),
            "premise_len": torch.full((b, k), LP),
            "premise_mask": torch.ones(b, k, dtype=torch.bool),
            "proof": proof}


class _FixedLogits:
    """Logits independent of `y_noisy` — see the module docstring for why this is the right model."""

    class cfg:                                     # a stand-in for `ScmdConfig`, one field deep
        causal = False
        ly = LY
        vocab_size = V
        k_max = K

    def __init__(self, seed: int = 3, scale: float = 1.5) -> None:
        import torch

        from scmd.common.schemas import MASK_ID

        g = torch.Generator().manual_seed(seed)
        self.logits = torch.randn(1, LY, V + K, generator=g) * scale
        self.logits[..., MASK_ID] = float("-inf")  # what `apply_output_constraints` does

    def encode(self, *a: Any, **k: Any) -> None:
        return None

    def decode(self, enc: Any, y: Any, **k: Any) -> Any:
        return self.logits.expand(y.shape[0], LY, V + K)


# ══ obj.nelbo_rel_err ════════════════════════════════════════════════════════════════════════════
def nelbo_rel_err(*, samples: int = 100_000, chunk: int = 2000, seed: int = 21) -> dict[str, Any]:
    """The `1/t` estimator against `Σ_i c_i`, through the SHIPPED `MdlmObjective.terms`.

    `stderr / closed_form` is reported beside the error for a reason the gate cannot express: a
    pass on a sample too small to fail is not a pass. The test asserts it is under a quarter of the
    bound; the report carries it so a later reader can check that themselves.
    """
    from scmd.model.objective import MdlmObjective, nelbo_monte_carlo

    chk = nelbo_monte_carlo(MdlmObjective(p_tac=0.0, seed=0), _FixedLogits(),
                            _batch(1, seed=seed), samples=samples, chunk=chunk)
    return {"rel_err": float(chk.rel_err), "estimate": float(chk.estimate),
            "closed_form": float(chk.closed_form), "stderr": float(chk.stderr),
            "samples": int(chk.samples),
            "stderr_over_closed_form": float(chk.stderr / chk.closed_form)}


# ══ noise.tactic_atomic_frac ═════════════════════════════════════════════════════════════════════
def tactic_atomic(*, draws: int = 12, b: int = 16, ly: int = 60) -> dict[str, Any]:
    """Every span masked in full or kept intact, at `p_tac = 1.0`, over many draws and many `t`.

    §6 quotes `leang2026pythagoras`: "a whole tactic is therefore either masked in full or kept
    intact; partial masking inside a tactic does not occur". A partial mask is a PER-DRAW event, so
    one seed proves nothing and the worst over `draws` is what is reported — a mean would let a
    single violating draw hide under eleven clean ones.
    """
    import torch

    from scmd.model.noise import LINEAR, Span, corrupt, tactic_atomic_frac

    def gen(s: int):
        return torch.Generator().manual_seed(s)

    spans = [[Span(0, 7), Span(7, 19), Span(19, 40), Span(44, 60)] for _ in range(b)]
    y0 = torch.randint(8, 40, (b, ly), generator=gen(5))
    per_draw = []
    all_tactic = True
    for s in range(draws):
        t = LINEAR.sample_t(b, generator=gen(100 + s))
        c = corrupt(y0, t=t, spans=spans, p_tac=1.0, generator=gen(s))
        per_draw.append(float(tactic_atomic_frac(c.masked, spans)))
        all_tactic = all_tactic and bool(c.tactic.all())
    return {"worst": min(per_draw), "per_draw": per_draw, "draws": draws,
            "n_spans": len(spans[0]) * b, "all_rows_flagged_tactic": all_tactic}


# ══ sample.overfit_loss ══════════════════════════════════════════════════════════════════════════
def overfit_loss(*, steps: int = 400, seed: int = 0) -> dict[str, Any]:
    """Eight examples to memorisation, then decoded back. `[S10]`'s `do_not_proceed_if`.

    "If one batch does not overfit, the loss is not wired up and every later number is noise"
    (`plan/P4-model/gates.md`). Both halves are reported at the same moment, because a loss that
    fell without the proofs decoding back is a loss that fell on a different problem.

    TWO DEVIATIONS FROM THE SHIPPED CONFIG, BOTH ARTIFACTS OF THE REDUCED GEOMETRY AND BOTH
    DISCLOSED. `r9_calibrate=False`: at `K = 4, V = 48` the R9 solve can return `balance = -8.2`,
    a barrier one scalar has to cross at ~`lr` per Adam step — ~2,700 steps against a budget of 400.
    At the shipped `K = 64` it solves to |balance| < 0.4. `init_std=0.1` against 0.02: with tied
    embeddings a 0.02 init puts every logit inside +/-0.3 and most of the budget goes into growing
    the output scale rather than fitting (0.4194 at 400 steps against 0.0023 here). This probe asks
    whether the LOSS is wired up, so it does not carry the init band's problem — but P5's warmup
    should know the second figure.
    """
    import torch

    from scmd.model.objective import MdlmObjective
    from scmd.model.sample import overfit_batch
    from scmd.model.scmd import Scmd, ScmdConfig

    torch.manual_seed(seed)
    cfg = ScmdConfig(vocab_size=V, d=64, h=4, n_enc=2, n_dec=2, lt=LT, lp=LP, ly=12,
                     k_max=K, init_std=0.1, r9_calibrate=False)
    model = Scmd(cfg)
    batch = _batch(8, seed=7, ly=12)
    res = overfit_batch(model, batch, MdlmObjective(p_tac=0.0, seed=0), steps=steps)
    return {"final_loss": float(res.final_loss), "steps_to_target": res.steps_to_target,
            "exact": int(res.n_exact), "n": int(res.n_examples),
            "converged": bool(res.converged), "best_loss": float(res.best_loss),
            "steps": steps}


# ══ repair.locality_exact ════════════════════════════════════════════════════════════════════════
def repair_locality(*, rounds: int = 4, b: int = 8) -> dict[str, Any]:
    """Exactly the enclosing span re-masked, everything else bitwise unchanged.

    `locality_exact` is a fraction of ROUNDS rather than of examples, which matters: an example that
    needed no repair at all contributes no round, so a loop that never fired would otherwise report
    1.0 having re-masked nothing. `rounds_used` is carried beside it so that reading is available.

    The verifier is INJECTED — `scmd.model` never imports `scmd.lean` — and here it is a function
    that reports the first position at which the proof differs from a known gold, which is the
    cheapest verdict shape that still exercises the enclosing-span lookup.
    """
    import torch

    from scmd.common.schemas import MASK_ID
    from scmd.model.noise import Span
    from scmd.model.repair import RepairLoop, Verdict
    from scmd.model.sample import ConfidenceSampler, SamplerConfig

    g = torch.Generator().manual_seed(11)
    gold = torch.randint(8, V, (b, LY), generator=g)
    spans = [[Span(0, 4), Span(4, 9), Span(9, LY)] for _ in range(b)]

    class _Cfg:
        causal, ly, vocab_size, k_max = False, LY, V, K

    class _WantsEverything:
        """Predicts GOLD inside a hole and a token nobody asked for at every RESOLVED position.

        The second half is what makes the locality figure mean anything. A stub that simply agreed
        with the surviving proof would satisfy "all else bitwise unchanged" without carry-over
        having done a thing, so the measurement would pass against a repair loop that did not
        preserve anything. A real `Scmd` at random init is the wrong instrument here for the same
        reason in reverse: what it predicts outside the hole is arbitrary, so a pass would be luck.
        """

        OTHER = 40

        def __init__(self) -> None:
            self.cfg = _Cfg()

        def encode(self, *a: Any, **k: Any) -> None:
            return None

        def decode(self, enc: Any, y: Any, **k: Any) -> Any:
            n = int(y.shape[0])
            lg = torch.full((n, LY, V + K), -8.0)
            lg[..., MASK_ID] = float("-inf")
            for i in range(n):
                for j in range(LY):
                    if int(y[i, j]) == MASK_ID:
                        lg[i, j, int(gold[i, j])] = 5.0
                    else:
                        lg[i, j, self.OTHER] = 9.0
            return lg

    batch = {"target": torch.randint(8, V, (b, LT), generator=g),
             "target_mask": torch.ones(b, LT, dtype=torch.bool),
             "premise": torch.randint(8, V, (b, K, LP), generator=g),
             "premise_len": torch.full((b, K), LP),
             "premise_mask": torch.ones(b, K, dtype=torch.bool),
             "proof": gold}

    def verify(proof: Any, *, example: int) -> Verdict:
        bad = (proof != gold[example]).nonzero().flatten()
        return Verdict(True) if bad.numel() == 0 else Verdict(False, int(bad[0]), "mismatch")

    # A candidate that differs from gold at one position per example, so every example needs
    # exactly one repair and `locality_exact` is a fraction of rounds that actually happened.
    y = gold.clone()
    y[:, 5] = (y[:, 5] + 1) % V

    res = RepairLoop(ConfidenceSampler(SamplerConfig(steps=8)), rounds=rounds).run(
        _WantsEverything(), batch, y, spans, verify)
    d = res.as_dict()
    return {"locality_exact": float(d["locality_exact"]),
            "max_rounds": int(d.get("max_rounds", 0)),
            "n_rounds": int(d["n_rounds"]), "verified_frac": float(d["verified_frac"]),
            "examples": b}


# ══ A6: [S10] under R14 (WP-P4) ══════════════════════════════════════════════════════════════════
def _decls_of(couple_of: Any) -> list[dict[int, list[int]]]:
    """Per row, `{proof declaration position: [its use positions]}` from a batch's `couple_of`."""
    out: list[dict[int, list[int]]] = []
    for row in couple_of.tolist():
        d: dict[int, list[int]] = {}
        for u, dp in enumerate(row):
            if dp >= 0:
                d.setdefault(int(dp), []).append(u)
        out.append(d)
    return out


def dv_tactic_atomic(batches: list[dict[str, Any]], *, draws: int = 12,
                     coupled: bool = True) -> dict[str, Any]:
    """`[S10]`'s atomicity, restated for A6's draw (R14) over REAL collated DV batches.

    Two figures, each the WORST draw (a violation is a per-draw event; a mean would hide it):
      * `tactic_worst` — `tactic_atomic_frac` over the ORIGINAL `proof_spans` at `p_tac = 1`: R14
        merges a tactic unit with every unit holding a coupled use, and a merged unit is a union of
        spans, so the property §6 quotes must survive the merge;
      * `couple_worst` — the fraction of proof DECLARATIONS masked together with ALL their uses
        (D6: no draw leaves a use visible with its declaration masked, `lc`'s DV5), at BOTH
        granularities (`p_tac` 0 and 1), with the D6 violations counted.
    `coupled = False` draws with the uncoupled `noise.corrupt` — the negative control that shows
    `couple_worst` is not 1.0 by construction. A population with no span (no couple) reads `None`,
    never a vacuous 1.0."""
    import torch

    from scmd.model.noise import LINEAR, corrupt, corrupt_coupled, tactic_atomic_frac
    from scmd.model.objective import batch_spans

    def gen(s: int) -> Any:
        return torch.Generator().manual_seed(s)

    tac: list[float] = []
    by: dict[str, list[float]] = {"0.0": [], "1.0": []}
    n_spans = n_couples = n_rows = d6 = 0
    for bi, b in enumerate(batches):
        y0, cpl = b["proof"], b["couple_of"]
        nb, ly = int(y0.shape[0]), int(y0.shape[1])
        spans = batch_spans(b["spans"])
        decls = _decls_of(cpl)
        n_rows += nb
        row_spans = sum(1 for row in spans for sp in row if sp.start < min(sp.end, ly))
        row_couples = sum(len(d) for d in decls)
        n_spans += row_spans
        n_couples += row_couples
        for s in range(int(draws)):
            t = LINEAR.sample_t(nb, generator=gen(1000 * bi + 100 + s))
            for p_tac in (1.0, 0.0):
                g = gen(1000 * bi + s)
                c = (corrupt_coupled(y0, t=t, couple_of=cpl, spans=spans, p_tac=p_tac, generator=g)
                     if coupled else corrupt(y0, t=t, spans=spans, p_tac=p_tac, generator=g))
                m = c.masked
                if p_tac == 1.0 and row_spans:
                    tac.append(float(tactic_atomic_frac(m, spans)))
                if not row_couples:
                    continue
                atomic = 0
                for r, d in enumerate(decls):
                    for dp, uses in d.items():
                        dm = bool(m[r, dp])
                        um = [bool(m[r, u]) for u in uses]
                        atomic += all(x == dm for x in um)
                        d6 += sum(1 for x in um if dm and not x)
                by[str(p_tac)].append(atomic / row_couples)
    both = by["0.0"] + by["1.0"]
    return {"tactic_worst": min(tac) if tac else None, "tactic_per_draw": tac,
            "couple_worst": min(both) if both else None,
            "couple_worst_by_p_tac": {k: (min(v) if v else None) for k, v in by.items()},
            "d6_violations": d6, "draws": int(draws), "n_batches": len(batches), "n_rows": n_rows,
            "n_spans": n_spans, "n_couples": n_couples, "coupled": bool(coupled)}


def dv_s10_pass(cfg_host: Any, spec: Any, *, n_rows: int, micro: int, draws: int,
                tokens: Any = None) -> dict[str, Any]:
    """`dv_tactic_atomic` over a DV view's REAL rows: the first `n_rows` SERVED examples of the run's
    train universe at epoch 0 (`scmd.train.dv_source.calibration_rows`), collated `micro` at a time by
    the view's `DvSource` (their `spans` are the view's `proof_spans`, their `couple_of` its R14
    `couple`). The source is M5's and the view M2's; imported inside the pass, as `dv-invariance`
    does — `scmd.model`'s own modules never read a view."""
    from scmd.model.scmd import TIERS
    from scmd.train.dv_source import DvSource, calibration_rows

    tier = str(spec.model_tier)
    if not getattr(TIERS.get(tier), "dv", False):
        raise SystemExit(f"s10-gate --dv: model tier {tier!r} is not a DV tier (A6)")
    src = DvSource.from_host(cfg_host, spec, device="cpu", tokens=tokens)
    exs = calibration_rows(src, int(n_rows), epoch=0, scan=max(256, 4 * int(n_rows)))
    batches = [src.collate(exs[i:i + int(micro)]) for i in range(0, len(exs), int(micro))]
    return {"tier": tier, "view_id": src.info.get("view_id"), "n_rows": len(exs),
            "micro": int(micro), "dv_tactic": dv_tactic_atomic(batches, draws=draws)}


def s10_dv_measurements(detail: dict[str, Any], gate: dict[str, Any]) -> list[dict[str, Any]]:
    """`DV_S10_KEYS`, report-only, each naming `[S10]`'s `tactic_atomic_frac` bound."""
    on = f" [{detail['host']}]" if detail.get("host") else ""
    t = detail.get("dv_tactic") or {}
    want = float(gate["tactic_atomic_frac"])
    where = (f"{t.get('n_rows')} real rows of view {str(detail.get('view_id'))[:16]} in "
             f"{t.get('n_batches')} batches, worst of {t.get('draws')} draws per batch{on}")

    def row(key: str, val: Any, what: str) -> dict[str, Any]:
        side = ("no population (an empty one is not a 1.0)" if val is None else
                f"{'inside' if val >= want else 'OUTSIDE'} [S10]'s `tactic_atomic_frac` = {want:g}")
        return {"key": key, "measured": val, "target": None, "tol": "report-only",
                "source": f"[m] A6's [S10] under R14: {what} — {where}; {side}. REPORT-ONLY "
                          "(WP-P4; the S50 draft)", "verdict": "pass"}

    return [row(DV_S10_KEYS[0], t.get("tactic_worst"),
                f"every ORIGINAL proof span masked in full or kept at p_tac = 1 through "
                f"`corrupt_coupled` ({t.get('n_spans')} spans; R14's merged units are unions of them)"),
            row(DV_S10_KEYS[1], t.get("couple_worst"),
                f"every proof declaration masked together with all its uses (D6) at p_tac 0 and 1 "
                f"({t.get('n_couples')} declarations, {t.get('d6_violations')} D6 violations; "
                f"by p_tac {t.get('couple_worst_by_p_tac')})")]


# ══ the rows ═════════════════════════════════════════════════════════════════════════════════════
def s10_measurements(detail: dict[str, Any], gate: dict[str, Any]) -> list[dict[str, Any]]:
    on = f" [{detail['host']}]" if detail.get("host") else ""

    def row(key, measured, target, tol, source, ok=None):
        return {"key": key, "measured": measured, "target": target, "tol": tol, "source": source,
                "verdict": "pass" if (ok is None or ok) else "fail"}

    rows: list[dict[str, Any]] = []

    n = detail.get("nelbo")
    if n is not None:
        want = float(gate["nelbo_rel_err_max"])
        rows.append(row(
            "obj.nelbo_rel_err", round(n["rel_err"], 6), want, "<=",
            f"the `1/t` estimator against the closed form `Σ c_i` over {n['samples']:,} draws of "
            f"`(t, mask)`{on}: estimate {n['estimate']:.6f} against {n['closed_form']:.6f}, stderr "
            f"{n['stderr']:.6f} ({n['stderr_over_closed_form']:.5f} of the closed form). Run through "
            "the SHIPPED `MdlmObjective.terms`, which calls `noise.corrupt`, so the check covers the "
            "weight and the forward process TOGETHER — the hand-written weight check cannot see "
            "whether they agree. The identity holds for any distribution over `t` because the `t` in "
            "the weight cancels the `t` in the masking probability, which is MDLM's whole reduction. "
            "The stderr ratio is reported because a pass on a sample too small to fail is not a pass",
            n["rel_err"] <= want))

    t = detail.get("tactic")
    if t is not None:
        want = float(gate["tactic_atomic_frac"])
        rows.append(row(
            "noise.tactic_atomic_frac", t["worst"], want, ">=",
            f"worst over {t['draws']} draws at `p_tac = 1.0`, {t['n_spans']} spans{on}: every span "
            "masked in full or kept intact. §6 quotes `leang2026pythagoras` — 'a whole tactic is "
            "therefore either masked in full or kept intact; partial masking inside a tactic does "
            "not occur'. The WORST draw is reported, not the mean: a partial mask is a per-draw "
            "event and a mean would let one violating draw hide under eleven clean ones. Every row "
            f"flagged tactic-masked: {t['all_rows_flagged_tactic']}",
            t["worst"] >= want))

    o = detail.get("overfit")
    if o is not None:
        want = float(gate["overfit_loss_max"])
        rows.append(row(
            "sample.overfit_loss", round(o["final_loss"], 6), want, "<=",
            f"eight examples to memorisation over {o['steps']} CPU steps{on}, reported as a running "
            f"mean at the END of the budget rather than at the moment it first crossed — stopping "
            f"early makes the figure a measurement of the stopping rule. Reached the bar at step "
            f"{o['steps_to_target']}; reconstruction {o['exact']} of {o['n']} exact through the "
            "sampler. Both halves at once, because a loss that fell without the proofs decoding "
            "back is a loss that fell on a different problem. `[S10]`'s `do_not_proceed_if`: if one "
            "batch does not overfit, the loss is not wired up and every later number is noise",
            o["final_loss"] <= want))

    r = detail.get("repair")
    if r is not None:
        want = float(gate["repair_locality_exact"])
        cap = int(gate["repair_rounds_max"])
        rows.append(row(
            "repair.locality_exact", r["locality_exact"], want, ">=",
            f"exactly the enclosing span re-masked and everything else bitwise unchanged, over "
            f"{r['n_rounds']} rounds on {r['examples']} examples{on} "
            f"({r['verified_frac']:.4f} verified), deepest round "
            f"{r['max_rounds']} against a cap of {cap}. A fraction of ROUNDS and not of examples: an "
            "example that needed no repair contributes no round, so a loop that never fired would "
            "report 1.0 having re-masked nothing. The verifier is injected — `scmd.model` never "
            "imports `scmd.lean`",
            r["locality_exact"] >= want and r["max_rounds"] <= cap))
    return rows
