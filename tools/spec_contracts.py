"""`spec/SCMDContracts.lean`'s clause tags: lex the file, parse the tags, resolve them against this
tree, and render the generated register `doc/module-contracts-register.md`.

WHAT THIS IS FOR
────────────────
The Lean file states the module contracts, and each clause's docstring carries TAGS naming where
the tree enforces it: a function, a test, a `gates.toml` key, a report measurement, a call order.
A tag is only worth anything while it still points at something. This module resolves every one
of them, and renders the clause register from the same parse, so the prose document cannot drift
from the spec either. It needs no Lean, no network and no repository but this one.

`tests/unit/test_spec_contracts.py` runs `problems()` and compares the committed register with
`render_register()`. `tests/integration/test_int_lean_spec_contracts.py` elaborates the Lean file
itself, through M1's REPL session, because only M1 may spawn Lean.

    python tools/spec_contracts.py --check    # print every problem; exit 1 if there is one
    python tools/spec_contracts.py --write    # regenerate doc/module-contracts-register.md

stdlib only: the unit tier runs it on any interpreter.
"""

from __future__ import annotations

import argparse
import ast
import importlib
import json
import re
import sys
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SPEC = REPO / "spec" / "SCMDContracts.lean"
TOOLCHAIN = REPO / "spec" / "lean-toolchain"
DOC = REPO / "doc" / "module-contracts.md"
REGISTER = REPO / "doc" / "module-contracts-register.md"

# ══ the tag grammar ═══════════════════════════════════════════════════════════════════════════════
#: Tags that say where a clause stands. A clause must carry at least one.
STATUS_TAGS = ("violated", "enforced", "gate", "measured", "order", "upstream", "branch",
               "planned", "prose")
#: The rest: identity, cross-references and flags.
OTHER_TAGS = ("clause", "serves", "headline", "gap", "see", "risk", "mirror")
KNOWN_TAGS = STATUS_TAGS + OTHER_TAGS

#: A clause's status is its strongest tag, in this order. A violated clause reads as violated even
#: when a test also enforces part of it: the finding is the fact to act on. A planned clause reads
#: as planned even where a branch records it: "not in force" is the fact that matters.
STATUS_ORDER = (("violated", "violated"), ("enforced", "enforced"), ("gate", "gated"),
                ("measured", "measured"), ("order", "ordered"), ("planned", "planned"),
                ("upstream", "upstream"), ("branch", "branch"), ("prose", "prose-only"))

AREAS = ("COM", "ALP", "KER", "SRC", "CON", "TOK", "SHD", "ARC", "TRN", "SMP", "EVL", "VER", "SYS")
CLAUSE_RE = re.compile(r"^MC\.(%s)\.\d{2}$" % "|".join(AREAS))
FINDING_RE = re.compile(r"^CF-\d{2}$")
GAP_RE = re.compile(r"^(GAP-[A-Z0-9]+-\d{3}|WR-\d+)$")
RISK_RE = re.compile(r"^R\d+$")
UPSTREAM_RE = re.compile(r"^scmd-bench-v2@[0-9a-f]{7,40}:\S+?(::\S+)?$")
#: The unmerged branches a clause may record a state on: the constitution's, and corpus_v5d's
#: database views, where amendment row 7 was adopted and built.
BRANCH_RE = re.compile(r"^corpus/(constitution|v5d-view)@[0-9a-f]{7,40}:\S+ "
                       r"state=(live|live-subset|partial|not-built|deferred|draft)$")
PROSE_RE = re.compile(r'^(\S+)\s+"(.+)"$')
ORDER_RE = re.compile(r"^(\S+?)::(\S+)\s*:\s*(.+)$")
MIRROR_RE = re.compile(r"^scmd\.common\.[a-z_]+\.[A-Z_][A-Z0-9_]*$")

#: Clause-bearing declaration kinds. A clause is a statement, a definition or a type: never an
#: instance, which states nothing.
CLAUSE_KINDS = ("def", "abbrev", "structure", "inductive", "theorem", "class")
DECL_RE = re.compile(
    r"^\s*(?:@\[[^\]]*\]\s*)?(?:(?:private|protected|noncomputable)\s+)*"
    r"(def|abbrev|structure|inductive|theorem|class|instance)\s+([^\s(:{\[]+)")

#: Must never appear in the code of the spec, comments and strings aside. Each one either proves
#: nothing (`sorry`, `admit`), trusts the compiler instead of the kernel (`native_decide`,
#: `ofReduceBool`), declares what it should prove (`axiom`, `opaque`), or changes what the file
#: means without being visible in it (`macro`, `syntax`, a `#` command, `skipKernelTC`).
FORBIDDEN_WORDS = ("sorry", "admit", "native_decide", "axiom", "opaque", "partial", "unsafe",
                   "implemented_by", "extern", "macro", "macro_rules", "syntax", "elab",
                   "ofReduceBool", "trustCompiler", "skipKernelTC", "import", "prelude")
FORBIDDEN_SUBSTRINGS = ("+native",)

#: The frozen constants the spec must mirror. The floor keeps the mirror check from going vacuous
#: if a refactor drops the tags.
REQUIRED_MIRRORS = frozenset(
    f"scmd.common.schemas.{n}" for n in (
        "LT", "LY", "LP", "K_MAX", "D_MAX", "NAME_LP", "K_CHOICES", "VOCAB_SIZES",
        "PAD_ID", "MASK_ID", "TARGET_ID", "BASE_ID", "PREMISE_ID", "PROOF_ID", "EOS_ID",
        "UNK_ID", "N_SPECIAL", "PTR_IN_VOCAB", "SHARD_SCHEMA", "CONFIG_SCHEMA", "METRIC_SCHEMA",
        "CKPT_SCHEMA", "REPORT_SCHEMA", "PINNED_LEAN_TOOLCHAIN"))


# ══ lexing ════════════════════════════════════════════════════════════════════════════════════════
_IDENT = re.compile(r"[\w'.!?]")
_CHAR = re.compile(r"'(?:\\[^']+|[^\\'\n])'")


@dataclass(frozen=True)
class Docstring:
    start: int
    end: int
    body: str


def lex(text: str) -> tuple[str, list[Docstring]]:
    """Blank every comment and string literal, keeping offsets and newlines, and collect `/--`
    docstrings. Block comments nest, as Lean's lexer nests them; a `--` inside a string is not a
    comment, and neither is a `"` inside a comment."""
    out = list(text)
    docs: list[Docstring] = []
    i, n = 0, len(text)

    def blank(a: int, b: int) -> None:
        for j in range(a, b):
            if out[j] != "\n":
                out[j] = " "

    while i < n:
        if text.startswith("--", i):
            j = text.find("\n", i)
            j = n if j < 0 else j
            blank(i, j)
            i = j
        elif text.startswith("/-", i):
            is_doc = text.startswith("/--", i) and not text.startswith("/--/", i)
            depth, j = 1, i + 2
            while j < n and depth:
                if text.startswith("/-", j):
                    depth, j = depth + 1, j + 2
                elif text.startswith("-/", j):
                    depth, j = depth - 1, j + 2
                else:
                    j += 1
            if depth:
                raise ValueError(f"unterminated block comment at offset {i}")
            if is_doc:
                docs.append(Docstring(i, j, text[i + 3:j - 2]))
            blank(i, j)
            i = j
        elif text[i] == '"':
            j = i + 1
            while j < n and text[j] != '"':
                j += 2 if text[j] == "\\" else 1
            blank(i, j + 1)
            i = j + 1
        elif text[i] == "'" and (i == 0 or not _IDENT.match(text[i - 1])) and \
                (m := _CHAR.match(text, i)):
            blank(i, m.end())
            i = m.end()
        else:
            i += 1
    return "".join(out), docs


# ══ parsing ═══════════════════════════════════════════════════════════════════════════════════════
@dataclass
class Decl:
    kind: str
    name: str
    full: str
    line: int
    offset: int
    tags: list[tuple[str, str]] = field(default_factory=list)
    statement: str = ""

    def values(self, tag: str) -> list[str]:
        return [v for t, v in self.tags if t == tag]

    @property
    def clause(self) -> str | None:
        v = self.values("clause")
        return v[0] if v else None

    @property
    def status(self) -> str:
        present = {t for t, _ in self.tags}
        for tag, label in STATUS_ORDER:
            if tag in present:
                return label
        return "none"


@dataclass
class Spec:
    text: str
    code: str
    decls: list[Decl]
    loose_tags: list[tuple[int, str]]      # tags on a docstring that is not a declaration's

    @property
    def clauses(self) -> list[Decl]:
        return [d for d in self.decls if d.clause]

    @property
    def theorems(self) -> list[Decl]:
        return [d for d in self.decls if d.kind == "theorem"]

    def mirrors(self) -> list[Decl]:
        return [d for d in self.decls if d.values("mirror")]


_TAG_LINE = re.compile(r"^\s*@([a-z]+)\b[ \t]*(.*?)\s*$")


def _split_doc(body: str) -> tuple[str, list[tuple[str, str]]]:
    prose, tags = [], []
    for line in body.splitlines():
        m = _TAG_LINE.match(line)
        if m and not line.lstrip().startswith("@["):
            tags.append((m.group(1), m.group(2)))
        elif not tags:
            prose.append(line.strip())
    statement = " ".join(p for p in prose if p)
    return statement, tags


def parse(text: str) -> Spec:
    code, docs = lex(text)
    decls: list[Decl] = []
    stack: list[tuple[str, str]] = []          # ("namespace" | "section", name)
    offset = 0
    for lineno, line in enumerate(code.splitlines(keepends=True), start=1):
        stripped = line.strip()
        if m := re.match(r"^namespace\s+(\S+)$", stripped):
            stack.append(("namespace", m.group(1)))
        elif m := re.match(r"^section(?:\s+(\S+))?$", stripped):
            stack.append(("section", m.group(1) or ""))
        elif m := re.match(r"^end(?:\s+(\S+))?$", stripped):
            if stack:
                stack.pop()
        elif m := DECL_RE.match(line):
            ns = ".".join(n for k, n in stack if k == "namespace")
            name = m.group(2)
            decls.append(Decl(m.group(1), name, f"{ns}.{name}" if ns else name, lineno,
                              offset + m.start(1)))
        offset += len(line)

    loose: list[tuple[int, str]] = []
    between = re.compile(r"\s*(?:@\[[^\]]*\]\s*)?(?:(?:private|protected|noncomputable)\s+)*")
    for doc in docs:
        statement, tags = _split_doc(doc.body)
        # The owner is the declaration whose keyword follows the docstring with nothing but
        # whitespace, one attribute and modifiers in between. Anything else (a structure field, a
        # constructor) owns a docstring but is not a declaration, so it may not carry tags.
        nxt = next((d for d in decls if d.offset >= doc.end), None)
        owner = nxt if nxt is not None and between.fullmatch(code[doc.end:nxt.offset]) else None
        if owner is None:
            if tags:
                loose.append((text.count("\n", 0, doc.start) + 1, doc.body.strip()[:60]))
            continue
        owner.tags, owner.statement = tags, statement
    return Spec(text, code, decls, loose)


# ══ resolvers ═════════════════════════════════════════════════════════════════════════════════════
def _py_symbol(tree: ast.Module, dotted: str) -> bool:
    """A `def`, `class` or module/class-level assignment reachable by the dotted path. Module-level
    `if`/`try` bodies count, since a guarded definition is still a definition."""
    def children(nodes: list[ast.stmt]) -> list[ast.stmt]:
        out: list[ast.stmt] = []
        for nd in nodes:
            out.append(nd)
            if isinstance(nd, (ast.If, ast.Try)):
                for block in (getattr(nd, "body", []), getattr(nd, "orelse", []),
                              getattr(nd, "finalbody", [])):
                    out.extend(children(block))
                for h in getattr(nd, "handlers", []):
                    out.extend(children(h.body))
        return out

    scope: list[ast.stmt] = tree.body
    parts = dotted.split(".")
    for k, part in enumerate(parts):
        hit = None
        for nd in children(scope):
            if isinstance(nd, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) \
                    and nd.name == part:
                hit = nd
                break
            if k == len(parts) - 1 and isinstance(nd, (ast.Assign, ast.AnnAssign)):
                targets = nd.targets if isinstance(nd, ast.Assign) else [nd.target]
                if any(isinstance(t, ast.Name) and t.id == part for t in targets):
                    return True
        if hit is None:
            return False
        scope = getattr(hit, "body", [])
    return True


def _find_function(tree: ast.Module, dotted: str) -> ast.FunctionDef | None:
    scope: list[ast.stmt] = tree.body
    node = None
    for part in dotted.split("."):
        node = next((nd for nd in scope
                     if isinstance(nd, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
                     and nd.name == part), None)
        if node is None:
            return None
        scope = node.body
    return node if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) else None


def _dotted(expr: ast.expr) -> str:
    if isinstance(expr, ast.Name):
        return expr.id
    if isinstance(expr, ast.Attribute):
        inner = _dotted(expr.value)
        return f"{inner}.{expr.attr}" if inner else expr.attr
    if isinstance(expr, ast.Call):
        return _dotted(expr.func)
    return ""


def _check_order(fn: ast.FunctionDef, names: list[str]) -> str | None:
    """Each named call occurs in `fn`; their first occurrences are in the stated order; and the
    first runs unconditionally, so the order is a property of every run and not of one branch."""
    parents: dict[ast.AST, ast.AST] = {}
    for nd in ast.walk(fn):
        for ch in ast.iter_child_nodes(nd):
            parents[ch] = nd
    calls = sorted(((nd.lineno, nd.col_offset, _dotted(nd.func), nd)
                    for nd in ast.walk(fn) if isinstance(nd, ast.Call)),
                   key=lambda t: (t[0], t[1]))
    firsts = []
    for want in names:
        hit = next((c for c in calls if c[2] == want or c[2].endswith("." + want)), None)
        if hit is None:
            return f"no call to `{want}` in `{fn.name}`"
        firsts.append(hit)
    for a, b, wa, wb in zip(firsts, firsts[1:], names, names[1:]):
        if (a[0], a[1]) >= (b[0], b[1]):
            return f"`{wa}` does not precede `{wb}` in `{fn.name}` (lines {a[0]} and {b[0]})"
    # Loops and a `try` body run their statements in order on every pass; a branch, a handler and a
    # `try`'s `else` do not, so an order that starts there holds on one path only.
    child: ast.AST = firsts[0][3]
    while child is not fn:
        nd = parents[child]
        conditional = isinstance(nd, (ast.If, ast.IfExp, ast.Match, ast.ExceptHandler)) or (
            isinstance(nd, ast.Try) and any(child is s for s in nd.orelse))
        if conditional:
            return f"`{names[0]}` is conditional in `{fn.name}`; the order would hold on one branch"
        child = nd
    return None


@dataclass
class Context:
    """Everything the resolvers read, loaded once. Tests build one over mutated texts."""
    repo: Path = REPO
    doc_text: str | None = None
    _gates: dict | None = None
    _gap_ids: set[str] | None = None
    _asts: dict[str, ast.Module] = field(default_factory=dict)

    def read(self, rel: str) -> str | None:
        p = self.repo / rel
        return p.read_text(encoding="utf-8") if p.is_file() else None

    def ast(self, rel: str) -> ast.Module | None:
        if rel not in self._asts:
            src = self.read(rel)
            if src is None:
                return None
            self._asts[rel] = ast.parse(src)
        return self._asts[rel]

    @property
    def gates(self) -> dict:
        if self._gates is None:
            with (self.repo / "config" / "gates.toml").open("rb") as fh:
                self._gates = tomllib.load(fh)
        return self._gates

    @property
    def gap_ids(self) -> set[str]:
        if self._gap_ids is None:
            ids: set[str] = set()
            for p in sorted((self.repo / "reports" / "gaps").glob("*.json")):
                for e in json.loads(p.read_text(encoding="utf-8")):
                    if isinstance(e, dict) and "id" in e:
                        ids.add(str(e["id"]))
            wr = self.read("WORK_REVIEW.md") or ""
            ids.update(re.findall(r"\bWR-\d+\b", wr))
            self._gap_ids = ids
        return self._gap_ids

    @property
    def doc(self) -> str:
        return self.doc_text if self.doc_text is not None else (self.read("doc/module-contracts.md")
                                                                or "")

    def _section_rows(self, heading: str, row: str) -> dict[str, str]:
        out: dict[str, str] = {}
        inside = False
        for line in self.doc.splitlines():
            if line.startswith("## "):
                inside = heading in line
            elif inside and (m := re.match(row, line)):
                out[m.group(1)] = line
        return out

    @property
    def findings(self) -> dict[str, str]:
        """`CF-NN -> row text`, from the doc's findings register."""
        return self._section_rows("Findings register", r"^\|\s*(CF-\d{2})\s*\|")

    @property
    def doc_theorems(self) -> dict[str, str]:
        """Theorem names the doc's theorem table quotes."""
        return self._section_rows("What the Lean file proves", r"^\|\s*`([^`]+)`\s*\|")


def _resolve(ctx: Context, tag: str, value: str, decl: Decl, spec: Spec) -> str | None:
    """`None` when the tag resolves, else why it does not."""
    if tag == "enforced":
        path, _, sym = value.partition("::")
        src = ctx.read(path)
        if src is None:
            return f"no file `{path}`"
        if not sym:
            return "`@enforced` needs `path::symbol`: a file alone enforces nothing"
        sym = re.sub(r"\[.*\]$", "", sym)
        if path.endswith(".py"):
            tree = ctx.ast(path)
            return None if tree and _py_symbol(tree, sym) else f"`{sym}` is not defined in `{path}`"
        return None if sym in src else f"`{sym}` does not occur in `{path}`"
    if tag == "gate":
        cur = ctx.gates
        for part in value.split("."):
            if not isinstance(cur, dict) or part not in cur:
                return f"`{value}` is not a path in config/gates.toml"
            cur = cur[part]
        return None
    if tag == "measured":
        path, _, key = value.partition("::")
        src = ctx.read(path)
        if src is None:
            return f"no report `{path}`"
        keys = {m.get("key") for m in json.loads(src).get("measurements", [])}
        return None if key in keys else f"`{key}` is not a measurement in `{path}`"
    if tag == "order":
        m = ORDER_RE.match(value)
        if not m:
            return "`@order` reads `path::function : a < b < ...`"
        path, fn_name, chain = m.groups()
        tree = ctx.ast(path)
        if tree is None:
            return f"no file `{path}`"
        fn = _find_function(tree, fn_name)
        if fn is None:
            return f"no function `{fn_name}` in `{path}`"
        names = [c.strip() for c in chain.split("<")]
        return _check_order(fn, names) if len(names) >= 2 else "`@order` needs two calls"
    if tag == "gap":
        if not GAP_RE.match(value):
            return f"`{value}` is not a GAP or WR id"
        return None if value in ctx.gap_ids else f"`{value}` is in no gap ledger and no WR entry"
    if tag == "prose":
        m = PROSE_RE.match(value)
        if not m:
            return '`@prose` reads `path "verbatim phrase"`'
        src = ctx.read(m.group(1))
        if src is None:
            return f"no file `{m.group(1)}`"
        norm = lambda s: " ".join(s.split())  # noqa: E731
        return None if norm(m.group(2)) in norm(src) else \
            f"`{m.group(1)}` does not say \"{m.group(2)}\""
    if tag in ("violated", "see"):
        if not FINDING_RE.match(value):
            return f"`{value}` is not a CF id"
        return None if value in ctx.findings else \
            f"`{value}` is not in doc/module-contracts.md's findings register"
    if tag == "serves":
        if decl.kind != "theorem":
            return "`@serves` belongs on a theorem"
        known = {d.clause for d in spec.clauses} | set(ctx.findings)
        return None if value in known else f"`{value}` is neither a clause here nor a finding"
    if tag == "headline":
        return None if decl.kind == "theorem" else "`@headline` belongs on a theorem"
    if tag == "risk":
        if not RISK_RE.match(value):
            return f"`{value}` is not a risk id"
        wp = ctx.read("whitepaper.md") or ""
        return None if re.search(rf"^\| {value} \|", wp, re.M) else \
            f"`{value}` is not in whitepaper §10's risk table"
    if tag == "upstream":
        return None if UPSTREAM_RE.match(value) else \
            "`@upstream` reads `scmd-bench-v2@<sha>:<path>[::symbol]`"
    if tag == "branch":
        return None if BRANCH_RE.match(value) else \
            "`@branch` reads `corpus/{constitution,v5d-view}@<sha>:<path> state=<state>`"
    if tag == "planned":
        return None if value else "`@planned` needs a reference"
    if tag == "clause":
        if not CLAUSE_RE.match(value):
            return f"`{value}` is not `MC.<AREA>.<NN>`"
        return None if decl.kind in CLAUSE_KINDS else f"a clause cannot be a `{decl.kind}`"
    if tag == "mirror":
        return _check_mirror(spec, decl, value)
    return f"unknown tag `@{tag}`"


def _lean_literal(rhs: str) -> object:
    rhs = rhs.strip()
    if rhs in ("true", "false"):
        return rhs == "true"
    if re.fullmatch(r"\d+", rhs):
        return int(rhs)
    if re.fullmatch(r'"[^"\\]*"', rhs):
        return rhs[1:-1]
    if rhs.startswith("[") and rhs.endswith("]"):
        inner = rhs[1:-1].strip()
        return [] if not inner else [_lean_literal(x) for x in inner.split(",")]
    raise ValueError(f"not a literal: {rhs!r}")


def _check_mirror(spec: Spec, decl: Decl, value: str) -> str | None:
    if not MIRROR_RE.match(value):
        return f"`{value}` is not `scmd.common.<module>.<NAME>`"
    if decl.kind != "def":
        return "`@mirror` belongs on a `def`"
    line = spec.text.splitlines()[decl.line - 1]
    m = re.match(r"^\s*def\s+\S+\s*:\s*[^:=]+:=\s*(.+?)\s*$", line)
    if not m:
        return f"`{decl.name}` is not a one-line literal definition"
    try:
        lean_value = _lean_literal(m.group(1))
    except ValueError as exc:
        return str(exc)
    modname, _, attr = value.rpartition(".")
    py_value = getattr(importlib.import_module(modname), attr, None)
    if isinstance(py_value, tuple):
        py_value = list(py_value)
    if py_value is None:
        return f"`{value}` does not exist"
    if type(py_value) is not type(lean_value) or py_value != lean_value:
        return f"`{decl.name}` is {lean_value!r} here and {py_value!r} in `{value}`"
    return None


# ══ the checks ════════════════════════════════════════════════════════════════════════════════════
def problems(text: str | None = None, *, ctx: Context | None = None,
             register_text: str | None = None, toolchain_text: str | None = None) -> list[str]:
    """Every way the spec and the tree disagree. Empty means the spec's tags all hold."""
    text = SPEC.read_text(encoding="utf-8") if text is None else text
    ctx = ctx or Context()
    out: list[str] = []
    try:
        spec = parse(text)
    except ValueError as exc:
        return [f"lex: {exc}"]

    # the pin and the shape of the file
    tc = (TOOLCHAIN.read_text(encoding="utf-8") if toolchain_text is None else toolchain_text)
    pinned = getattr(importlib.import_module("scmd.common.schemas"), "PINNED_LEAN_TOOLCHAIN")
    if tc.strip() != pinned:
        out.append(f"spec/lean-toolchain says {tc.strip()!r}; the project pins {pinned!r}")
    code_lines = [ln.strip() for ln in spec.code.splitlines() if ln.strip()]
    if not code_lines or code_lines[0] != "namespace SCMD" or code_lines[-1] != "end SCMD":
        out.append("the spec must open with `namespace SCMD` and close with `end SCMD`")
    for word in FORBIDDEN_WORDS:
        for m in re.finditer(rf"(?<![\w.']){re.escape(word)}(?![\w'])", spec.code):
            out.append(f"forbidden `{word}` at line {spec.code.count(chr(10), 0, m.start()) + 1}")
    for sub in FORBIDDEN_SUBSTRINGS:
        if sub in spec.code:
            out.append(f"forbidden `{sub}`")
    for m in re.finditer(r"^\s*#\w+", spec.code, re.M):
        out.append(f"a `#` command at line {spec.code.count(chr(10), 0, m.start()) + 1}: the "
                   "spec states; the lean-tier test does the checking")
    for line, head in spec.loose_tags:
        out.append(f"tags on a docstring that belongs to no declaration (line {line}: {head!r})")

    # tags
    seen: dict[str, Decl] = {}
    for d in spec.decls:
        for tag, value in d.tags:
            if tag not in KNOWN_TAGS:
                out.append(f"{d.full}: unknown tag `@{tag}`")
                continue
            if (why := _resolve(ctx, tag, value, d, spec)) is not None:
                out.append(f"{d.full}: @{tag} {value}: {why}")
        if (cid := d.clause) is not None:
            if len(d.values("clause")) > 1:
                out.append(f"{d.full}: more than one `@clause`")
            if cid in seen:
                out.append(f"{cid} is declared twice ({seen[cid].full} and {d.full})")
            seen[cid] = d
            if d.status == "none":
                out.append(f"{cid} ({d.full}) carries no status tag")
            present = {t for t, _ in d.tags}
            if "planned" in present and present & {"enforced", "gate", "measured", "order"}:
                out.append(f"{cid}: a planned clause cannot also be enforced")
        elif d.tags and not d.values("mirror") and d.kind != "theorem":
            out.append(f"{d.full}: tags without `@clause`")

    mirrored = {v for d in spec.mirrors() for v in d.values("mirror")}
    if missing := sorted(REQUIRED_MIRRORS - mirrored):
        out.append(f"constants no longer mirrored: {', '.join(missing)}")

    # findings: every one the doc defines is cited, or says why not
    cited = {v for d in spec.decls for t, v in d.tags if t in ("violated", "see", "serves")}
    if not ctx.findings:
        out.append("doc/module-contracts.md has no findings register the parser can read")
    for fid, row in ctx.findings.items():
        if fid not in cited and "(no clause)" not in row:
            out.append(f"{fid} is cited by no clause; cite it or mark its row `(no clause)`")

    # the doc's theorem table names theorems that exist, and every headline theorem appears in it
    theorem_names = {d.name for d in spec.theorems}
    for name in ctx.doc_theorems:
        if name not in theorem_names:
            out.append(f"doc/module-contracts.md §7 quotes `{name}`, "
                       "which is no theorem in the spec")
    for d in spec.theorems:
        if d.values("headline") and d.name not in ctx.doc_theorems:
            out.append(f"headline theorem `{d.name}` is missing from doc/module-contracts.md §7")

    if register_text is not None and register_text != render_register(spec, ctx):
        out.append("doc/module-contracts-register.md is stale: run "
                   "`python tools/spec_contracts.py --write`")
    return out


# ══ freshness probes ══════════════════════════════════════════════════════════════════════════════
def _matched_fields(ctx: Context) -> list[str]:
    tree = ctx.ast("scmd/train/run.py")
    for nd in tree.body if tree else []:
        if isinstance(nd, (ast.Assign, ast.AnnAssign)):
            targets = nd.targets if isinstance(nd, ast.Assign) else [nd.target]
            if any(isinstance(t, ast.Name) and t.id == "MATCHED_FIELDS" for t in targets) and \
                    isinstance(nd.value, ast.Tuple):
                return [e.value for e in nd.value.elts if isinstance(e, ast.Constant)]
    raise LookupError("MATCHED_FIELDS is no longer a literal tuple in scmd/train/run.py")


def _imports_scmd_lean(ctx: Context, rel: str) -> bool:
    tree = ctx.ast(rel)
    for nd in ast.walk(tree) if tree else []:
        if isinstance(nd, ast.ImportFrom) and (nd.module or "").startswith("scmd.lean"):
            return True
        if isinstance(nd, ast.Import) and any(a.name.startswith("scmd.lean") for a in nd.names):
            return True
    return False


#: A finding the tree can show mechanically. Each probe returns True while the finding still holds;
#: when a fix lands the probe flips, and the unit test names the finding so the register moves with
#: the code — `xfail_strict`'s reasoning, without an xfail that would need a GAP id.
FRESHNESS = {
    "CF-09": ("tok/align.py still imports scmd.lean",
              lambda ctx: _imports_scmd_lean(ctx, "scmd/tok/align.py")),
    "CF-13": ("dropout_dec is still absent from MATCHED_FIELDS",
              lambda ctx: "dropout_dec" not in _matched_fields(ctx)),
}


def stale_findings(ctx: Context | None = None) -> list[str]:
    ctx = ctx or Context()
    return [f"{fid} appears fixed ({why} is no longer true): update doc/module-contracts.md's "
            "findings register and the clauses that cite it"
            for fid, (why, probe) in FRESHNESS.items() if not probe(ctx)]


# ══ the generated register ════════════════════════════════════════════════════════════════════════
def _cell(s: str) -> str:
    return s.replace("|", "\\|")


def render_register(spec: Spec | None = None, ctx: Context | None = None) -> str:
    spec = spec or parse(SPEC.read_text(encoding="utf-8"))
    clauses = sorted(spec.clauses, key=lambda d: (AREAS.index(d.clause.split(".")[1]), d.clause))
    counts: dict[str, int] = {}
    for d in clauses:
        counts[d.status] = counts.get(d.status, 0) + 1
    lines = [
        "# Module contracts — the clause register",
        "",
        "Generated from `spec/SCMDContracts.lean` by `python tools/spec_contracts.py --write`. Do "
        "not edit: `tests/unit/test_spec_contracts.py` fails when this file and the spec disagree. "
        "The prose, the protocols and the findings register are in `doc/module-contracts.md`.",
        "",
        "A clause's status is its strongest tag: violated, then enforced / gated / measured / "
        "ordered (the tree checks it), then planned (not in force), then upstream / branch "
        "(checked outside this branch), then prose-only.",
        "",
        "## Counts",
        "",
        "| status | clauses |",
        "|---|---|",
    ]
    for _, label in STATUS_ORDER:
        if label in counts:
            lines.append(f"| {label} | {counts[label]} |")
    lines += [f"| **total** | **{len(clauses)}** |", "", "## Clauses", "",
              "| id | statement | Lean declaration | status | evidence |", "|---|---|---|---|---|"]
    for d in clauses:
        ev = "<br>".join(f"`@{t} {_cell(v)}`" for t, v in d.tags if t not in ("clause",))
        lines.append(f"| `{d.clause}` | {_cell(d.statement)} | `{d.full}` | {d.status} | {ev} |")
    lines += ["", "## Theorems", "",
              "Every theorem is elaborated and axiom-audited by the `lean` tier: each may rest "
              "only on `propext`, `Classical.choice` and `Quot.sound`.", "",
              "| theorem | headline | serves | statement |", "|---|---|---|---|"]
    for d in spec.theorems:
        serves = ", ".join(f"`{v}`" for v in d.values("serves")) or "—"
        head = "yes" if d.values("headline") else ""
        lines.append(f"| `{d.full}` | {head} | {serves} | {_cell(d.statement)} |")
    return "\n".join(lines) + "\n"


# ══ CLI ═══════════════════════════════════════════════════════════════════════════════════════════
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--check", action="store_true", help="print every problem; exit 1 on any")
    g.add_argument("--write", action="store_true", help="regenerate the clause register")
    args = ap.parse_args(argv)
    if str(REPO) not in sys.path:
        sys.path.insert(0, str(REPO))
    if args.write:
        REGISTER.write_text(render_register(), encoding="utf-8")
        print(f"wrote {REGISTER.relative_to(REPO)}")
        return 0
    probs = problems(register_text=REGISTER.read_text(encoding="utf-8")
                     if REGISTER.is_file() else "") + stale_findings()
    for p in probs:
        print(p)
    print(f"{len(probs)} problem(s)")
    return 1 if probs else 0


if __name__ == "__main__":
    raise SystemExit(main())
