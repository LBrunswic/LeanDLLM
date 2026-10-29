"""X-094 / X-095: the one contract every competitor arm shares.

It defines four things, so the data side (exporter, job writer, scorer) and the generator side (vLLM sampler,
`claude -p` driver) cannot drift apart:

- **PROMPT records.** One per (population, condition, target). Written by `tools/x094/export.py`.
- **`render_lean_file`.** The single Lean text every arm is shown. Model-specific wrappers (the DeepSeek-style
  "Complete the following Lean 4 code", Kimina's `# Formal statement`, the Claude system prompt) wrap THIS
  string and never re-render it.
- **GENERATION records.** One per (arm, prompt, draw). Written by the sampler and the driver; read by the job
  writer.
- **`extract_proof` / `back_translate`.** A reply becomes the `:=`-suffix that `v5e-verify` splices after its
  own header (`scmd/eval/v5e_draw.py:341-345`: the record's `text`).

Design: `doc/competitor-benchmark-2026-10-29.md` §3. Nothing here talks to Lean or to a model.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

CONDITIONS = ("OPEN", "BASE", "ANON")
PINS = ("v5e", "v6b")
#: the pre-registration's population keys (tests/fixtures/x094_prereg.json)
POPULATIONS = ("v5e_test1000", "v6b_mathlib", "v6b_p2m", "v6b_ns_euler", "v6b_init", "v6b_std")

#: PROMPT record fields. `base` is empty under OPEN. Under ANON `base[i].name` is the randomised slot name and
#: `anon_map` maps it back to the real name; under BASE `anon_map` is empty.
PROMPT_FIELDS = ("pop", "pin", "cond", "target", "c", "module", "family", "prompt_id", "imports", "preamble",
                 "name", "statement", "base", "anon_map", "gold_proof", "strata")
#: GENERATION record fields. `reply` is the model's whole text output; `truncated` means the output hit the
#: cap; `model_served` is what actually answered (vLLM: the HF revision sha; Claude: `modelUsage`'s key).
GENERATION_FIELDS = ("arm", "prompt_id", "draw", "reply", "tokens_out", "truncated", "stop_reason",
                     "model_served", "wall_s", "meta")


def prompt_id(rec: dict[str, Any]) -> str:
    """Content address of what the model is SHOWN.

    Two prompts with identical text share an id: one generation then serves both pins. That is how the 793
    statement-identical v5e/v6b-mathlib targets are generated once and verified twice.
    """
    shown = {k: rec[k] for k in ("cond", "imports", "preamble", "name", "statement")}
    shown["base"] = [[b["name"], b["render"]] for b in rec.get("base", [])]
    return hashlib.sha256(json.dumps(shown, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:20]


def validate_prompt(rec: dict[str, Any]) -> None:
    """Refuse rather than skip a malformed record (the getattr-guard lesson)."""
    missing = [k for k in PROMPT_FIELDS if k not in rec]
    if missing:
        raise ValueError(f"prompt record missing {missing}")
    if rec["cond"] not in CONDITIONS or rec["pin"] not in PINS or rec["pop"] not in POPULATIONS:
        raise ValueError(f"bad cond/pin/pop: {rec['cond']}/{rec['pin']}/{rec['pop']}")
    if (rec["cond"] == "OPEN") != (not rec["base"]):
        raise ValueError("OPEN carries no base; BASE/ANON carry one")
    if (rec["cond"] == "ANON") != bool(rec["anon_map"]):
        raise ValueError("anon_map is present exactly under ANON")
    if not str(rec["gold_proof"]).lstrip().startswith(":="):
        raise ValueError("gold_proof is the verifier's `:=` suffix")
    if prompt_id(rec) != rec["prompt_id"]:
        raise ValueError("prompt_id is not the content address of the shown fields")


def render_lean_file(rec: dict[str, Any]) -> str:
    """The Lean source every arm is shown: imports, the context in force at the declaration, the premise list
    (BASE/ANON) as comments, and the statement to prove ending in `sorry`.

    The statement is the release's canonical render: the binders and type the verifier checks
    (`RowCheck.lean:13-24`). A proof naming mathlib's original hypothesis names therefore fails, for every
    arm alike (doc §0.4).
    """
    out: list[str] = [f"import {m}" for m in rec["imports"]]
    if rec["preamble"].strip():
        out += ["", rec["preamble"].rstrip()]
    if rec["base"]:
        out += ["", "-- Premises. Use only these lemmas from the library (tactics are allowed):"]
        out += [f"-- {b['name']} {b['render']}" for b in rec["base"]]
    out += ["", f"theorem {rec['name']} {rec['statement']} := by", "  sorry", ""]
    return "\n".join(out)


# ── extraction ────────────────────────────────────────────────────────────────────────────────────

_FENCE = re.compile(r"```[ \t]*(lean4?|)[ \t]*\n(.*?)```", re.S)
_DECL = re.compile(r"(?m)^[ \t]*(?:@\[[^\]]*\][ \t]*)?(?:private[ \t]+|protected[ \t]+)?(theorem|lemma|example)\b")
_TOP = re.compile(r"(?m)^(?:theorem|lemma|example|def|instance|abbrev|end\b|namespace\b|section\b|open\b|#|@\[|"
                  r"noncomputable\b|variable\b|set_option\b|attribute\b)")
_OPEN = "([{⟨⦃"
_CLOSE = ")]}⟩⦄"


@dataclass(frozen=True)
class Extracted:
    text: str | None       # ":= ..." or None
    reason: str            # "ok", "no_block", "no_decl", "no_assign", "empty", "sorry"
    name_match: bool       # the declaration found carries the target's name


def _top_level_assign(src: str, start: int) -> int:
    """Index of the first `:=` at bracket depth 0 at or after `start`, or -1.

    The non-greedy regex X-022 copied from scmd-bench stops at a `:=` inside a binder (an optional argument
    `(x : α := d)`). This tracks depth, and skips comments and string literals.
    """
    depth, i, n = 0, start, len(src)
    while i < n:
        ch = src[i]
        if src.startswith("--", i):
            j = src.find("\n", i)
            i = n if j < 0 else j
            continue
        if src.startswith("/-", i):
            j = src.find("-/", i + 2)
            i = n if j < 0 else j + 2
            continue
        if ch == '"':
            j = i + 1
            while j < n and src[j] != '"':
                j += 2 if src[j] == "\\" else 1
            i = j + 1
            continue
        if ch in _OPEN:
            depth += 1
        elif ch in _CLOSE:
            depth = max(0, depth - 1)
        elif depth == 0 and src.startswith(":=", i):
            return i
        i += 1
    return -1


def extract_proof(reply: str, name: str) -> Extracted:
    """A model's reply -> the `:=` suffix to verify. Deterministic, and every failure is named.

    The rules are pre-registered in doc §3:
    - Take the last fenced block tagged `lean`, `lean4` or untagged.
    - Inside it, take the declaration named `name`; failing that, the last `theorem` / `lemma` / `example`
      (flagged `name_match=False`).
    - Take the text from its top-level `:=` to the next top-level command, or the block's end.
    The statement the model wrote is DISCARDED: the verifier checks the proof against the true statement, so
    a model that altered the statement fails there, honestly.
    """
    blocks = [b for _tag, b in _FENCE.findall(reply or "") if b.strip()]
    if not blocks:
        return Extracted(None, "no_block", False)
    body = blocks[-1]
    decls = list(_DECL.finditer(body))
    if not decls:
        return Extracted(None, "no_decl", False)
    short = name.rsplit(".", 1)[-1]
    named = [m for m in decls if re.match(rf"\s*(?:{re.escape(name)}|{re.escape(short)})\b", body[m.end():])]
    m = (named or decls)[-1]
    k = _top_level_assign(body, m.end())
    if k < 0:
        return Extracted(None, "no_assign", bool(named))
    rest = body[k + 2:]
    nxt = _TOP.search(rest)
    proof = (rest[:nxt.start()] if nxt else rest).rstrip()
    if not proof.strip():
        return Extracted(None, "empty", bool(named))
    if re.search(r"\bsorry\b", proof):
        return Extracted(None, "sorry", bool(named))
    return Extracted(":=" + proof, "ok", bool(named))


# ── ANON back-translation (X-022 `tools/offshelf/common.py` back_translate, branch offshelf/design) ──

@dataclass(frozen=True)
class BackTranslation:
    source: str
    n_replaced: int
    #: atoms whose head is a slot name but which were left as written, with the reason; counted, never silent
    withheld: tuple[tuple[str, str], ...]


def back_translate(source: str, anon_map: dict[str, str]) -> BackTranslation:
    """Slot names -> real names, ATOM-LEVEL, never a string replace.

    Uses M1's pure lexer, `lean_atoms`, which spawns nothing and skips comments and strings. An atom whose
    first dotted component is a slot name is rewritten, except:
    - on dot-notation on a term (`(f x).foo`): no name is written there;
    - at a tactic head when the slot name is a tactic or keyword word (`exact` the tactic). A withheld rewrite
      is a counted verifier failure; a wrong rewrite would be a silently different proof.
    """
    from scmd.lean.ambient import NON_IDENTIFIER_TOKENS
    from scmd.lean.deps import is_tactic_head, lean_atoms

    out: list[str] = []
    cur = n = 0
    withheld: list[tuple[str, str]] = []
    for a in lean_atoms(source):
        head, _, rest = a.text.partition(".")
        if head not in anon_map:
            continue
        if a.dot_on_term:
            withheld.append((a.text, "dot_on_term"))
            continue
        if head in NON_IDENTIFIER_TOKENS and is_tactic_head(source, a.char_start):
            withheld.append((a.text, "tactic_head"))
            continue
        out.append(source[cur:a.char_start])
        out.append(anon_map[head] + (("." + rest) if rest else ""))
        cur = a.char_end
        n += 1
    out.append(source[cur:])
    return BackTranslation("".join(out), n, tuple(withheld))


def read_jsonl(path: str | Path) -> Iterable[dict[str, Any]]:
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                yield json.loads(line)
