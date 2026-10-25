"""The code-tree campaign's scoring: K7 (tree vs flat_ctl), K8 (tree vs tree_ar) and every validity
refusal of `tests/fixtures/tree_train_prereg.json` (SIGNED 2026-10-13, amendments A1 and A2).

PURE, like `scmd.eval.v5e_score`, whose machinery it reuses rather than restates — `Job`, `join`,
`pass_table` (Codex's estimator through `scmd.eval.passk`, which REFUSES n <= k), `bootstrap_ci`
(through `decide`), `require_text_layer` and the row shape. Nothing here samples, verifies or opens
a card. `tt_measurements(detail, prereg)` is the emitter; `cmd_tt_score` (`scmd.eval.v5e_cli`,
`python -m scmd.eval.cli tt-score`) gathers `detail` from a campaign directory.

WHY A SECOND SCORER. `s43f_measurements` keys arms on the manifest's `arm`, which is the VIEW's D7
core arm — `none` for X-066, for X-067's flat reading and for X-074 alike — so it cannot tell the
three code-tree arms apart, and its rule is [S43f]'s three-arm D7, not K7/K8. Here an arm is the
pre-registered arm whose `run_tier` equals the draw manifest's `run_tier` (`v5e-draw` records it
since this module exists), and the rule is the pre-registration's.

EVERY CONSTANT IS THE PRE-REGISTRATION'S, READ, NEVER RE-TYPED (`parse_prereg`). The arms, their
seeds and tiers, the horizon, the ranking k and the reported ks, `draws_min`, the bootstrap
(resamples, `default_rng` seed, interval level) and the population sha are read from its JSON; the
thresholds the signed text states only in prose (the card class and its hosts, unverified <= 0.01,
conflicts = 0, the bug counters, gold >= 0.99, the stop-for-cost margin) are parsed out of that
prose by patterns that REFUSE when they do not match — so an edited pre-registration is followed or
refused, never silently scored by yesterday's constants. The few numbers the code must agree with
are asserted: `draws_min` = k + 1 and `draws_min_pass128` = 128 + 1 (`pass_at_k` refuses n <= k),
the seeds K7's text names are the arms' seeds, and the headline epoch the ranking key, the horizon
and the epoch-100 refusal name is one number. A `validity_refusals` entry this module does not
recognise is a REFUSAL: a pre-registered refusal the scorer cannot evaluate must not pass by being
skipped.

THE RULE (K7, transcribed): gain_s(t) = tree's pass@32 at seed s on target t minus flat_ctl's at the
same seed, over the complement of the ambient floor. The tree QUALIFIES iff mean_t gain_s(t) > 0 for
s = 1 AND s = 2, and the 95% bootstrap interval of the two-seed mean gain excludes 0 — targets
resampled with replacement, SHARED across seeds (one index draw per resample applied to the two-seed
mean of each target, `v5e_score.decide`'s reading, which keeps the pairing by target), 10,000
resamples, `numpy.random.default_rng(20261004)`, percentile interval. Otherwise K7 FIRES. K8 is the
same rule with tree_ar in place of flat_ctl. Each K draws its bootstrap from a fresh generator at
the declared seed, so K7's interval does not depend on whether K8 was computed first.

AND K7/K8 ARE UNREAD — no verdict is computed — IF ANY VALIDITY ROW FAILS OR IS MISSING, or the floor
is absent (the scored set is then undefined). A missing validity input yields a FAILING row that
says MISSING, never no row: a refusal that cannot be evaluated has not been passed. A missing
REPORT-ONLY input yields no row at all, never a fabricated one.

REFUSED OUTRIGHT (`ScoreError`), because each would otherwise be a silently mis-assigned draw: a job
with no `run_tier` (a manifest older than this scorer, or a gold control — gold is read from
`detail["gold"]`, never from `jobs`), one naming no pre-registered arm, one at a seed its arm does
not declare, two jobs for one (arm, seed, epoch), a tree arm's job not drawn with `TreeSampler` or
not rendered and printed (`require_text_layer`), a tree arm's drawn under another sampler POLICY
than the pre-registered one (`declared_tree_policy`; WP-M V13-02, ruling R22 2026-10-25), and a flat
arm's not drawn with the declared flat sampler class. Epochs 16 and 50 are REPORT-ONLY: per-arm pass@k tables and the e50 stop-for-cost
reading, never a decision. A job at any other epoch is listed as not read.
"""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Mapping, Sequence

from scmd.eval.v5e_score import (UNVERIFIED, Job, ScoreError, _row, decide, mean,
                                 pass_table, require_text_layer)

#: the repo-relative default the CLI reads
PREREG_PATH = "tests/fixtures/tree_train_prereg.json"
#: the decision row's three readings
QUALIFIES, FIRES, UNREAD = "QUALIFIES", "FIRES", "UNREAD"

#: `validity_refusals` entries, recognised by a phrase each must contain. Order is the rows' order.
_REFUSAL_KINDS: tuple[tuple[str, str], ...] = (
    ("runs_complete", "did not reach epoch"),
    ("draw_card_class", "card class"),
    ("distinct_init", "distinct_init"),
    ("population_sha", "population sha"),
    ("draws_min", "draws_min"),
    ("unverified_frac", "unverified fraction"),
    ("tree_bug_counters", "bug counters"),
    ("gold_control", "gold positive control"),
)


def _find(pattern: str, text: str, what: str) -> re.Match:
    m = re.search(pattern, text)
    if m is None:
        raise ScoreError(f"the pre-registration's {what} does not state what this scorer reads "
                         f"(pattern {pattern!r} on {text!r}); refused rather than defaulted")
    return m


@dataclass(frozen=True)
class Rules:
    """The pre-registration, parsed. Every field is read from the JSON; see `parse_prereg`."""

    status: str
    arms: dict[str, dict[str, Any]]                 # arm name -> its prereg entry
    by_tier: dict[str, str]                          # run_tier -> arm name
    tree_arms: frozenset[str]
    seeds: tuple[int, ...]
    epochs: int
    headline_epoch: int
    report_only_epochs: tuple[int, ...]
    k: int
    report_ks: tuple[int, ...]
    draws_min: int
    draws_min_pass128: int
    draws_per_target: int
    resamples: int
    rng_seed: int
    ci: float
    comparisons: dict[str, tuple[str, str]]          # "K7" -> (treatment, comparator)
    population_name: str
    population_sha: str
    complement_n: int | None
    card_class: str
    card_hosts: tuple[str, ...]
    unverified_max: float
    conflicts_max: int
    bug_statuses: tuple[str, ...]
    bug_max: int
    gold_min: float
    stop: dict[str, Any] | None
    samplers: dict[str, Any]
    refusals: dict[str, str] = field(default_factory=dict)   # kind -> the entry's text


def parse_prereg(prereg: Mapping[str, Any]) -> Rules:
    """`tree_train_prereg.json` -> `Rules`, REFUSING anything it cannot read or that disagrees with
    itself. Nothing here has a default: a field the pre-registration does not state is an error."""
    status = str(prereg.get("status"))
    if status != "signed":
        raise ScoreError(f"the pre-registration's status is {status!r}: a decision is read only "
                         "under a SIGNED rule (a draft may still move)")
    hz = prereg["horizon"]
    epochs, headline = int(hz["epochs"]), int(hz["headline_epoch"])
    if headline != epochs:
        raise ScoreError(f"horizon.headline_epoch {headline} != horizon.epochs {epochs}: the "
                         "headline is the last epoch of a full run")
    arms: dict[str, dict[str, Any]] = {}
    by_tier: dict[str, str] = {}
    for a in prereg["arms"]:
        name, tier = str(a["arm"]), str(a["run_tier"])
        if name in arms or tier in by_tier:
            raise ScoreError(f"arm {name!r} / run_tier {tier!r} is declared twice")
        arms[name], by_tier[tier] = dict(a), name
    seed_sets = {tuple(int(s) for s in a["seeds"]) for a in arms.values()}
    if len(seed_sets) != 1:
        raise ScoreError(f"the arms declare different seed lists {sorted(seed_sets)}: the K rules "
                         "pair arms AT THE SAME SEED")
    seeds = seed_sets.pop()
    tree_arms = frozenset(n for n, a in arms.items() if "tree_policy" in a)

    rk = str(prereg["ranking_key"])
    ks = [int(x) for x in re.findall(r"pass@(\d+)", rk)]
    if not ks:
        raise ScoreError(f"ranking_key {rk!r} names no pass@k")
    k, report_ks = ks[0], tuple(sorted(set(ks[1:])))
    if "scmd.eval.passk" not in rk:
        raise ScoreError("ranking_key does not name scmd.eval.passk, the estimator this scorer uses")
    if int(_find(r"epoch (\d+)", rk, "ranking_key epoch").group(1)) != headline:
        raise ScoreError("ranking_key's epoch is not horizon.headline_epoch")

    smp = prereg["samplers"]
    draws_min, dm128 = int(smp["draws_min"]), int(smp["draws_min_pass128"])
    # `pass_at_k` refuses n <= k (scmd.eval.passk), so the minimum that makes pass@k defined is k+1.
    if draws_min != k + 1:
        raise ScoreError(f"samplers.draws_min {draws_min} is not ranking k {k} + 1: pass@{k} is "
                         f"defined from n = {k + 1} draws (pass_at_k refuses n <= k)")
    if not report_ks or dm128 != max(report_ks) + 1:
        raise ScoreError(f"samplers.draws_min_pass128 {dm128} is not the largest reported k "
                         f"{max(report_ks, default=None)} + 1")

    # The comparisons are read from the rules' own words: the base rule states the gain ("X's
    # pass@k at seed s on target t minus Y's"), a derived one substitutes an arm ("the same rule with
    # Z in place of Y"). The rule ids (K7, K8) are the keys' prefixes.
    rules = prereg["decision_rules"]
    comparisons: dict[str, tuple[str, str]] = {}
    base = None
    for key, text in rules.items():
        m = re.match(r"^(K\d+)_", key)
        mm = re.search(r"(\w+)'s pass@(\d+) at seed s on target t minus (\w+)'s", text) if m else None
        if mm:
            if base is not None:
                raise ScoreError(f"two decision rules state a gain ({base[0]}, {key})")
            if int(mm.group(2)) != k:
                raise ScoreError(f"{key} differences pass@{mm.group(2)}; the ranking key is pass@{k}")
            base = (key, text)
            comparisons[m.group(1)] = (mm.group(1), mm.group(3))
    if base is None:
        raise ScoreError("no decision rule states the gain (\"X's pass@k ... minus Y's\")")
    base_key, base_text = base
    treat, base_comp = next(iter(comparisons.values()))
    for key, text in rules.items():
        m = re.match(r"^(K\d+)_", key)
        if not m or key == base_key:
            continue
        mm = _find(r"with (\w+) in place of (\w+)", text, key)
        if mm.group(2) != base_comp:
            raise ScoreError(f"{key} substitutes for {mm.group(2)!r}; the base rule's comparator "
                             f"is {base_comp!r}")
        comparisons[m.group(1)] = (treat, mm.group(1))
    for kid, pair in comparisons.items():
        for a in pair:
            if a not in arms:
                raise ScoreError(f"{kid} names arm {a!r}, which the pre-registration does not declare")
    text_seeds = tuple(int(x) for x in re.findall(r"\bs = (\d+)", base_text))
    if text_seeds != seeds:
        raise ScoreError(f"{base_key} names seeds {text_seeds}; the arms declare {seeds}")
    resamples = int(_find(r"([\d,]+) resamples", base_text, base_key).group(1).replace(",", ""))
    rng_seed = int(_find(r"default_rng\((\d+)\)", base_text, base_key).group(1))
    ci = int(_find(r"(\d+)% bootstrap interval", base_text, base_key).group(1)) / 100.0

    pop = prereg["population"]
    m = re.search(r"\(([\d,]+) targets", str(pop.get("scored_on", "")))
    complement_n = int(m.group(1).replace(",", "")) if m else None

    refusals: dict[str, str] = {}
    for i, text in enumerate(prereg["validity_refusals"]):
        kinds = [kind for kind, phrase in _REFUSAL_KINDS if phrase in text]
        if len(kinds) != 1:
            raise ScoreError(f"validity_refusals[{i}] ({text!r}) is not one refusal this scorer "
                             f"implements (matched {kinds}); a refusal it cannot evaluate must not "
                             "pass by being skipped")
        if kinds[0] in refusals:
            raise ScoreError(f"validity_refusals: two entries are {kinds[0]!r}")
        refusals[kinds[0]] = text
    missing = [kind for kind, _ in _REFUSAL_KINDS if kind not in refusals]
    if missing:
        raise ScoreError(f"validity_refusals has no entry for {missing}; this scorer's validity "
                         "rows are the pre-registration's, one for one")
    if int(_find(r"reach epoch (\d+)", refusals["runs_complete"], "epoch refusal").group(1)) != headline:
        raise ScoreError("the epoch refusal's epoch is not horizon.headline_epoch")
    cm = _find(r"card class \(([^:]+):\s*([^;)]+)", refusals["draw_card_class"], "card refusal")
    card_hosts = tuple(h.strip() for h in cm.group(2).split(",") if h.strip())
    un = refusals["unverified_frac"]
    unverified_max = float(_find(r"unverified fraction > ([\d.]+)", un, "unverified refusal").group(1))
    conflicts_max = int(_find(r"verdict conflicts > (\d+)", un, "conflict refusal").group(1))
    bm = _find(r"bug counters ([\w +]+?) > (\d+)", refusals["tree_bug_counters"], "bug refusal")
    bug_statuses = tuple(s.strip() for s in bm.group(1).split("+") if s.strip())
    gold_min = float(_find(r"below ([\d.]+)", refusals["gold_control"], "gold refusal").group(1))

    stop = None
    st = prereg.get("stop_for_cost_report_only")
    if st:
        sm = _find(r"at e(\d+), if the (\w+) trails (\w+) by more than ([\d.]+) complement "
                   r"pass@(\d+) at both seeds", str(st), "stop_for_cost_report_only")
        stop = {"epoch": int(sm.group(1)), "treat": sm.group(2), "comp": sm.group(3),
                "margin": float(sm.group(4)), "k": int(sm.group(5))}
        if stop["epoch"] not in hz["report_only_epochs"] or stop["k"] != k:
            raise ScoreError("stop_for_cost_report_only is not at a report-only epoch or not on the "
                             "ranking k")
        if stop["comp"] not in arms or stop["treat"] not in arms:
            raise ScoreError("stop_for_cost_report_only names an undeclared arm")

    return Rules(status=status, arms=arms, by_tier=by_tier, tree_arms=tree_arms, seeds=seeds,
                 epochs=epochs, headline_epoch=headline,
                 report_only_epochs=tuple(int(e) for e in hz["report_only_epochs"]), k=k,
                 report_ks=report_ks, draws_min=draws_min, draws_min_pass128=dm128,
                 draws_per_target=int(smp["draws_per_target"]), resamples=resamples,
                 rng_seed=rng_seed, ci=ci, comparisons=comparisons,
                 population_name=str(pop["name"]), population_sha=str(pop["sha"]),
                 complement_n=complement_n, card_class=cm.group(1).strip(), card_hosts=card_hosts,
                 unverified_max=unverified_max, conflicts_max=conflicts_max,
                 bug_statuses=bug_statuses, bug_max=int(bm.group(2)), gold_min=gold_min, stop=stop,
                 samplers=dict(smp), refusals=refusals)


# ══ assignment ═══════════════════════════════════════════════════════════════════════════════════
def declared_tree_policy(R: Rules, arm: str) -> str | None:
    """The draw policy a tree arm is pre-registered under: the causal TreeAr control's own
    `tree_policy` (`preorder` — a causal tree model is refused by `TreeSampler` under any other), and
    `samplers.tree.policy` (`sequential`) for every other tree arm. `tt.sampler_as_declared` reads the
    same rule; `assign` refuses a job drawn otherwise."""
    if R.arms[arm].get("causal") and "tree_policy" in R.arms[arm]:
        return str(R.arms[arm]["tree_policy"])
    pol = (R.samplers.get("tree") or {}).get("policy")
    return None if pol is None else str(pol)


def assign(jobs: Sequence[Job], R: Rules) -> dict[tuple[str, int, Any], Job]:
    """`(arm, seed, epochs_completed) -> Job`, REFUSING every job that cannot be placed (module
    docstring). The sampler class is checked here because a tree arm drawn flat, or a flat arm drawn
    with another sampler, is not the comparison the rule was signed over — and so, for a tree arm,
    is the sampler POLICY (WP-M V13-02, R22: `v5e-draw --sampler tree` defaults to `frontier-random`
    while the signed rule draws `sequential`; a policy mismatch was scored to a K7/K8 verdict with only
    the report-only `tt.sampler_as_declared` row recording it). A tree job recording no policy, or a
    pre-registration declaring none, is refused too."""
    out: dict[tuple[str, int, Any], Job] = {}
    flat_cls = str((R.samplers.get("flat") or {}).get("class"))
    tree_cls = str((R.samplers.get("tree") or {}).get("class"))
    for j in jobs:
        where = f"draw job ({j.arm!r} seed {j.seed} epoch {j.epochs_completed}, {j.identity})"
        if not j.run_tier:
            raise ScoreError(f"{where} records no run_tier: it cannot be assigned to a "
                             "pre-registered arm (re-draw with a v5e-draw that records it, or "
                             "keep it out of the campaign's draws/)")
        arm = R.by_tier.get(str(j.run_tier))
        if arm is None:
            raise ScoreError(f"{where}: run_tier {j.run_tier!r} is no pre-registered arm's "
                             f"({sorted(R.by_tier)})")
        if int(j.seed) not in R.seeds:
            raise ScoreError(f"{where}: seed {j.seed} is not one {arm} declares {list(R.seeds)}")
        cls = ((j.manifest or {}).get("sampler") or {}).get("class")
        want = tree_cls if arm in R.tree_arms else flat_cls
        if cls != want:
            raise ScoreError(f"{where}: arm {arm} is drawn with {want}, this job with {cls!r}")
        if arm in R.tree_arms:
            want_pol = declared_tree_policy(R, arm)
            got_pol = ((j.manifest or {}).get("sampler") or {}).get("policy")
            if want_pol is None or got_pol != want_pol:
                raise ScoreError(f"{where}: arm {arm} is pre-registered to be drawn under the {want_pol!r} "
                                 f"policy ({PREREG_PATH} samplers.tree.policy, or the causal arm's "
                                 f"tree_policy), this job under {got_pol!r}: not the comparison the rule "
                                 "was signed over (R22 / WP-M V13-02; the launcher passes --tree-policy)")
            # scored on the PRINTED text: a raw tree job would read decode_error on every draw
            require_text_layer(j.manifest)
        key = (arm, int(j.seed), j.epochs_completed)
        if key in out:
            raise ScoreError(f"two draw jobs for {arm} seed {j.seed} epoch {j.epochs_completed}: "
                             f"{out[key].identity} and {j.identity}; one is a re-take that must be "
                             "moved out of draws/")
        out[key] = j
    return out


def card_ok(identity: str, R: Rules) -> bool:
    """`host|device|card` is on the declared card class: a declared host, a card naming the class."""
    parts = str(identity).split("|")
    host, card = parts[0], (parts[2] if len(parts) > 2 else "")
    return host in R.card_hosts and R.card_class in card


def _tables(job: Job, comp: Sequence[str], k: int) -> dict[str, float] | None:
    if not comp or any(len(job.per_target.get(t, [])) <= k for t in comp):
        return None
    return pass_table(job, comp, k)


# ══ the emitter ══════════════════════════════════════════════════════════════════════════════════
def tt_measurements(detail: Mapping[str, Any], prereg: Mapping[str, Any]) -> list[dict[str, Any]]:
    """`(detail, prereg) -> rows`. Pure. `detail` carries:
      · `population` — `{"names": [...], "sha": str, "final": bool, "name": str}`
      · `floor`      — `{"reachable": [...], ...}` (`v5e-floor`'s floor.json) or absent
      · `jobs`       — `[Job]` with `run_tier`, `init_seed`, `manifest` (and `tree_statuses` for a
                       tree job, counted from its draw records)
      · `conflicts`  — verdict conflicts over every verdict file read (absent = MISSING)
      · `gold`       — the tree path's gold positive control, `{"accepted": int, "n": int, ...}`
                       (`tools/measure/tree_gold_control.py`'s control.json), or absent = MISSING
      · `incumbent`  — `[Job]`: [S43f] none e100 drawn with the flat incumbent (report-only)
    """
    R = parse_prereg(prereg)
    rows: list[dict[str, Any]] = []
    valid: dict[str, bool] = {}
    by = assign(list(detail.get("jobs") or []), R)
    arms = list(R.arms)
    pop = detail.get("population") or {}
    names = list(pop.get("names") or [])
    floor = detail.get("floor")
    floor_hit = set((floor or {}).get("reachable") or [])
    comp = [t for t in names if t not in floor_hit] if floor is not None else []

    headline = {(a, s): j for (a, s, e), j in by.items()
                if e == R.headline_epoch and j.run_epochs == R.epochs and j.ablation is None}
    report = {(a, s, e): j for (a, s, e), j in by.items()
              if e in R.report_only_epochs and j.run_epochs == R.epochs and j.ablation is None}
    read = {(a, s, R.headline_epoch) for a, s in headline} | set(report)
    not_read = sorted(f"{a}.seed{s}.e{e}" for (a, s, e) in by if (a, s, e) not in read)

    def vrow(kind: str, key: str, measured: Any, target: Any, tol: Any, source: str, ok: bool) -> None:
        """One validity row: `kind` names its pre-registered refusal, `key` its own validity slot."""
        valid[key] = bool(ok)
        rows.append(_row(key, measured, target, tol,
                         f"{source} VALIDITY (prereg: {R.refusals[kind]!r}).", bool(ok)))

    # ── validity, one row per pre-registered refusal ────────────────────────────────────────────
    want = [(a, s) for a in arms for s in R.seeds]
    have = sorted(p for p in want if p in headline)
    vrow("runs_complete", "tt.runs_complete", len(have), len(want), "==",
         f"[m] (arm, seed) runs with draws at epoch {R.headline_epoch} of {R.epochs} "
         f"(have {have}; missing {sorted(set(want) - set(have))}). A run short of epoch "
         f"{R.headline_epoch} is resumed, not read early.", len(have) == len(want))

    groups: dict[tuple[Any, int], dict[str, str]] = {}
    for (a, s), j in headline.items():
        groups.setdefault((R.headline_epoch, s), {})[a] = j.identity
    bad = {f"epoch{e}.seed{s}": {a: i for a, i in g.items() if not card_ok(i, R)}
           for (e, s), g in sorted(groups.items())}
    bad = {k: v for k, v in bad.items() if v}
    vrow("draw_card_class", "tt.draw_card_class",
         None if not headline else ({"off_class": bad} if bad else
                                    {f"epoch{e}.seed{s}": sorted(set(g.values()))
                                     for (e, s), g in sorted(groups.items())}),
         f"{R.card_class}: {list(R.card_hosts)}", "every compared arm per (epoch, seed)",
         f"[m] host|device|card of every headline draw job, grouped by (epoch, seed) across the "
         f"compared arms; each must be a {R.card_class} on one of {list(R.card_hosts)} "
         f"(GAP-M7-008: an identical checkpoint flipped 11 of 200 targets across machines)."
         + ("" if headline else " MISSING: no headline job."), bool(headline) and not bad)

    inits: dict[str, dict[str, Any]] = {}
    init_bad: list[str] = []
    for (a, s, e), j in sorted(by.items(), key=str):
        if (a, s, e) not in read:
            continue
        ck = (j.manifest or {}).get("checkpoint") or {}
        inits.setdefault(a, {})[f"seed{s}"] = j.init_seed
        if j.init_seed is None:
            init_bad.append(f"{a}.seed{s}.e{e}: no init_seed recorded (MISSING)")
        elif R.arms[a].get("init_seed_from_run") and int(j.init_seed) != int(s):
            init_bad.append(f"{a}.seed{s}.e{e}: init_seed {j.init_seed} != seed {s} under "
                            "init_seed_from_run")
        if ck.get("run_seed") is not None and int(ck["run_seed"]) != int(s):
            init_bad.append(f"{a}.seed{s}.e{e}: the checkpoint was trained at seed "
                            f"{ck['run_seed']}, the manifest says {s}")
        if ck.get("run_tier") is not None and str(ck["run_tier"]) != str(j.run_tier):
            init_bad.append(f"{a}.seed{s}.e{e}: the checkpoint's run tier {ck['run_tier']!r} is "
                            f"not the manifest's {j.run_tier!r}")
    for a in arms:
        per_seed: dict[Any, set] = {}
        for (aa, s, e), j in by.items():
            if aa == a and j.init_seed is not None:
                per_seed.setdefault(s, set()).add(int(j.init_seed))
        for s, v in per_seed.items():
            if len(v) > 1:
                init_bad.append(f"{a}.seed{s}: checkpoints of one run report init_seeds {sorted(v)}")
        flat = [next(iter(v)) for v in per_seed.values() if len(v) == 1]
        if len(flat) != len(set(flat)):
            init_bad.append(f"{a}: two seeds share init_seed {sorted(flat)} (distinct_init)")
    vrow("distinct_init", "tt.distinct_init", inits or None, "distinct across seeds of one arm",
         "!=", f"[m] each read job's init_seed (the manifest's, derived by v5e-draw from the "
               f"checkpoint's own config_resolved as run.py builds it). Two seeds of one arm "
               f"sharing an init sample data order and noise only ([S43f] post-mortem §2.3, D22). "
               f"Problems: {init_bad or 'none'}.", bool(by) and not init_bad)

    shas = sorted({j.population_sha for j in by.values()} | ({pop["sha"]} if pop.get("sha") else set()))
    pop_name_ok = pop.get("name") in (None, R.population_name)
    ok = shas == [R.population_sha] and bool(pop.get("final")) and pop_name_ok and bool(by)
    vrow("population_sha", "tt.population_sha", shas[0] if len(shas) == 1 else (shas or None),
         R.population_sha, "==",
         f"[m] the population fixture's names sha ({pop.get('name')}, final = {pop.get('final')}) "
         f"and every read job's recorded sha, against the pre-registered {R.population_name}.", ok)

    counts = [len(j.per_target.get(t, [])) for j in headline.values() for t in comp]
    worst = min(counts) if counts else None
    vrow("draws_min", "tt.draws_min", worst, R.draws_min, ">=",
         f"[m] fewest draws any scored complement target carries in any headline job. "
         f"`pass_at_k` REFUSES n <= k, so a short job is a validity failure, never a dropped term."
         + ("" if counts else " MISSING: no headline job or no floor complement."),
         worst is not None and worst >= R.draws_min)

    vc: Counter = Counter()
    for j in headline.values():
        for t in names:
            vc.update(j.per_target.get(t, []))
    total = sum(vc.values())
    frac = (vc[UNVERIFIED] / total) if total else None
    vrow("unverified_frac", "tt.unverified_frac", None if frac is None else round(frac, 6),
         R.unverified_max, "<=",
         f"[m] unverified headline candidates over all {total} ({dict(sorted(vc.items()))}); each "
         f"counted a FAILURE in pass@k. Amendment A2: a singleton Lean timeout is REJECTED, so it "
         f"is not in this count.", frac is not None and frac <= R.unverified_max)
    conf = detail.get("conflicts")
    vrow("unverified_frac", "tt.verdict_conflicts", conf, R.conflicts_max, "<=",
         "[m] (target, proof sha) keys two verdict files answer differently."
         + (" MISSING: no verdict files were read." if conf is None else ""),
         conf is not None and int(conf) <= R.conflicts_max)

    bugs: dict[str, Any] = {}
    bug_bad: list[str] = []
    for (a, s), j in sorted(headline.items()):
        if a not in R.tree_arms:
            continue
        man_st = (j.manifest or {}).get("tree_statuses")
        n_man = None if man_st is None else sum(int(man_st.get(b, 0)) for b in R.bug_statuses)
        n_rec = (None if j.tree_statuses is None
                 else sum(int(j.tree_statuses.get(b, 0)) for b in R.bug_statuses))
        if n_man is None and n_rec is None:
            bug_bad.append(f"{a}.seed{s}: no tree_statuses in the manifest or the draws (MISSING)")
        elif n_man is not None and n_rec is not None and n_man != n_rec:
            bug_bad.append(f"{a}.seed{s}: the manifest counts {n_man}, the draw records {n_rec}")
        n = n_rec if n_rec is not None else n_man
        bugs[f"{a}.seed{s}"] = n
        if n is not None and n > R.bug_max:
            bug_bad.append(f"{a}.seed{s}: {n} draws in {list(R.bug_statuses)}")
    tree_have = any(a in R.tree_arms for a, _ in headline)
    vrow("tree_bug_counters", "tt.tree_bug_counters", bugs or None, R.bug_max, "<= per job",
         f"[m] TreeSampler draws ending {' + '.join(R.bug_statuses)} (the sampler's bug states, "
         f"`scmd.model.tree_sample.STATUSES`), from the draw records' `tree_status`, cross-checked "
         f"against the manifest's `tree_statuses`. Problems: {bug_bad or 'none'}"
         + ("" if tree_have else "; MISSING: no headline tree job") + ".",
         tree_have and not bug_bad)

    gold = detail.get("gold")
    if gold and int(gold.get("n") or 0) > 0:
        rate = int(gold["accepted"]) / int(gold["n"])
        vrow("gold_control", "tt.gold_control", round(rate, 6), R.gold_min, ">=",
             f"[m] {gold['accepted']} of {gold['n']} gold trees accepted through render -> "
             f"tree_print -> kernel-mode verify ({gold.get('source')}; population "
             f"{gold.get('population_key')}, view {str(gold.get('view_id'))[:12]}).",
             rate >= R.gold_min)
    else:
        vrow("gold_control", "tt.gold_control", None, R.gold_min, ">=",
             "[m] MISSING: no gold positive control was given (tools/measure/tree_gold_control.py "
             "--out ... writes control.json; `tt-score --gold-control`).", False)

    # ── the floor, the complement, and the per-arm tables ───────────────────────────────────────
    if floor is not None and names:
        rows.append(_row("tt.floor_complement", len(comp), R.complement_n, "report-only",
                         f"[m] {len(floor_hit & set(names))} of {len(names)} targets closed by the "
                         f"zero-parameter battery; the K rules are scored on the other {len(comp)} "
                         f"(the pre-registration names {R.complement_n} at [S43f]'s floor)."))
    tables: dict[tuple[str, int], dict[str, float]] = {}
    for (a, s), j in sorted(headline.items()):
        tab = _tables(j, comp, R.k)
        if tab is None:
            continue
        tables[(a, s)] = tab
        rows.append(_row(f"tt.pass{R.k}_complement.{a}.seed{s}", round(mean(list(tab.values())), 6),
                         None, "report-only",
                         f"[m] pass@{R.k} (Codex's unbiased estimator) over the {len(comp)} "
                         f"complement targets, EMA weights, epoch {j.epochs_completed}, "
                         f"{sum(1 for t in comp if j.nc(t)[1])} ever solved."))
    for kk in R.report_ks:
        got = {}
        for (a, s), j in sorted(headline.items()):
            tab = _tables(j, comp, kk)
            if tab is not None:
                got[f"{a}.seed{s}"] = round(mean(list(tab.values())), 6)
        if got:
            rows.append(_row(f"tt.pass{kk}_complement", got, None, "report-only",
                             f"[m] pass@{kk} on the complement at epoch {R.headline_epoch}, per arm "
                             f"and seed (reported beside the ranking key; needs n > {kk})."))
        elif headline:
            print(f"NOT MEASURED: tt.pass{kk}_complement — pass@{kk} needs more than {kk} draws per "
                  f"complement target; the headline jobs carry {worst}")

    # ── K7 / K8 ─────────────────────────────────────────────────────────────────────────────────
    unread = sorted(k for k, v in valid.items() if not v)
    if floor is None:
        unread.append("floor (MISSING: the scored complement is undefined)")
    for kid, (treat, compa) in sorted(R.comparisons.items()):
        kk = kid.lower()
        why: str
        if unread:
            verdict, why = UNREAD, f"validity not met: {unread}"
        elif not all((a, s) in tables for a in (treat, compa) for s in R.seeds):
            verdict, why = UNREAD, "a pass@k table is missing"
        else:
            gains = {s: {t: tables[(treat, s)][t] - tables[(compa, s)][t] for t in comp}
                     for s in R.seeds}
            for s in R.seeds:
                rows.append(_row(f"tt.{kk}_gain.seed{s}", round(mean(list(gains[s].values())), 6),
                                 0.0, "> (decision input)",
                                 f"[m] mean over the {len(comp)} complement targets of "
                                 f"pass@{R.k}({treat}) - pass@{R.k}({compa}), seed {s}, paired by "
                                 "target."))
            dec = decide({treat: gains}, comp, seeds=list(R.seeds), resamples=R.resamples,
                         seed=R.rng_seed, ci=R.ci)["arms"][treat]
            rows.append(_row(f"tt.{kk}_gain_ci{int(round(R.ci * 100))}",
                             [round(x, 6) for x in dec["ci"]], "excludes 0", "decision input",
                             f"[m] {R.resamples} resamples of the complement's targets, shared "
                             f"across seeds (numpy default_rng({R.rng_seed})), percentile interval "
                             f"of the two-seed mean gain {dec['two_seed_mean_gain']:.6f}; per-seed "
                             f"means {dec['mean_gain']}."))
            verdict = QUALIFIES if dec["qualifies"] else FIRES
            why = (f"mean gain > 0 at every seed: {dec['positive_every_seed']}; interval excludes "
                   f"0: {dec['ci_excludes_0']}")
        rows.append(_row(f"tt.{kk}", verdict, f"{QUALIFIES} | {FIRES} | {UNREAD}", "decision",
                         f"[m] {kid} ({treat} vs {compa}) by the signed pre-registration: {why}."))

    # ── report-only ─────────────────────────────────────────────────────────────────────────────
    ep_tabs: dict[tuple[str, int, int], dict[str, float]] = {}
    for ep in R.report_only_epochs:
        got = {}
        for (a, s, e), j in sorted(report.items(), key=str):
            if e != ep:
                continue
            tab = _tables(j, comp, R.k)
            if tab is None:
                continue
            ep_tabs[(a, s, e)] = tab
            got[f"{a}.seed{s}"] = round(mean(list(tab.values())), 6)
        if got:
            off = sorted(f"{a}.seed{s}" for (a, s, e), j in report.items()
                         if e == ep and not card_ok(j.identity, R))
            rows.append(_row(f"tt.pass{R.k}_epoch{ep}", got, None, "report-only",
                             f"[m] pass@{R.k} on the complement at the epoch-{ep} checkpoint, per "
                             f"arm and seed (EMA). REPORT-ONLY: never a decision."
                             + (f" Off the {R.card_class} class: {off}." if off else "")))
    if R.stop is not None:
        st = R.stop
        if all((a, s, st["epoch"]) in ep_tabs for a in (st["treat"], st["comp"]) for s in R.seeds):
            trail = {f"seed{s}": round(mean(list(ep_tabs[(st["comp"], s, st["epoch"])].values()))
                                       - mean(list(ep_tabs[(st["treat"], s, st["epoch"])].values())), 6)
                     for s in R.seeds}
            fires = all(v > st["margin"] for v in trail.values())
            rows.append(_row(f"tt.stop_for_cost_e{st['epoch']}", {"trail": trail,
                                                                   "may_stop": fires},
                             st["margin"], "report-only",
                             f"[m] pass@{st['k']} by which {st['treat']} trails {st['comp']} on the "
                             f"complement at e{st['epoch']}, per seed. If it exceeds "
                             f"{st['margin']} at both seeds the maintainer MAY stop the follow-on "
                             f"arms before they launch; never applied to the arms read here."))

    inc = list(detail.get("incumbent") or [])
    treat0 = R.comparisons[min(R.comparisons)][0]          # the treatment every K rule shares
    if inc:
        got = {}
        for s in R.seeds:
            tj, ttab = headline.get((treat0, s)), tables.get((treat0, s))
            for ij in inc:
                if int(ij.seed) != int(s) or tj is None or ttab is None:
                    continue
                if not (card_ok(ij.identity, R) and card_ok(tj.identity, R)):
                    continue
                itab = _tables(ij, comp, R.k)
                if itab is None:
                    continue
                got[f"seed{s}"] = {treat0: round(mean(list(ttab.values())), 6),
                                   "incumbent": round(mean(list(itab.values())), 6),
                                   "diff": round(mean([ttab[t] - itab[t] for t in comp]), 6)}
        if got:
            rows.append(_row("tt.incumbent_check", got, None, "report-only",
                             f"[m] {treat0} pass@{R.k} against [S43f] none e100 drawn with the flat "
                             f"incumbent, same seed, both on the {R.card_class} class. Does not "
                             f"decide: [S43f] used init_seed 0."))

    mc = {}
    for kid, (treat, compa) in sorted(R.comparisons.items()):
        for s in R.seeds:
            jt, jc = headline.get((treat, s)), headline.get((compa, s))
            if jt is None or jc is None or not comp:
                continue
            spc = {}
            for a, j in ((treat, jt), (compa, jc)):
                m = j.manifest or {}
                if m.get("wall_s") is None or not m.get("n_candidates"):
                    break
                spc[a] = float(m["wall_s"]) / float(m["n_candidates"])
            if len(spc) != 2 or spc[treat] <= 0:
                continue
            budget = R.k * spc[compa]
            k_eq = int(budget // spc[treat])
            n_min = min(len(jt.per_target.get(t, [])) for t in comp)
            if k_eq >= n_min:
                v_t = None
            elif k_eq == 0:
                v_t = 0.0
            else:
                v_t = round(mean(list(pass_table(jt, comp, k_eq).values())), 6)
            ctab = tables.get((compa, s))
            mc[f"{kid}.seed{s}"] = {"budget_s_per_target": round(budget, 3),
                                    f"{treat}_k": k_eq, f"{treat}_pass": v_t,
                                    f"{compa}_k": R.k,
                                    f"{compa}_pass": None if ctab is None
                                    else round(mean(list(ctab.values())), 6)}
    if mc:
        rows.append(_row("tt.matched_compute", mc, None, "report-only",
                         f"[m] pass@k at equal sampling GPU-seconds per target: the comparator's "
                         f"cost of its {R.k} draws (manifest wall_s / n_candidates) buys the "
                         f"treatment floor(budget / its s per draw) draws; None = beyond the draws "
                         f"it has (pass_at_k refuses n <= k). Draw wall time only: render, print "
                         f"and verify are not in it. Beside the per-draw rule, never instead."))

    decl: dict[str, Any] = {}
    for (a, s), j in sorted(headline.items()):
        want_s = dict(R.samplers.get("tree" if a in R.tree_arms else "flat") or {})
        if a in R.tree_arms:
            want_s["policy"] = declared_tree_policy(R, a)      # the TreeAr control's own order
        have_s = (j.manifest or {}).get("sampler") or {}
        diff = {}
        for key, v in want_s.items():
            if key in ("why", "class"):
                continue
            got_v = have_s.get(key, "absent")
            if key == "render_safe":
                got_v = bool(have_s.get(key))
            if got_v != v:
                diff[key] = {"declared": v, "drawn": got_v}
        n = ((j.manifest or {}).get("draw") or {}).get("n")
        if n is not None and int(n) != R.draws_per_target:
            diff["draws_per_target"] = {"declared": R.draws_per_target, "drawn": int(n)}
        decl[f"{a}.seed{s}"] = diff or "as declared"
    if decl:
        rows.append(_row("tt.sampler_as_declared", decl, None, "report-only",
                         "[m] each headline job's sampler entry against the pre-registration's "
                         "`samplers` block (the causal tree arm read at its own tree_policy). "
                         "Report-only: not among the validity refusals."))
    if not_read:
        rows.append(_row("tt.jobs_not_read", not_read, None, "report-only",
                         f"[m] assigned jobs at an epoch neither the headline ({R.headline_epoch} of "
                         f"a {R.epochs}-epoch run) nor report-only {list(R.report_only_epochs)}: "
                         "listed, never scored."))
    return rows


__all__ = ["FIRES", "PREREG_PATH", "QUALIFIES", "Rules", "UNREAD", "assign", "card_ok",
           "declared_tree_policy", "parse_prereg", "tt_measurements"]
