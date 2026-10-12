"""`spec/SCMDContracts.lean`, elaborated by Lean itself, through M1.

The unit tier (`tests/unit/test_spec_contracts.py`) checks every tag in the spec without Lean.
This module is the other half. The file must ELABORATE under the pinned toolchain with no error,
no warning and no `sorry`. Every theorem in it may rest on no axiom but `propext`,
`Classical.choice` and `Quot.sound`: the same standard the verifier's `axioms_ok` holds a proof
to, applied here fail-closed.

It goes through `lean_session`, conftest's one REPL session for the whole tier, because only M1
may spawn Lean. The file has no imports and no `#` commands, so the REPL processes it in path
mode with no environment, `Init` alone. The audit is then sent against the environment that
produced.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.lean

REPO = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(REPO / "tools"))

import spec_contracts as sc  # noqa: E402

STANDARD_AXIOMS = frozenset({"propext", "Classical.choice", "Quot.sound"})
_DEPENDS = re.compile(r"^'(?P<name>[^']+)' depends on axioms: \[(?P<axs>[^\]]*)\]$")
_NO_AXIOMS = re.compile(r"^'(?P<name>[^']+)' does not depend on any axioms$")


@pytest.fixture(scope="module")
def spec() -> sc.Spec:
    return sc.parse(sc.SPEC.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def elaborated(lean_session):
    """The spec, run in path mode. The path is absolute because the REPL's cwd is its own tree
    (`scmd/lean/repl.py`). Never `lean_session.run(text)` without an env: that defaults to the
    Mathlib environment, which would hide any dependency the file has on something it did not
    define."""
    return lean_session.run_file(sc.SPEC.resolve(), all_tactics=False, infotree=None)


def _describe(messages: list[dict]) -> list[str]:
    return [f"{m.get('severity')} {m.get('pos')}: {str(m.get('data') or '')[:300]}"
            for m in messages]


def test_the_spec_elaborates_with_no_message_at_all(elaborated):
    assert elaborated.ok, elaborated.error
    assert elaborated.env is not None
    assert elaborated.messages == [], "\n".join(_describe(elaborated.messages))
    assert elaborated.sorries == []


def test_every_theorem_rests_only_on_the_standard_axioms(lean_session, elaborated, spec):
    names = [d.full for d in spec.theorems]
    assert len(names) >= 60
    reply = lean_session.run("\n".join(f"#print axioms {n}" for n in names), env=elaborated.env)
    assert reply.ok and not reply.errors, "\n".join(_describe(reply.messages))
    seen: dict[str, set[str]] = {}
    for m in reply.infos:
        text = str(m.get("data") or "").strip()
        if mm := _DEPENDS.match(text):
            seen[mm["name"]] = {a.strip() for a in mm["axs"].split(",") if a.strip()}
        elif mm := _NO_AXIOMS.match(text):
            seen[mm["name"]] = set()
        else:
            pytest.fail(f"an axiom reply this test cannot read, so it fails closed: {text[:300]!r}")
    missing = sorted(set(names) - set(seen))
    assert not missing, f"no axiom reply for: {missing}"
    extra = {n: sorted(axs - STANDARD_AXIOMS) for n, axs in seen.items() if axs - STANDARD_AXIOMS}
    assert not extra, f"theorems resting on a non-standard axiom: {extra}"


def test_every_clause_names_a_declaration_lean_knows(lean_session, elaborated, spec):
    reply = lean_session.run("\n".join(f"#check @{d.full}" for d in spec.clauses),
                             env=elaborated.env)
    assert reply.ok and not reply.errors, "\n".join(_describe(reply.errors))
    assert len(reply.infos) == len(spec.clauses)


def test_the_file_was_elaborated_by_the_pinned_toolchain(lean_session, elaborated):
    from scmd.common.schemas import PINNED_LEAN_TOOLCHAIN
    want = PINNED_LEAN_TOOLCHAIN.rsplit(":v", 1)[1]
    reply = lean_session.run("#eval Lean.versionString", env=elaborated.env)
    text = " ".join(str(m.get("data") or "") for m in reply.infos)
    assert f'"{want}"' in text, f"Lean reports {text!r}; the project pins {want}"


def test_a_planted_sorry_is_caught(lean_session):
    """The control: the same text with one `sorry` planted must not come back clean."""
    text = sc.SPEC.read_text(encoding="utf-8")
    planted = text[:text.rindex("end SCMD")] + "theorem planted : False := sorry\n\nend SCMD\n"
    reply = lean_session.send({"cmd": planted})
    assert reply.ok, reply.error
    assert reply.sorries or any("sorry" in str(m.get("data") or "") for m in reply.messages)
    assert not reply.clean()
