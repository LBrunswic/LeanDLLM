"""`[S15]`'s measurements, computed rather than quoted — and the ones needing Lean left UNTAKEN.

WHAT THIS PASS IS FOR
─────────────────────
`gates.toml` declares `required_measurements` per stage and `tools/scoreboard.py` refuses `green`
without them. A test says a property held; a row says what the number WAS, and the row is what a
later reader audits. Every function here drives `scmd.eval.{harness,ablations,passk}` and
`scmd.data.ablate` directly — none of them prints a figure a pytest run once produced.

THE HALF THIS PASS CANNOT TAKE, AND WHY IT EMITS NOTHING RATHER THAN SOMETHING
─────────────────────────────────────────────────────────────────────────────
`[S15]`'s two required rows are `eval.gold_oracle_pass1` and `eval.verify_per_s`, and both need a
live REPL:

  * The oracle's claim is that **render -> verify** is not silently rejecting valid proofs. The
    render half is arithmetic and is measured here (`render_roundtrip`, 200/200). The verify half is
    an elaborator, and there is no cheaper instrument — `verify.py` stage 1 is deliberately
    permissive and may only *fail to reject*, so a stage-1-only oracle would score 1.000 on a
    verifier that accepts everything.
  * `verify_per_s` is a throughput claim about 16 REPL workers. `plan/P7-eval/caveats.md` §4 is
    explicit that it is a RE-measurement and not a carry-forward, because the 1-5 s/check estimate
    predates the K-slot substrate.

So `s15_measurements` emits a row only for a detail key that is PRESENT. A pass run without Lean
produces the CPU rows, omits the two required ones, and `scoreboard.py` renders the stage
`INCOMPLETE` — which is the correct state and is not a milder green. Fabricating a placeholder
number, or emitting the key with a `not-measured` verdict so the required-measurement check is
satisfied, would turn a `do_not_proceed_if` clause into a decoration. `reports/gaps/S15.json`
records what each missing row needs.

WHY THE CPU ROWS ARE WORTH TAKING AT ALL
────────────────────────────────────────
Three of them are load-bearing on their own, and none of them is a proxy for the oracle:

  * `eval.oracle_render_exact_frac` — the gold proof re-derived through the model's OWN label
    alphabet (`dep_occurrences` -> `gold_labels` -> `render_proof`) and compared to
    `canonical_text`. If this were below 1.0, the oracle would fail for a reason having nothing to
    do with Lean, and finding that out on node1 after a REPL pass would be the expensive way.
  * `eval.naive_estimator_in_passk_rows` — `[S15]` gates it at 0 and `plan/P7-eval/caveats.md` §2
    asks for three enforcement points. All three are checkable here: the call site raises, the naive
    entry point returns an object rather than a float, and `MetricStore.log_eval` refuses the write.
  * `eval.ablation_arms_complete` — §9's five arms traversing the whole pipeline on a minted tiny
    checkpoint. `ckpt_tiny` does not exist yet, so this pass mints one rather than blocking, and the
    row says so.

`eval.deps_removed_stage1_frac` IS REPORT-ONLY AND THE REASON IS THE FINDING
───────────────────────────────────────────────────────────────────────────
`plan/P7-eval/objective.md`'s exit criterion is "Deps-removed on gold ⇒ `admissible = False` on
**every** candidate". Measured here against `verify.py`'s stage 1 over the 200 committed gold
triples it is **0.9504** (134 of 141 with a non-empty dependency set), and the seven that survive are
not a floor failure: stage 1 "rejects only on names that resolved UNAMBIGUOUSLY" and defers
everything else to the elaborator, by design and for the reason its own docstring gives — a wrong
rejection is a false verdict no later stage revisits. So the exit criterion is a stage-2 claim, the
stage-1 figure is reported beside it as the part that is checkable without a REPL, and the seven
declarations are named on the row rather than averaged away. The rate moved at [S15]
(0.9362 -> 0.9504 over the SAME 141 eligible declarations, the draw now pinned by name) and the
move is not a quality change: stage 1 now defers on a single word at a tactic head inside a
TACTIC proof — the class that wrongly rejected three GOLD proofs — so two of the nine former
survivors are challenged elsewhere and the residue shrinks.

The figure is identical (0.9504, same seven names) against the real environment table
and against a synthetic universe built from the fixtures' own dependency sets, which is what makes
it a property of stage 1 rather than of the name table it was measured with.
"""

from __future__ import annotations

import time
from typing import Any, Final, Mapping, Sequence

from scmd.common.schemas import PASSK_KS, PASSK_N

__all__ = [
    "S15_DIR",
    "TOKENIZER_KEY",
    "TOKENIZER_V",
    "ablation_arms",
    "load_tokenizer",
    "naive_estimator",
    "render_roundtrip",
    "run_oracle",
    "s15_measurements",
    "stage1_floor",
    "verify_throughput",
]

#: Under `$data_root/data/`. One definition, resolved through `data-path` — the WR-21 lesson.
S15_DIR: Final[str] = "s15_v1"

#: The tokenizer the corpus is built with. Pinned here rather than taken from a flag: the render
#: round trip is a claim about the shipped label alphabet, and re-taking it at another vocabulary
#: would produce a number that is not comparable to the corpus the model trains on.
TOKENIZER_KEY: Final[str] = "ms16k"
TOKENIZER_V: Final[int] = 16384


def load_tokenizer(key: str = TOKENIZER_KEY) -> Any:
    """The shipped artifact, through whichever backend this host has.

    `LeanTokenizer` where `tokenizers` is installed, `PureTokenizer` on node1 where it deliberately
    is not — §2.2's throughput figures are comparable only while the environment stays pinned by the
    project, and `tokenizers` is not on the training host for the same reason pyarrow is not. The two
    are parity-tested id-for-id on every committed fixture, so which one runs is a property of the
    host and never of the number. Importing `scmd.tok.hf` unconditionally would make every CPU row
    in this pass unrunnable on the one machine that matters.
    """
    try:
        from scmd.tok.hf import LeanTokenizer

        return LeanTokenizer.from_artifact(key)
    except ImportError:
        from scmd.tok.pure import PureTokenizer

        return PureTokenizer.from_artifact(key)


def _used_of(row: Mapping[str, Any]) -> tuple[str, ...] | None:
    """The fixture row's `used_constants`, `None` when the declaration was spanless.

    One definition for every oracle path, because the whole point ([S15]'s configuration-difference
    clause) is that `dep_occurrences` here runs with the SAME inputs `scmd.data.build` passes —
    an oracle measuring a strictly weaker filter than the corpus is built with produces a number
    that is not comparable to the corpus's own.
    """
    u = row.get("used_constants")
    return tuple(u) if u is not None else None


def _uncertain_of(row: Mapping[str, Any]) -> tuple[str, ...] | None:
    """The row's ambiguous-and-unconfirmed deps, absent when the extraction found none."""
    u = row.get("deps_uncertain")
    return tuple(u) if u is not None else None


# ══ the render half of the oracle — no Lean ══════════════════════════════════════════════════════
def render_roundtrip(rows: Sequence[Mapping[str, Any]], *, tokenizer: Any,
                     vocab_size: int) -> dict[str, Any]:
    """Every gold proof through `dep_occurrences -> gold_labels -> render_proof`, against
    `canonical_text`.

    This is the half of the oracle that does not need an elaborator, and it is a JOINT assertion
    about four modules exactly as the full oracle is: the occurrence matcher, the label builder, the
    pointer renderer and the layout codec. A failure here is a failure of the model's output space,
    not of Lean, and it is much cheaper to find at this end.

    `canonical_text` and not the raw source is the comparison, and that is forced rather than
    chosen: §5.3 gives one premise one slot serving every occurrence, and mathlib writes the same
    premise two ways in one proof often enough (`Set.ext` beside a bare `ext`) that a label sequence
    cannot reproduce the source. S5 measured the canonical form at `render_exact_frac = 1.0`.
    """
    from scmd.eval.harness import TargetSpec, render_candidate
    from scmd.tok.align import canonical_text, dep_occurrences, gold_labels

    t0 = time.perf_counter()
    n = exact = 0
    failures: list[dict[str, Any]] = []

    for r in rows:
        n += 1
        deps = list(r["deps"])
        slots = {d: i for i, d in enumerate(deps)}
        spec = TargetSpec(decl=r["full_name"], base_names=tuple(deps), gold_deps=tuple(deps))
        try:
            al = dep_occurrences(r["proof_source"], deps, used_constants=_used_of(r),
                                 stmt_source=r.get("stmt_source", ""),
                                 uncertain=_uncertain_of(r))
            ids = gold_labels(r["proof_source"], al.occurrences, slots, tokenizer, vocab_size,
                              base_names=deps)
            source = render_candidate(ids, spec, vocab_size, tokenizer=tokenizer)
            canon = canonical_text(r["proof_source"], al.occurrences, deps, slots)
        except Exception as exc:  # noqa: BLE001 — a label failure IS a round-trip failure
            failures.append({"decl": r["full_name"], "error": f"{type(exc).__name__}: {exc}"[:180]})
            continue
        if source == canon:
            exact += 1
        else:
            failures.append({"decl": r["full_name"], "error": "render != canonical_text"})
    return {"n": n, "n_exact": exact, "frac": (exact / n) if n else 0.0,
            "failures": failures[:10], "tokenizer": TOKENIZER_KEY,
            "wall_s": round(time.perf_counter() - t0, 3)}


# ══ R1's floor, as far as a REPL-free host can take it ═══════════════════════════════════════════
def stage1_floor(rows: Sequence[Mapping[str, Any]], universe: Any = None) -> dict[str, Any]:
    """Every gold proof against an EMPTY `BASE`, through `verify.py` stage 1. Report-only.

    Stage 1 is pure Python — it lexes the proof, resolves what it names through `deps.resolve_deps`
    and rejects on anything outside `B ∪ A` — so this runs anywhere. What it cannot do is stand in
    for the gated criterion: the stage is documented as permissive in exactly one direction, and the
    residue it leaves is the ambiguity it refuses to guess about. See the module docstring.

    `universe=None` builds a synthetic `NameUniverse` from the fixtures' own dependency sets. That
    is not a shortcut being hidden: the measured figure and the named residue are IDENTICAL against
    the real 488,820-name table, which is the evidence that the number describes stage 1 and not the
    table, and `test_the_stage1_floor_is_the_same_against_a_synthetic_universe` pins it.
    """
    from scmd.lean.ambient import NameUniverse
    from scmd.lean.verify import Target, admissibility

    if universe is None:
        names: set[str] = set()
        for r in rows:
            names.update(r["deps"])
            names.add(r["full_name"])
        universe = NameUniverse.from_rows(sorted((n, "Mathlib.Synthetic", "theorem")
                                                 for n in names))
        source = "synthetic universe from the fixtures' own dependency sets"
    else:
        source = f"{universe.n_public} public names"

    n = eligible = inadmissible = 0
    offenders: list[str] = []
    for r in rows:
        n += 1
        if not r["deps"]:
            # 25.8% of mathlib targets cite nothing (§3.1 [m]). A gold proof of one names no
            # premise and is admissible against ANY base, empty included. Counting it as a floor
            # failure would report R1 broken on a fact about mathlib.
            continue
        eligible += 1
        target = Target(full_name=r["full_name"], source_name=r["source_name"],
                        module=r["module"], stmt_source=r["stmt_source"], header="",
                        prefix_source=r.get("prefix_source", ""), opens=tuple(r.get("opens", ())),
                        value_sep=r.get("value_sep", " := "))
        ok, _outside = admissibility(r["proof_source"], target, [], universe)
        if ok:
            offenders.append(r["full_name"])
        else:
            inadmissible += 1
    return {"n": n, "n_eligible": eligible, "n_inadmissible": inadmissible,
            "frac": (inadmissible / eligible) if eligible else 1.0,
            "n_no_deps": n - eligible, "offenders": offenders, "universe": source}


# ══ the naive-estimator rule, at all three of its enforcement points ═════════════════════════════
def naive_estimator(*, store_path: str | None = None) -> dict[str, Any]:
    """`[S15].naive_estimator_in_passk_rows = 0`, measured where the rule is enforced.

    `plan/P7-eval/caveats.md` §2: "Three enforcement points for one rule, deliberately — because
    this is the number that gets quoted out of context." All three are exercised:

      1. `pass_at_k(n, c, k)` RAISES at `n <= k`.
      2. `pass_at_k_naive` returns a `NaiveEstimate`, not a float, so it cannot be handed to a
         function expecting the other one and produce a plausible row.
      3. `MetricStore.log_eval` refuses `estimator="naive"` on a `pass@k` row.

    The third is measured against a real store built in a temporary directory rather than asserted
    from the source, because it is the layer a campaign actually writes through and the one whose
    failure would be silent. `store_path` counts naive rows in an EXISTING store, which is what the
    row reports once a campaign has run.
    """
    import tempfile
    from pathlib import Path

    from scmd.eval.harness import PASSK_ESTIMATOR
    from scmd.eval.passk import NaiveEstimate, PassAtKError, pass_at_k, pass_at_k_naive

    call_site_raises = False
    try:
        pass_at_k(8, 3, 8)
    except PassAtKError:
        call_site_raises = True

    naive = pass_at_k_naive(8, 3, 8)
    returns_object = isinstance(naive, NaiveEstimate) and not isinstance(naive, float)

    from scmd.train.metrics import (EvalKey, MetricError, MetricStore, NAIVE_ESTIMATOR,
                                    PASSK_ESTIMATOR as STORE_ESTIMATOR, RunProvenance)

    store_refuses = False
    accepted = False
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        with MetricStore(root / "m.sqlite3", runs_root=root / "runs") as store:
            prov = RunProvenance(run_id="s15probe", arm="scmd", tier="smoke",
                                 corpus_id="s15", config_hash="s15", tokenizer_id=TOKENIZER_KEY,
                                 shard_manifest_sha="s15", git_sha="0" * 40, git_dirty=False,
                                 host="s15-gate")
            store.open_run(prov)
            store.log_eval("s15probe", EvalKey("pass@1", "file"), 0.25, step=0, n=PASSK_N,
                           estimator=STORE_ESTIMATOR)
            try:
                store.log_eval("s15probe", EvalKey("pass@1", "temporal"), float(naive.value),
                               step=0, n=8, estimator=NAIVE_ESTIMATOR)
                accepted = True
            except MetricError:
                store_refuses = True

    n_naive = _count_naive_rows(store_path) if store_path else 0
    return {"call_site_raises": call_site_raises, "naive_returns_object": returns_object,
            "store_refuses": store_refuses, "store_accepted_a_naive_row": accepted,
            "n_naive_rows": n_naive, "store_path": store_path or "",
            "estimator_label": PASSK_ESTIMATOR, "store_estimator_label": STORE_ESTIMATOR}


def _count_naive_rows(store_path: str) -> int:
    """`pass@k` rows in a real store carrying the naive estimator. The row's actual denominator."""
    import sqlite3

    with sqlite3.connect(store_path) as conn:
        cur = conn.execute("SELECT COUNT(*) FROM eval_metric WHERE metric LIKE 'pass@%' "
                           "AND estimator != ?", ("chen2021codex",))
        return int(cur.fetchone()[0])


# ══ §9's five arms, end to end on a minted tiny checkpoint ═══════════════════════════════════════
#: The probe's geometry. Small on purpose everywhere EXCEPT the vocabulary: this row asserts that
#: five DATA conditions traverse the pipeline and produce five recorded arms, not that any pass@k
#: figure is meaningful, so `d`, `Lt`, `Lp`, `Ly` and `K` are cut to whatever still exercises the
#: path. `V` is the shipped `ms16k` vocabulary in full and is NOT cut, because the tokenizer, the
#: codec and `render_proof` are the real ones — a truncated `V` would make a real token id an
#: out-of-range embedding lookup, which is a probe failing on its own scaffolding.
ARM_K, ARM_LT, ARM_LP, ARM_LY = 4, 8, 6, 12
ARM_V: Final[int] = TOKENIZER_V


def ablation_arms(*, seed: int = 0, n: int = 4) -> dict[str, Any]:
    """The five §9 arms through `EvalHarness`, with a minted `ckpt_tiny` and an injected verifier.

    THE CHECKPOINT IS MINTED, NOT COMMITTED. `plan/P7-eval/grounding.md` lists `ckpt_tiny` (S12)
    among the fixtures this stage consumes and it does not exist yet. Minting one from a tiny `Scmd`
    and round-tripping it through `scmd.train.ckpt.save`/`load` is strictly more than the criterion
    asks — it also proves the arms can be run from a checkpoint rather than from a live model, which
    is what the probe protocol does inside a training run — and it blocks on nothing.

    THE VERIFIER IS A STUB AND THE ROW SAYS SO. What is being measured is that the arms differ in
    the DATA and produce five distinct recorded conditions; the stub decides admissibility by §3's
    own rule (`cites ⊆ BASE`) over the pointer ids, which is exactly the property `deps_removed`
    turns on and needs no elaborator. Any pass@k number this produces is about a random-init model
    and is deliberately not emitted as a row.
    """
    import tempfile
    from pathlib import Path

    import torch

    from scmd.eval.ablations import ARMS, deps_removed_floor, run_ablations
    from scmd.eval.harness import (EvalHarness, EvalProtocol, ProofVerdict, TargetSpec,
                                   render_candidate)
    from scmd.model.sample import ConfidenceSampler, SamplerConfig
    from scmd.model.scmd import Scmd, ScmdConfig
    from scmd.train import ckpt as ckpt_mod

    t0 = time.perf_counter()
    tokenizer = load_tokenizer()
    torch.manual_seed(seed)
    cfg = ScmdConfig(vocab_size=ARM_V, d=32, h=4, n_enc=1, n_dec=1, lt=ARM_LT, lp=ARM_LP,
                     ly=ARM_LY, k_max=ARM_K, init_std=0.1, r9_calibrate=False, init_seed=seed)
    model = Scmd(cfg)

    with tempfile.TemporaryDirectory() as tmp:
        stem = ckpt_mod.save(
            Path(tmp) / "ckpt_tiny", model=model, step=0, epoch=0, lr=3e-4,
            data_position=ckpt_mod.DataPosition(epoch=0, epoch_seed=seed,
                                                sampler_index_sha256="0" * 64),
            config_resolved={"tier": "tiny", "minted_by": "scmd.eval.gate"},
            notes="minted by [S15]'s pass; ckpt_tiny is not committed yet")
        loaded = ckpt_mod.load(stem)
        ckpt_mod.restore(loaded, model=model, rng=False)
        ckpt_step = loaded.step

    examples = _arm_examples(tokenizer)
    all_deps = tuple(sorted({d for e in examples for d in e.deps}))
    protocol = EvalProtocol(name="probe", n=n, ks=(1,), repair_rounds=0, pool=1,
                            temperature=1.0)

    def verify(source: str, spec: TargetSpec) -> ProofVerdict:
        # §3's admissibility rule and nothing else: the candidate is admissible iff every premise it
        # NAMES is in BASE. The name universe is closed over here rather than read off the spec,
        # because `deps_removed` empties BOTH `base_names` and `gold_deps` — a stub that asked the
        # spec what to look for would find nothing to look for and call the arm admissible, which
        # is precisely the R1 floor failing silently.
        named = [d for d in all_deps if d in source]
        outside = tuple(d for d in named if d not in spec.base_names)
        return ProofVerdict(verified=False, admissible=not outside, correct=False,
                            status="stub", outside_base=outside)

    signatures: dict[str, str] = {}

    def batch_for(name: str, wrapper: Any) -> tuple[Mapping[str, Any], list[TargetSpec]]:
        rows = [wrapper.apply(e, tokenizer=tokenizer, vocab_size=ARM_V) if wrapper is not None
                else e for e in examples]
        # The arms are supposed to differ in the DATA and in nothing else, so the data is what is
        # fingerprinted. Two arms with the same signature are two arms that ran the same condition,
        # which is how a five-row ablation table acquires two rows that mean one thing.
        signatures[name] = _signature(rows)
        return _arm_batch(rows), [
            TargetSpec(decl=e.decl, base_names=tuple(e.deps),
                       slot_names=tuple(f"scmdSlot{j}" for j in range(len(e.deps))),
                       gold_deps=tuple(e.deps)) for e in rows]

    # GAP-M7-005: `run` refuses a tempered multi-draw without a generator, and this protocol is
    # `temperature = 1.0`. CPU because this whole gate is a CPU wiring check; `run_ablations`
    # re-seeds it per arm so the five arms share one stream.
    arm_gen = torch.Generator()
    arm_gen.manual_seed(seed)
    suite = run_ablations(EvalHarness(ConfidenceSampler(SamplerConfig(steps=4)),
                                      tokenizer=tokenizer, vocab_size=ARM_V),
                          model, verify, batch_for=batch_for, protocol=protocol, seed=seed,
                          acknowledged=True, arms=ARMS, generator=arm_gen)

    # R1's floor, on the wiring rather than on a model: the GOLD proof rendered through the pointer
    # path names its premises by their real names, so with `BASE` emptied every one of them must be
    # inadmissible. A random-init model's own candidates cannot test this — they name nothing — so
    # measuring the floor off `admissibility_rejection_rate` here would report 0.0 and read as the
    # floor failing when it is the sampler saying nothing.
    gold_specs = [TargetSpec(decl=e.decl, base_names=tuple(e.deps), gold_deps=tuple(e.deps))
                  for e in examples]
    gold_sources = [render_candidate(list(e.proof), s, ARM_V, tokenizer=tokenizer)
                    for e, s in zip(examples, gold_specs)]
    floor = deps_removed_floor(gold_specs, gold_sources, verify)

    rows = [r for a in suite.ran for r in suite.arms[a].result.as_rows()]
    return {"arms": list(suite.ran), "complete": suite.complete, "n_arms": len(suite.ran),
            "floor_wiring": floor.as_dict(),
            "ckpt_step": ckpt_step, "n_rows": len(rows),
            "rows_with_protocol": sum(1 for r in rows if r.get("protocol")),
            "passk_rows": sum(1 for r in rows if str(r["metric"]).startswith("pass@")),
            "passk_rows_with_estimator": sum(
                1 for r in rows if str(r["metric"]).startswith("pass@")
                and r.get("estimator") == "chen2021codex"),
            "n_distinct_conditions": len(set(signatures.values())),
            "signature_of": dict(sorted(signatures.items())),
            "n": n, "protocol": protocol.name,
            "wall_s": round(time.perf_counter() - t0, 3)}


def _signature(examples: Sequence[Any]) -> str:
    """A digest of what an arm actually feeds the model: proofs, premises and BASE names."""
    from scmd.common.ids import sha256_obj

    return sha256_obj([{"decl": e.decl, "proof": list(map(int, e.proof)),
                        "deps": list(e.deps),
                        "premises": [list(map(int, p)) for p in e.premises]}
                       for e in examples])[:16]


def _arm_examples(tokenizer: Any) -> list[Any]:
    """Five shard examples whose proofs CONTAIN pointer labels.

    A proof of pure vocabulary tokens exercises `[vocab ; pointer]` only on its vocabulary side, so
    `deps_removed` — whose whole job is to turn pointer labels back into text — would be a no-op and
    the arm would report as run without having done anything. Same reason `s10_gate._batch` plants a
    pointer.
    """
    from scmd.data.shard import Example

    out: list[Any] = []
    for i in range(5):
        deps = [f"Scmd.premise_{i}_{j}" for j in range(2)]
        premises = [tokenizer.encode_codec(f" : True{j}")[:ARM_LP - 2] for j in range(2)]
        head = tokenizer.encode_codec("exact ")[:2]
        tail = tokenizer.encode_codec(" h")[:2]
        proof = list(head) + [ARM_V + 0] + list(tail) + [ARM_V + 1]
        out.append(Example(decl=f"Scmd.target_{i}",
                           target=tokenizer.encode_codec(f"theorem t{i} : True")[:ARM_LT],
                           proof=proof[:ARM_LY], premises=premises, deps=deps))
    return out


def _arm_batch(examples: Sequence[Any]) -> dict[str, Any]:
    """`Example`s -> the tensor dict `Scmd.encode`/`decode` take. Padding, and nothing clever.

    Not `scmd.data.dataset.collate`: that takes `Assembled` objects from a per-epoch assembly this
    probe deliberately does not run, and reaching for it would put the premise pools, the name pool
    and the curriculum on the path of a measurement about M7.
    """
    import torch

    from scmd.common.schemas import PAD_ID

    b = len(examples)
    target = torch.full((b, ARM_LT), PAD_ID, dtype=torch.long)
    tmask = torch.zeros(b, ARM_LT, dtype=torch.bool)
    proof = torch.full((b, ARM_LY), PAD_ID, dtype=torch.long)
    prem = torch.full((b, ARM_K, ARM_LP), PAD_ID, dtype=torch.long)
    plen = torch.zeros(b, ARM_K, dtype=torch.long)
    pmask = torch.zeros(b, ARM_K, dtype=torch.bool)
    for i, ex in enumerate(examples):
        t = list(ex.target)[:ARM_LT]
        target[i, :len(t)] = torch.tensor(t, dtype=torch.long)
        tmask[i, :len(t)] = True
        p = list(ex.proof)[:ARM_LY]
        proof[i, :len(p)] = torch.tensor(p, dtype=torch.long)
        for s, toks in enumerate(list(ex.premises)[:ARM_K]):
            toks = list(toks)[:ARM_LP]
            if not toks:
                continue
            prem[i, s, :len(toks)] = torch.tensor(toks, dtype=torch.long)
            plen[i, s] = len(toks)
            pmask[i, s] = True
    return {"target": target, "target_mask": tmask, "proof": proof, "premise": prem,
            "premise_len": plen, "premise_mask": pmask}


# ══ the two Lean rows — implemented, and NOT run from this host ══════════════════════════════════
def _oracle_rows(prepared: Sequence[Mapping[str, Any]]) -> list[Any]:
    """`OracleRow`s from prepared fixture rows — ONE construction for every REPL-facing pass here.

    `run_oracle` and `verify_throughput` must verify the same triples the same way; two copies of
    this comprehension would let them drift, and a drift is exactly the class of defect [S15]'s
    configuration-difference clause exists to forbid.
    """
    from scmd.eval.harness import OracleRow, TargetSpec

    return [
        OracleRow(spec=TargetSpec(decl=r["full_name"], base_names=tuple(r["deps"]),
                                  gold_deps=tuple(r["deps"]),
                                  context={"full_name": r["full_name"],
                                           "source_name": r["source_name"], "module": r["module"],
                                           "stmt_source": r["stmt_source"], "header": r["header"],
                                           "prefix_source": r.get("prefix_source", ""),
                                           "opens": tuple(r.get("opens", ())),
                                           "value_sep": r.get("value_sep", " := ")}),
                  proof_source=r["proof_source"],
                  has_tactic_proof=bool(r.get("has_tactic_proof", True)),
                  used_constants=_used_of(r), uncertain=_uncertain_of(r))
        for r in prepared]


def run_oracle(rows: Sequence[Mapping[str, Any]], *, paths: Any, mathlib_root: Any, universe: Any,
               tokenizer: Any, vocab_size: int, rss_gb: float = 6.0,
               corrupt: bool = False, sources: Sequence[Any] = ()) -> dict[str, Any]:
    """`eval.gold_oracle_pass1` — the 200 committed triples through render -> verify.

    Two things this does NOT do, both deliberate:

      * It does not call `scmd.lean.corpus.run_gold_oracle`. That function verifies `proof_source`
        directly, which is S3's question ("does the dependency extraction support the proof?"). S15
        asks a strictly larger one — whether the proof still verifies after a round trip through the
        model's own pointer alphabet — and answering it by reusing a function that skips the round
        trip would make `[S15]`'s oracle a second copy of `[S3]`'s.
      * It does not rewrite the target, mint a prelude or substitute randomised names into the
        verified text. That is the substrate-appropriate layer, deferred behind Track B; the R4
        layer runs on gold proofs AS EXTRACTED (`plan/P7-eval/objective.md`).

    `SessionCycler` rather than one session, for the reason S3 measured: 200 targets in one session
    reached the point where the REPL closed its output stream and every target after that reported
    `error` for a reason having nothing to do with its proof.
    """
    from scmd.eval.harness import gold_oracle, lean_verifier
    from scmd.lean.corpus import SessionCycler, prepare_targets

    prepared = prepare_targets(rows, mathlib_root, sources=sources)
    oracle_rows = _oracle_rows(prepared)

    with SessionCycler(paths, rss_gb=rss_gb) as cyc:
        def verify(source: str, spec: TargetSpec) -> Any:
            cyc.fresh()
            return lean_verifier(session=cyc.session, cache=cyc.cache,
                                 universe=universe)(source, spec)

        res = gold_oracle(oracle_rows, verify, tokenizer=tokenizer, vocab_size=vocab_size,
                          corrupt=corrupt)
        out = res.as_dict()
        out["n_recycles"] = cyc.n_recycles
    out["corrupt"] = corrupt
    return out


def _header_groups(oracle_rows: Sequence[Any]) -> list[list[Any]]:
    """CONSECUTIVE same-header runs, order preserved — one group is one pool job.

    ON REAL DATA EVERY GROUP IS ONE TARGET, and that is not a defect: a `header` is
    `declaration_context(src, char_start, ...)`, i.e. the file cut AT that declaration, so two
    targets in one file have different headers by construction and no grouping can merge them.
    Measured at [S15]: 200 targets, 200 groups. The function stays because the property it encodes
    is still the right one — if a future fixture ever carries repeated headers, the environment is
    paid once for them, and consecutive-run grouping preserves the `(file, char_start)` order
    `prepare_targets` establishes, which a dict keyed by header would destroy.

    So the amortisation the `verify_per_s_min = 8.0` budget actually rests on is the one INSIDE a
    job: one header environment, then `candidates_per_target` checks against it. That is also what
    the real campaign does — §9 verifies n samples per target in the target's own context — which
    is why the measured rate transfers.
    """
    groups: list[list[Any]] = []
    for r in oracle_rows:
        if groups and groups[-1][0].spec.context["header"] == r.spec.context["header"]:
            groups[-1].append(r)
        else:
            groups.append([r])
    return groups


def _run_candidates(session: Any, todo: Sequence[tuple[Any, str]], vf: Any,
                    worker_rss_gb: float | None) -> dict[str, Any]:
    """The guarded candidate loop of one `verify_throughput` job — GAP-RUNS-014's in-job bound.

    Module-level so the bound is testable against a mock session with no REPL, and delegated to
    `scmd.lean.pool.guarded_candidates` so the semantics are the same object
    `tools/measure/verify_pool.py` runs, not a copy of it. A candidate that trips the bound is
    COUNTED and not verified — a verdict row for the rate, never a hole — the session is retired,
    and the un-attempted `remaining` goes back to the caller for a fresh session.
    """
    from scmd.lean.pool import guarded_candidates

    def check(it: tuple[Any, str]) -> bool:
        row, cand = it
        return bool(vf(cand, row.spec).verified)

    def mark_unverified(it: tuple[Any, str], gb: float) -> bool:
        # Same semantics as `verify_pool.py`'s `status: "memory-bound"` record: unverified.
        del it, gb
        return False

    results, remaining, tripped_gb = guarded_candidates(session, todo, check, mark_unverified,
                                                        limit_gb=worker_rss_gb)
    if tripped_gb is None:
        # Retire the session rather than hand it back: it now holds one environment per target
        # in this group, all anonymous, and the pool's RSS guard is only consulted BETWEEN jobs.
        # Retiring is what keeps N workers at N environments instead of N x jobs (the 2026-08-03
        # OOM; see `verify_throughput`'s docstring). On the tripped path `guarded_candidates`
        # already retired it.
        session.retire()
    return {"n": len(results), "n_verified": sum(bool(r) for r in results),
            "n_memory_bound": int(tripped_gb is not None), "remaining": remaining}


def verify_throughput(rows: Sequence[Mapping[str, Any]], *, paths: Any, mathlib_root: Any,
                      universe: Any, workers: int = 8, candidates_per_target: int = 32,
                      job_timeout_s: int = 1800, worker_rss_gb: float | None = None,
                      pool_rss_gb: float | None = None,
                      sources: Sequence[Any] = ()) -> dict[str, Any]:
    """`eval.verify_per_s` — verifications per second at `workers` REPL sessions, via `ReplPool`.

    A RE-measurement, not a carry-forward: `plan/P7-eval/caveats.md` §4 — the 1-5 s/check estimate
    predates the K-slot substrate, which adds K slot elaborations to every check.

    WHY `workers` IS 8 HERE AND 16 FOR THE CORPUS PASS — MEASURED BY OOMING NODE1
    ────────────────────────────────────────────────────────────────────────────
    `recommend_workers` measures the corpus pool at 13.98 GB TOTAL for 16 workers, because mathlib's
    ~5.8 GB of oleans are mmapped and shared, so marginal Pss falls to ~0.87 GB/worker. Reading that
    as "16 is node1's number" and passing it here drove a **global OOM** (2026-08-03): the kernel
    killed a worker holding `anon-rss 8.3 GB`, and user `systemd` units with it.

    Shared-page arithmetic does not apply to VERIFICATION. A corpus worker elaborates a file and
    hands back a record; a verification worker RETAINS every environment it elaborates — S3's
    lesson, one layer over — and a header environment is a per-declaration elaboration of the file
    prefix, which is ANONYMOUS memory and shares with nothing. Measured at the OOM: 6.6-8.9 GB RSS
    per worker, 8.3 GB of it anonymous, against the corpus pool's 0.87 GB marginal.

    AND 8 IS FASTER, WHICH IS THE PART WORTH REMEMBERING. Re-measured on a quiet node1 after the
    fix: **30.789 checks/s at 8 workers, peak 10 GB** — against 15.5-23.7/s at 16, peak ~80 GB. The
    over-provisioned pool was not merely unsafe, it was HALF THE SPEED, because the workers were
    competing for memory they did not have. "More workers is faster" is exactly backwards past the
    cliff, and the throughput number is what says so.

    Two changes, because worker count alone would only move the cliff: the count is 8, and each job
    RETIRES its session when it finishes. The pool can only recycle BETWEEN jobs, and one job here
    is `candidates_per_target` verifications in one session — so without the retire, a worker
    accumulates a job's worth of environments and the `recycle_after_rss_gb` guard never gets a
    chance to fire inside it.

    GAP-RUNS-014 then added the two bounds that stand INSIDE a job, in lockstep with
    `tools/measure/verify_pool.py` (both consume `scmd.lean.pool.guarded_candidates` /
    `map_rounds`, so the semantics cannot drift): `worker_rss_gb` is sampled between candidates —
    past it the session is retired and the in-flight candidate COUNTS as an unverified verdict
    (`n` up, `n_verified` not; a verdict row, never a hole), with the un-attempted remainder
    re-run on a fresh session next round — and `pool_rss_gb` is the total past which the pool
    refuses to admit new jobs. One malformed candidate reached 40 GB in a single worker in 45 s
    against a 300 s timeout, so a timeout is no substitute.

    Measured against `scmd.lean.pool.ReplPool` and never approximated from one session — a
    per-session rate multiplied by 16 is not a pool measurement (GAP-M7-002). The shape mirrors the
    campaign the gate protects, in the direction that can only understate the rate:

      * one JOB per header group — in practice one per TARGET, since a header is the file cut at
        the declaration (see `_header_groups`) — so each job pays one header environment and then
        runs `candidates_per_target` checks against it. That is the campaign's own shape, over 32
        candidates instead of §9's ~320, so the header's share here is LARGER than the campaign's
        and the rate is a floor;
      * per target, one gold candidate and `candidates_per_target - 1` corrupted ones
        (`corrupt_proof` appends an unknown `exact`, so the candidate parses and fails in
        elaboration — the failure a sampled proof actually makes, and the dominant candidate class
        of a low-pass@1 campaign);
      * the wall clock covers the whole `pool.map`, including any restart or recycle the pool had
        to pay; a job the pool could not complete contributes its time and none of its checks.

    Session spawn is outside the window (`pool.warmup()`), as it is amortised to nothing over the
    2.2-hour campaign the gate budgets for.
    """
    from scmd.eval.harness import corrupt_proof
    from scmd.lean.corpus import prepare_targets
    from scmd.lean.env_cache import EnvCache
    from scmd.lean.pool import (DEFAULT_POOL_TOTAL_RSS_GB, DEFAULT_WORKER_RSS_GB, Job, PoolConfig,
                                ReplPool, map_rounds)
    from scmd.lean.repl import ReplOutcome, ReplResult

    if worker_rss_gb is None:
        worker_rss_gb = DEFAULT_WORKER_RSS_GB
    if pool_rss_gb is None:
        pool_rss_gb = DEFAULT_POOL_TOTAL_RSS_GB

    prepared = prepare_targets(rows, mathlib_root, sources=sources)
    groups = _header_groups(_oracle_rows(prepared))
    m = max(1, int(candidates_per_target))

    def make_job(round_no: int, gi: int, item: tuple[list[Any] | None, list[Any], int]) -> Job:
        # First round: (group, [], len(group)). A resumed job: (None, leftover items, 0) —
        # `n_targets` is 0 so a target split across rounds is counted exactly once.
        group, resumed_items, n_targets_here = item

        def work(session: Any, timeout_s: int) -> tuple[ReplResult, Any]:
            del timeout_s
            from scmd.eval.harness import lean_verifier

            cache = EnvCache(session, max_envs=2)
            vf = lean_verifier(session=session, cache=cache, universe=universe)
            todo = resumed_items
            if group is not None:
                todo = [(row, c) for row in group
                        for c in [row.proof_source] + [
                            corrupt_proof(row.proof_source, has_tactic_proof=row.has_tactic_proof)
                            for _ in range(m - 1)]]

            out = _run_candidates(session, todo, vf, worker_rss_gb)
            # The per-check outcomes are the value; the pool classifies infrastructure only, the
            # same convention as `hypo.py`'s chunk driver.
            return (ReplResult(ok=True, outcome=ReplOutcome.CLEAN, raw={"messages": []}),
                    {"n": out["n"], "n_verified": out["n_verified"],
                     "n_targets": n_targets_here, "n_memory_bound": out["n_memory_bound"],
                     "resume": (None, out["remaining"], 0) if out["remaining"] else None})

        return Job(key=f"vgroup-r{round_no}-{gi:03d}", work=work, timeout_s=job_timeout_s)

    items = [(g, [], len(g)) for g in groups]
    cfg = PoolConfig(n_workers=workers, warm="none", recycle_after_rss_gb=worker_rss_gb or 8.0,
                     max_total_rss_gb=pool_rss_gb or None)
    n = n_verified = n_targets = n_failed_jobs = n_memory_bound = 0
    with ReplPool(cfg, paths) as pool:
        warm = pool.warmup()
        t0 = time.perf_counter()
        for res in map_rounds(pool, items, make_job):
            if res.ok and res.value:
                n += res.value["n"]
                n_verified += res.value["n_verified"]
                n_targets += res.value["n_targets"]
                n_memory_bound += res.value.get("n_memory_bound", 0)
            else:
                n_failed_jobs += 1
        wall = time.perf_counter() - t0
        stats = pool.stats.as_dict()

    return {"per_s": (n / wall) if wall > 0 else 0.0, "n": n, "wall_s": round(wall, 1),
            "workers": workers, "n_targets": n_targets, "n_groups": len(groups),
            "candidates_per_target": m, "n_verified": n_verified,
            "n_failed_jobs": n_failed_jobs, "n_memory_bound": n_memory_bound,
            "worker_rss_gb": worker_rss_gb, "pool_rss_gb": pool_rss_gb,
            "warmup": warm, "pool": stats}


# ══ the rows ═════════════════════════════════════════════════════════════════════════════════════
def s15_measurements(detail: Mapping[str, Any], gate: Mapping[str, Any]) -> list[dict[str, Any]]:
    """`[S15]`'s rows, one per PRESENT detail key. A missing key emits nothing — see the docstring."""
    on = f" [{detail['host']}]" if detail.get("host") else ""

    def row(key, measured, target, tol, source, ok=None):
        return {"key": key, "measured": measured, "target": target, "tol": tol, "source": source,
                "verdict": "pass" if (ok is None or ok) else "fail"}

    rows: list[dict[str, Any]] = []

    o = detail.get("oracle")
    if o is not None:
        want = float(gate["gold_oracle_pass1"])
        modes = ", ".join(f"{k} {v}" for k, v in sorted(o["by_status"].items()))
        rows.append(row(
            "eval.gold_oracle_pass1", round(o["rate"], 4), want, ">=",
            f"{o['n_verified']}/{o['n']} human proofs verify AFTER a round trip through the model's "
            f"own label alphabet{on} — `dep_occurrences` -> `gold_labels` -> `render_proof` -> M1's "
            f"two-stage `verify`, in the target's true prefix environment. Verdicts: {modes}. "
            f"{o.get('n_recycles', 0)} session recycles, {o['wall_s']}s. This is a strictly larger "
            "claim than [S3]'s `verify.gold_oracle`, which verifies `proof_source` directly: it "
            "asserts that render -> verify is not silently rejecting valid proofs, which is why it "
            "is a `do_not_proceed_if` and not a threshold with a tolerance. Gold proofs AS "
            "EXTRACTED — the R4 layer; no rewritten targets, no minted prelude, no randomised name "
            "in the verified text",
            o["rate"] >= want))

    c = detail.get("corrupted")
    if c is not None:
        want = float(gate["corrupted_gold_pass1"])
        rows.append(row(
            "eval.corrupted_gold_pass1", round(c["rate"], 4), want, "<=",
            f"the same {c['n']} proofs with an `exact {detail.get('corruption', '<unknown>')}` line "
            f"appended{on}, through the same path. The oracle is only evidence if it can say no: a "
            "verifier that accepted everything would score 1.000 on the positive half and make "
            "every pass@k number afterwards free. Appended rather than truncated, so the candidate "
            "still PARSES and the failure is an elaboration failure — which is the failure a "
            "sampled proof actually makes",
            c["rate"] <= want))

    if o is not None and gate.get("oracle_fail_by_mechanism_report_only"):
        # Pre-registered with the identity clause: the emission PRINTS the decomposition instead
        # of leaving a reader to infer it from target names. One row per mechanism of [S15]'s
        # firing, plus `other` so no failure hides in an unnamed bucket — the four counts must sum
        # to the failure total. All-zero is the expected shape after the three fixes; a non-zero
        # `other` is a NEW mechanism, not a recurrence.
        fails = [f for f in o.get("failures", ()) if f.get("status") != "render-mismatch"]
        n1 = sum(1 for f in fails if any("unknown tactic" in str(e) for e in f.get("errors", ())))
        n2 = sum(1 for f in fails
                 if any("Unknown identifier" in str(e) or "unknown identifier" in str(e)
                        for e in f.get("errors", ())))
        n3 = sum(1 for f in fails if f.get("status") == "inadmissible"
                 and f.get("outside_base"))
        other = len(fails) - n1 - n2 - n3
        for key, n, what in (
                ("eval.oracle_fail_keyword_head", n1,
                 "a tactic keyword rewritten into tactic-head position (M4: `dep_occurrences`'s "
                 "`_is_tactic_head` guard is the fix)"),
                ("eval.oracle_fail_misresolution", n2,
                 "a dep resolved against the import-Mathlib dump that the target's own closure "
                 "cannot name (M1: the fixture builder's closure-existence re-resolution is the "
                 "fix)"),
                ("eval.oracle_fail_misranged_ident", n3,
                 "an `ident` range inside a longer identifier admitted by the macro guard (M1: "
                 "`ident_atoms`' maximality rule is the fix)"),
                ("eval.oracle_fail_other", other,
                 "failures matching NONE of the three characterised mechanisms — a non-zero here "
                 "is a NEW defect class, to be characterised before any bar moves")):
            rows.append(row(key, n, "—", "report-only",
                            f"of {o['n']} targets: {what}. Decomposition pre-registered by "
                            "[S15.thresholds] `oracle_fail_by_mechanism_report_only`"))

    fx = detail.get("fixture")
    if fx is not None:
        rows.append(row(
            "eval.oracle_used_constants_rows", fx["n_with_used"], "—", "report-only",
            f"{fx['n_with_used']}/{fx['n']} fixture rows carry `used_constants`, and every oracle "
            "path passes it to `dep_occurrences` — the SAME configuration `scmd.data.build` "
            "builds the corpus with ([S15.thresholds] `oracle_uses_the_corpus_filter_"
            "configuration`). Rows without it are spanless (term-mode) declarations, for which "
            "build.py passes None too — an empty set would claim elaborator knowledge nobody has"))

    t = detail.get("throughput")
    if t is not None:
        want = float(gate["verify_per_s_min"])
        rows.append(row(
            "eval.verify_per_s", round(t["per_s"], 3), want, ">=",
            f"{t['n']} verifications in {t['wall_s']}s at {t['workers']} REPL workers{on}. A "
            "RE-measurement and not a carry-forward: the 1-5 s/check estimate predates the K-slot "
            "substrate, and the pool caps on RAM rather than on cores",
            t["per_s"] >= want))

    r = detail.get("render")
    if r is not None:
        # The target is `gold_oracle_pass1` and NOT an inline 1.0: the render half is a factor of
        # the oracle, so a lossy round trip caps the gated number at exactly this value. Sourcing it
        # from the pre-registered threshold is what keeps the two moving together if it ever moves.
        want = float(gate["gold_oracle_pass1"])
        rows.append(row(
            "eval.oracle_render_exact_frac", round(r["frac"], 6), want, ">=",
            f"{r['n_exact']}/{r['n']} gold proofs re-derived through the model's own label "
            f"alphabet and compared to `canonical_text`{on}, at {r['tokenizer']} in "
            f"{r['wall_s']}s — the half of the oracle that needs no elaborator. A joint assertion "
            "about `dep_occurrences`, `gold_labels`, `render_proof` and the layout codec: if this "
            "were below 1.0 the oracle would fail for a reason having nothing to do with Lean, and "
            "finding that out on node1 after a REPL pass would be the expensive way. The "
            "comparison is the CANONICAL text, not the source, because one premise gets one slot "
            "serving every occurrence and mathlib writes the same premise two ways in one proof",
            r["frac"] >= want))

    nv = detail.get("naive")
    if nv is not None:
        want = int(gate["naive_estimator_in_passk_rows"])
        ok = (nv["n_naive_rows"] <= want and nv["call_site_raises"]
              and nv["naive_returns_object"] and nv["store_refuses"]
              and not nv["store_accepted_a_naive_row"])
        rows.append(row(
            "eval.naive_estimator_in_passk_rows", nv["n_naive_rows"], want, "<=",
            f"all three enforcement points exercised{on}: `pass_at_k` raises at n <= k "
            f"({nv['call_site_raises']}), `pass_at_k_naive` returns a NaiveEstimate rather than a "
            f"float ({nv['naive_returns_object']}), and a real `MetricStore` refuses "
            f"estimator={'naive'!r} on a pass@k row ({nv['store_refuses']}; accepted="
            f"{nv['store_accepted_a_naive_row']}). Three points for one rule, deliberately, because "
            "this is the number that gets quoted out of context — and the store is the layer a "
            "campaign actually writes through, so it is measured against a store rather than read "
            f"off the source. Rows counted in {nv['store_path'] or 'no store yet'}",
            ok))

    a = detail.get("arms")
    if a is not None:
        fw = a["floor_wiring"]
        ok = (bool(a["complete"]) and a["passk_rows"] == a["passk_rows_with_estimator"]
              and a["n_rows"] == a["rows_with_protocol"] and fw["frac"] >= 1.0)
        from scmd.eval.ablations import ARMS

        rows.append(row(
            "eval.ablation_arms_complete", a["n_arms"], len(ARMS), "==",
            f"§9's five arms — {', '.join(a['arms'])} — each traversing assemble -> sample -> "
            f"render -> verify -> record at protocol {a['protocol']!r} with n={a['n']}{on}, from a "
            f"MINTED tiny checkpoint (step {a['ckpt_step']}) round-tripped through "
            "`scmd.train.ckpt`, because `ckpt_tiny` does not exist yet and blocking on it would "
            "stop the criterion being checked at all. The verifier is a stub deciding §3's "
            "admissibility rule over the pointer ids, so no pass@k figure from this probe is "
            f"emitted as a row. All {a['n_rows']} emitted rows carry their protocol "
            f"({a['rows_with_protocol']}) and all {a['passk_rows']} pass@k rows carry the Codex "
            f"estimator ({a['passk_rows_with_estimator']}); `deps_removed` was reached only through "
            f"an explicit acknowledgement. {a['n_distinct_conditions']} distinct DATA conditions "
            f"over the five arms ({a['signature_of']}) — `gold_only` is the identity at this layer "
            "by construction (distractors arrive at assembly, which this probe does not run), so "
            "four is the expected count and five would mean something else moved. R1's floor is "
            f"checked on the WIRING here: {fw['n_inadmissible']}/{fw['n_eligible']} gold proofs "
            "rendered through the pointer path are inadmissible against an emptied BASE. A "
            "random-init model's own candidates cannot test that — they name nothing — so the "
            "arm's own rejection rate is not the evidence and is not quoted",
            ok))

    f = detail.get("floor")
    if f is not None:
        rows.append(row(
            "eval.deps_removed_stage1_frac", round(f["frac"], 4), "—", "report-only",
            f"{f['n_inadmissible']}/{f['n_eligible']} gold proofs are refused by `verify.py` STAGE "
            f"1 against an emptied BASE{on} ({f['n_no_deps']} of {f['n']} targets cite nothing and "
            "cannot test R1 at all — 25.8% of mathlib, so not a corner). REPORT-ONLY, and the "
            "reason is the finding: the exit criterion is `admissible = False` on EVERY candidate, "
            "and stage 1 rejects only on names that resolved UNAMBIGUOUSLY — it may fail to reject, "
            "never wrongly reject, and defers the rest to the elaborator. So the gated form of this "
            f"criterion is a stage-2 claim. The {len(f['offenders'])} that survive stage 1 are "
            f"named: {', '.join(f['offenders'][:6])}"
            f"{' …' if len(f['offenders']) > 6 else ''}. Measured against {f['universe']}; the "
            "figure and the residue are identical against the real 488,820-name table, which is "
            "what makes it a property of stage 1 rather than of the table"))

    return rows


def s15_detail_keys_for(protocol_n: int = PASSK_N, ks: Sequence[int] = PASSK_KS) -> dict[str, Any]:
    """§9's pinned campaign shape, echoed into the pass's detail so a report states it once."""
    return {"passk_n": int(protocol_n), "passk_ks": [int(k) for k in ks]}
