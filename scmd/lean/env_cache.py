"""Cached REPL environments, so verification costs one command instead of one `import Mathlib`.

THE COST THIS EXISTS TO REMOVE
──────────────────────────────
Measured at S1 and reconfirmed here: `import Mathlib` takes 13.78 s and every subsequent command in
that session takes ~0.08 s. §9's campaign is `n = 64` samples over 1,000 theorems, and S15's gate
asks for **>= 8 verifications/s at 16 workers**. Paying the import per verification puts that three
orders of magnitude out of reach; paying it once per session puts it within reach of the 0.08 s
figure. Everything here is bookkeeping around that one fact.

WHY NOT JUST `import Mathlib` AND BE DONE
─────────────────────────────────────────
Because the TARGET theorem is *in* mathlib. In a full-mathlib environment a sampled proof can close
the goal by citing the target itself — `exact Nat.foo` where the target is `Nat.foo` — or by citing
any of the 358,640 Mathlib premises regardless of what `BASE` contains. Either way the verifier
reports success and §9's "verified pass@k" measures something other than the task §3 defines.

`ReplSession.header_env` elaborates a file's source *up to* the target declaration, which yields an
environment where the target does not exist and neither does anything declared after it in its own
file. That is the honest substrate, and it is why this cache is keyed by HEADER TEXT rather than
being a single global environment. `declaration_context` builds that text, and its docstring records
the two cheaper substrates that were tried first and measured at 0.000 and 0.005 on the oracle.

THE PREFIX IS PART OF THE ENVIRONMENT, AND FORGETTING IT LOOKS LIKE A MODEL FAILURE
──────────────────────────────────────────────────────────────────────────────────
S2 found 16,832 declarations that are reached only by unwrapping a `set_option … in` / `open … in` /
`variable … in` wrapper, and kept the wrapper text as `Decl.prefix_source` for exactly this moment: a
proof that elaborates only under `set_option maxHeartbeats 400000 in` does not verify without it. A
verifier that drops the prefix reports a *correct* proof as wrong, and the failure is invisible —
it looks like the model being bad at 5% of the corpus rather than like a missing string.

ENV IDS ARE PER SESSION, SO THE CACHE IS TOO
────────────────────────────────────────────
The REPL's `env` is an index into that process's own list of snapshots. Sharing one cache across
sessions would hand session B an integer that means something else entirely in session A — and
because both are small integers it would not error, it would silently verify against the wrong
environment. So an `EnvCache` owns exactly one session and dies with it.
"""

from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass
from typing import Any, Final

from scmd.common import ids

#: mathlib's own `leanOptions`, which the REPL does NOT apply — it reads a file, not a lake target.
#: Transcribed from `lakefile.lean`'s `mathlibLeanOptions`, minus the `weak`-prefixed linters, which
#: only emit warnings. `maxSynthPendingDepth` is the load-bearing one: Lean's default is 1, mathlib
#: needs 3, and without it real declarations fail with "failed to synthesize instance of type class".
#: `autoImplicit false` is the other half — under the default `true` an unknown identifier silently
#: becomes an implicitly bound variable, so a proof citing a name that is NOT in scope elaborates
#: anyway and the verifier reports a success it should not.
#:
#: S2 recorded 177 files that "do not elaborate cleanly under the REPL, mostly heartbeat exhaustion,
#: because the REPL does not apply mathlib's lakefile `leanOptions`" and left it to S3. Reading the
#: lakefile shows heartbeats are not in it at all; these three are. Instrumented at
#: `tools/measure/nonelab_audit.py` (fixture `tests/fixtures/nonelab_audit.json`): a seed-0 re-draw
#: from those 177 measures 7/11 real errors cleared by these options — and the one heartbeat-shaped
#: failure in the draw clears too, the timeout being synthesis work `maxSynthPendingDepth 3` removes.
MATHLIB_LEAN_OPTIONS: Final[str] = (
    "set_option autoImplicit false\n"
    "set_option maxSynthPendingDepth 3\n"
    "set_option pp.unicode.fun true\n"
)

#: Modifiers that may precede a command. mathlib v4.31.0 is on Lean's MODULE system, so its import
#: lines read `public import Mathlib.X` (4,763 of them) and `public meta import Mathlib.Y` (265),
#: with only 117 plain `import`. Keying on the first token of the line therefore matched almost no
#: imports at all — measured, the gold-proof oracle scored 0.005/200 with every context missing
#: every import, reported by Lean as `unknown namespace 'CategoryTheory'`. Stripping modifiers first
#: is what makes `public section` scope and `public def` not.
_COMMAND_MODIFIERS: frozenset[str] = frozenset({
    "public", "meta", "private", "protected", "noncomputable", "scoped", "local", "partial",
    "unsafe", "nonrec",
})


def _command_keyword(stripped: str) -> str:
    """The command a source line introduces, with any leading modifiers removed."""
    for tok in stripped.split():
        if tok not in _COMMAND_MODIFIERS:
            return tok
    return ""


def context_cut(source: str, char_start: int, prefix_source: str = "") -> int:
    """The OFFSET `declaration_context` cuts at — where this declaration's context ends.

    Split out so a caller can build several contexts in one file INCREMENTALLY: the context for the
    n-th declaration is the context for the (n-1)-th plus the source between them, and elaborating
    the delta in the previous environment costs a fraction of re-elaborating the whole prefix.
    """
    cut = len(source[:char_start].rstrip())
    ps = prefix_source.strip()
    if ps and source[:char_start].rstrip().endswith(ps):
        cut -= len(ps)
    return cut


def _cut_dangling_wrapper(prefix: str, prefix_source: str) -> str:
    """Drop a trailing `set_option … in` / `open … in` / `variable … in` that wraps what comes next.

    S2 records `char_start` at the WRAPPED declaration, so a raw slice ends on the wrapper's `in` with
    nothing after it, and Lean reports `unexpected end of input`. Measured on the oracle set: exactly
    the 15 of 200 targets that carry a `prefix_source` are the 15 whose raw slice dangles, and for all
    15 the stripped `prefix_source` ends the slice exactly. So the authoritative cut is by that text.

    The wrapper is not lost — `Target.render` re-emits it in front of the statement, which is where it
    belongs: `set_option maxHeartbeats 400000 in` scopes to one declaration, and baking it into a
    cached environment would silently apply it to every other target sharing that header.
    """
    ps = prefix_source.strip()
    stripped = prefix.rstrip()
    if ps and stripped.endswith(ps):
        return stripped[:len(stripped) - len(ps)]
    # Defensive: a prefix that still dangles would make every target in this file an `error` verdict
    # rather than a wrong one, so trim trailing wrapper commands by keyword instead of trusting text.
    while True:
        stripped = stripped.rstrip()
        if not (stripped.endswith(" in") or stripped.endswith("\nin")):
            return stripped + "\n" if stripped else stripped
        lines = stripped.splitlines()
        for i in range(len(lines) - 1, -1, -1):
            if _command_keyword(lines[i].strip()) in _WRAPPER_KEYWORDS:
                stripped = "\n".join(lines[:i])
                break
        else:
            return stripped + "\n"


#: Commands that can wrap a declaration with `… in`. Anything else ending in `in` is not a wrapper.
_WRAPPER_KEYWORDS: frozenset[str] = frozenset({
    "set_option", "open", "variable", "variables", "include", "omit", "attribute", "universe",
    "suppress_compilation",
})


def lean_options_block(src: Any = None) -> str:
    """The `set_option` lines a declaration context carries: its SOURCE's lakefile `leanOptions`.

    `MATHLIB_LEAN_OPTIONS` when `src` is `None` or sets none — every pre-v5 caller, byte-identical.
    A source with `lean_options` gets exactly those and NOT mathlib's: FLT's lakefile sets 20x
    heartbeats and `backward.isDefEq.respectTransparency.types false`, and does not set
    `maxSynthPendingDepth`, so mathlib's block would be the wrong elaborator for FLT's own files —
    the per-target twin of the extraction defect `scmd.lean.corpus.elaboration_path` fixed.
    """
    opts = tuple(getattr(src, "lean_options", ()) or ())
    if not opts:
        return MATHLIB_LEAN_OPTIONS
    return "".join(f"set_option {o}\n" for o in opts)


def insert_after_imports(text: str, block: str) -> str:
    """`block` inserted as lines after the last `import` line of `text` (at the top if none)."""
    lines = text.splitlines(keepends=True)
    last_import = 0
    for i, line in enumerate(lines):
        if _command_keyword(line.strip()) == "import":
            last_import = i + 1
    lines[last_import:last_import] = [block]
    return "".join(lines)


def declaration_context(source: str, char_start: int, prefix_source: str = "",
                        src: Any = None) -> str:
    """The scope a declaration at `char_start` is written in: imports plus every scope command above it.

    WHY THE IMPORT BLOCK IS NOT ENOUGH, MEASURED
    ────────────────────────────────────────────
    The first version of the gold-proof oracle used `file_header` and scored **0.0 on 200 of 200**.
    The errors say exactly why, and none of them are about the proofs:

        failed to synthesize instance of type class  Semiring K
        failed to synthesize instance of type class  Quiver C
        the identifier `forget₂` is unknown, and Lean's `autoImplicit` option causes an unknown
          identifier to be treated as an implicitly bound variable

    A mathlib theorem is written inside `namespace CategoryTheory`, under `open Limits`, with
    `variable {K : Type*} [Semiring K]` in scope — and every one of those commands sits *after* the
    file's first declaration, so an import-only header misses all of them. `Decl.prefix_source`
    catches `set_option … in`-style wrappers (S2) but not section-level scope, which is a different
    mechanism entirely.

    WHY THE WHOLE PREFIX, AND NOT JUST THE SCOPE COMMANDS
    ────────────────────────────────────────────────────
    Keeping only `namespace`/`section`/`open`/`variable`/`set_option` lines and dropping the
    intervening declarations is cheaper and was tried first. It fails, and it fails on scope commands
    themselves: `variable {B : Type u} [Bicategory B]` and `variable (X : AlexDisc)` name things
    DECLARED EARLIER IN THE SAME FILE, so a context without those declarations cannot elaborate its
    own `variable` lines. Measured, that left the oracle at 0.005/200 with errors reading
    `Unknown identifier 'Bicategory'`. A file's prefix is not separable into "scope" and "content";
    the scope depends on the content.

    So the context is `source[:char_start]` verbatim — less any `… in` wrapper it would dangle on,
    see `_cut_dangling_wrapper` — plus mathlib's `leanOptions` inserted after the last import.
    Everything the declaration actually had, and nothing it did not.

    That the earlier declarations ARE in scope is correct rather than a concession: a target may
    legitimately cite a lemma proved earlier in its own file, `deps.py` extracts those as premises,
    and `BASE` therefore has to contain them. Citing one that is NOT in `BASE` still fails — not
    because the constant is missing but because `verify.py` refuses it as inadmissible, which is the
    check that is supposed to be doing that work. The substrate stays leak-free where it matters: the
    target itself is never in scope, so a sampled proof cannot close the goal by citing the theorem
    it is proving.
    """
    prefix = _cut_dangling_wrapper(source[:char_start], prefix_source)
    return insert_after_imports(prefix, lean_options_block(src))


@dataclass
class EnvStats:
    hits: int = 0
    misses: int = 0
    evictions: int = 0
    build_s: float = 0.0
    failures: int = 0

    @property
    def hit_rate(self) -> float:
        n = self.hits + self.misses
        return self.hits / n if n else 0.0

    def as_dict(self) -> dict[str, Any]:
        return {"hits": self.hits, "misses": self.misses, "evictions": self.evictions,
                "failures": self.failures, "build_s": round(self.build_s, 2),
                "hit_rate": round(self.hit_rate, 4)}


class EnvCache:
    """LRU of `header text -> REPL env id`, bound to ONE session.

    `max_envs` is a memory bound, not a speed knob. Each retained environment is a full elaboration
    snapshot, and S2 measured a session holding several of those into the tens of GB — which is what
    the corpus pass's `recycle_after_rss_gb=3.0` exists to contain. 8 is chosen to fit the eval
    access pattern (a campaign walks theorem-by-theorem, so headers repeat in long runs) without
    letting a session accumulate.
    """

    def __init__(self, session: Any, *, max_envs: int = 8, timeout_s: int = 900):
        self._session = session
        self._max = max(1, max_envs)
        self._timeout = timeout_s
        self._envs: OrderedDict[str, int] = OrderedDict()
        self.stats = EnvStats()

    def __len__(self) -> int:
        return len(self._envs)

    @staticmethod
    def key(header: str) -> str:
        """Headers differing only in whitespace are the same environment."""
        return ids.sha256_str("\n".join(ln.rstrip() for ln in header.strip().splitlines()))[:32]

    def env_for(self, header: str) -> int:
        """The env id for this header, elaborating it if it is not cached. Raises on failure."""
        import time

        k = self.key(header)
        if k in self._envs:
            self._envs.move_to_end(k)
            self.stats.hits += 1
            return self._envs[k]

        self.stats.misses += 1
        t0 = time.perf_counter()
        reply = self._session.header_env(header, timeout_s=self._timeout)
        self.stats.build_s += time.perf_counter() - t0
        if not reply.ok or reply.env is None:
            self.stats.failures += 1
            raise RuntimeError(f"header env failed ({reply.outcome.value}): "
                               f"{(reply.error or str(reply.errors[:1]))[:300]}")
        if reply.errors:
            # A header that reports errors establishes SOMETHING, and verifying against a partially
            # elaborated environment is how a missing import becomes "the model wrote a bad proof".
            self.stats.failures += 1
            raise RuntimeError(f"header env reported errors: {reply.errors[:2]}")

        self._envs[k] = reply.env
        self._envs.move_to_end(k)
        while len(self._envs) > self._max:
            self._envs.popitem(last=False)
            self.stats.evictions += 1
        return reply.env
