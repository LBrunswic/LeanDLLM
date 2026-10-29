"""`cst2k_release measure` keeps no record in its parent: the spool's external sort reproduces
Python's order on `w`, and `MeasureAcc` gives the figures the record list gave (the full v6a run
held every record and was killed at its 48 GB cap, 2026-10-21)."""
from __future__ import annotations

import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools" / "measure"))


def test_the_spool_sort_is_pythons_str_order_and_stable(tmp_path):
    import cst2k_release as C
    keys = ["c1:stmt", "c10:stmt", "c1", "a b", "a", "a!", "row9", "row10", "target:x", "slot:é", "slot:z",
            "slot:ε", "c1:stmt", "Z", "_", "~", "ab\\c", 'q"q']
    rng = random.Random(0)
    recs = [(k, i) for i, k in enumerate(keys * 3)]
    rng.shuffle(recs)
    spool = tmp_path / "texts.spool"
    with open(spool, "w", encoding="utf-8") as fh:
        for w, i in recs:
            fh.write(w + "\t" + json.dumps({"w": w, "i": i, "t": "a\tb"}, ensure_ascii=False) + "\n")
    C.sort_spool(spool, tmp_path / "texts.jsonl")
    got = [json.loads(line) for line in open(tmp_path / "texts.jsonl", encoding="utf-8")]
    want = sorted(recs, key=lambda x: x[0])          # stable: ties keep spool order
    assert [(r["w"], r["i"]) for r in got] == want
    assert all(r["t"] == "a\tb" for r in got)


def test_the_accumulator_equals_the_record_list(tmp_path):
    import argparse
    import cst2k_release as C
    from scmd.tok.cst.tokenizer import DEFAULT_DIR
    rng = random.Random(1)
    recs = []
    for i in range(400):
        s = rng.choice(["render", "proof", "term"])
        w = {"render": f"c{i}:{rng.choice(['stmt', 'sig'])}", "proof": f"row{i}",
             "term": f"{rng.choice(['target', 'slot'])}:{i}"}[s]
        r = {"w": w, "s": s, "p": rng.choice(["train", "held"]), "L": rng.choice([0, 1]),
             "v": rng.choice(sorted(C.IDENTITY) + ["bad"])}
        if rng.random() < .1:
            r["r"] = rng.choice(["undeclared_word", "local_overflow"])
        else:
            r.update(n_base=rng.randint(1, 90), n_fit=rng.randint(1, 60), n_ms16k=rng.randint(1, 80),
                     unk=0, rt=rng.random() < .99, parity=True)
            if rng.random() < .3:
                r["al"] = [3, rng.randint(2, 3), 3]
            if rng.random() < .1:
                r["n_spelled"] = {rng.choice(["pointer", "word", "local"]): 1}
        recs.append(r)
    a = argparse.Namespace(artifact=str(DEFAULT_DIR), fit_text=None)
    acc = C.MeasureAcc()
    for r in recs:
        acc.add(r)
    doc = C.summarise_measure(acc, a)
    assert doc == C.summarise_measure(iter(recs), a)   # a one-pass iterator suffices
    # the figures, computed here from the list, independently of MeasureAcc
    enc = [r for r in recs if "r" not in r]
    rows = {r["key"]: r for r in doc["rows"]}
    assert doc["n_texts"] == len(recs) and doc["n_encoded"] == len(enc)
    assert rows["v5e.cst2k_round_trip_frac"]["measured"] == sum(r["rt"] for r in enc) / len(enc)
    assert rows["v5e.cst2k_round_trip_frac"]["by_stream"] == {
        st: {"n": sum(r["s"] == st for r in enc), "round_trip": sum(r["s"] == st and r["rt"] for r in enc)}
        for st in sorted({r["s"] for r in enc})}
    assert rows["v5e.cst2k_span_alignment_frac"]["n_spans"] == sum(r["al"][0] for r in enc if "al" in r)
    for name, pick in C._LENGTH_PICKS:
        for pop in ("served", "held_served"):
            xs = [r for r in enc if pick(r) and C.served(r) and (pop == "served" or r["p"] == "held")]
            key = f"{name}.{pop}"
            if not xs:
                assert key not in doc["lengths"]
                continue
            row = doc["lengths"][key]
            assert row["n"] == len(xs)
            assert row["n_fit"]["sum"] == sum(r["n_fit"] for r in xs)
            assert row["n_base"]["max"] == max(r["n_base"] for r in xs)
            assert row["n_ms16k"]["p50"] == sorted(r["n_ms16k"] for r in xs)[len(xs) // 2]


def test_the_block_hash_is_the_whole_file_hash(tmp_path):
    import hashlib
    import cst2k_release as C
    f = tmp_path / "x.bin"
    f.write_bytes(bytes(range(256)) * 5000)
    assert C.sha256_file(f, block=1000) == hashlib.sha256(f.read_bytes()).hexdigest()
