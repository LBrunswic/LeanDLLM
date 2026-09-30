"""`[S43d]`'s gold-oracle population is pinned before any v5d database exists (plan D-0), so the file
must stay what the draw made: this test fails on any edit that changes its shape."""
import json
from collections import Counter
from pathlib import Path

FIX = Path(__file__).resolve().parents[1] / "fixtures" / "v5d_oracle_sample.json"


def test_the_oracle_population_is_the_seeded_stratified_draw():
    d = json.loads(FIX.read_text(encoding="utf-8"))
    assert d["seed"] == 20260929 and d["n_pairs"] == len(d["pairs"]) == 1000
    assert d["source_corpus_id"].startswith("d8edcd7502f2560e")          # corpus_v5c
    assert Counter(str(p["role"]) for p in d["pairs"]) == Counter(d["alloc"])
    assert len({(p["module"], p["full_name"]) for p in d["pairs"]}) == 1000   # module-qualified, distinct
    assert all(p["module"] and p["full_name"] for p in d["pairs"])
