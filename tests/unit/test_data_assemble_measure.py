"""The `measure` tier for S8: the golden batch re-assembled, and the pass's figures re-derived.

`tests/fixtures/batch_golden.npz` is the artifact S8 asks to be committed, and its value is that
every property of the assembler is a property of an ARRAY. A golden file catches a change; the
arithmetic tests in `test_data_assemble.py` say whether the change was right. Neither replaces the
other, and a golden file nobody rebuilds is a file that pins the bug it was generated with — so the
test here REBUILDS it from the shard rather than comparing it to itself.

Same construction as `test_data_measure.py`, and for the same reason: `--measurements` reads a JSON
a CLI command wrote, so on its own a gate proves that a file exists with the right numbers in it.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from pathlib import Path

import pytest

from scmd.data.cli import measure_dir, premise_universe
from scmd.data.dataset import GOLDEN_EPOCH, GOLDEN_INDICES, GOLDEN_SEED, golden_batch
from scmd.data.distractors import PremisePools
from scmd.data.premise import SOURCE, premise_rest
from scmd.data.shard import ShardReader
from scmd.lean.corpus import ARTIFACT_DIRS

pytestmark = pytest.mark.measure

REPO = Path(__file__).resolve().parents[2]
GOLDEN = REPO / "tests" / "fixtures" / "batch_golden.npz"

#: The ledger states that mean "this row is red, and the ledger knows it". `open-*` is the ordinary
#: one. `superseded-*` is the state `CLAUDE.md` defines as *"not closed (nothing was repaired) and
#: not dropped"* — which is exactly what a withdrawn construction's still-failing rows are in, and
#: `nearmiss.per_example` 1.776 is one of them on every host that ran S7. A `closed-*` or
#: `fix-landed-*` entry is NOT a recording of a live red row: if the row still fails, the ledger and
#: the artifact disagree, and that disagreement is the finding rather than the exemption.
RECORDED_STATES: tuple[str, ...] = ("open", "superseded")


def unnamed_failing_rows(stages: Sequence[str], rows: Iterable[dict]) -> list[str]:
    """WR-46's rule as a function: which failing rows no live gap entry names. Empty is compliant.

    Extracted so the per-artifact test below and the cross-artifact walk in
    `test_measure_ledger_coverage.py` (WR-56) enforce ONE rule rather than two copies that drift.

    `stages` is a sequence because a single artifact can be judged by more than one gate block —
    S8 and S8b both write `assemble_v1`, S6 and S8b both merge `f2_v1` — and a row named by either
    ledger is a row that is recorded. Matching is on the SHORT key (`k_freq_maxdev` for
    `assemble.k_freq_maxdev`) because a ledger naming only the gate key is what `b84b740` fixed the
    day it landed.
    """
    import json

    failing = [m["key"] for m in rows if m.get("verdict") == "fail"]
    if not failing:
        return []
    ledgers = [REPO / "reports" / "gaps" / f"{s}.json" for s in stages]
    live = [p for p in ledgers if p.is_file()]
    if not live:
        return [f"{'/'.join(stages)} has {len(failing)} failing row(s) "
                f"({', '.join(failing)}) and no gap ledger at all"]
    prose = " ".join(
        f"{e.get('summary', '')} {e.get('fix', '')}"
        for p in live for e in json.loads(p.read_text(encoding="utf-8"))
        if str(e.get("state", "")).startswith(RECORDED_STATES))
    return [f"{key} fails on this host's {'/'.join(stages)} artifact and no live entry in "
            f"{', '.join('reports/gaps/' + p.name for p in live)} names it. "
            "Record the gap or repair the row."
            for key in failing if key.split(".", 1)[-1] not in prose]


@pytest.fixture(scope="module")
def built(host_cfg, artifact_sha):
    """The shard, the pools and the slot tokens — everything `golden_batch` needs, rebuilt."""
    import json

    from scmd.data.dataset import build_slot_tokens
    from scmd.tok.corpus import load_deps
    from scmd.tok.pure import PureTokenizer

    corpus = Path(host_cfg.corpus_root)
    records = corpus / ARTIFACT_DIRS["extract"] / "records.jsonl"
    deps = corpus / ARTIFACT_DIRS["deps"] / "deps.jsonl"
    shard = measure_dir("shards", host_cfg.data_root)
    for p in (records, deps, shard / "manifest.json"):
        if not p.is_file():
            pytest.fail(f"the `measure` tier needs {p}. A missing artifact for a SELECTED tier is "
                        "a session error, not a skip.")
    artifact_sha(shard / "manifest.json")  # records/deps are attested by `corpus_paths`'s hashes

    types, _ = premise_universe(records, deps)
    text = {n: premise_rest(n, pp, style=SOURCE, stmt_source=src)
            for n, (pp, src) in types.items()}
    from scmd.data.cli import _modules_of
    tok = PureTokenizer.from_artifact("ms16k")
    reader = ShardReader(shard)
    # THE POOLS MUST BE THE PASS'S POOLS, and this line is why the test is worth having. It built
    # them the pre-GAP-M2-012 way — `module_of` keyed by the premise universe alone — while
    # `cmd_assemble` had moved to keying it by universe AND targets with `drawable` confining the
    # draw. Same shard, same seed, different sibling pool for the 108,165 targets no theorem cites,
    # so the rebuild diverged from the committed fixture and the golden batch went red. A golden
    # file is only evidence while the thing rebuilding it is the thing that built it.
    pools = PremisePools.build(_modules_of(records, set(text) | set(reader.decls)),
                               drawable=set(text))

    hard_path = measure_dir("assemble", host_cfg.data_root) / "hard_negatives.json"
    hard = {}
    if hard_path.is_file():
        hard = json.loads(hard_path.read_text(encoding="utf-8")).get("lists", {})
    from scmd.data.cli import _name_pool
    return (reader, pools, build_slot_tokens(text, tok), load_deps(deps), hard,
            _name_pool(host_cfg, tok)[0])


def test_the_committed_golden_batch_rebuilds_from_the_shard(built):
    """A golden file nobody rebuilds pins the bug it was generated with.

    Every array must match element for element: the padded target and proof, the `V + slot` pointer
    labels after the shuffle, the premise slots in slot order, and the mask marking which of the
    `K_MAX` slots are real.
    """
    import numpy as np

    if not GOLDEN.is_file():
        pytest.fail(f"no {GOLDEN}. Run `make assemble` on this host — S8 commits it.")
    reader, pools, slot_tokens, deps_by_decl, hard, names = built
    fresh = golden_batch(reader, pools=pools, slot_tokens=slot_tokens,
                         deps_by_decl=deps_by_decl, hard_by_decl=hard, names=names)
    with np.load(GOLDEN, allow_pickle=True) as z:
        for key in ("target", "target_mask", "proof", "proof_mask", "premise", "premise_len",
                    "premise_mask", "k"):
            assert np.array_equal(z[key], fresh[key]), key
        assert list(z["decls"]) == list(fresh["decls"])


def test_the_golden_coordinates_are_pinned_and_not_a_default(built):
    """The artifact's whole value is that regenerating it is not a choice.

    Epoch 7 rather than 0 because epoch 0 is the curriculum's START, and a golden batch taken at an
    endpoint pins the one point every off-by-one in `epoch_progress` agrees on. The coordinate did
    NOT move when the fourth tier was withdrawn at S8b, deliberately: moving a pinned coordinate to
    match a change is what pinning it was meant to prevent.
    """
    assert (GOLDEN_SEED, GOLDEN_EPOCH) == (0, 7)
    assert len(GOLDEN_INDICES) == len(set(GOLDEN_INDICES)) == 8


def _assemble_stage(host_cfg) -> str:
    """Which gate block produced the artifact on disk. S8 for anything written before S8b.

    S8 and S8b run the same pass over two different corpora into the SAME directory, so the file
    has to say which block judged it. Before S8b there was only one, hence the default — an
    artifact with no `stage` key predates the ambiguity and is S8's by construction.
    """
    import json

    p = measure_dir("assemble", host_cfg.data_root) / "SUMMARY.json"
    if not p.is_file():
        pytest.fail(f"no {p}. Run `make assemble` (S8) or `make s8b-measure` (S8b) on this host.")
    return str(json.loads(p.read_text(encoding="utf-8"))["detail"].get("stage") or "S8")


def test_the_committed_measurements_are_judged_by_the_block_that_produced_them(host_cfg, gates):
    """The passing rows must really pass — against their OWN stage's bounds, not S8's.

    This assertion used to name `gates["S8"]` unconditionally, which was right while one pass wrote
    this directory. S8b's run over corpus_v2 then landed here and was judged by corpus_v1's block:
    `k_freq_maxdev` 0.012705 against `[S8]`'s 0.0041 read as a broken assembler when it is a
    corpus property that `[S8b]` gates in its own block and GAP-M2-011 records.
    """
    import json

    stage = _assemble_stage(host_cfg)
    p = measure_dir("assemble", host_cfg.data_root) / "measurements.json"
    ms = {m["key"]: m for m in json.loads(p.read_text(encoding="utf-8"))}
    th = gates[stage]["thresholds"]
    checks = {
        "assemble.slot_chi2": lambda v: v <= float(th["slot_chi2_max"]),
        "assemble.k_freq_maxdev": lambda v: v <= float(th["k_freq_maxdev"]),
        "assemble.dataloader_ex_per_s": lambda v: v >= float(th["dataloader_ex_per_s_min"]),
        "assemble.epoch37_pure": lambda v: v is True,
    }
    for key, ok in checks.items():
        if ms[key]["verdict"] == "pass":
            assert ok(ms[key]["measured"]), (stage, key, ms[key]["measured"])


def test_a_failing_row_is_named_by_an_open_gap_in_that_stages_ledger(host_cfg):
    """WR-46, made structural: a gate that fires and is recorded nowhere is the failure the
    `xfail`+GAP-id rule exists to prevent.

    S8b measured two failing rows on corpus_v2 and the ledger recorded one of them; the other —
    `assemble.tier_mix_maxdev`, the sibling pool short by 0.0562 — sat in no ledger, plan document
    or brief until an audit found it. A red row is allowed, and committing one is the discipline
    S7 established. Leaving it unnamed is not.

    This runs where the assemble pass runs, which is why it survives WR-56's generalisation: the
    walk in `test_measure_ledger_coverage.py` reads whatever is on disk, and this reads the artifact
    the pass beside it just wrote.
    """
    import json

    stage = _assemble_stage(host_cfg)
    p = measure_dir("assemble", host_cfg.data_root) / "measurements.json"
    unnamed = unnamed_failing_rows([stage], json.loads(p.read_text(encoding="utf-8")))
    assert not unnamed, "\n  ".join(unnamed)


def test_the_drawn_arity_is_uniform_even_where_the_realised_one_is_not(host_cfg):
    """The distinction WR-27's lesson demands: `k_freq_maxdev` measures what the model SEES, and
    §3's sufficiency guarantee raises K for examples whose gold set does not fit the draw. The
    sampler is measured by `k_drawn_maxdev`, and only that one would move if `random.choice` or the
    seed derivation were biased."""
    import json

    p = measure_dir("assemble", host_cfg.data_root) / "SUMMARY.json"
    if not p.is_file():
        pytest.fail(f"no {p}. Run `make assemble` on this host.")
    h = json.loads(p.read_text(encoding="utf-8"))["detail"]["hist"]["1.0"]
    assert h["k_drawn_maxdev"] <= h["k_freq_maxdev"], (h["k_drawn_maxdev"], h["k_freq_maxdev"])
    assert h["n_k_raised"] > 0, "no example needed its K raised — check the corpus, not the sampler"
    assert sum(h["k_drawn_freq"].values()) == sum(h["k_freq"].values())
