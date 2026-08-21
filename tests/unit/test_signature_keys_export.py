"""`tools/measure/signature_keys.py --export` — the S30 artifact producer's pure parts.

The Lean pass itself is lean-tier work; what is unit-testable is the compact-rendering contract
the export depends on: `split_keys` must invert the renderer for every atom kind, the template
must actually carry the binder-key field and the `{tele_keep}` cap, and the binder separator must
be the one character the renderer can never emit. GAP-M2-002's typed-signal question and the
[S30] rows all read through this file, so its encoding is pinned here rather than assumed.
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location(
    "signature_keys", REPO / "tools" / "measure" / "signature_keys.py")
sk = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(sk)


def test_split_keys_inverts_the_renderer_for_every_atom_kind() -> None:
    # One of each single-char kind plus two const atoms, exactly as the Lean side renders them:
    # `Name/arity ` space-terminated, everything else one character.
    compact = "*?>#vjEq/3 Nat.add/2 "
    atoms = sk.split_keys(compact)
    assert atoms == ["*", "?", ">", "#", "v", "j", "Eq/3", "Nat.add/2"]


def test_split_keys_tolerates_a_missing_trailing_space() -> None:
    # A truncated tail (the cap can cut after a const atom's name) must not drop the atom.
    assert sk.split_keys("*Eq/3") == ["*", "Eq/3"]


def test_template_carries_the_binder_field_and_its_cap() -> None:
    # The 9th tab field is the binder-key channel; `{tele_keep}` is its cap. A template without
    # either silently regresses the export to the length-only survey this tool used to be.
    assert "{tele_keep}" in sk.LEAN_TEMPLATE
    assert r"\t{{bkeys}}" in sk.LEAN_TEMPLATE
    src = sk.LEAN_TEMPLATE.format(names='"Nat.add"', keep=8, tele_keep=4)
    assert "renderCap bk 4" in src
    assert "renderCap ck 8" in src


def test_binder_separator_is_unrenderable() -> None:
    # Binder paths are joined by \x1f (unit separator). The renderer's alphabet is the six
    # single-char kinds plus `Name/arity ` — none of which can contain \x1e, so the split is
    # unambiguous without escaping.
    assert "\\x1f" in sk.LEAN_TEMPLATE
    for kind_char in sk.KINDS:
        assert "\x1f" not in kind_char
    # \x1e (record separator) IS a str.splitlines boundary and silently cut the SK line in two —
    # the first shakeout lost every binder path after the first. The separator must never be a
    # splitlines boundary, and this is the pin.
    assert len("a\x1fb".splitlines()) == 1
    assert len("a\x1eb".splitlines()) == 2
