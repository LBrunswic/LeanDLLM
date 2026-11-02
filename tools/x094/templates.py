"""X-094 / X-095: the per-arm prompt wrappers around `contract.render_lean_file`.

Every arm is shown the SAME Lean text — `render_lean_file(rec)`, the contract's one render. A template only
WRAPS it: the authors' instruction text around a ```lean4 fence (open-weight arms), or a system prompt with
the rendered file as the user message (Claude arms). Nothing here re-renders a statement, a context line or
a premise. The only edits a template makes to the rendered string are whitespace `.strip()` (the cards
strip their own statement the same way) and, for Kimina alone, dropping the closing `  sorry` line, because
that card's statement ends at `:= by` (`lean_form = "strip_sorry_tail"`, asserted, never silent).

Each template carries a stable `id` and a `sha` (sha256 over its defining fields) that the sampler and the
`claude -p` driver write into every GENERATION record's `meta` (U-4: the template is part of an arm's
identity). Changing any defining field changes the sha; bump the id's `/N` suffix with it.

Sources, as fetched 2026-10-29 (cards at the revisions pinned in `tools/x094/model_pins.json`):
- DeepSeek-Prover-V2: paper arXiv 2504.21801 Appendix A.1 (non-CoT input) and A.2 (CoT input), local
  `references/pdf/2504.21801.pdf`; HF card `deepseek-ai/DeepSeek-Prover-V2-7B` §5 Quick Start.
- Kimina: HF card `AI-MO/Kimina-Prover-RL-1.7B` "Quick Start with vLLM".
- Pythagoras: GitHub `Pythagoras-LM/Pythagoras-Prover` `evaluation/utils.py` (PROMPT_TEMPLATE,
  `generate_proofs`) — the authors' evaluation harness; HF card §5 differs in two details (recorded below).
- Goedel: HF card `Goedel-LM/Goedel-Prover-V2-8B` §6 Quick Start and GitHub `Goedel-LM/Goedel-Prover-V2`
  `src/utils.py` `DeepSeekCoTHandler` (the handler `scripts/pipeline.sh` selects, `dpskcot`).
- Claude: this benchmark's own text (doc §5.4 "Prompt"); no author template exists.

Pure: stdlib only, and `contract.py` is loaded by path, so this module imports under the `scmd-hf` env
(vLLM) as well as `scmd-t211` (tests).
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


def _load_contract() -> Any:
    name = "x094_contract"
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, Path(__file__).resolve().parent / "contract.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod                    # dataclasses resolve postponed annotations through sys.modules
    spec.loader.exec_module(mod)
    return mod


C = _load_contract()

#: The DeepSeek-style CoT instruction, verbatim from the DeepSeek-Prover-V2 card (and the paper's A.2, which
#: line-wraps the same words differently in the PDF; the card's two-line form is the text).
DSP_PLAN = ("Before producing the Lean 4 code to formally prove the given theorem, provide a detailed proof plan "
            "outlining the main proof steps and strategies.\n"
            "The plan should highlight key ideas, intermediate lemmas, and proof structures that will guide the "
            "construction of the final formal proof.")

LEAN_FORMS = ("as_is", "strip", "strip_sorry_tail")
ROUTES = ("hf-chat", "claude")


@dataclass(frozen=True)
class Template:
    id: str
    route: str                       # "hf-chat": apply_chat_template(messages); "claude": system + user
    user: str                        # format string over {lean} (and {problem} for Kimina)
    system: str | None = None
    lean_form: str = "as_is"
    #: extra kwargs to `tokenizer.apply_chat_template`, exactly as the authors pass them
    chat_kwargs: dict[str, Any] = field(default_factory=dict)
    #: fixed values for the other format fields (Kimina's empty `# Problem`)
    fixed: dict[str, str] = field(default_factory=dict)
    sources: tuple[str, ...] = ()
    #: every template fact not confirmed from the paper/card/repo; also listed in the report
    unverified: tuple[str, ...] = ()
    notes: tuple[str, ...] = ()

    def defining(self) -> dict[str, Any]:
        return {"id": self.id, "route": self.route, "user": self.user, "system": self.system,
                "lean_form": self.lean_form, "chat_kwargs": self.chat_kwargs, "fixed": self.fixed}

    @property
    def sha(self) -> str:
        blob = json.dumps(self.defining(), ensure_ascii=False, sort_keys=True).encode()
        return hashlib.sha256(blob).hexdigest()[:16]


def lean_text(rec: dict[str, Any], form: str) -> str:
    """The contract's render, with only the whitespace/`sorry`-tail edit the template's source makes."""
    src = C.render_lean_file(rec)
    if form == "as_is":
        return src
    if form == "strip":
        return src.strip()
    if form == "strip_sorry_tail":
        tail = ":= by\n  sorry\n"
        if not src.endswith(tail):              # the contract's render changed: refuse, never guess
            raise ValueError("render_lean_file no longer ends in ':= by\\n  sorry\\n'")
        return src[: -len("  sorry\n")]
    raise ValueError(f"unknown lean_form {form!r}")


# ── open-weight arms ──────────────────────────────────────────────────────────────────────────────

DSP_NONCOT = Template(
    id="dsp-v2-noncot/1", route="hf-chat",
    user="Complete the following Lean 4 code:\n\n```lean4\n{lean}\n```",
    lean_form="strip",
    sources=("paper 2504.21801 App. A.1: the non-CoT input is 'Complete the following Lean 4 code:' then the "
             "lean4 block, with no instruction after it",
             "HF card deepseek-ai/DeepSeek-Prover-V2-7B §5: blank line after the colon, statement .strip()ed, "
             "one user message, apply_chat_template(add_generation_prompt=True), no system message"),
    unverified=("the card shows only the CoT prompt; the non-CoT form here is the card's prompt without the "
                "two-line plan instruction, as A.1 shows. Neither paper nor card says the non-CoT mode was "
                "queried through the chat template. (Goedel-Prover-V2's repo DeepSeekNonCoTHandler queries a "
                "non-CoT model as a raw completion ending at ':= by', with no chat template: not taken here.)",
                "A.1 prints no blank line between the colon and the fence; the card's blank line is taken"),
)

DSP_COT = Template(
    id="dsp-v2-cot/1", route="hf-chat",
    user="Complete the following Lean 4 code:\n\n```lean4\n{lean}\n```\n\n" + DSP_PLAN,
    lean_form="strip",
    sources=("HF card deepseek-ai/DeepSeek-Prover-V2-7B §5 Quick Start prompt, verbatim (the paper's A.2 input "
             "carries the same plan instruction)",
             "card: one user message, apply_chat_template(add_generation_prompt=True), no system message"),
)

KIMINA = Template(
    id="kimina-rl/1", route="hf-chat",
    system="You are an expert in mathematics and proving theorems in Lean 4.",
    user=("Think about and solve the following problem step by step in Lean 4."
          "\n# Problem:{problem}"
          "\n# Formal statement:\n```lean4\n{lean}\n```\n"),
    lean_form="strip_sorry_tail",
    fixed={"problem": ""},
    sources=("HF card AI-MO/Kimina-Prover-RL-1.7B 'Quick Start with vLLM': system message, the user string "
             "built by the card's three `prompt +=` lines, apply_chat_template(tokenize=False, "
             "add_generation_prompt=True); the card's formal statement ends at ':= by\\n' with no sorry",),
    notes=("`# Problem` is the card's natural-language section. SCMD's targets have no NL statement, so it is "
           "LEFT EMPTY (the line reads '# Problem:'), as doc §5.3 pre-registers",
           "Goedel-Prover-V2's repo KiminaCoTHandler uses a different system line ('You are an expert in "
           "mathematics and Lean 4.') and fills # Problem with the statement; the card is the authority here"),
)

PYTHAGORAS = Template(
    id="pythagoras/1", route="hf-chat",
    user="Complete the following Lean 4 code:\n\n```lean4\n{lean}\n```\n\n" + DSP_PLAN,
    lean_form="strip",
    chat_kwargs={"enable_thinking": False},
    sources=("GitHub Pythagoras-LM/Pythagoras-Prover evaluation/utils.py: PROMPT_TEMPLATE (verbatim) formatted "
             "with statement.strip(); one user message; apply_chat_template(tokenize=False, "
             "add_generation_prompt=True, enable_thinking=False)",),
    unverified=("the HF card §5 differs from the repo harness in two details: its template closes the fence "
                "directly after the statement ('{}```', no newline) and it calls apply_chat_template without "
                "enable_thinking (so the generation prompt carries no empty <think></think> block). Which form "
                "produced the published 86.07% is not stated; the repo's evaluation harness is taken",),
)

GOEDEL = Template(
    id="goedel-v2/1", route="hf-chat",
    user="Complete the following Lean 4 code:\n\n```lean4\n{lean}```\n\n" + DSP_PLAN,
    lean_form="strip",
    sources=("HF card Goedel-LM/Goedel-Prover-V2-8B §6 Quick Start prompt, verbatim: the statement .strip()ed "
             "and the fence closed directly after it ('{}```'); one user message; apply_chat_template("
             "add_generation_prompt=True), no enable_thinking kwarg",
             "GitHub Goedel-LM/Goedel-Prover-V2 src/utils.py DeepSeekCoTHandler (pipeline.sh's 'dpskcot'): the "
             "same text and the same '{}```' close; self-correction rounds are not run (prereg: off)"),
    notes=("the repo handler rewrites the statement as `split(':= by')[0] + ':= by sorry'` (one line); the card's "
           "'...:= by\\n  sorry' form is what the contract's render already is, so the card form is taken",),
)

# ── Claude arms (X-095) ───────────────────────────────────────────────────────────────────────────

_CLAUDE_TASK = (
    "You are an expert in Lean 4 and mathlib. The user message is a Lean 4 source file: its imports, the "
    "namespace and `open` lines in force, and a theorem whose proof is `sorry`. The file is checked with Lean "
    "4 (toolchain v4.33 or v4.34) and the mathlib release matching it, or Lean core alone when the file "
    "imports no Mathlib. Prove the theorem.\n\n")
_CLAUDE_CONTRACT = (
    "\n\nOutput contract: reply with exactly one fenced code block tagged `lean`, holding the theorem with its "
    "complete proof: the statement exactly as given, then `:=` and the proof. Do not use `sorry` or `admit`. "
    "Only that block is read.")
RULE_OPEN = "You may use any lemma from the library the file imports, and any tactic."
#: Amendment 2 (2026-10-29): an OPEN prompt now carries the module's own source before the theorem (`file_prefix`),
#: so the task text says so. `claude-x095-open/1` stays the template of the pre-amendment (`nofile`) prompts the
#: pilot ran; `build` picks /2 exactly when the record carries a prefix, so a template id names what was shown.
_CLAUDE_TASK_FILE = (
    "You are an expert in Lean 4 and mathlib. The user message is a Lean 4 source file: its imports, the "
    "earlier part of the module verbatim (everything before the theorem, front-truncated when long; its "
    "declarations are in scope and may be cited by name), and a theorem whose proof is `sorry`. The file is "
    "checked with Lean 4 (toolchain v4.33 or v4.34) and the mathlib release matching it, or Lean core alone when "
    "the file imports no Mathlib. Prove the theorem.\n\n")

RULE_BASE = ("Use only the premises listed in the file's `-- Premises` comment, plus tactics. Do not cite any "
             "other lemma or theorem from the library by name.")

CLAUDE_OPEN = Template(
    id="claude-x095-open/1", route="claude",
    system=_CLAUDE_TASK + RULE_OPEN + _CLAUDE_CONTRACT, user="{lean}", lean_form="as_is",
    sources=("doc §5.4 'Prompt': system = the task, the condition's rule ('any lemma from the library'), the "
             "output contract; user = the rendered Lean file, identical to the open-weight arms' content",),
    notes=("pin-independent on purpose: one prompt_id serves both pins (contract.prompt_id), so the system "
           "prompt names both toolchains rather than the pin's",),
)
CLAUDE_OPEN_FILE = Template(
    id="claude-x095-open/2", route="claude",
    system=_CLAUDE_TASK_FILE + RULE_OPEN + _CLAUDE_CONTRACT, user="{lean}", lean_form="as_is",
    sources=("doc §5.4 'Prompt' with amendment 2: the OPEN render carries the module's source before the theorem",),
    notes=("chosen by build() exactly when the record's file_prefix is non-empty",),
)
CLAUDE_BASE = Template(
    id="claude-x095-base/1", route="claude",
    system=_CLAUDE_TASK + RULE_BASE + _CLAUDE_CONTRACT, user="{lean}", lean_form="as_is",
    sources=("doc §5.4 'Prompt': the BASE/ANON rule 'use only the listed premises, plus tactics'",),
    notes=("ANON uses this template too: the premise names are SCMD's randomised slot names, back-translated "
           "after extraction (contract.back_translate)",
           "the accept rule also refuses search tactics (exact?, apply?, ...; v5e_verify.py); the prompt does "
           "not say so, as the open-weight arms' prompts do not"),
)

TEMPLATES: dict[str, Template] = {t.id: t for t in (DSP_NONCOT, DSP_COT, KIMINA, PYTHAGORAS, GOEDEL,
                                                     CLAUDE_OPEN, CLAUDE_OPEN_FILE, CLAUDE_BASE)}

#: arm id (tests/fixtures/x094_prereg.json) -> template id; Claude arms resolve by condition
ARM_TEMPLATES: dict[str, str | dict[str, str]] = {
    "DSP-nc": DSP_NONCOT.id, "DSP-nc-ANON": DSP_NONCOT.id, "DSP-cot": DSP_COT.id,
    "Kim-1.7": KIMINA.id, "Pyth-4": PYTHAGORAS.id, "Goe-8": GOEDEL.id,
    **{a: {"OPEN": CLAUDE_OPEN.id, "BASE": CLAUDE_BASE.id, "ANON": CLAUDE_BASE.id}
       for a in ("Hk", "Sn", "Op", "Hk-ANON")},
}


def template_for(arm: str, cond: str) -> Template:
    t = ARM_TEMPLATES.get(arm)
    if t is None:
        raise KeyError(f"no template registered for arm {arm!r}")
    if isinstance(t, dict):
        if cond not in t:
            raise KeyError(f"arm {arm!r} has no template for condition {cond!r}")
        t = t[cond]
    return TEMPLATES[t]


@dataclass(frozen=True)
class Built:
    template_id: str
    template_sha: str
    route: str
    system: str | None
    user: str
    chat_kwargs: dict[str, Any]

    @property
    def messages(self) -> list[dict[str, str]]:
        m = [{"role": "system", "content": self.system}] if self.system is not None else []
        return m + [{"role": "user", "content": self.user}]

    def meta(self) -> dict[str, str]:
        return {"template_id": self.template_id, "template_sha": self.template_sha}


def build(arm: str, rec: dict[str, Any]) -> Built:
    """The arm's prompt for one PROMPT record. The record is validated first: a malformed record is refused."""
    C.validate_prompt(rec)
    t = template_for(arm, rec["cond"])
    if t is CLAUDE_OPEN and rec.get("file_prefix"):
        t = CLAUDE_OPEN_FILE                      # amendment 2: the task text names what the render shows
    user = t.user.format(lean=lean_text(rec, t.lean_form), **t.fixed)
    return Built(t.id, t.sha, t.route, t.system, user, dict(t.chat_kwargs))
