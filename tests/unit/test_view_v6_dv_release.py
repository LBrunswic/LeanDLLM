"""A6's view additions on the REAL v6a release (measure tier: it reads /data): V-1 and V-2 built into a
small view of the release's first rows, and A6's dynamic-locals path end to end.

  * with cst2k_v6's base (static locals: the names are in the ids), numbering every load by the view's
    LINKS (V-1 `universe/view_links`, V-2 `examples/stmt_term_links`) gives the SAME ids as numbering
    it by the phase-1 name rules wherever those rules are exact, and every served example meets the
    contract (`DvExample.check`);
  * with a dynamic base made from cst2k_v6's (its local rows replaced by the three placeholders), the
    ids carry no name, the allocator reads links only, and every served example still meets the
    contract; the refusals are the ones the data explains (`this` unlinked, no sidecar yet).
"""
from __future__ import annotations

import json
import os
from collections import Counter
from pathlib import Path

import pytest

pytestmark = pytest.mark.measure

REPO = Path(__file__).resolve().parents[2]
RELEASE = Path(os.environ.get("SCMD_V6A_RELEASE", "/data/scmd-bench/releases/v6a-59a84fd0825ec6e1"))
DB = "59a84fd0825ec6e1d9f0a3e07caedc052e0d3363a8b30fbaa789af5ab13d0272"
N_ROWS = int(os.environ.get("SCMD_DV_RELEASE_ROWS", "1500"))


SIDECAR = Path(os.environ.get("SCMD_V6A_LINKS", "/data/scmd-bench/releases/v6a-59a84fd0825ec6e1-links/links.jsonl"))


def _spec(sidecar: bool = False):
    import hashlib
    import tomllib
    from scmd.data.view.spec2 import ViewSpec2
    raw = tomllib.loads((REPO / "config/views/v6a-ml-cst2k.toml").read_text(encoding="utf-8"))
    raw["fields"] = {"binder_links": True, "view_links": True, "stmt_term_links": True}
    if sidecar:
        raw["fields"]["local_links"] = {"path": str(SIDECAR),
                                        "sha256": hashlib.sha256(SIDECAR.read_bytes()).hexdigest()}
    return ViewSpec2.from_dict(raw)


def _dynamic_base(d: Path):
    """cst2k_v6's base with its local rows replaced by A6's three placeholders (`BaseRule.dynamic`)."""
    from scmd.tok.artifacts import CARD_FILE
    from scmd.tok.cst.symbols import DYN_LOCAL_KEYS
    from scmd.tok.cst.tokenizer import SYMBOLS_FILE, TOKENS_FILE, Cst2k, tokenizer_id_of
    src = REPO / "scmd/tok/artifacts/cst2k_v6"
    sy = json.loads((src / SYMBOLS_FILE).read_text(encoding="utf-8"))
    keep = [(k, c) for k, c in zip(sy["keys"], sy["classes"]) if c not in ("local", "local_machine")]
    at = next(j for j, (k, c) in enumerate(keep) if c == "layout") + 1
    keep[at:at] = [(k, "local_placeholder") for k in DYN_LOCAL_KEYS]
    d.mkdir(parents=True, exist_ok=True)
    (d / SYMBOLS_FILE).write_text(json.dumps({"n_special": sy["n_special"], "keys": [k for k, _ in keep],
                                              "classes": [c for _, c in keep]}, ensure_ascii=False))
    (d / TOKENS_FILE).write_bytes((src / TOKENS_FILE).read_bytes())
    card = {"key": "cst2k", "stage": "base", "V": None, "rule": {"dynamic_locals": True, "word_floor": 20},
            "self_id": [k for k, _ in keep].index("⟨self⟩")}
    files = {n: (d / n).read_bytes() for n in (SYMBOLS_FILE, TOKENS_FILE)}
    card["tokenizer_id"] = tokenizer_id_of(card, files)
    (d / CARD_FILE).write_text(json.dumps(card))
    return Cst2k.base(d)


def _build(tmp, tok, name, sidecar: bool = False):
    if not (RELEASE / "MANIFEST.json").is_file():
        pytest.fail(f"{RELEASE} is absent: the measure tier runs where the v6a release is")
    from scmd.data.view.build2 import ViewBuilder2
    from scmd.data.view.shard2 import Shard2
    from scmd.data.view.source2 import Scmdb5Layer
    layer = Scmdb5Layer(RELEASE, expect_database_id=DB)
    man = ViewBuilder2(layer, _spec(sidecar), tok, log=lambda *a: None).build(tmp / name, limit=N_ROWS)
    return Shard2(tmp / name, verify=True), man


@pytest.fixture(scope="module")
def static(tmp_path_factory):
    from scmd.tok.cst.tokenizer import Cst2k
    return _build(tmp_path_factory.mktemp("dvrel"), Cst2k.base(REPO / "scmd/tok/artifacts/cst2k_v6"), "static")


def _ser(s, T, **kw):
    from scmd.data.view.allocate import DvSerializer, assembler_for
    asm = assembler_for(s, pool_rows=list(range(len(s))))
    return DvSerializer(s, T, assembler=asm, q5="stub", geometry=(1024, 256, 512), **kw)


def _local_partition(x, a, T) -> list[list[int]]:
    """The positions of every local token, grouped by the declaration they read."""
    ids = [t for sg in x.segments for t in (sg.ids if len(sg.ids) == sg.n else [-1] * sg.n)]
    g: dict[int, list[int]] = {}
    for p, t in enumerate(ids):
        if t in T.local_kind:
            g.setdefault(a.decl_of[p], []).append(p)
    return sorted(g.values())


def test_links_group_locals_as_the_exact_name_rules_do_and_meet_the_contract(static):
    """V-1/V-2 against the phase-1 name rules on the same shard. Measured on the release's first 1,500
    rows (773 emitted), 2026-10-20: the two group every local token identically on 614 of 621 loads
    both serve; on the other 7 the name rule merges two binders of one name in a print slot that
    the render numbers apart (the links are right: each is its own binding occurrence). The k
    difference is the term streams' `_` binders, which phase 1 counted as entities and the links do
    not (a hidden binder is syntax, never referenced)."""
    from scmd.data.view.allocate import DvTokens
    from scmd.data.view.shard2 import Shard2
    from scmd.tok.cst.tokenizer import Cst2k
    s, man = static
    assert s.has_view_links and s.has_term_links and man["fields"]["view_links"]
    st = man["stats"]["term"]
    assert st.get("proof_links_unmapped", 0) == 0 and st.get("stmt_term_links_unbound", 0) == 0
    T = DvTokens.from_tokenizer(Cst2k.base(REPO / "scmd/tok/artifacts/cst2k_v6"))
    linked = _ser(s, T)
    s2 = Shard2(s.dir)
    s2.has_view_links = s2.has_term_links = False         # the phase-1 name rules, same shard
    named = _ser(s2, T)
    same = diff = served = only_named = 0
    ref = Counter()
    for i in range(len(s)):
        x, a = linked.allocate(i, seed=1, epoch=0)
        xb, b = named.allocate(i, seed=1, epoch=0)
        ref.update(a.reasons)
        if a.refused:
            only_named += not b.refused
            continue
        served += 1
        linked.example(i, seed=1, epoch=0).check()
        if b.refused:
            continue
        if _local_partition(x, a, T) == _local_partition(xb, b, T):
            same += 1
        else:
            diff += 1
    assert served > 0.8 * len(s), ref
    assert same >= 0.98 * (same + diff), (same, diff)
    # the links refuse no load the name rules serve beyond a 1% residue (a slot local the render
    # omits whose name is ambiguous)
    assert only_named <= 0.01 * len(s), only_named
    assert set(ref) <= {"unlinked_local", "undeclared_local", "stmt_binder_ambiguous", "unbound_term_variable"}


def _served(s, T):
    ser = _ser(s, T)
    ref, served = Counter(), 0
    for i in range(len(s)):
        x = ser.example(i, seed=1, epoch=0)
        if hasattr(x, "check"):
            x.check()
            served += 1
        else:
            ref.update(x.reasons)
    return served, ref


def test_a6_dynamic_locals_number_from_links_alone_and_the_sidecar_serves_this(static, tmp_path):
    from scmd.data.view.allocate import DvTokens
    tok = _dynamic_base(tmp_path / "dyn")
    assert tok.dynamic_locals
    s, man = _build(tmp_path, tok, "dynamic")
    T = DvTokens.from_tokenizer(tok)
    assert T.dynamic and s.has_view_links and len(T.local_kind) == 3
    served, ref = _served(s, T)
    assert served > 0.8 * len(s), ref
    # no sidecar: `this` stays unlinked (V-3) and helpers unlinked (V-4); nothing else
    assert set(ref) <= {"unlinked_local", "aux_unlinked", "undeclared_local"}, ref
    # the static cap is gone: the dynamic build refuses no row for `local_overflow`
    assert not any("local_overflow" in k for k in man["stats"]["refusals"])
    if not SIDECAR.is_file():
        pytest.fail(f"{SIDECAR} is absent: the measure tier runs where the V-3/V-4 sidecar is")
    s2, man2 = _build(tmp_path, tok, "dynamic-links", sidecar=True)
    st = man2["stats"]["term"]
    assert man2["fields"]["local_links"]["sha256"] == _spec(True).local_links["sha256"]
    assert st["local_links_this"] > 0 and st.get("proof_links_unmapped", 0) == 0
    served2, ref2 = _served(s2, T)
    # V-3 serves the anonymous-`this` rows the sidecar links; what stays refused is what it does not
    assert served2 > served and ref2.get("unlinked_local", 0) < ref.get("unlinked_local", 0), (served, served2, ref, ref2)
