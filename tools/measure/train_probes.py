"""TRAIN PROBES — the measured training knowledge base's evidence producer.

`references/gpu/` pins the CARD, `references/lean/` pins the TOOLCHAIN, `references/` pins the
LITERATURE. Nothing pinned what this corpus and this model actually DO, which is why
`tools/sweep.py`'s docstring could say that "which architecture" had been answered from the
literature and never from this corpus. `references/train/` is that fourth KB and this file is its
registry.

WHAT A "PROBE" MEANS HERE, AND WHY IT CANNOT MEAN WHAT IT MEANS FOR LEAN
───────────────────────────────────────────────────────────────────────
`scmd/lean/probes.py` gets byte-stability for free: a probe is a Lean command, `run_probes`
re-elaborates it in seconds, and the recorded reply must come back identical. A training
observation costs GPU-HOURS and is not reproducible across hosts at all. So the axis is split by
cost, and only the cheap layer is a probe:

  LAYER 1 — DERIVED PROBES (this file). A probe reads a FROZEN INPUT — a committed fixture, or a
      `$data_root` artifact recorded with its sha256 — and recomputes a statistic from it. CPU,
      seconds, fully deterministic. Byte-stability holds CONDITIONALLY ON THE INPUT DIGESTS, and the
      digests live in the fixture beside the observations. That is the honest replacement for the
      Lean KB's unconditional property, and it keeps the doctrine intact: if a digest moves, that is
      a fact about an artifact having been re-measured, and recording it needs `--force`.

  LAYER 2 — DRAWS (the `draws` block, written by hand). A training run, a pass@1 campaign, a
      throughput pass. These are NOT probes. What replaces re-runnability is two rules the GPU KB
      already enforces: argue from RATIOS and WITHIN-ARM comparisons rather than from absolutes
      across hosts (finding 23 — every ratio survived a 2.2x contaminated draw; only the absolutes
      moved), and keep a superseded draw beside its successor rather than deleting it.

  LAYER 3 — EXTERNAL. The literature stays in `references/`; a note cites the bib key.

THIS IS NOT GREENFIELD, AND THAT IS THE POINT
─────────────────────────────────────────────
Six fixtures already carry this project's training evidence and are each read by a unit test that
RECOMPUTES the claim rather than reading a stored answer — `test_heldout_curves.py` re-fits the OLS,
`test_r4_pilot_arm_comparison.py` recomputes McNemar. That is already the KB contract. What was
missing is the registry, the digests, the consumer lines, the index and the force gate: `grep -rn`
over `tools/ scmd/ Makefile` found NO writer for any of the six. They were copied in by hand, which
is why `references/STATUS.md` grades every training claim **A** — analysed, with no producer.

NOTHING HERE CAN SATISFY A `required_measurement`, and that is structural rather than promised.
This file lives in `tools/measure/` for the same reason `gpu_probes.py` does; `scmd/model/cli.py
throughput` and the stage measurement passes remain the only programs that can. `train_probes`
appears nowhere in `config/gates.toml` and `tests/unit/test_train_kb.py` asserts it.

CLI:
  python3 tools/measure/train_probes.py --list
  python3 tools/measure/train_probes.py                 # print, write nothing
  python3 tools/measure/train_probes.py --write         # refuse if it would change the fixture
  python3 tools/measure/train_probes.py --write --force # record a change deliberately
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]
FIXTURES = REPO / "tests" / "fixtures"
DEST = FIXTURES / "train_probes" / "replies.json"

PROBE_SCHEMA = "train_probes/1"

#: Area prefixes, two letters so probe ids stay greppable across four KBs without colliding with
#: Lean's `[KETN]-` or the GPU KB's `[A-F]-`.
#:   TC  the corpus            TL  learning curves        TS  sampling / decoding
#:   TV  verification / pass@1  TR  run mechanics
AREAS = ("TC", "TL", "TS", "TV", "TR")


@dataclass(frozen=True)
class Probe:
    """One question about what this corpus and this model do, and the input that answers it.

    `inputs` names the frozen artifacts the observer may read. Every one is digested into the
    fixture, which is what makes "regenerate twice, diff empty" a real check *conditional on those
    bytes* — the strongest property available when the underlying evidence costs GPU-hours.

    `note` is the `references/train/notes/` stem that must cite this probe;
    `tests/unit/test_train_kb.py` asserts the citation in both directions.
    """

    id: str
    note: str
    asks: str
    inputs: tuple[str, ...]
    observe: str

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


# ── inputs ───────────────────────────────────────────────────────────────────────────────────────

def _load(rel: str) -> Any:
    return json.loads((FIXTURES / rel).read_text(encoding="utf-8"))


def _digest(rel: str) -> dict[str, Any]:
    b = (FIXTURES / rel).read_bytes()
    return {"kind": "committed", "path": f"tests/fixtures/{rel}",
            "sha256": hashlib.sha256(b).hexdigest(), "bytes": len(b)}


# ── observers: a frozen input -> a small, deterministic, JSON-able fact ─────────────────────────
#
# Pure functions of the input's CONTENT. Anything depending on when the probe ran, on the host, or
# on a path does not belong in a fixture a later run must reproduce byte for byte.

def _ols(points: Sequence[tuple[float, float]]) -> dict[str, float]:
    """Slope, its SE and t. Plain arithmetic — this repo has no scipy, and `scmd.eval.heldout.trend`
    is the same computation one module away; duplicated here only so a `tools/measure` probe imports
    no `scmd.eval` machinery it would then be pinning."""
    n = len(points)
    xs = [float(x) for x, _ in points]
    ys = [float(y) for _, y in points]
    xb, yb = sum(xs) / n, sum(ys) / n
    sxx = sum((x - xb) ** 2 for x in xs)
    slope = sum((x - xb) * (y - yb) for x, y in zip(xs, ys)) / sxx
    icept = yb - slope * xb
    sse = sum((y - (icept + slope * x)) ** 2 for x, y in zip(xs, ys))
    se = math.sqrt(sse / (n - 2) / sxx) if n > 2 and sse > 0 else 0.0
    return {"slope": slope, "se": se, "t": (slope / se if se else float("inf")), "n": n}


def _series(arm: str, split: str = "union") -> list[tuple[int, float]]:
    """`(epoch, loss)` for one arm. The fixture stores `epochs` and `series[split]` as two parallel
    lists, which is why this zips rather than reading a row shape."""
    a = _load("heldout_curves.json")["arms"][arm]
    return sorted(zip((int(e) for e in a["epochs"]), (float(v) for v in a["series"][split])))


def obs_heldout_turn(arm: str) -> Callable[[], dict[str, Any]]:
    def go() -> dict[str, Any]:
        pts = _series(arm)
        best_ep, best = min(pts, key=lambda p: p[1])
        last_ep, last = pts[-1]
        late = [p for p in pts if p[0] >= 85]
        return {"n_checkpoints": len(pts), "best_epoch": best_ep,
                "best": round(best, 6), "final": round(last, 6), "final_epoch": last_ep,
                "overshoot_frac": round(last / best - 1.0, 6),
                "late_slope": round(_ols(late)["slope"], 10),
                "late_t": round(_ols(late)["t"], 3)}
    return go


def obs_epoch_hole() -> dict[str, Any]:
    """GAP-RUNS-012 as a number: which epochs `ckpt.retain = 16` destroyed, on both arms."""
    out: dict[str, Any] = {}
    for arm in ("scmd", "ar"):
        have = {e for e, _ in _series(arm)}
        missing = sorted(set(range(1, 101)) - have)
        out[arm] = {"present": len(have), "missing": len(missing),
                    "gap_lo": missing[0] if missing else None,
                    "gap_hi": missing[-1] if missing else None}
    return out


def obs_c2_ratio() -> dict[str, Any]:
    """C2 in one row: the two arms' late-window degradation rates, and their ratio.

    A RATIO, deliberately — the GPU KB's finding 23 is that ratios survive contamination that moves
    absolutes, and here the two estimators are different estimands whose LEVELS may never share an
    axis. The ratio of within-arm slopes is the comparison the design licenses."""
    s = _ols([p for p in _series("scmd") if p[0] >= 85])["slope"]
    a = _ols([p for p in _series("ar") if p[0] >= 85])["slope"]
    return {"scmd_late_slope": round(s, 10), "ar_late_slope": round(a, 10),
            "ratio_ar_over_scmd": round(a / s, 4)}


def obs_arm_gap() -> dict[str, Any]:
    """The pilot pass@1 gap and its exact McNemar, RECOMPUTED from the 200 per-target cells.

    Recomputed rather than read: the fixture also stores the headline, so an observer that copied it
    would certify nothing. The discordant pair is (SCMD solves it, AR does not) against its mirror,
    at the TARGET level — "ever solved" — which is the unit the pre-registered rule names."""
    d = _load("r4_pilot_arm_comparison.json")
    arms = d["arms"]
    b = c = 0
    for cell in d["per_target"].values():
        s_ok, a_ok = bool(cell["scmd_ok"]), bool(cell["ar_ok"])
        b += s_ok and not a_ok
        c += a_ok and not s_ok
    n = b + c
    # Exact two-sided binomial on the discordant cells at p = 1/2.
    p = min(1.0, 2.0 * sum(math.comb(n, k) for k in range(0, min(b, c) + 1)) / (2.0 ** n)) if n else 1.0
    return {"n_targets": d["n_common_targets"],
            "scmd_pass1": arms["scmd"]["pass_at_1"], "ar_pass1": arms["ar"]["pass_at_1"],
            "gap_pp": round((arms["ar"]["pass_at_1"] - arms["scmd"]["pass_at_1"]) * 100, 3),
            "mcnemar_b": b, "mcnemar_c": c, "p_exact": round(p, 6),
            "scmd_syntax_failures": arms["scmd"]["syntax_failures"],
            "ar_syntax_failures": arms["ar"]["syntax_failures"]}


def obs_ambient_floor() -> dict[str, Any]:
    """GAP-M7-007: a zero-parameter policy against a 47.2M checkpoint, on the same 200 targets.

    Reads the ARM-COMPARISON fixture's own `ambient_floor` block rather than the standalone
    baseline, so the floor and the headline it qualifies come from one file and cannot drift apart.
    """
    d = _load("r4_pilot_arm_comparison.json")
    af, arms = d["ambient_floor"], d["arms"]
    n = af["n_targets"]
    return {"n_targets": n,
            "any_constant_tactic_frac": round(af["any_constant_tactic_targets"] / n, 5),
            "by_aesop_frac": round(af["by_aesop_targets"] / n, 5),
            "scmd_pass1": arms["scmd"]["pass_at_1"], "ar_pass1": arms["ar"]["pass_at_1"],
            "floor_over_scmd": round(af["any_constant_tactic_targets"] / n
                                     / arms["scmd"]["pass_at_1"], 3)}


OBSERVERS: dict[str, Callable[[], dict[str, Any]]] = {
    "heldout_turn_scmd": obs_heldout_turn("scmd"),
    "heldout_turn_ar": obs_heldout_turn("ar"),
    "epoch_hole": obs_epoch_hole,
    "c2_ratio": obs_c2_ratio,
    "arm_gap": obs_arm_gap,
    "ambient_floor": obs_ambient_floor,
}


# ── the registry ─────────────────────────────────────────────────────────────────────────────────

PROBES: tuple[Probe, ...] = (
    Probe(id="TL-scmd-arm-is-past-its-optimum", note="learning-curves",
          asks="Was the SCMD arm still improving at epoch 100?",
          inputs=("heldout_curves.json",), observe="heldout_turn_scmd"),
    Probe(id="TL-ar-arm-turns-at-epoch-8", note="learning-curves",
          asks="Where does the matched AR arm's held-out loss turn, and how far past it does the "
               "matched schedule run?",
          inputs=("heldout_curves.json",), observe="heldout_turn_ar"),
    Probe(id="TL-c2-degradation-ratio", note="learning-curves",
          asks="C2 as a within-arm ratio: how much faster does AR degrade than SCMD after the turn?",
          inputs=("heldout_curves.json",), observe="c2_ratio"),
    Probe(id="TR-retain-destroyed-a-curve", note="run-mechanics",
          asks="Which epochs did `ckpt.retain = 16` delete, on each arm?",
          inputs=("heldout_curves.json",), observe="epoch_hole"),
    Probe(id="TV-pilot-arm-gap", note="arm-comparison",
          asks="The pilot pass@1 gap and its exact McNemar, from per-target counts.",
          inputs=("r4_pilot_arm_comparison.json",), observe="arm_gap"),
    Probe(id="TV-ambient-floor-beats-both-arms", note="pass1",
          asks="What does a zero-parameter one-tactic policy score on the same 200 targets?",
          inputs=("r4_pilot_arm_comparison.json",), observe="ambient_floor"),
)


def by_id(pid: str) -> Probe:
    for p in PROBES:
        if p.id == pid:
            return p
    raise KeyError(f"no probe {pid!r}; registry has {len(PROBES)}")


def registry_digest(probes: Sequence[Probe] = PROBES) -> str:
    """Stable over the registry's CONTENT, id-sorted so declaration order is not part of it."""
    blob = json.dumps([p.as_dict() for p in sorted(probes, key=lambda p: p.id)],
                      sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def run_probes(probes: Sequence[Probe] = PROBES) -> dict[str, Any]:
    """Every observation. A probe that raises records the failure rather than vanishing — a missing
    observation and a failing one are different facts, and only one of them is a bug here."""
    out: dict[str, Any] = {}
    for p in sorted(probes, key=lambda x: x.id):
        try:
            out[p.id] = OBSERVERS[p.observe]()
        except Exception as exc:                                        # noqa: BLE001
            out[p.id] = {"error": f"{type(exc).__name__}: {exc}"}
    return out


def fixture(observations: dict[str, Any], *, probes: Sequence[Probe] = PROBES) -> dict[str, Any]:
    """The committed record. No timestamp and no host: byte-stable on a re-run, CONDITIONAL on the
    input digests, which is why `inputs` is part of the file rather than a comment."""
    inputs: dict[str, dict[str, Any]] = {}
    for p in probes:
        for rel in p.inputs:
            inputs.setdefault(rel, _digest(rel))
    return {
        "schema": PROBE_SCHEMA,
        "registry_digest": registry_digest(probes),
        "n_probes": len(probes),
        "inputs": {k: inputs[k] for k in sorted(inputs)},
        "observations": {k: observations[k] for k in sorted(observations)},
    }


def dumps(fx: dict[str, Any]) -> str:
    return json.dumps(fx, indent=1, sort_keys=True, ensure_ascii=False) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--list", action="store_true", help="print the registry and exit")
    ap.add_argument("--write", action="store_true", help="record the fixture")
    ap.add_argument("--force", action="store_true",
                    help="record a CHANGED fixture. A diff here is a fact about an artifact having "
                         "been re-measured, which is why recording one is deliberate.")
    args = ap.parse_args()

    if args.list:
        for p in sorted(PROBES, key=lambda x: x.id):
            print(f"  {p.id:38s} {p.note:16s} <- {', '.join(p.inputs)}")
        print(f"\n{len(PROBES)} probes · registry {registry_digest()[:16]}")
        return 0

    text = dumps(fixture(run_probes()))
    if not args.write:
        sys.stdout.write(text)
        return 0

    DEST.parent.mkdir(parents=True, exist_ok=True)
    if DEST.is_file() and DEST.read_text(encoding="utf-8") == text:
        print(f"unchanged: {DEST.relative_to(REPO)}")
        return 0
    if DEST.is_file() and not args.force:
        print(f"WOULD CHANGE {DEST.relative_to(REPO)} — re-run with --force to record it.\n"
              "A diff is a fact about an input having been re-measured, not a stale fixture: read "
              "the diff, fix the note, then force.", file=sys.stderr)
        return 1
    DEST.write_text(text, encoding="utf-8")
    print(f"wrote {DEST.relative_to(REPO)} ({len(PROBES)} probes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
