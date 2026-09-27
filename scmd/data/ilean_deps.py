"""BASE at depth 1: the constants a declaration's source WRITES, as Lean resolved them (corpus_v5c).

THE RULE (maintainer, 2026-09-26, ruling 1 + 5)
───────────────────────────────────────────────
Depth 1 is what the statement and the gold proof NAME — each identifier the elaborator resolved to a
global constant, read from the build's `.ilean` files (`scmd.lean.ilean`, emitted by
`tools/corpus/ilean_occurrences.py`). Every such constant is a BASE slot, core Init/Std/Lean/Batteries
included, EXCEPT a declared ambient list `A` — only what cannot be rendered is declared. Constants the
kernel term uses but the source never writes (instances, automation's picks) are disclosed surplus,
not BASE. The boundary is therefore `** minus A`, and no module prefix enters into it.

Excluded from a declaration's deps, each counted:
  * `self`       the declaration itself, and its own auxiliaries (`foo.go`, `foo.match_1`): the proof
                 DEFINES them, so presenting one as a premise would present part of the answer;
  * `cont`       a reference after a `.` — the second piece of a dotted atom (`h.symm` -> `Eq.symm`,
                 `Subtype.coe_inj.symm`'s `symm`): field notation reaches that constant through a
                 term's type, the name is not written;
  * `label`      a case-alternative label (`| zero =>`) — the constitution's row-2 exemption;
  * `ambient`    a member of `A`.

This replaces corpus_v5b/v5c-r*'s lexer patch: there is no resolver here to disagree with Lean.

THE STAMP (Article 5)
─────────────────────
Every module record of a deps file built by this rule carries `deps_stamp` — the rule, the boundary,
the sha256 of the occurrences artifact it read, the sha256 of `A`, and the code revision — and a build
given `--ambient` REFUSES a deps file whose stamp is missing or disagrees with the inputs it was handed
(`check_stamp`). A deps file resolved under one boundary and built under another is the defect that
put 22.5% of corpus_v5b's rows outside BASE; this makes it a refusal instead of a measurement.
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Final, Iterable, Mapping, Sequence

DEPS_RULE: Final[str] = "ilean_source_refs_v1"
BOUNDARY: Final[str] = "** minus A"


@dataclass(frozen=True)
class Stamp:
    occurrences_sha: str
    ambient_sha: str
    code_rev: str
    rule: str = DEPS_RULE
    boundary: str = BOUNDARY

    def as_dict(self) -> dict[str, str]:
        return {"rule": self.rule, "boundary": self.boundary,
                "occurrences_sha": self.occurrences_sha, "ambient_sha": self.ambient_sha,
                "code_rev": self.code_rev}


def load_ambient(path: str | Path) -> tuple[frozenset[str], str]:
    """`(names, sha256 of the file's bytes)` from a declared-ambient JSON: `{"constants": [{"name",
    "reason"}, ...]}` (or a bare list of names). Exact names only — no prefix, no pattern."""
    raw = Path(path).read_bytes()
    doc = json.loads(raw)
    items = doc["constants"] if isinstance(doc, dict) else doc
    names = frozenset(x["name"] if isinstance(x, dict) else str(x) for x in items)
    return names, hashlib.sha256(raw).hexdigest()


#: The context a declared-ambient constant is checked in beside its bare form: mid-proof, after a
#: word, which is where a proof writes it (`exact inferInstance`). A leading space is how every
#: fragment is encoded (`scmd.tok` prepends one), so the bare form IS the fragment-start case.
ONE_TOKEN_CONTEXT = "exact"


def ambient_token_problems(names: Iterable[str], encode: Callable[[str], Sequence[int]]
                           ) -> list[str]:
    """Constitution Article 2's one-token clause, as a build refusal (corpus-master, 2026-09-26).

    The declared ambient list A exists only for a constant the model is never shown a slot for, so
    the model must WRITE it — and a constant it writes must be ONE token of the corpus tokenizer, or
    the vocabulary is carrying a name the model spells from memory in pieces, which is the defect
    corpus_v5c repairs. Checked twice per name: bare (a fragment's start) and after a word
    (`exact NAME` must encode as `exact`'s ids followed by exactly one more). Returns one message per
    failing name; empty means every member is a single token.
    """
    ctx = list(encode(ONE_TOKEN_CONTEXT))
    out = []
    for n in sorted(names):
        bare = list(encode(n))
        mid = list(encode(f"{ONE_TOKEN_CONTEXT} {n}"))
        if len(bare) != 1 or mid != ctx + bare:
            out.append(f"{n!r} encodes to {len(bare)} token(s) bare and {len(mid) - len(ctx)} "
                       f"after a word")
    return out


def is_own(const: str, full_name: str) -> bool:
    """The declaration itself or one of its own auxiliaries (`foo.go`, `foo.match_1`, `foo.eq_1`)."""
    return const == full_name or const.startswith(full_name + ".")


def decl_deps(row: Mapping[str, Any], ambient: frozenset[str]) -> tuple[list[str], Counter]:
    """One occurrences line -> `(deps in first-occurrence order, excluded counts)`.

    Statement references come first (the target's vocabulary), then the proof's; each constant once.
    """
    full = row["n"]
    dropped: Counter = Counter()
    deps: dict[str, None] = {}

    def take(refs: Sequence[Sequence[Any]], skip: set[int]) -> None:
        for i, ref in enumerate(refs):
            c = ref[2]
            if i in skip:
                dropped["cont_or_label"] += 1
            elif is_own(c, full):
                dropped["self"] += 1
            elif c in ambient:
                dropped["ambient"] += 1
            else:
                deps.setdefault(c, None)

    take(row.get("target_refs") or (), set(row.get("target_cont") or ()))
    take(row.get("refs") or (), set(row.get("proof_cont") or ()) | set(row.get("proof_label") or ()))
    return list(deps), dropped


def read_stamps(deps_path: str | Path, *, probe: int = 4096) -> list[dict[str, Any]]:
    """The distinct `deps_stamp`s in the head of a deps file (empty for an unstamped one)."""
    seen: list[dict[str, Any]] = []
    with Path(deps_path).open("r", encoding="utf-8") as fh:
        for i, line in enumerate(fh):
            if i >= probe:
                break
            st = json.loads(line).get("deps_stamp")
            if st is not None and st not in seen:
                seen.append(st)
    return seen


def check_stamp(deps_path: str | Path, *, ambient_sha: str, occurrences_sha: str | None) -> dict:
    """REFUSE (ValueError) a deps file that is unstamped, stamped twice, built by another rule, or
    built against a different `A` or occurrences artifact than the build was handed. Returns the
    stamp. `occurrences_sha=None` skips that comparison (a build without `--resolved-refs`)."""
    stamps = read_stamps(deps_path)
    if not stamps:
        raise ValueError(f"{deps_path} carries no deps_stamp: its boundary is unknown, and a build "
                         "under a declared ambient list refuses what it cannot check")
    if len(stamps) > 1:
        raise ValueError(f"{deps_path} carries {len(stamps)} different deps_stamps — assembled from "
                         "runs under different inputs")
    st = stamps[0]
    if st.get("rule") != DEPS_RULE or st.get("boundary") != BOUNDARY:
        raise ValueError(f"{deps_path} was built by rule {st.get('rule')!r} / boundary "
                         f"{st.get('boundary')!r}; this build expects {DEPS_RULE!r} / {BOUNDARY!r}")
    if st.get("ambient_sha") != ambient_sha:
        raise ValueError(f"{deps_path} was built against ambient list {str(st.get('ambient_sha'))[:16]}"
                         f", this build declares {ambient_sha[:16]}")
    if occurrences_sha is not None and st.get("occurrences_sha") != occurrences_sha:
        raise ValueError(f"{deps_path} was built from occurrences "
                         f"{str(st.get('occurrences_sha'))[:16]}, this build reads "
                         f"{occurrences_sha[:16]}")
    return st
