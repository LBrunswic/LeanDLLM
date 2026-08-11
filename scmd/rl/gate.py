"""`[S23]`'s measurements, computed rather than quoted — and the one needing Lean left UNTAKEN.

WHAT THIS PASS IS FOR
─────────────────────
`gates.toml` declares `required_measurements = ["rl.env_parity_frac", "rl.reward_oracle_agreement"]`
for S23 and `tools/scoreboard.py` refuses `green` without them. The tests in `test_rl_env.py`
assert the same properties; a row says what the number WAS, over WHICH battery, and the row is
what a later reader audits — the same split `scmd.eval.gate` runs for S15.

THE PARITY BATTERY IS A COMMITTED FIXTURE, NOT A LOOP SOMEONE CAN SHRINK
────────────────────────────────────────────────────────────────────────
`tests/fixtures/rl_parity_battery.json` pins every configuration the gated row is measured over:
both schedule domains (the quota arithmetic differs between them and the policy hook sits beside
it) × both substrates — the R10 pad-cascade adversary stub, and a real tiny seed-0 `Scmd` at
temperature, where an unshared draw generator would make "parity" compare two different
trajectories and pass on luck. The row's figure is the MIN over cases: a battery whose weakest
case is 1.0 is a battery that passed, and an average would let one broken domain hide behind
five working ones.

THE HALF THIS PASS CANNOT TAKE, AND WHY IT EMITS NOTHING RATHER THAN SOMETHING
──────────────────────────────────────────────────────────────────────────────
`rl.reward_oracle_agreement` needs a live REPL: the M9 adapter composed over
`render_candidate -> lean_verifier` against the 200-target gold-oracle fixture, gold and
corrupted arms both. That composition is the REPL-owning caller's and lives in
`scmd/eval/agreement.py` — M9 never spawns Lean (`test_scmd_rl_never_imports_scmd_lean` holds
this module too). A pass run without it emits the rows it took, omits that one, and
`scoreboard.py` renders the stage INCOMPLETE — the honest state, exactly as `[S15]`'s split
established.
"""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Final, Mapping, Sequence

import torch

from scmd.common.ids import sha256_file
from scmd.common.paths import repo_root
from scmd.common.schemas import MASK_ID, PAD_ID
from scmd.model.sample import SamplerConfig
from scmd.rl.env import env_parity
from scmd.rl.policy import N_FEATURES, CnnPolicy, obs_features

__all__ = [
    "BATTERY_FIXTURE",
    "parity_battery",
    "policy_shape",
    "s23_measurements",
]

#: The committed battery. One definition, read by the pass and by `test_rl_gate.py`'s coverage
#: assertions, so the domain the row claims and the domain the test pins cannot drift apart.
BATTERY_FIXTURE: Final[str] = "rl_parity_battery.json"

#: `policy_forward_ms`'s default geometry: the SHIPPED one (`Ly = 384`, ms16k's V = 16,384,
#: `K_MAX = 64`), because a per-step overhead priced at a toy width would understate the
#: `log_softmax` over `V + K` that dominates `obs_features`.
SHIPPED_LY: Final[int] = 384
SHIPPED_V: Final[int] = 16384
SHIPPED_K: Final[int] = 64


def _battery_doc(path: Path | None = None) -> tuple[Path, dict[str, Any]]:
    p = path or repo_root() / "tests" / "fixtures" / BATTERY_FIXTURE
    return p, json.loads(p.read_text(encoding="utf-8"))


class _CascadeStubConfig:
    def __init__(self, ly: int, v: int, k: int) -> None:
        self.causal, self.ly, self.vocab_size, self.k_max = False, ly, v, k


class _CascadeStub:
    """R10's own adversary, the same construction `test_model_sample.py` and `test_rl_env.py`
    use: over-confident on `<pad>` next to a resolved `<pad>`, gold elsewhere. It is IN the
    battery because it is the stub whose cascade a mis-wired hook would let loose — a parity
    check over a model that never tempts the guard proves less than one over the model built to.
    """

    def __init__(self, geom: Mapping[str, int], gold: torch.Tensor) -> None:
        self.cfg = _CascadeStubConfig(geom["ly"], geom["v"], geom["k"])
        self._gold = gold
        self._plen = int(geom["plen"])

    def encode(self, *a: Any, **k: Any) -> None:
        return None

    def decode(self, enc: Any, y: torch.Tensor, **k: Any) -> torch.Tensor:
        b, ly, v = int(y.shape[0]), self.cfg.ly, self.cfg.vocab_size
        lg = torch.full((b, ly, v + self.cfg.k_max), -8.0)
        lg[..., MASK_ID] = float("-inf")
        for i in range(b):
            for j in range(ly):
                left = int(y[i, j - 1]) if j > 0 else None
                right = int(y[i, j + 1]) if j + 1 < ly else PAD_ID
                if j >= self._plen or left == PAD_ID or right == PAD_ID:
                    lg[i, j, PAD_ID] = 20.0
                else:
                    lg[i, j, int(self._gold[0, j])] = 3.0
        return lg


def _gold_block(geom: Mapping[str, int]) -> torch.Tensor:
    plen, ly = int(geom["plen"]), int(geom["ly"])
    return torch.tensor([[9 + i for i in range(plen)] + [PAD_ID] * (ly - plen)])


def _batch(geom: Mapping[str, int], proof: torch.Tensor, *, seed: int) -> dict[str, Any]:
    g = torch.Generator().manual_seed(seed)
    b = int(proof.shape[0])
    v, k, lt, lp = int(geom["v"]), int(geom["k"]), int(geom["lt"]), int(geom["lp"])
    return {"target": torch.randint(8, v, (b, lt), generator=g),
            "target_mask": torch.ones(b, lt, dtype=torch.bool),
            "premise": torch.randint(8, v, (b, k, lp), generator=g),
            "premise_len": torch.full((b, k), lp),
            "premise_mask": torch.ones(b, k, dtype=torch.bool),
            "proof": proof}


def _case_model(geom: Mapping[str, int], kind: str, gold: torch.Tensor) -> Any:
    if kind == "cascade":
        return _CascadeStub(geom, gold)
    if kind == "scmd":
        from scmd.model.scmd import Scmd, ScmdConfig

        return Scmd(ScmdConfig(vocab_size=int(geom["v"]), d=16, h=2, n_enc=1, n_dec=1,
                               lt=int(geom["lt"]), ly=int(geom["ly"]), lp=int(geom["lp"]),
                               k_max=int(geom["k"]), init_seed=0))
    raise ValueError(f"unknown battery substrate {kind!r}")


def parity_battery(fixture: Path | None = None) -> dict[str, Any]:
    """`rl.env_parity_frac`'s producer: `env_parity` over every committed battery case.

    Each case is one call to `scmd.rl.env.env_parity` — the fixed `ConfidencePolicy` through the
    hook against no policy at all, id-for-id on `y`, `resolved_at` and `steps_taken`, draws seeded
    identically on both sides. The returned `min_frac` is the row; per-case fractions are in the
    detail so a failure names its case instead of averaging into the battery.
    """
    path, doc = _battery_doc(fixture)
    geom = doc["geometry"]
    t0 = time.perf_counter()
    cases: list[dict[str, Any]] = []
    for c in doc["cases"]:
        gold = _gold_block(geom)
        proof = gold if int(c["b"]) == 1 else torch.cat([gold] * int(c["b"]), dim=0)
        model = _case_model(geom, str(c["kind"]), gold)
        cfg = SamplerConfig(steps=int(c["steps"]), temperature=float(c["temperature"]),
                            schedule_domain=str(c["schedule_domain"]))
        frac = env_parity(model, _batch(geom, proof, seed=int(c["batch_seed"])), cfg,
                          seed=int(c["seed"]))
        cases.append({"name": c["name"], "kind": c["kind"], "domain": c["schedule_domain"],
                      "temperature": c["temperature"], "frac": frac})
    domains = sorted({c["domain"] for c in cases})
    kinds = sorted({c["kind"] for c in cases})
    return {"fixture": str(path.relative_to(repo_root())), "fixture_sha": sha256_file(path)[:16],
            "n_cases": len(cases), "cases": cases, "domains": domains, "kinds": kinds,
            "min_frac": min(c["frac"] for c in cases),
            "wall_s": round(time.perf_counter() - t0, 3)}


def policy_shape(*, ly: int = SHIPPED_LY, vocab: int = SHIPPED_V, k: int = SHIPPED_K,
                 b: int = 1, reps: int = 20, warmup: int = 3, seed: int = 0) -> dict[str, Any]:
    """The two report-only rows: the baseline's parameter count and its per-step forward cost.

    The forward is timed through `CnnPolicy.rank` on a synthetic `PolicyObs` at the SHIPPED
    geometry, so the figure includes `obs_features`' `log_softmax` over the full `(Ly, V + K)`
    logits — the dominant term, and the one a toy-width measurement would hide. A CPU wall-clock:
    the overhead that matters operationally is the GPU one beside the model forward, and that
    figure belongs to S24 on node1. No bar on either row — `[S23.thresholds]` marks both
    report-only because the baseline's shape is a starting point, not a gate.
    """
    from scmd.model.sample import PolicyObs

    g = torch.Generator().manual_seed(seed)
    policy = CnnPolicy()
    width = vocab + k
    logits = torch.randn((b, ly, width), generator=g)
    logits[..., MASK_ID] = float("-inf")
    conf = torch.softmax(logits.float(), dim=-1).amax(dim=-1)
    obs = PolicyObs(step=1, steps=32,
                    y=torch.full((b, ly), MASK_ID, dtype=torch.long),
                    masked=torch.ones(b, ly, dtype=torch.bool),
                    eligible=torch.ones(b, ly, dtype=torch.bool),
                    rank=conf.clone(), conf=conf,
                    greedy=logits.argmax(dim=-1), logits=logits,
                    quota=torch.full((b,), max(1, ly // 32), dtype=torch.long),
                    remaining=torch.full((b,), ly, dtype=torch.long))
    with torch.no_grad():
        for _ in range(warmup):
            policy.rank(obs)
        t0 = time.perf_counter()
        for _ in range(reps):
            policy.rank(obs)
        ms = (time.perf_counter() - t0) * 1000.0 / max(reps, 1)
    return {"param_count": policy.param_count, "n_features": N_FEATURES,
            "forward_ms": round(ms, 3), "b": b, "ly": ly, "vocab": vocab, "k": k,
            "reps": reps, "device": "cpu"}


# ══ the rows ═════════════════════════════════════════════════════════════════════════════════════
def s23_measurements(detail: Mapping[str, Any], gate: Mapping[str, Any]) -> list[dict[str, Any]]:
    """`[S23]`'s rows, one per PRESENT detail key. A missing key emits nothing — see the module
    docstring for why an omitted required row beats a fabricated one."""
    on = f" [{detail['host']}]" if detail.get("host") else ""

    def row(key: str, measured: Any, target: Any, tol: str, source: str,
            ok: bool | None = None) -> dict[str, Any]:
        return {"key": key, "measured": measured, "target": target, "tol": tol, "source": source,
                "verdict": "pass" if (ok is None or ok) else "fail"}

    rows: list[dict[str, Any]] = []

    p = detail.get("parity")
    if p is not None:
        want = float(gate["env_parity_frac_min"])
        worst = min(p["cases"], key=lambda c: c["frac"])
        rows.append(row(
            "rl.env_parity_frac", round(p["min_frac"], 6), want, ">=",
            f"MIN over the {p['n_cases']} committed battery cases ({p['fixture']}, sha "
            f"{p['fixture_sha']}){on}: schedule domains {p['domains']} × substrates {p['kinds']} "
            f"(the R10 pad-cascade adversary, and a real tiny seed-0 Scmd at temperature, where "
            f"an unshared draw generator would let parity pass on luck). Each case compares one "
            f"trajectory drawn through the policy hook under the fixed ConfidencePolicy against "
            f"one with no hook, id-for-id on y, resolved_at and steps_taken, draws seeded "
            f"identically on both sides — the DDPD fixed-planner identity (liu2025ddpd Remark "
            f"3.2) as arithmetic. Worst case: {worst['name']} at {worst['frac']:.6f}. The min and "
            f"not the mean, so one broken domain cannot hide behind five working ones; a break "
            f"here means the observation or the hook is mis-wired, and the fix is the env, never "
            f"the fixture (plan/P12-rl/caveats.md §4)",
            p["min_frac"] >= want))

    a = detail.get("agreement")
    if a is not None:
        want = float(gate["reward_oracle_agreement_min"])
        rows.append(row(
            "rl.reward_oracle_agreement", round(a["frac"], 6), want, ">=",
            f"{a['n_match']}/{a['n_cases']} cases agree{on}: the M9 adapter "
            f"(scmd.rl.reward.VerifyReward over an INJECTED render_candidate -> lean_verifier "
            f"composition — M9 spawned nothing) against the oracle's expected verdict, in each "
            f"target's true prefix environment. {a['n_gold']} gold proofs from the committed "
            f"200-target fixture, expect verified (S15's repaired 1.000000 set; "
            f"{a['gold_verified']} verified live), plus {a['n_corrupted']} ids-level corrupted "
            f"companions, expect not ({a['corrupted_verified']} verified live — must be 0): the "
            f"corruption appends `exact {a['corruption']}` AS TOKEN IDS, because a sampled proof "
            f"is wrong at the ids level, and it is byte-identical to S15's source-level negative "
            f"arm on tactic proofs. {a['n_term_excluded']} term-mode proofs are excluded from the "
            f"corrupted arm only (the term corruption wraps the proof rather than appending, "
            f"which no ids suffix can express) and are named in the detail. {a['workers']} pooled "
            f"REPL workers (8, not 16 — the S15 cliff), sessions retired per target, "
            f"{a['n_failed_jobs']} failed jobs, {a['wall_s']}s. Below 1.0 the policy would train "
            f"against verifier bugs rather than against Lean, which is why this is a "
            f"do_not_proceed_if and not a threshold with a tolerance",
            a["frac"] >= want))

    s = detail.get("policy")
    if s is not None:
        if gate.get("policy_param_count_report_only"):
            rows.append(row(
                "rl.policy_param_count", s["param_count"], "—", "report-only",
                f"CnnPolicy at its defaults — two Conv1d layers over the block axis with a "
                f"stride-1 MaxPool between them, {s['n_features']} feature channels (8 "
                f"top-log-probs + 7 per-position scalars), one score per position. The "
                f"2026-08-11 decision's 'shallow CNN on logits with max-pooling', priced; "
                f"report-only because the baseline's shape is a starting point, not a gate"))
        if gate.get("policy_forward_ms_report_only"):
            rows.append(row(
                "rl.policy_forward_ms", s["forward_ms"], "—", "report-only",
                f"mean of {s['reps']} calls to CnnPolicy.rank on a synthetic PolicyObs at the "
                f"SHIPPED geometry (B={s['b']}, Ly={s['ly']}, V+K={s['vocab'] + s['k']}), "
                f"{s['device']}{on} — includes obs_features' log_softmax over the full "
                f"vocabulary width, the dominant term a toy-width figure would hide. A CPU "
                f"wall-clock: the operational overhead beside the model forward is a GPU "
                f"question and belongs to S24 on node1"))

    return rows
