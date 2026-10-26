"""WP-S1 (the measurement contract, M1/M4): `scmd.eval.strata` and `v5e-strata`, on hand-built views.

  * the BASE-SYMBOL table re-derives VER-TWIN's rule from a cst2k-shaped tokenizer: a base id is
    itself, a merge is its view's characters as base ids with the name-position marker skipped, and
    layout / space / glue symbols are dropped;
  * first-occurrence hole labels, the target's own constant as SELF;
  * D0 is proof shape up to constant RENAMING (relabel invariance) and NEAR1 is NOLAYOUT up to ONE
    deleted symbol per side (a layout-only difference, a merged spelling, one inserted symbol and one
    substituted symbol are NEAR1 twins; two edits and a row longer than 200 symbols are not);
  * the ROLLING deletion hashes equal the direct hash of every variant, and the hash index's NEAR1 twin
    status equals the brute-force tuple definition;
  * gold length is the stored proof's length (one id per hole), bucketed 1-7 / 8-15 / 16-23 / >=24;
    gold citations are the proof holes minus the target;
  * refusals, each named: a population drawn on another view, a key the view lacks, a target trained
    on in every split, a target outside its module-held-out slice's modules, a merge character the
    alphabet lacks, holes that do not match the stream, and a second write of a strata file; the CLI
    refuses a missing view (an ERROR, never a skip).
"""
from __future__ import annotations

import json
import random
from pathlib import Path
from types import SimpleNamespace

import pytest

from scmd.data.view.shard2 import HOLE_ID as H
from scmd.data.view.shard2 import ExampleRec, Shard2, ShardWriter, UniverseRec
from scmd.eval import strata as ST
from scmd.eval import v5e_population as P
from scmd.eval.v5e_draw import DrawError
from scmd.tok.cst.encode import NAME_CHAR, Alphabet

pytestmark = pytest.mark.cpu_int

VID = "f" * 64
DB = "d" * 64
#: a cst2k-shaped alphabet: 8 specials, then ⟨self⟩, space, glue, a layout row, syntax, a local, a
#: numeral; NBASE = 21
KEYS = ["<pad>", "<mask>", "<2>", "<3>", "<4>", "<5>", "<eos>", "<unk>", "⟨self⟩", "_", "g", "l1",
        "sby", "ssimp", "s[", "s]", "s,", "xh₀", "n1", "srw", "sexact"]
BY, SP, GL, LAY, SBY, SIMP, LB, RB, COMMA, LOC, N1, RW, EXACT = 12, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20


class Tok:
    """A cst2k-shaped tokenizer: `alphabet`, `token_view` (base chars, then three merges) and an id."""

    tokenizer_id = "7" * 64

    def __init__(self, extra: tuple[str, ...] = ()):
        self.alphabet = Alphabet(list(KEYS), 8)
        ch = self.alphabet.char
        self.token_view = list(ch) + [
            ch[SIMP] + ch[SP] + ch[LB],            # 21: "simp ["       -> simp [
            ch[LB] + NAME_CHAR + ch[RB],           # 22: "[P]"          -> [ ]  (filler follows)
            ch[SBY] + ch[SP] + ch[EXACT] + ch[SP] + NAME_CHAR,   # 23: "by exact P" -> by exact
            *extra]


SIMP_M, TPL, BYEX = 21, 22, 23
#: the train row every twin case is read against: `by simp [h0, h1]`
A = [SBY, SP, SIMP, SP, LB, H, COMMA, H, RB]


def _row(const, proof, holes, side):
    return {"c": const, "proof": proof, "holes": holes, "side": side}


#: (name, const, proof, holes, side) — `side` "train" (every split) or "test" (file)
ROWS = [
    _row(100, A, [5, 6], "train"),
    _row(101, A, [7, 8], "test"),                                            # renamed: D0 + NEAR1
    _row(102, [SBY, LAY, SIMP, SP, LB, H, COMMA, H, RB], [7, 8], "test"),     # layout only: NEAR1
    _row(103, [SBY, SP, SIMP, SP, LB, H, COMMA, H, COMMA, RB], [7, 8], "test"),  # one insertion: NEAR1
    _row(104, [SBY, SP, SIMP, SP, LB, H, N1, H, RB], [7, 8], "test"),        # one substitution: NEAR1
    _row(105, [SBY, SP, RW, SP, LB, H, N1, H, RB], [7, 8], "test"),          # two edits: neither
    _row(106, [SBY, SP, SIMP_M, H, COMMA, H, RB], [7, 8], "test"),           # merged spelling: NEAR1
    _row(107, A, [7, 7], "test"),                                            # h0, h0: NEAR1 only
    _row(110, [EXACT, H], [110], "train"),                                   # `exact SELF`
    _row(111, [EXACT, H], [111], "test"),                                    # D0 (SELF == SELF)
    _row(112, [EXACT, H], [5], "test"),                                      # SELF vs h0: NEAR1 only
    _row(120, [RW] * 201, [], "train"),                                      # 201 symbols
    _row(121, [RW] * 201, [], "test"),                                       # D0, but past NEAR1's 200
    _row(130, [EXACT, H, COMMA, H], [6, 130], "test"),                       # citations: {6}
]


def build_view(root: Path, rows=ROWS, *, modules=("M",), module_of=None, view_id=VID) -> Path:
    w = ShardWriter(root)
    for i, r in enumerate(rows):
        assert sum(1 for x in r["proof"] if x == H) == len(r["holes"])
        w.add(ExampleRec(const_id=r["c"], row=i, module=(module_of or {}).get(r["c"], 0), family=0,
                         alpha=bytes([i]) * 16, target=[SBY, H], target_holes=[1],
                         proof=r["proof"], proof_holes=r["holes"], w=[], spans=[0, len(r["proof"])],
                         d1=[], trefs=[]))
    uni = [UniverseRec(const_id=c, view=[H], view_holes=[c], role=0, family=0, ncomp=0, comp=0,
                       d1=[], trefs=[]) for c in range(1, 10)]
    consts = {c: {"name": f"C{c}", "module": modules[0], "uid": f"{c:032x}", "kind": "thm", "role": 0,
                  "package": "mathlib"} for c in [*range(1, 10), *(r["c"] for r in rows)]}
    for c, m in (module_of or {}).items():
        consts[c]["module"] = modules[m]
    w.finish(uni, consts, list(modules),
             {"view": {"view_id": view_id, "database_id": DB, "name": "t"},
              "tokenizer": {"name": "cst2k", "tokenizer_id": Tok.tokenizer_id, "vocab_size": 24,
                            "self_id": 8, "stage": "fitted", "artifact": None}, "stage": "encode"})
    side = {str(r["c"]): ({"file": "train", "novel_premises": "train"} if r["side"] == "train" else
                          {"file": "test", "novel_premises": "train"}) for r in rows}
    (root / "splits.json").write_text(json.dumps({"format": "scmd-view-splits/2",
                                                  "splits": ["file", "novel_premises"],
                                                  "assignment_by_id": side}), encoding="utf-8")
    return root


def entry(rows=ROWS, *, view_id=VID, only=None):
    names = sorted(f"C{r['c']}" for r in rows if r["side"] == "test" and (only is None or r["c"] in only))
    return {"names": names, "names_sha256": P.names_sha(names), "n": len(names), "view_id": view_id}


@pytest.fixture
def view(tmp_path):
    return Shard2(build_view(tmp_path / "v"))


def run(shard, pops=None, tok=None):
    splits = json.loads((shard.dir / "splits.json").read_text())
    return ST.compute(shard, tok or Tok(), splits, pops or {"test": entry()})


# ══ the base-symbol table ════════════════════════════════════════════════════════════════════════
def test_the_symbol_table_is_ver_twins_rule_re_derived_from_the_tokenizer():
    exp, info = ST.symbol_table(Tok(), 24)
    assert info["nbase"] == len(KEYS) == 21
    assert exp[SBY] == (SBY,) and exp[LOC] == (LOC,) and exp[N1] == (N1,) and exp[8] == (8,)
    assert exp[SP] == exp[GL] == exp[LAY] == ()                 # space, glue, layout dropped
    assert exp[0] == (0,)                                        # a special is kept
    assert exp[SIMP_M] == (SIMP, LB)                             # the merge's space dropped
    assert exp[TPL] == (LB, RB)                                  # the name position skipped
    assert exp[BYEX] == (SBY, EXACT)
    # a stand-in tokenizer (no alphabet / merge view): every id its own symbol, nothing dropped
    exp2, info2 = ST.symbol_table(SimpleNamespace(), 5)
    assert exp2 == [(0,), (1,), (2,), (3,), (4,)] and "stand-in" in info2["rule"]


def test_a_merge_character_the_alphabet_lacks_is_refused():
    with pytest.raises(ST.StrataError, match="alphabet does not have"):
        ST.symbol_table(Tok(extra=("\U000F0000",)), 25)


# ══ labels and hashes ════════════════════════════════════════════════════════════════════════════
def test_hole_labels_are_first_occurrence_ranks_and_the_target_is_self():
    row = [0, 0, 0, 0, 1, 1, 1]
    val = [9, 5, 9, 7, 3, 4, 3]
    selfv = [5, 5, 5, 5, 4, 4, 4]
    assert ST.hole_labels(row, val, selfv).tolist() == [0, -1, 0, 1, 0, -1, 0]


def test_the_rolling_deletion_keys_equal_the_direct_key_of_every_variant():
    rng = random.Random(7)
    seqs = [[rng.randrange(6) for _ in range(rng.randrange(1, 30))] for _ in range(60)]
    seqs += [[3], [1, 1, 1], list(range(200))]
    vals = [x for s in seqs for x in s]
    orig, dels = ST.deletion_keys(vals, [len(s) for s in seqs])
    j = 0
    for s, o in zip(seqs, orig.tolist()):
        assert o == ST.poly_key(s)
        for p in range(len(s)):
            assert int(dels[j]) == ST.poly_key(s[:p] + s[p + 1:]), (s, p)
            j += 1
    # distinct sequences, distinct keys (lengths are mixed in: [0] and [0, 0] differ)
    assert ST.poly_key([0]) != ST.poly_key([0, 0]) and ST.poly_key([1, 2]) != ST.poly_key([2, 1])


def test_the_hash_indexs_near1_twins_equal_the_brute_force_definition(tmp_path):
    """Random NOLAYOUT-sized proofs over a small alphabet (so near-matches are common): the view's
    NEAR1 twin status, through the rolling-hash index, equals `brute_near1` over the same rows."""
    rng = random.Random(11)
    rows = []
    for i in range(160):
        n = rng.randrange(1, 9)
        proof = [rng.choice([SBY, SIMP, LB, RB, COMMA, RW, EXACT, N1]) for _ in range(n)]
        rows.append(_row(1000 + i, proof, [], "train" if i % 3 else "test"))
    sh = Shard2(build_view(tmp_path / "v", rows))
    doc = run(sh, {"t": entry(rows)})["t"]
    exp, _ = ST.symbol_table(Tok(), 24)
    seq = {r["c"]: [s for x in r["proof"] for s in exp[x]] for r in rows}
    train = [seq[r["c"]] for r in rows if r["side"] == "train"]
    test = [r for r in rows if r["side"] == "test"]
    brute = ST.brute_near1([seq[r["c"]] for r in test], train)
    got = [doc["targets"][f"C{r['c']}"]["twin"]["NEAR1"] for r in test]
    assert got == brute and any(brute) and not all(brute)


# ══ the strata on a hand view ════════════════════════════════════════════════════════════════════
def test_d0_and_near1_on_the_hand_view(view):
    d = run(view)["test"]
    tw = {k: (t["twin"]["D0"], t["twin"]["NEAR1"]) for k, t in d["targets"].items()}
    assert tw == {"C101": (True, True), "C102": (False, True), "C103": (False, True),
                  "C104": (False, True), "C105": (False, False), "C106": (False, True),
                  "C107": (False, True), "C111": (True, True), "C112": (False, True),
                  "C121": (True, False), "C130": (False, False)}
    assert d["targets"]["C101"]["twin_class"] == {"D0": 1, "NEAR1": 1}
    assert d["n_train"] == 3 and d["counts"]["twins"] == {"D0": 3, "NEAR1": 8}
    assert d["order"] == sorted(d["targets"]) and d["names_sha256"] == entry()["names_sha256"]
    assert d["view_id"] == VID and d["tokenizer_id"] == Tok.tokenizer_id and d["format"] == ST.FORMAT
    assert d["vocab_size"] == 24          # the view's id space, which the contract reads pointers through


def test_gold_length_buckets_and_citations(view):
    d = run(view)["test"]["targets"]
    assert d["C101"]["gold_len"] == 9 and d["C101"]["bucket"] == "8-15"
    assert d["C111"]["gold_len"] == 2 and d["C111"]["bucket"] == "1-7"
    assert d["C121"]["gold_len"] == 201 and d["C121"]["bucket"] == ">=24"
    assert d["C130"]["gold_citations"] == [6] and d["C101"]["gold_citations"] == [7, 8]
    assert d["C111"]["gold_citations"] == [] and d["C107"]["gold_citations"] == [7]
    assert [ST.bucket_of(n) for n in (1, 7, 8, 15, 16, 23, 24, 999)] == \
        ["1-7", "1-7", "8-15", "8-15", "16-23", "16-23", ">=24", ">=24"]
    assert ST.in_len(8, "8+") and not ST.in_len(7, "8+") and ST.in_len(3, "all")


def test_strata_are_invariant_to_relabelling_the_constants(tmp_path):
    """D0 is shape up to constant renaming: a consistent permutation of every constant id (targets
    and holes) moves no twin, length or bucket — only the citations' ids, by the same map."""
    perm = {c: 5000 + (c * 37) % 997 for c in [*range(1, 10), *(r["c"] for r in ROWS)]}
    rows2 = [_row(perm[r["c"]], r["proof"], [perm[h] for h in r["holes"]], r["side"]) for r in ROWS]
    a = run(Shard2(build_view(tmp_path / "a")))["test"]
    b = run(Shard2(build_view(tmp_path / "b", rows2)), {"test": entry(rows2)})["test"]
    back = {f"C{perm[r['c']]}": f"C{r['c']}" for r in ROWS}
    for k, t in b["targets"].items():
        u = a["targets"][back[k]]
        assert (t["twin"], t["twin_class"], t["gold_len"], t["bucket"], t["nbase"]) == \
            (u["twin"], u["twin_class"], u["gold_len"], u["bucket"], u["nbase"])
        assert t["gold_citations"] == sorted(perm[c] for c in u["gold_citations"])


# ══ refusals ═════════════════════════════════════════════════════════════════════════════════════
def test_a_population_drawn_on_another_view_is_refused(view):
    with pytest.raises(ST.StrataError, match="drawn on view"):
        run(view, {"test": entry(view_id="e" * 64)})


def test_a_key_the_view_lacks_and_a_trained_target_are_refused_by_rows_for(view):
    e = entry()
    bad = {"names": sorted(e["names"] + ["Nope"])}
    bad["names_sha256"] = P.names_sha(bad["names"])
    with pytest.raises(DrawError, match="not rows of this view"):
        run(view, {"test": bad})
    tr = {"names": ["C100"], "names_sha256": P.names_sha(["C100"])}
    with pytest.raises(DrawError, match="TRAIN-side in every split"):
        run(view, {"test": tr})


def test_a_target_outside_its_module_held_out_slice_is_refused(tmp_path):
    mods = ("Init.A", "Init.B")
    sh = Shard2(build_view(tmp_path / "v", modules=mods, module_of={101: 1}))
    splits = json.loads((sh.dir / "splits.json").read_text())
    splits["slices"] = {"test": {"unit": "module", "modules_taken": ["Init.A"]}}
    with pytest.raises(ST.StrataError, match="outside its modules_taken"):
        ST.compute(sh, Tok(), splits, {"test": entry()})
    splits["slices"]["test"]["modules_taken"] = ["Init.A", "Init.B"]
    d = ST.compute(sh, Tok(), splits, {"test": entry()})["test"]
    assert d["modules"] == {"n_target_modules": 2, "modules_taken": 2,
                            "rule": "every target's module is one of splits.json slices.<s>.modules_taken"}


def test_holes_that_do_not_match_the_stream_are_refused(tmp_path):
    w = ShardWriter(tmp_path / "v")
    w.add(ExampleRec(const_id=101, row=0, module=0, family=0, alpha=bytes(16), target=[], target_holes=[],
                     proof=[SBY, H], proof_holes=[], w=[], spans=[], d1=[], trefs=[]))
    w.finish([], {101: {"name": "C101", "module": "M"}}, ["M"],
             {"view": {"view_id": VID, "database_id": DB}, "tokenizer": {"vocab_size": 24}})
    (tmp_path / "v" / "splits.json").write_text(json.dumps(
        {"splits": ["file"], "assignment_by_id": {"101": {"file": "test"}}}))
    sh = Shard2(tmp_path / "v")
    with pytest.raises(ST.StrataError, match="holes do not match"):
        ST.compute(sh, Tok(), json.loads((sh.dir / "splits.json").read_text()),
                   {"t": {"names": ["C101"], "names_sha256": P.names_sha(["C101"])}})


def test_strata_are_write_once(view, tmp_path):
    d = run(view)["test"]
    p = ST.write(tmp_path / "camp", d)
    assert p == tmp_path / "camp" / "strata" / "test.json" and (p.parent / "test.json.sha256").is_file()
    assert json.loads(p.read_text())["targets"] == d["targets"]
    with pytest.raises(ST.StrataError, match="write-once"):
        ST.write(tmp_path / "camp", d)
    assert ST.strata_path(tmp_path, "init", "dv_") == tmp_path / "strata" / "dv_init.json"


# ══ the CLI ══════════════════════════════════════════════════════════════════════════════════════
def _cli(*argv):
    from scmd.eval.cli import build_parser
    return build_parser().parse_args(["v5e-strata", *argv])


def test_the_cli_writes_one_file_per_population_and_names_the_pass(tmp_path, monkeypatch):
    from scmd.eval import v5e_cli as C
    from scmd.eval import v5e_draw as D

    vdir = build_view(tmp_path / "v")
    fx = tmp_path / "pop.json"
    fx.write_text(json.dumps({"format": P.FORMAT_V6, "populations": {
        "test": entry(), "other": entry(only={101, 111})}}))
    monkeypatch.setattr(D, "view_tokenizer", lambda shard: (Tok(), "hand"))
    assert C.cmd_v5e_strata(_cli("--view", str(vdir), "--population", str(fx),
                                 "--campaign", str(tmp_path / "c"))) == 0
    for k, n in (("test", 11), ("other", 2)):
        d = json.loads((tmp_path / "c" / "strata" / f"{k}.json").read_text())
        assert d["n_targets"] == n and d["slice"] == k and d["population"] == str(fx)
        assert {"code_git_sha", "code_git_dirty", "pass"} <= set(d)
        assert d["pass"]["n_rows"] == len(ROWS) and d["pass"]["wall_s"] >= 0
    with pytest.raises(SystemExit, match="write-once"):
        C.cmd_v5e_strata(_cli("--view", str(vdir), "--population", str(fx), "--population-key", "test",
                              "--campaign", str(tmp_path / "c")))


def test_the_cli_refuses_a_missing_view(tmp_path):
    from scmd.eval import v5e_cli as C

    with pytest.raises(SystemExit, match="no view there"):
        C.cmd_v5e_strata(_cli("--view", str(tmp_path / "nope"), "--population", "x",
                              "--campaign", str(tmp_path / "c")))
