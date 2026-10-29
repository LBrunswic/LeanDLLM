"""`tools/corpus/v5_bank.py` and `scmd.lean.hypo.render_one` — rendering private helpers.

corpus_v5c, 2026-09-25: 3,757 of the 5,113 environment-only names the premise patch had to refuse
are PRIVATE helpers, and a private cannot be `#check`ed from outside its module. `open private … from
M` makes it checkable (measured live on node1); every private of the module must be opened together,
or a sibling prints as `x✝` — which never re-parses and is refused by name.
"""
from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scmd.lean import hypo                                            # noqa: E402
from tools.corpus.v5_bank import (chunks_for, demangle_key,           # noqa: E402
                                  open_private_commands)


def test_chunks_are_ordered_mathlib_then_public_then_private():
    by_module = {"Mathlib.A.x": "Mathlib.A", "Def.y": "Definitions.D", "P.p1": "P2M.Sol.S",
                 "P.pub": "P2M.Sol.S"}
    out = chunks_for(by_module, names_per_chunk=10, modules_per_chunk=5,
                     private=frozenset({"P.p1"}))
    assert [k for k, _, _ in out] == ["root0000", "flt0000", "fltp0000"]
    assert out[1][2] == ["Def.y", "P.pub"] and out[2][2] == ["P.p1"]
    assert out[2][1] == ["P2M.Sol.S"]


def test_every_private_of_the_module_is_opened_and_only_where_a_private_is_rendered():
    privs = {"P2M.Sol.S": ["P.helper", "P.p1", "P.sibling"], "P2M.Sol.T": ["Q.q"]}
    cmds = open_private_commands(["P2M.Sol.S", "P2M.Sol.T"], ["P.p1"], privs)
    assert cmds == ["open private P.helper P.p1 P.sibling from P2M.Sol.S"]
    assert open_private_commands(["P2M.Sol.S"], ["P.pub"], privs) == []   # quiet: no private asked


def test_mangled_keys_render_under_the_user_name():
    assert demangle_key("_private.P2M.Sol.S.0.P.p1") == "P.p1"
    assert demangle_key("Def.y") == "Def.y"


class _Session:
    """`#check` answers with `printed`; the probe elaborates iff the type carries no `✝`."""

    def __init__(self, printed: str):
        self.printed = printed
        self.probes = 0

    def run(self, code, env=None, timeout_s=0):
        if code.startswith("#check"):
            return SimpleNamespace(ok=True, errors=[], messages=[{"data": self.printed}])
        self.probes += 1
        return SimpleNamespace(ok=True, errors=[], messages=[])


def test_a_printed_type_carrying_an_inaccessible_name_is_refused_by_name():
    s = _Session("@P.p1 : ∀ {n : ℕ}, P.sibling✝ n = 0")
    r, err = hypo.render_one(s, {"root": 1}, "P.p1")
    assert r is None and "inaccessible" in err and s.probes == 0


def test_the_same_type_with_the_sibling_opened_renders():
    s = _Session("@P.p1 : ∀ {n : ℕ}, P.sibling n = 0")
    r, err = hypo.render_one(s, {"root": 1}, "P.p1")
    assert r is not None and r.hyp_type == "∀ {n : ℕ}, P.sibling n = 0" and err == ""


def test_with_module_prefixes_every_other_name_is_root_including_core():
    by_module = {"rfl": "Init.Prelude", "Nat.succ_le": "Init.Data.Nat.Basic",
                 "mul_comm": "Mathlib.Algebra.Group.Defs", "Def.y": "Definitions.D",
                 "P.p1": "P2M.Sol.S"}
    out = chunks_for(by_module, names_per_chunk=10, modules_per_chunk=5,
                     private=frozenset({"P.p1"}),
                     module_prefixes=("P2M.", "Definitions.", "Theorems."))
    assert [k for k, _, _ in out] == ["root0000", "flt0000", "fltp0000"]
    assert out[0][2] == ["Nat.succ_le", "mul_comm", "rfl"] and out[0][1] == []
    # quiet: the default keeps core names out of root (each imports its own module)
    dflt = chunks_for(by_module, names_per_chunk=10, modules_per_chunk=5)
    assert dflt[0][2] == ["mul_comm"]


class _LevelSession:
    """`#check` answers with a levelled head; the probe elaborates only when it instantiates levels
    (what `Rep`/`Small` do in Lean: `@Rep` alone leaves a level metavariable)."""

    def __init__(self, printed: str):
        self.printed = printed
        self.probes: list[str] = []

    def run(self, code, env=None, timeout_s=0):
        if code.startswith("#check"):
            return SimpleNamespace(ok=True, errors=[], messages=[{"data": self.printed}])
        self.probes.append(code)
        ok = ".{" in code.rsplit(":=", 1)[1]
        return SimpleNamespace(ok=True, errors=[] if ok else [{"data": "stuck at solving universe "
                                                                       "constraint"}], messages=[])


def test_a_constant_whose_levels_the_type_cannot_fix_renders_on_a_level_rung():
    """FIRING: every base rung fails, `rootL` instantiates `@Small.{u_1, u_2}` and is accepted, with
    the root printing as the rendering."""
    s = _LevelSession("Small.{u_1, u_2} : Type u_2 → Prop")
    envs = {r: i for i, r in enumerate(hypo.RUNGS)}
    r, err = hypo.render_one(s, envs, "Small")
    assert r is not None and r.rung == "rootL" and r.hyp_type == "Type u_2 → Prop", err
    assert s.probes[-1].endswith(":= @Small.{u_1, u_2}")


def test_a_head_without_levels_never_reaches_a_level_rung():
    """QUIET: nothing to instantiate, so the level rungs are skipped rather than re-asking the base
    rung's question — the failure stays the base rungs' error."""
    s = _LevelSession("@Foo.bar : ℕ")
    envs = {r: i for i, r in enumerate(hypo.RUNGS)}
    r, err = hypo.render_one(s, envs, "Foo.bar")
    assert r is None and "universe" in err
    assert len(s.probes) == 5
