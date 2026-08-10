"""`name_collision_max`'s stated universe, pinned against the one `NameUniverse` actually defines.

WHY THIS EXISTS
───────────────
The gate's comment used to read *"Checked against the full `env-names` universe (all 358,640
names), **not** against the premise universe"*. But 358,640 IS the premise universe — that is
`scmd/lean/ambient.py`'s own defining sentence — so the clause excluded exactly the number it
cited, and the 130,180 ambient names sat outside the gate. Under the hypothesis-binder substrate
that omission is harmless (a binder shadows a global silently); under the minted-globals candidate
every omitted name is a hard "has already been declared" error, and the ambient half is where the
short Lean-conventional strings a name randomiser emits most often actually live.

Prose cannot be trusted to stay true to a number it restates, which is `test_reports_gap_prose.py`'s
lesson one file over. So the coupling is asserted rather than reviewed:

  * the three population figures are read from `ambient.py`'s defining sentence, never retyped here,
    so a re-dump that moves them moves this test too (the sentence is in turn pinned to the real
    artifact by `tests/integration/test_int_lean_verify.py`, which asserts `n_public == 488820` and
    `n_premises == 358640` against a loaded `NameUniverse`);
  * the gate comment must name the PUBLIC total as the universe it is checked against, and must
    name the premise and ambient halves as its parts;
  * the semantics are pinned on a synthetic `NameUniverse`, so "the premise universe is a strict
    subset that excludes `id`/`rfl`/`trivial`" is a property of the code rather than of a comment.

`unit` tier throughout: no `$data_root`, no Lean, no artifact.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from scmd.common.paths import repo_root
from scmd.lean import ambient as ambient_mod
from scmd.lean.ambient import DEFAULT_PREMISE_PREFIXES, NameUniverse

#: `ambient.py`'s defining sentence. Whitespace-normalised first because it wraps mid-clause.
_DEFINITION = re.compile(
    r"([\d,]+) of the ([\d,]+) public names are Mathlib-defined and so are candidate premises; "
    r"([\d,]+) are ambient"
)

#: The clause in the gate comment that names the universe the count is taken over.
_CHECKED_AGAINST = re.compile(r"all ([\d,]+) names")


def _int(s: str) -> int:
    return int(s.replace(",", ""))


def _populations() -> tuple[int, int, int]:
    """`(premise, public, ambient)` as `ambient.py` defines them — the record, not a retyping."""
    doc = " ".join((ambient_mod.__doc__ or "").split())
    hit = _DEFINITION.search(doc)
    assert hit is not None, (
        "scmd/lean/ambient.py's module docstring no longer states how the public name table splits "
        "into premise and ambient. That sentence is the definition every `name_collision_max` "
        "reader depends on; restore it (or update this regex) rather than dropping it."
    )
    premise, public, amb = (_int(g) for g in hit.groups())
    assert premise + amb == public, f"{premise} + {amb} != {public} — the partition does not close"
    return premise, public, amb


def _comment_above(lines: list[str], i: int) -> str:
    """The contiguous `#` lines immediately above line `i`."""
    block: list[str] = []
    i -= 1
    while i >= 0 and lines[i].lstrip().startswith("#"):
        block.append(lines[i])
        i -= 1
    return "\n".join(reversed(block))


def _collision_blocks() -> list[str]:
    """Every `name_collision_max` key's comment block, in file order."""
    lines = (repo_root() / "config" / "gates.toml").read_text(encoding="utf-8").splitlines()
    idx = [i for i, ln in enumerate(lines) if ln.startswith("name_collision_max")]
    assert idx, "no `name_collision_max` key in gates.toml — the collision bar has been dropped"
    blocks = [_comment_above(lines, i) for i in idx]
    for n, b in enumerate(blocks):
        assert b, (f"`name_collision_max` occurrence {n + 1} has no comment block — the threshold "
                   "must say why it exists")
    return blocks


def _gate_comment_block() -> str:
    """THE specification block: the one occurrence that states the universe it counts over.

    More than one stage may gate collisions — `[S7b]` pre-registered it for the randomiser and
    `[S8b]` gates it over the corpus the randomiser actually writes. What must NOT happen is two
    copies of the specification, because the whole defect this file exists for was a comment that
    drifted from the number it restated. So: exactly one block states the universe, and every other
    occurrence must point at the stage that carries it instead of repeating it.
    """
    blocks = _collision_blocks()
    spec = [b for b in blocks if _CHECKED_AGAINST.search(b)]
    assert len(spec) == 1, (
        f"{len(spec)} of the {len(blocks)} `name_collision_max` comment blocks state the universe "
        "in the form `all N names`. Exactly one must: a second copy is a second thing to keep "
        "true, and a comment drifting from the number it restates is the 2026-08-02 defect."
    )
    for b in blocks:
        if b is spec[0]:
            continue
        assert "[S7b]" in b, (
            "a `name_collision_max` occurrence neither states the universe nor names the block "
            "that does. Point at `[S7b]` rather than restating its specification."
        )
    return spec[0]


# ── the comment against the code ─────────────────────────────────────────────────────────────────

def test_the_gate_is_checked_against_the_public_universe_not_the_premise_universe():
    """The clause that names the counted universe must name the PUBLIC total.

    This is the defect verbatim: the old wording put the premise count inside a clause that
    claimed to exclude the premise universe, so a reader implementing the check against 358,640
    would have been following the comment correctly and still leaving 130,180 names unguarded.
    """
    premise, public, ambient = _populations()
    block = _gate_comment_block()

    stated = _CHECKED_AGAINST.search(block)
    assert stated is not None, (
        "the `name_collision_max` comment no longer says how many names it is checked against. "
        "It must, in the form `all N names`, because the number IS the specification."
    )
    n = _int(stated.group(1))
    assert n != premise, (
        f"the gate says it is checked against `all {stated.group(1)} names`, but {premise} is the "
        f"PREMISE universe (ambient.py), not the full name table. That leaves the {ambient} ambient "
        "names — `id`, `rfl`, `trivial`, `absurd`, `congr`, `funext` among them — outside the gate."
    )
    assert n == public, (
        f"the gate says `all {stated.group(1)} names`; the public name table has {public}. "
        "A collision only needs the name to EXIST, so the universe is every public name."
    )


def test_the_gate_comment_names_both_halves_of_the_partition():
    """Naming the total is not enough: the reader has to be able to see what is inside it."""
    premise, public, ambient = _populations()
    block = _gate_comment_block()
    for label, value in (("premise", premise), ("ambient", ambient), ("public total", public)):
        assert f"{value:,}" in block, (
            f"the `name_collision_max` comment does not name the {label} population ({value:,}). "
            "The partition is the whole point of the correction; state all three or the next "
            "reader re-derives which one `all N names` meant."
        )


def test_the_gate_comment_does_not_reinstate_the_exclusion_that_was_wrong():
    """The specific sentence that was false, as a string, so it cannot be pasted back."""
    premise, _public, _ambient = _populations()
    block = " ".join(_gate_comment_block().split())
    bad = f"all {premise:,} names), not against the premise universe"
    assert bad not in block.replace("**", ""), (
        f"the comment claims to check `all {premise:,} names` while excluding the premise "
        f"universe, but {premise:,} IS the premise universe. This is the 2026-08-02 defect."
    )


# ── the semantics the comment has to respect ─────────────────────────────────────────────────────

def _synthetic() -> NameUniverse:
    """A name table with both halves — ambient shorts in `Init.*`, premises in `Mathlib.*`."""
    rows = [
        ("id", "Init.Prelude", ""), ("rfl", "Init.Prelude", ""),
        ("absurd", "Init.Prelude", ""), ("congr", "Init.Prelude", ""),
        ("trivial", "Init.Core", "t"), ("funext", "Init.Core", "t"),
        ("le_trans", "Mathlib.Order.Defs.PartialOrder", "t"),
        ("sq", "Mathlib.Algebra.Group.Defs", ""),
        ("Dchar_one", "Mathlib.NumberTheory.Whatever", "p"),
    ]
    return NameUniverse.from_rows(rows)


def test_the_premise_universe_is_a_strict_subset_of_the_public_name_table():
    """`n_premises < n_public` is what makes "check the premise universe" the weaker gate."""
    u = _synthetic()
    assert u.n_premises < u.n_public
    assert u.n_public - u.n_premises == 6, "the six ambient rows are outside the premise universe"


@pytest.mark.parametrize("name", ["id", "rfl", "trivial", "absurd", "congr", "funext"])
def test_the_short_ambient_names_a_randomiser_emits_are_outside_the_premise_universe(name):
    """The concrete leak: a gate scoped to `is_premise` would pass every one of these.

    Each is root-level (undotted, so binder-legal), short, and Lean-conventional — the shape a
    conventional-name generator produces most often. Measured 2026-08-02 over the real table:
    2,093 of the 33,891 root-level public names are ambient, but they are 45.4% of everything
    four characters or shorter.
    """
    u = _synthetic()
    assert name in u, f"{name} must be in the public name table at all"
    assert not u.is_premise(name), f"{name} is ambient"
    assert u.is_ambient(name), f"{name} must be reachable by the ambient predicate"
    assert "." not in name, "the randomiser emits undotted names; a dotted name is not a binder"


def test_a_private_mathlib_name_is_not_in_the_public_table():
    """Verified live 2026-08-02: minting `Dchar_one` against Mathlib's private one is clean.

    So the gate's universe is the PUBLIC table, and widening it to the 45,640 private names would
    reject examples Lean accepts. `visible()` is the mechanism — a private name is citable only
    from its own module, and a minted declaration is never in that module.
    """
    u = _synthetic()
    assert "Dchar_one" not in u
    assert not u.is_premise("Dchar_one") and not u.is_ambient("Dchar_one")
    assert u.visible("Dchar_one", from_module="Mathlib.NumberTheory.Whatever")
    assert not u.visible("Dchar_one", from_module="Mathlib.Somewhere.Else")


def test_the_premise_predicate_is_the_module_prefix_and_nothing_else():
    """Pins WHY ambient is excluded by `is_premise`: one prefix test, no name-shape heuristic."""
    u = _synthetic()
    for name, module in u.modules.items():
        assert u.is_premise(name) == module.startswith(DEFAULT_PREMISE_PREFIXES)
        assert u.is_premise(name) != u.is_ambient(name)


def test_the_gate_comment_states_the_consequence_under_both_substrates():
    """GAP-M2-008 left the substrate open, so the comment must be readable under either arm.

    The failure mode is what moves — silent shadowing under a binder, a hard redeclaration error
    under a minted global — and a reader who knows only one arm will size the gate wrong.
    """
    block = _gate_comment_block().lower()
    assert "hypothesis" in block and "minted" in block, (
        "the `name_collision_max` comment must say what a collision DOES under each substrate: "
        "legal-and-silent under a hypothesis binder, a hard redeclaration error under a minted "
        "global. Zero is a memorisation bound in one arm and a legality bound in the other."
    )
    assert "already been declared" in block, (
        "state the elaborator's actual message, so the next reader can recognise it in a log "
        "rather than rediscover it in a REPL."
    )


def test_the_gate_comment_points_at_a_live_instrument_for_its_measured_numbers():
    """Every `[m]`-shaped figure in this repo names its re-derivation. This block does too."""
    block = _gate_comment_block()
    assert "env_names_v1.tsv" in block, (
        "the root-level counts come from the env-names table; name the artifact so they can be "
        "re-derived rather than trusted."
    )
    named = [Path(m) for m in re.findall(r"tools/measure/\S+?\.py", block)]
    for p in named:
        assert (repo_root() / p).is_file(), f"{p} is named by the gate comment but does not exist"
