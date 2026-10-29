"""WP-S1 (the measurement contract): `v5e-score` reads the contract WHERE THE STANZA DECLARES IT.

On `test_v6_gates_draft.py`'s synthetic one-seed campaign (every gen-1 arm on the mathlib slice; its
records carry no ids, so non-termination is the labelled proxy and pointer metrics read n/a), scored
against the draft stanza with `measurement_contract = "s1/1"` added (and, where said, a
`decision_stratum` and `cluster_slices`), plus a strata sidecar written for its 40 targets:

  * the contract's rows appear — M1 (pass@32 and non-gold by length x novelty, the 8+ shadow primary
    per arm), M2 (n/a without a companion, read with one), M3, M4, M6 (n/a and FAILING without the
    refreshed floor, read with one) and, on a cluster slice, the module-cluster bootstrap;
  * the decision rows, `per_target.jsonl` and every other row are exactly what the stanza without the
    contract scores (`decision_stratum = "all"` is the identity), and `per_target_contract.jsonl`
    appears beside `per_target.jsonl` only with the contract;
  * switching to `decision_stratum = "8+"` moves ONLY the decision rows, and under "8+" a missing
    strata sidecar leaves every arm UNREAD;
  * the provenance row hashes the contract's inputs only when the contract is declared.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import test_v6_gates_draft as GD  # noqa: E402
from scmd.eval import strata as ST  # noqa: E402
from scmd.lean.v5e_verify import proof_sha  # noqa: E402

pytestmark = pytest.mark.cpu_int

DECISION = ("_paired_gain.", "_single_gain.", "_single_ci95.", "_single_p.", "_single_p_holm.",
            "_single_verdict.")
CONTRACT = ("_m1_", "_m2_", "_m3_", "_m4_", "_m6_", "_cluster_gain.")


def _gold_len(i: int) -> int:
    return (5, 10, 20, 30)[i // 10]


def write_strata(camp: Path, names, sha, *, slice_key="mathlib", missing=False):
    if missing:
        return
    tg = {t: {"row": i, "c": 9000 + i, "module": f"M{i % 3}", "gold_len": _gold_len(i),
              "bucket": ST.bucket_of(_gold_len(i)), "nbase": _gold_len(i),
              "twin": {"D0": i % 2 == 0, "NEAR1": i % 3 != 1}, "twin_class": {"D0": 1, "NEAR1": 1},
              "gold_citations": [1, 2]} for i, t in enumerate(names)}
    doc = {"format": ST.FORMAT, "slice": slice_key, "names_sha256": sha, "n_targets": len(names),
           "view_id": GD.TEXT_VIEW, "tokenizer_id": "t" * 64, "vocab_size": 2560, "order": list(names),
           "targets": tg, "buckets": [list(b) for b in ST.BUCKETS], "twin_defs": ST.TWIN_RULE,
           "train_rule": ST.TRAIN_RULE, "n_train": 99}
    p = ST.strata_path(camp, slice_key)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(doc))


def set_stanza(argv, *, contract: bool, stratum: str | None = None, cluster: str | None = None):
    """Edit BOTH stanzas of the campaign's gates copy (the draft, which declares the contract since
    WP-S1's C9): drop the contract's three keys (`contract=False`: the stanza as it was before), or set
    `decision_stratum` / `cluster_slices`."""
    g = Path(argv[argv.index("--gates") + 1])
    text = g.read_text(encoding="utf-8")
    keys = ("measurement_contract", "decision_stratum", "cluster_slices")
    for k in keys:
        assert len(re.findall(rf"(?m)^{k} = ", text)) == 2, k
    if not contract:
        text = re.sub(r"(?m)^(measurement_contract|decision_stratum|cluster_slices) = .*\n", "", text)
    if stratum is not None:
        text = re.sub(r'(?m)^decision_stratum = .*$', f'decision_stratum = "{stratum}"', text)
    if cluster is not None:
        text = re.sub(r'(?m)^cluster_slices = .*$', f"cluster_slices = {cluster}", text)
    g.write_text(text, encoding="utf-8")


def a4_flat_on_short(argv, names):
    """Make a4 tie a0 on the 1-7 bucket (t000..t009): its accepted draws there drop to a0's one, so its
    gain differs between the complement and the 8+ targets."""
    camp = Path(argv[argv.index("--campaign") + 1])
    ep = GD._checkpoint_record("a4", "1x")["epochs_completed"]
    flip = {proof_sha(f":= a4 None {ep} {t} {j}") for t in names[:10] for j in (1, 2, 3)}
    vf = camp / "verdicts" / "all.jsonl"
    out = []
    for line in vf.read_text().splitlines():
        r = json.loads(line)
        if r["proof_sha"] in flip and r["verdict"] == "accepted":
            r["verdict"] = "rejected"
        out.append(json.dumps(r))
    vf.write_text("\n".join(out) + "\n")


def campaign(tmp_path, *, contract=True, stratum=None, strata=True, cluster=None):
    """The draft's synthetic campaign WITHOUT its default contract inputs (each test writes its own),
    the strata written here (three modules), and a4 tied to a0 on the 1-7 bucket."""
    argv, names = GD._draft_campaign(tmp_path, contract=False)
    camp = Path(argv[argv.index("--campaign") + 1])
    from scmd.eval import v5e_population as P
    write_strata(camp, names, P.names_sha(names), missing=not strata)
    a4_flat_on_short(argv, names)
    set_stanza(argv, contract=contract, stratum=stratum, cluster=cluster)
    return argv, names, camp


def _score(argv, out):
    rc, rows = GD._score(argv, out)
    return rc, rows


def _strip(rows, root, *, drop=()):
    """Every row but the dropped ones and the input hashes, the campaign root written `<root>`."""
    def norm(x):
        return json.loads(json.dumps(x).replace(str(root), "<root>"))
    return {k: norm((r["measured"], r["source"], r["verdict"])) for k, r in rows.items()
            if not any(d in k for d in drop) and k != "eval.s50_input_sha256"}


def test_the_contract_rows_appear_and_nothing_else_moves(tmp_path):
    argv0, _, _ = campaign(tmp_path / "off", contract=False)
    rc0, rows0 = _score(argv0, tmp_path / "off" / "o")
    argv1, names, camp = campaign(tmp_path / "on")
    rc1, rows1 = _score(argv1, tmp_path / "on" / "o")
    new = set(rows1) - set(rows0)
    assert not set(rows0) - set(rows1)
    assert all(any(c in k for c in CONTRACT) for k in new), sorted(new)
    for k in ("eval.s50_m1_pass32.mathlib", "eval.s50_m1_nongold.mathlib", "eval.s50_m4_diag.mathlib",
              "eval.s50_m2_second_sampler", "eval.s50_m3_distinct_init", "eval.s50_m6_floor_refreshed.mathlib",
              "eval.s50_m6_pass32_refreshed.mathlib", *(f"eval.s50_m1_gain_8plus.{a}" for a in
                                                       ("a1", "a2", "a4", "a5", "a6", "a8"))):
        assert k in rows1, k
    assert "eval.s50_m3_runlevel.a4" not in rows1               # one seed: the run-level rule is inert
    # every row both runs emit is identical, the decision's included ("all" is the identity)
    assert _strip(rows0, tmp_path / "off") == _strip({k: rows1[k] for k in rows0}, tmp_path / "on")
    assert (tmp_path / "off" / "o" / "per_target.jsonl").read_bytes() == \
        (tmp_path / "on" / "o" / "per_target.jsonl").read_bytes()
    assert not (tmp_path / "off" / "o" / "per_target_contract.jsonl").exists()
    pc = [json.loads(x) for x in (tmp_path / "on" / "o" / "per_target_contract.jsonl").read_text().splitlines()]
    assert [r["target"] for r in pc] == names and pc[12]["strata"]["bucket"] == "8-15"
    e = GD._checkpoint_record("a4", "1x")["epochs_completed"]
    col = pc[12][f"a1.seed1.e{e}"]
    assert col["n"] == 40 and col["c"] == 1 and col["c_nongold"] == 1
    # a4 is the TREE arm: its gold is the tree control's prints, absent here, so non-gold is n/a
    assert pc[12][f"a4.seed1.e{e}"]["c_nongold"] is None
    # M1: a4's 8+ gain over a0 is positive, its 1-7 gain is 0 (tied there by construction)
    m1 = rows1["eval.s50_m1_pass32.mathlib"]["measured"]["seed1"]["cells"]
    assert m1["1-7"]["gain_vs_a0"]["a4"]["mean"] == 0.0 and m1["8+"]["gain_vs_a0"]["a4"]["mean"] > 0.0
    assert m1["8+|D0:non"]["n_targets"] == 15 and m1[">=24|NEAR1:twin"]["n_targets"] == 7
    g8 = rows1["eval.s50_m1_gain_8plus.a4"]["measured"]
    assert g8["n_targets"] == 30 and g8["family_size"] == 6 and g8["p_holm"] >= g8["p"]
    # M4 off a job without ids: the labelled proxy, pointer metrics n/a — disclosed, never skipped
    m4 = rows1["eval.s50_m4_diag.mathlib"]["measured"]["seed1"]
    assert m4["a0"]["nonterm_mode"] == "proxy_nreal>=496" and m4["a0"]["by_length"]["8+"]["eos_rate"].startswith("n/a")
    assert m4["a0"]["by_length"]["8+"]["ptr_recall"].startswith("n/a")
    # M2 without aux/c1, M6 without a refreshed floor: n/a (M6 fails: its input is missing)
    assert rows1["eval.s50_m2_second_sampler"]["measured"].startswith("n/a")
    assert rows1["eval.s50_m6_floor_refreshed.mathlib"]["verdict"] == "fail"
    assert rows1["eval.s50_m3_distinct_init"]["measured"]["vacuous"] is True
    assert rc0 == 0 and rc1 == 1


def test_m2_and_m6_are_read_when_their_inputs_exist(tmp_path):
    argv, names, camp = campaign(tmp_path)
    # the refreshed floor reaches t004 and t005 (t000..t003 are the default floor's)
    from scmd.eval import v5e_population as P
    rf = camp / "floor" / "mathlib" / "refresh"
    rf.mkdir(parents=True)
    (rf / "floor.json").write_text(json.dumps({"reachable": [names[3], names[4], names[5]], "battery": ["by grind"],
                                               "per_tactic": {"by grind": 3}, "population_sha": P.names_sha(names),
                                               "n_unverified": 0, "battery_name": "refresh"}))
    # the C1 companion, as the queue draws it: a0's and a4's checkpoints under C1 into aux/c1/draws/, its
    # OWN texts verified into aux/c1/verdicts/ (never the main verdicts/): a0 solves 2 of 40, a4 6
    from scmd.eval.passk import pass_at_k
    solved = {"a0": 2, "a4": 6}
    for arm, k in solved.items():
        src = next((camp / "draws" / arm / "seed1").glob("epoch*[0-9]"))
        dst = camp / "aux" / "c1" / "draws" / arm / "seed1" / src.name
        dst.mkdir(parents=True)
        man = json.loads((src / "manifest.json").read_text())
        man["sampler"] = {"class": "ConfidenceSampler", "steps": 32, "temperature": 0.7,
                          "schedule_domain": "eligible"}
        (dst / "manifest.json").write_text(json.dumps(man))
        rows_, vs = [], []
        for t in names:
            for j in range(40):
                txt = f":= c1 {arm} {t} {j}"
                rows_.append({"target": t, "draw": j, "text": txt, "proof_sha": proof_sha(txt),
                              "decode_error": None, "base": "c1base0000000000"})
                vs.append({"target": t, "proof_sha": proof_sha(txt), "base": "c1base0000000000",
                           "verdict": "accepted" if j < k else "rejected"})
        (dst / "draws.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows_))
        vd = camp / "aux" / "c1" / "verdicts" / arm / "seed1" / src.name
        vd.mkdir(parents=True)
        (vd / "mathlib.jsonl").write_text("".join(json.dumps(v) + "\n" for v in vs))
    rc, rows = _score(argv, tmp_path / "o")
    m6 = rows["eval.s50_m6_floor_refreshed.mathlib"]["measured"]
    assert (m6["default"], m6["refreshed"], m6["union"], m6["only_refreshed"]) == (4, 3, 6, 2)
    p6 = rows["eval.s50_m6_pass32_refreshed.mathlib"]["measured"]
    assert p6["n_targets"] == 34 and p6["by_arm"]["a4.seed1"]["gain_vs_a0"]["n_targets"] == 34
    m2 = rows["eval.s50_m2_second_sampler"]["measured"]
    assert len(m2["sampler"]) == 1 and "eligible" in m2["sampler"][0]
    assert set(m2["by_arm"]) == {"a0.seed1", "a4.seed1"}
    assert m2["by_arm"]["a4.seed1"]["pass32"] == pytest.approx(round(pass_at_k(40, 6, 32), 6))
    assert m2["by_arm"]["a0.seed1"]["pass32"] == pytest.approx(round(pass_at_k(40, 2, 32), 6))
    assert m2["by_arm"]["a4.seed1"]["gain_vs_a0"]["mean"] > 0
    assert m2["by_arm"]["a4.seed1"]["sign_agrees_with_primary"] is True
    prov = rows["eval.s50_input_sha256"]["measured"]["files"]
    assert any(p.startswith("aux/c1/draws/") for p in prov) and any(p.startswith("aux/c1/verdicts/") for p in prov)
    assert any(p.endswith("refresh/floor.json") for p in prov)
    assert any(p.startswith("strata/") for p in prov)


def test_the_cluster_bootstrap_is_emitted_on_a_cluster_slice(tmp_path):
    argv, names, _ = campaign(tmp_path, cluster='["mathlib"]')
    rc, rows = _score(argv, tmp_path / "o")
    cg = rows["eval.s50_cluster_gain.mathlib"]["measured"]
    assert cg["a4"]["n_clusters"] == 3 and cg["a4"]["n_targets"] == 36
    argv2, _, _ = campaign(tmp_path / "b")
    _rc, rows2 = _score(argv2, tmp_path / "b" / "o")
    assert "eval.s50_cluster_gain.mathlib" not in rows2       # mathlib is not one of the draft's cluster slices


def test_switching_to_8plus_moves_only_the_decision_rows(tmp_path):
    argv_a, _, _ = campaign(tmp_path / "all", stratum="all")
    _rc, ra = _score(argv_a, tmp_path / "all" / "o")
    argv_b, _, _ = campaign(tmp_path / "8p", stratum="8+")
    _rc, rb = _score(argv_b, tmp_path / "8p" / "o")
    assert set(ra) == set(rb)
    sa, sb = _strip(ra, tmp_path / "all"), _strip(rb, tmp_path / "8p")
    assert {k: v for k, v in sa.items() if not any(d in k for d in DECISION)} == \
        {k: v for k, v in sb.items() if not any(d in k for d in DECISION)}
    moved = sorted(k for k in sa if sa[k] != sb[k])
    assert moved and all(any(d in k for d in DECISION) for k in moved), moved
    assert rb["eval.s50_single_gain.a4"]["measured"] > ra["eval.s50_single_gain.a4"]["measured"]
    assert "30 8+-token complement targets" in rb["eval.s50_single_gain.a4"]["source"]
    assert rb["eval.s50_single_gain.a4"]["measured"] == pytest.approx(
        rb["eval.s50_m1_gain_8plus.a4"]["measured"]["mean"], abs=1e-6)


def test_under_8plus_a_missing_strata_sidecar_leaves_every_arm_unread(tmp_path):
    argv, _, _ = campaign(tmp_path / "x", stratum="8+", strata=False)
    rc, rows = _score(argv, tmp_path / "x" / "o")
    for a in ("a1", "a2", "a4", "a5", "a6", "a8"):
        r = rows[f"eval.s50_single_verdict.{a}"]
        assert r["measured"] == "undecided" and "UNREAD" in r["source"], (a, r)
    assert "eval.s50_single_gain.a4" not in rows and rc == 1
    assert rows["eval.s50_m1_pass32.mathlib"]["measured"].startswith("n/a: no strata")
    # under "all" the same missing sidecar fails the contract rows and leaves the decision as it was
    argv2, _, _ = campaign(tmp_path / "y", stratum="all", strata=False)
    _rc, rows2 = _score(argv2, tmp_path / "y" / "o")
    assert rows2["eval.s50_single_verdict.a4"]["measured"] == "better"
    assert rows2["eval.s50_m1_pass32.mathlib"]["verdict"] == "fail"


def test_provenance_hashes_the_contracts_inputs_only_when_it_is_declared(tmp_path):
    argv0, _, _ = campaign(tmp_path / "off", contract=False)
    _rc, rows0 = _score(argv0, tmp_path / "off" / "o")
    argv1, _, _ = campaign(tmp_path / "on")
    _rc, rows1 = _score(argv1, tmp_path / "on" / "o")
    f0 = [p.replace(str(tmp_path / "off"), "<root>") for p in rows0["eval.s50_input_sha256"]["measured"]["files"]]
    f1 = [p.replace(str(tmp_path / "on"), "<root>") for p in rows1["eval.s50_input_sha256"]["measured"]["files"]]
    assert not any(p.startswith("strata/") for p in f0) and any(p.startswith("strata/") for p in f1)
    assert set(f0) <= set(f1)


def test_with_no_headline_job_every_contract_row_says_so(tmp_path):
    """Found by WP-S1's v6b dry run (a micro trunk checkpoint, short of the stanza's epochs): with no
    headline job the contract rows are n/a — M3 read `distinct: True` over an empty set and M6 an empty
    `by_arm` mapping, both looking like results."""
    argv, names = GD._draft_campaign(tmp_path, reads=("mid",))
    rc, rows = _score(argv, tmp_path / "o")
    assert rows["eval.s50_runs_complete"]["measured"] == 0
    for k in ("eval.s50_m1_pass32.mathlib", "eval.s50_m1_nongold.mathlib", "eval.s50_m4_diag.mathlib",
              "eval.s50_m3_distinct_init", "eval.s50_m1_gain_8plus.a4"):
        assert str(rows[k]["measured"]).startswith("n/a: no headline job"), (k, rows[k]["measured"])
    assert rows["eval.s50_m6_pass32_refreshed.mathlib"]["measured"]["by_arm"].startswith("n/a: no headline job")
