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
#: Amendment 2 (2026-10-29, found by the pilot): under OPEN the record also carries `file_prefix`, the module's
#: own source between its import block and the declaration (the declarations EARLIER IN THE SAME FILE, which
#: the verifier has in scope: 752 of v5e's 1,000 gold proofs cite one), front-truncated at a line boundary to
#: the last 24,000 characters, and `file_prefix_truncated`. Both are "" / False under BASE and ANON. They are
#: OPTIONAL fields with those defaults — a record written before the amendment reads as a prefix-less one,
#: with the same `prompt_id` — and the exporter always writes them.
OPTIONAL_PROMPT_FIELDS = {"file_prefix": "", "file_prefix_truncated": False}
#: The render's comment lines around a prefix (amendment 2).
PREFIX_HEAD = "-- Earlier in this file (verbatim source before the theorem):"
PREFIX_OMITTED = "-- … (earlier part of this file omitted)"
PREFIX_SCOPE = "-- Scope in force at the theorem (namespace, `open`s, options, universes):"
#: GENERATION record fields. `reply` is the model's whole text output; `truncated` means the output hit the
#: cap; `model_served` is what actually answered (vLLM: the HF revision sha; Claude: `modelUsage`'s key).
GENERATION_FIELDS = ("arm", "prompt_id", "draw", "reply", "tokens_out", "truncated", "stop_reason",
                     "model_served", "wall_s", "meta")


#: The value forms a gold proof (the release's `text/rows.jsonl` `proof`, the suffix `v5e-verify` splices
#: after the header) takes: `:= …`, equation-compiler alternatives `| … => …`, and a structure instance
#: `where …`. Measured on v5e test1000 (2026-10-29): 990 / 6 / 4. The exporter refused the other 10
#: under the `:=`-only rule, which would have dropped them from every comparison.
GOLD_VALUE = re.compile(r"\s*(?::=|\||where\b)")


def prompt_id(rec: dict[str, Any]) -> str:
    """Content address of what the model is SHOWN.

    Two prompts with identical text share an id: one generation then serves both pins. That is how the 793
    statement-identical v5e/v6b-mathlib targets are generated once and verified twice.
    """
    shown = {k: rec[k] for k in ("cond", "imports", "preamble", "name", "statement")}
    shown["base"] = [[b["name"], b["render"]] for b in rec.get("base", [])]
    if rec.get("file_prefix"):
        # amendment 2: only a NON-EMPTY prefix enters the address, so every prompt-less-prefix id is unchanged
        shown["file_prefix"] = rec["file_prefix"]
        shown["file_prefix_truncated"] = bool(rec.get("file_prefix_truncated"))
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
    fp = rec.get("file_prefix", "")
    if not isinstance(fp, str) or not isinstance(rec.get("file_prefix_truncated", False), bool):
        raise ValueError("file_prefix is a str and file_prefix_truncated a bool")
    if fp and rec["cond"] != "OPEN":
        raise ValueError("a file_prefix is shown under OPEN only; BASE/ANON carry none")
    if rec.get("file_prefix_truncated") and not fp:
        raise ValueError("file_prefix_truncated without a file_prefix")
    if not GOLD_VALUE.match(str(rec["gold_proof"])):
        raise ValueError("gold_proof is the verifier's value suffix (`:=`, `|` alternatives or `where`)")
    if prompt_id(rec) != rec["prompt_id"]:
        raise ValueError("prompt_id is not the content address of the shown fields")


def render_lean_file(rec: dict[str, Any]) -> str:
    """The Lean source every arm is shown: imports, the context in force at the declaration, the premise list
    (BASE/ANON) as comments, and the statement to prove ending in `sorry`. Under OPEN with a `file_prefix`
    (amendment 2) the context is the file's own earlier source (`_prefix_block`), and the preamble is code only
    when there is no prefix. The last two lines are always `theorem <name> <statement> := by` / `  sorry`.

    The statement is the release's canonical render: the binders and type the verifier checks
    (`RowCheck.lean:13-24`). A proof naming mathlib's original hypothesis names therefore fails, for every
    arm alike (doc §0.4).
    """
    out: list[str] = [f"import {m}" for m in rec["imports"]]
    fp = str(rec.get("file_prefix") or "")
    if fp:
        out += ["", *_prefix_block(fp, bool(rec.get("file_prefix_truncated")), rec["preamble"])]
    elif rec["preamble"].strip():
        out += ["", rec["preamble"].rstrip()]
    if rec["base"]:
        out += ["", "-- Premises. Use only these lemmas from the library (tactics are allowed):"]
        out += [f"-- {b['name']} {b['render']}" for b in rec["base"]]
    out += ["", f"theorem {rec['name']} {rec['statement']} := by", "  sorry", ""]
    return "\n".join(out)


_UNIVERSE = re.compile(r"(?m)^[ \t]*universe[ \t]+([^\n]*)$")


def _prefix_block(prefix: str, truncated: bool, preamble: str) -> list[str]:
    """Amendment 2's render of an OPEN prefix: the head comment, `PREFIX_OMITTED` when front-truncated, the
    verbatim prefix, then — truncated only — the scope in force at the theorem as a comment block (the
    preamble's lines). The preamble is NOT repeated as code where the prefix carries it; what the prefix
    cannot carry is emitted as code: the `universe` line's names the visible prefix does not declare (the
    checker writes `universe <lparams>` itself, `RowCheck.lean` checkText; a `Type*` level `u_1` is declared
    nowhere in the source), and — untruncated only — the preamble's `open` / `set_option` lines that are not
    a line of the prefix (the declaration's own `… in` wrappers, which sit inside its command, after the cut)."""
    pre = [ln for ln in preamble.splitlines() if ln.strip()]
    body = prefix.strip("\n").rstrip()
    out = [PREFIX_HEAD] + ([PREFIX_OMITTED] if truncated else []) + [body]
    if truncated and pre:
        out += ["", PREFIX_SCOPE] + [f"-- {ln}" for ln in pre]
    lines = {" ".join(ln.split()) for ln in body.splitlines()}
    code = []
    if not truncated:
        code += [ln for ln in pre if ln.split(" ", 1)[0] in ("open", "set_option") and " ".join(ln.split()) not in lines]
    declared = {u for m in _UNIVERSE.finditer(body) for u in m.group(1).split("--")[0].split()}
    for ln in pre:
        if ln.startswith("universe "):
            need = [u for u in ln.split()[1:] if u not in declared]
            if need:
                code.append("universe " + " ".join(need))
    if code:
        out += [""] + code
    return out


# ── extraction ────────────────────────────────────────────────────────────────────────────────────

_FENCE = re.compile(r"```[ \t]*(lean4?|)[ \t]*\n(.*?)```", re.S)
_DECL = re.compile(r"(?m)^[ \t]*(?:@\[[^\]]*\][ \t]*)?(?:private[ \t]+|protected[ \t]+)?(theorem|lemma|example)\b")
_TOP = re.compile(r"(?m)^(?:theorem|lemma|example|def|instance|abbrev|end\b|namespace\b|section\b|open\b|#|@\[|"
                  r"noncomputable\b|variable\b|set_option\b|attribute\b)")
_OPEN = "([{⟨⦃"
_CLOSE = ")]}⟩⦄"


@dataclass(frozen=True)
class Extracted:
    text: str | None       # ":= ...", "| ... => ..." or "where ...", or None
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


#: A declaration's value, in the three forms the verifier splices after its header (`GOLD_VALUE`): `:=`,
#: equation-compiler alternatives (a `|` opening a line, then a space: `| 0 => …`; an absolute value
#: `|x|` never has the space), and a structure instance `where`.
_ALT = re.compile(r"\|[ \t]")
_WHERE = re.compile(r"where(?![\w'!?])")


def _top_level_value(src: str, start: int) -> tuple[int, str]:
    """`(index, form)` of the declaration's value at bracket depth 0 at or after `start`: the first
    `:=`, line-opening `| ` alternative or `where`, whichever comes first; `(-1, "")` when none.
    Comments and string literals are skipped, as `_top_level_assign` skips them."""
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
        elif depth == 0:
            if src.startswith(":=", i):
                return i, ":="
            line_open = src[src.rfind("\n", 0, i) + 1:i].strip() == ""
            if ch == "|" and line_open and _ALT.match(src, i):
                return i, "|"
            if ch == "w" and (i == 0 or not (src[i - 1].isalnum() or src[i - 1] in "_'.")) and _WHERE.match(src, i):
                return i, "where"
        i += 1
    return -1, ""


def _skip_statement(body: str, start: int, statement: str | None) -> int:
    """The index just past `statement` when `body[start:]` opens with it up to whitespace, else `start`.

    A statement may itself hold a depth-0 `:=` (`have x₁₅ : ℝ → ℝ := …; ∀ …`, a `let`) or a line-opening
    `| ` (a `match … with` alternative), and the value scan would stop there (the U-1 gold path, 2026-10-29:
    2 of ns_euler's 267, 3 of init's 1,011 and 3 of std's 1,157 golds). A reply that restates the shown
    statement verbatim — every gold-path reply, and what the prompt asks for — is read past it; one that
    altered it falls back to the scan from the name."""
    if not statement:
        return start
    i, n = start, len(body)
    for ch in statement:
        if ch.isspace():
            continue
        while i < n and body[i].isspace():
            i += 1
        if i >= n or body[i] != ch:
            return start
        i += 1
    return i


def extract_proof(reply: str, name: str, statement: str | None = None) -> Extracted:
    """A model's reply -> the `:=` suffix to verify. Deterministic, and every failure is named.

    The rules are pre-registered in doc §3:
    - Take the last fenced block tagged `lean`, `lean4` or untagged.
    - Inside it, take the declaration named `name`; failing that, the last `theorem` / `lemma` / `example`
      (flagged `name_match=False`).
    - Take the text from its top-level value to the next top-level command, or the block's end. The value is
      `:=` (the doc §3 rule), or — amended 2026-10-29 by the U-1 gold path, where the `:=`-only rule failed the
      equation-compiler gold proofs (6 of v5e's 1,000; and 4 `where`) — a line-opening `| ` alternative or a
      `where`, whichever comes first (`_top_level_value`). The suffix is returned as written (`:= …`,
      `| … => …`, `where …`): the form the verifier splices after its header.
    - With `statement` (the record's shown statement), a reply that restates it verbatim (up to whitespace)
      is scanned for its value only AFTER it (`_skip_statement`): a statement can hold its own `:=` or `| `.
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
    # a name ends where an identifier character cannot follow (`\b` fails after a trailing `'`)
    named = [m for m in decls
             if re.match(rf"\s*(?:{re.escape(name)}|{re.escape(short)})(?![\w'!?.₀-₉])", body[m.end():])]
    m = (named or decls)[-1]
    at = m.end()
    if named and m is named[-1]:
        nm = re.match(rf"\s*(?:{re.escape(name)}|{re.escape(short)})(?![\w'!?.₀-₉])", body[at:])
        at = _skip_statement(body, at + nm.end(), statement)
    k, form = _top_level_value(body, at)
    if k < 0:
        return Extracted(None, "no_assign", bool(named))
    rest = body[k + 2:] if form == ":=" else body[k:]
    nxt = _TOP.search(rest)
    proof = (rest[:nxt.start()] if nxt else rest).rstrip()
    if not proof.strip() or proof.strip() in ("|", "where"):
        return Extracted(None, "empty", bool(named))
    if re.search(r"\bsorry\b", proof):
        return Extracted(None, "sorry", bool(named))
    return Extracted((":=" + proof) if form == ":=" else proof, "ok", bool(named))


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
