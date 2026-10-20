"""Fitting cst2k: which symbols are rows (the base), and the T2L merges over them (proposal §3, §6).

THE BASE (the sizing rule, §3.1, under the v5e rulings)
───────────────────────────────────────────────────────
The base is every symbol the FIT TEXT uses, class by class:
- closed by construction: the 8 specials (ids 0-7), `⟨self⟩`, the declared ambient rows (none in
  v5e-mathlibonly), the space and the glue, a layout row per width 0…`MAX_LAYOUT`, and the local
  indices `x₀…x₆₃`, `h₀…h₆₃` (Q11's cap) and `this`;
- closed classes the fit text samples: every numeral character, every token of the table, and every
  tactic word, non-reserved keyword, rcases pattern word and configuration option the fit text uses
  (a rare one stays a row: Q20's default; a character fallback would spell syntax);
- the term family's keywords (its O1, `scmd.tok.cst.term`): every `%` keyword the fit text's term
  streams use, a closed class, plus the view's companion markers `%eqn`/`%ctor`, rows by construction;
- OPEN classes, which name things rather than being Lean's syntax: universe names, named
  arguments' labels, field and alternative labels, goal tags, notation words the table does not
  hold, namespaces an `open` names, simp-set names, the term family's annotation payloads (O1), and the
  render pass's machine locals. D6 makes them "a declared label vocabulary": a word of
  these classes is a row when at least `word_floor` fit texts use it, and a text using one that is
  not is refused (`undeclared_word`), never spelled. A `where` helper's name (`auxlocal`) is never
  a row: it names a definition the proof itself makes, which only a rename could make canonical.

V follows the pre-registered rule (`tokenizer.v_rule`): 2,048, or 2,560 if the base exceeds 1,536
rows. The merges fill the rest: `V - len(base)`.

THE MERGES (§6, TT's T2L arm, TTtool:256-284)
─────────────────────────────────────────────
HF `tokenizers` BPE over the merge view (`encode.merge_view`): `initial_alphabet` = the base symbols'
characters and `P`, `min_frequency` 2, `max_token_length` 16, and the T2L split as the pre-tokenizer.
Coverage is asserted: every base character is in the trained vocabulary (HF's BPE without an `unk`
silently drops what it has no entry for, which is how TT's first scoring run went wrong, TT:121-124).
"""
from __future__ import annotations

import hashlib
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Final, Iterable, Mapping, Sequence

from scmd.common.schemas import SPECIAL_TOKENS
from scmd.tok.cst.encode import (CUT_AFTER_KEYS, ISOLATE_KEYS, MAX_TOKEN_LENGTH, NAME_CHAR, Alphabet,
                                 cut_pattern, split_pattern)
from scmd.tok.cst.term import ANNOTATION, MARKERS, TERM
from scmd.tok.cst.symbols import (AUXLOCAL, CANONICAL_LOCAL, CASE, DYN_LOCAL_KEYS, GLUE, KEYWORD, LABEL, LAYOUT,
                                  LOCAL, LOCAL_CAP, MAX_LAYOUT, NAMED_ARG, NAMESPACE, NOTATION,
                                  NUMERAL, OPTION, PATTERN, SIMPSET, SPACE, SPECIAL_LOCALS, SYNTAX,
                                  TACTIC, UNIVERSE)

SELF_KEY: Final[str] = "⟨self⟩"
AMBIENT: Final[str] = "a"

CLOSED_WORDS: Final[tuple[str, ...]] = (TACTIC, KEYWORD, PATTERN, OPTION)
#: A simp-set name is open: a name in a simp list that no reference explains is a simp set or a
#: simproc only by elimination, and the rare ones (`sqrt`, `im_eq_zero` on the 4A release) are the
#: database's unrecorded references, not simp sets.
OPEN_WORDS: Final[tuple[str, ...]] = (UNIVERSE, NAMED_ARG, LABEL, CASE, NOTATION, NAMESPACE, SIMPSET,
                                      ANNOTATION)
NEVER_WORDS: Final[tuple[str, ...]] = (AUXLOCAL,)


@dataclass(frozen=True)
class BaseRule:
    """The pre-declared rule that turns a census of the fit text into the base symbol list."""

    #: an open-class word (or a machine local) is a row when at least this many fit texts use it
    word_floor: int = 10
    closed_words: tuple[str, ...] = CLOSED_WORDS
    open_words: tuple[str, ...] = OPEN_WORDS
    never_words: tuple[str, ...] = NEVER_WORDS
    max_layout: int = MAX_LAYOUT
    local_cap: int = LOCAL_CAP
    ambient: tuple[str, ...] = ()
    #: the term family's companion markers, rows by construction (the term keywords are closed)
    term_markers: tuple[str, ...] = MARKERS
    #: A6 (X-083 phase 2, `cst2k_v6dv`): no local is a row. The canonical indices, `this` and the
    #: machine locals give way to the three placeholder rows of `symbols.DYN_LOCAL_KEYS` (term, hyp,
    #: helper), `local_cap` is moot, and `auxlocal` leaves `never_words` (a `where` helper is a local
    #: of kind constant, V-4). Off, the base is exactly as before (and `as_dict` omits the key, so
    #: every existing artifact's card, and so its `tokenizer_id`, is unchanged).
    dynamic_locals: bool = False

    def as_dict(self) -> dict[str, Any]:
        d = asdict(self)
        if not self.dynamic_locals:
            d.pop("dynamic_locals")
        return d

    @classmethod
    def dynamic(cls, **kw: Any) -> "BaseRule":
        """A6's rule: `dynamic_locals` on and `auxlocal` admitted."""
        never = tuple(w for w in kw.pop("never_words", NEVER_WORDS) if w != AUXLOCAL)
        return cls(dynamic_locals=True, never_words=never, **kw)


def canonical_locals(cap: int = LOCAL_CAP) -> list[str]:
    sub = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")
    return [f"{p}{str(i).translate(sub)}" for p in "xh" for i in range(cap)]


@dataclass
class Census:
    """Per-symbol counts of the fit text: in how many texts each symbol occurs.
    `syntax[t]`: texts with `t` as a token (or an unmatched character); `words[cls][w]`: texts with
    `w` as a word of class `cls`; `locals_[x]`, `numerals[c]`, `term[k]` (a term keyword): likewise."""

    syntax: dict[str, int] = field(default_factory=dict)
    words: dict[str, dict[str, int]] = field(default_factory=dict)
    locals_: dict[str, int] = field(default_factory=dict)
    numerals: dict[str, int] = field(default_factory=dict)
    term: dict[str, int] = field(default_factory=dict)
    n_texts: int = 0

    def add(self, syntax: Iterable[str], words: Mapping[str, Iterable[str]], locals_: Iterable[str],
            numerals: Iterable[str], term: Iterable[str] = ()) -> None:
        self.n_texts += 1
        for k in set(term):
            self.term[k] = self.term.get(k, 0) + 1
        for t in set(syntax):
            self.syntax[t] = self.syntax.get(t, 0) + 1
        for cls, ws in words.items():
            d = self.words.setdefault(cls, {})
            for w in set(ws):
                d[w] = d.get(w, 0) + 1
        for x in set(locals_):
            self.locals_[x] = self.locals_.get(x, 0) + 1
        for c in set(numerals):
            self.numerals[c] = self.numerals.get(c, 0) + 1


def base_symbols(census: Census, rule: BaseRule = BaseRule()) -> tuple[list[str], dict[str, str]]:
    """The base symbol keys in id order, and each key's class. Deterministic in `census` and `rule`."""
    cls_of: dict[str, str] = {}
    keys: list[str] = list(SPECIAL_TOKENS)
    for k in keys:
        cls_of[k] = "special"

    def put(k: str, c: str) -> None:
        if k not in cls_of:
            cls_of[k] = c
            keys.append(k)

    put(SELF_KEY, "self")
    for a in rule.ambient:
        put(AMBIENT + a, "ambient")
    put(SPACE, "space")
    put(GLUE, "glue")
    for w in range(rule.max_layout + 1):
        put(f"{LAYOUT}{w}", "layout")
    for c in sorted(census.numerals):
        put(NUMERAL + c, "numeral")
    if rule.dynamic_locals:
        for k in DYN_LOCAL_KEYS:
            put(k, "local_placeholder")
    else:
        for x in canonical_locals(rule.local_cap):
            put(LOCAL + x, "local")
        for x in sorted(SPECIAL_LOCALS):
            put(LOCAL + x, "local")
        for x, n in sorted(census.locals_.items()):
            if not CANONICAL_LOCAL.fullmatch(x) and x not in SPECIAL_LOCALS and n >= rule.word_floor:
                put(LOCAL + x, "local_machine")
    syntax: dict[str, str] = {t: "token" for t, n in census.syntax.items() if n >= 1}
    for c in rule.closed_words:
        for w, n in census.words.get(c, {}).items():
            if n >= 1:
                syntax.setdefault(w, c)
    for c in rule.open_words:
        for w, n in census.words.get(c, {}).items():
            if n >= rule.word_floor:
                syntax.setdefault(w, c)
    for t in sorted(syntax):
        put(SYNTAX + t, syntax[t])
    for k in rule.term_markers:
        put(TERM + k, "term_marker")
    for k in sorted(k for k, n in census.term.items() if n >= 1):
        put(TERM + k, "term_keyword")
    return keys, cls_of


def class_counts(cls_of: Mapping[str, str]) -> dict[str, int]:
    out: dict[str, int] = {}
    for c in cls_of.values():
        out[c] = out.get(c, 0) + 1
    return dict(sorted(out.items()))


def fit_merges(views: Iterable[str], alphabet: Alphabet, n_merges: int) -> Any:
    """HF BPE over merge-view strings (T2L): returns the trained `tokenizers.Tokenizer`.
    Raises if the trained table loses a base character or does not reach `n_merges` merges."""
    from tokenizers import Regex, Tokenizer, models, pre_tokenizers, trainers
    alpha = alphabet.merge_alphabet()
    tok = Tokenizer(models.BPE(unk_token=None))
    steps = [pre_tokenizers.Split(pattern=Regex(split_pattern(alphabet)), behavior="isolated")]
    if cut_pattern(alphabet):
        steps.append(pre_tokenizers.Split(pattern=Regex(cut_pattern(alphabet)), behavior="merged_with_previous"))
    tok.pre_tokenizer = pre_tokenizers.Sequence(steps)
    trainer = trainers.BpeTrainer(vocab_size=len(alpha) + n_merges, initial_alphabet=alpha,
                                  min_frequency=2, max_token_length=MAX_TOKEN_LENGTH,
                                  show_progress=False, special_tokens=[])
    tok.train_from_iterator(views, trainer=trainer)
    vocab = tok.get_vocab()
    missing = [c for c in alpha if c not in vocab]
    if missing:
        raise RuntimeError(f"the trained table lost {len(missing)} base characters")
    import json
    merges = json.loads(tok.to_str())["model"]["merges"]
    if len(merges) != n_merges:
        raise RuntimeError(f"BPE stopped at {len(merges)} merges, {n_merges} asked")
    return tok


#: Article 13(a)2's record: the comment policy of the fit text, the stripper, the text's sha256.
FIT_TEXT_STRIPPER: Final[str] = (
    "scmd-bench text layer: every comment character blanked, newlines kept (FORMAT.md, 'Text rows'); "
    "scmd.tok.cst.lex refuses any comment left (LexRefusal 'comment'), so no fit text holds one; "
    "the fit text is checked again with scmd.data.compliance.comment_spans on each source text")


def fit_artifact(fit_text: str | Path, base_dir: str | Path, out_dir: str | Path, *,
                 population: Mapping[str, Any], comment_free_checked: int,
                 n_merges: int | None = None) -> dict[str, Any]:
    """Fit the merges on `fit_text` (merge views, one text per line) over the base in `base_dir`,
    and write the fitted artifact to `out_dir`: the base's `symbols.json` and `tokens.json`, the
    HF `tokenizer.json`, and a card with the `fit_text` record (Article 13), V, the merge count,
    the arity table and `tokenizer_id`. `comment_free_checked` is how many fit texts the caller
    checked with `comment_spans` (all of them, or the fit is refused upstream)."""
    import json
    import shutil
    from scmd.tok.artifacts import CARD_FILE, TOKENIZER_FILE
    from scmd.tok.cst.tokenizer import (SYMBOLS_FILE, TOKENS_FILE, Cst2k, tokenizer_id_of, v_rule)
    base_dir, out_dir = Path(base_dir), Path(out_dir)
    base = Cst2k.base(base_dir)
    if n_merges is None:                        # the pre-registered rule
        V = v_rule(len(base.alphabet))
        n_merges = V - len(base.alphabet)
        rule = "v_rule"
    else:                                       # an experiment (Q19's ladder), or a test
        V = len(base.alphabet) + n_merges
        rule = "n_merges given"
    if n_merges <= 0:
        raise ValueError(f"the base has {len(base.alphabet)} rows; V = {V} leaves no merges")
    sha, n_texts = text_sha256(_lines(fit_text))
    tok = fit_merges(_lines(fit_text), base.alphabet, n_merges)
    out_dir.mkdir(parents=True, exist_ok=True)
    for name in (SYMBOLS_FILE, TOKENS_FILE):
        shutil.copyfile(base_dir / name, out_dir / name)
    tok.save(str(out_dir / TOKENIZER_FILE))
    base_card = json.loads((base_dir / CARD_FILE).read_text(encoding="utf-8"))
    card = {k: v for k, v in base_card.items() if k != "tokenizer_id"}
    merges = json.loads((out_dir / TOKENIZER_FILE).read_text(encoding="utf-8"))["model"]["merges"]
    toks = ["".join(m) if not isinstance(m, str) else m.replace(" ", "") for m in merges]
    arity = [t.count(NAME_CHAR) for t in toks]
    card.update({
        "stage": "fitted",
        "base_tokenizer_id": base_card.get("tokenizer_id"),
        "V": V, "n_merges": n_merges, "V_from": rule,
        "fit_text": {"comments": "stripped", "stripper": FIT_TEXT_STRIPPER, "sha256": sha,
                     "n_texts": n_texts, "comment_free_checked": comment_free_checked,
                     "unit": "one merge view per line, UTF-8, '\\n' after each"},
        "fit_population": dict(population),
        "recipe": {"library": "tokenizers", "model": "BPE(unk_token=None)", "min_frequency": 2,
                   "max_token_length": 16,
                   "pre_tokenizer": {"isolated": "a name next to a name, each layout symbol, and "
                                                 + ", ".join(k[1:] for k in ISOLATE_KEYS),
                                     "cut_after": [k[1:] for k in CUT_AFTER_KEYS],
                                     "why": "T2L (TT:26-31), plus the tactic boundaries span "
                                            "alignment needs (note §5)"},
                   "initial_alphabet": "every base character and P"},
        "templates": {"n": sum(1 for a in arity if a), "by_arity": {str(k): arity.count(k) for k in sorted(set(arity))},
                      "arity_of_merge_ids": "the k-th merge is id len(base)+k; its arity is its count of P"},
    })
    files = {n: (out_dir / n).read_bytes() for n in (SYMBOLS_FILE, TOKENS_FILE, TOKENIZER_FILE)}
    card["tokenizer_id"] = tokenizer_id_of(card, files)
    (out_dir / CARD_FILE).write_text(json.dumps(card, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    fitted = Cst2k.load(out_dir)
    if fitted.V != V:
        raise RuntimeError(f"the fitted tokenizer has {fitted.V} ids, V is {V}")
    return card


def _lines(path: str | Path) -> Iterable[str]:
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            yield line.rstrip("\n")


def text_sha256(views: Iterable[str]) -> tuple[str, int]:
    """sha256 of the fit text as fit: each merge-view string, one per line, UTF-8."""
    h = hashlib.sha256()
    n = 0
    for v in views:
        h.update(v.encode("utf-8"))
        h.update(b"\n")
        n += 1
    return h.hexdigest(), n


def main(argv: Sequence[str] | None = None) -> int:
    """`python -m scmd.tok.cst.fit --fit-text F --base DIR --out DIR`: the merges, fit on a fit text.

    The fit text is the view's train split at the curriculum endpoint, one merge view per line
    (`Cst2k.merge_view` of each served text: targets, slot views, proofs). Beside it, `F` with the
    suffix `.json` says what it is: `{"comment_free_checked": n, "population": {...}}`, where `n` is
    how many of its source texts `scmd.data.compliance.comment_spans` found comment-free (all of
    them, or Article 13 refuses the fit)."""
    import argparse
    import json
    ap = argparse.ArgumentParser(description=main.__doc__)
    ap.add_argument("--fit-text", required=True)
    ap.add_argument("--base", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--merges", type=int, default=None, help="an experiment's merge count; default: the V rule")
    a = ap.parse_args(argv)
    meta = json.loads(Path(a.fit_text).with_suffix(".json").read_text(encoding="utf-8"))
    n_checked = int(meta.get("comment_free_checked", 0))
    _sha, n = text_sha256(_lines(a.fit_text))
    if n_checked != n:
        raise SystemExit(f"{n_checked} of {n} fit texts checked comment-free: Article 13 refuses the fit")
    card = fit_artifact(a.fit_text, a.base, a.out, population=meta.get("population", {}),
                        comment_free_checked=n_checked, n_merges=a.merges)
    print(json.dumps({k: card[k] for k in ("tokenizer_id", "V", "n_merges", "templates")}, indent=1))
    return 0


__all__ = ["BaseRule", "Census", "base_symbols", "class_counts", "fit_merges", "fit_artifact",
           "text_sha256", "canonical_locals", "SELF_KEY", "NAME_CHAR", "FIT_TEXT_STRIPPER"]


if __name__ == "__main__":
    raise SystemExit(main())
