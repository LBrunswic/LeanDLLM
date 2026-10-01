"""Organise the module contracts: the taxonomy sidecar of `spec/SCMDContracts.lean`.

WHY THIS EXISTS
───────────────
The spec files each clause under one AREA and gives it one status. That answers two questions:
where the clause is filed, and whether it is broken. The maintainer asked three more (2026-09-30):

  * SCOPE: what the clause is about. That can be a package, a seam between two modules, one
    function, a persisted artifact, the corpus, a run, a pair of runs, and so on.
  * TYPE: what kind of constraint it is. That can be shape, identity, order, soundness, and so on.
  * CLASS: whether it is boilerplate, intent-carrying or structural.
    - boilerplate: any well-engineered pipeline states it;
    - intent-carrying: it exists because of SCMD's thesis, risks or task definition;
    - structural: its content is a relationship between modules, not merely a type or a runtime
      check.

Those are judgements, so they live in a hand-written sidecar, `spec/contracts-taxonomy.toml`,
keyed by clause id. The sidecar also records how each clause conforms to the code, which splits the
spec's single `violated` status into kinds: a defect, a broken import rule, a guard that checks the
wrong expression, a pending ruling, and so on.

Two further facets are not judgements. They are derived here from the spec itself, so they cannot
drift:

  * DEPTH: how much the Lean adds.
    - P0: the clause is only a name, a type or a constant.
    - P1: a Prop that no theorem touches.
    - P2: a theorem proves something about it.
    - P3: a `@headline` theorem, one the spec itself says has content, touches it.
  * EVIDENCE: what the tree runs to check the clause: a test, a gate, a measurement or an order.
    When the only citation is a function that exists, the evidence reads "code only".

A theorem "touches" a clause in three cases:
  * it declares `@serves` for the clause;
  * it names the clause's declaration;
  * it names a helper definition that names the declaration (one hop). `Train.Reach` wraps
    `Train.Next` that way, for example.

The page `doc/module-contracts-taxonomy.md` is generated from the spec and the sidecar.
`tests/unit/test_contracts_taxonomy.py` requires the committed page to equal a fresh render. It
also requires every clause to have exactly one row, and every value to come from its vocabulary.

    python tools/contracts_taxonomy.py --check     # print every problem; exit 1 if there is one
    python tools/contracts_taxonomy.py --write     # regenerate doc/module-contracts-taxonomy.md
    python tools/contracts_taxonomy.py --imports   # the measured package import graph (markdown)

stdlib only. The unit tier runs it on any interpreter.
"""

from __future__ import annotations

import argparse
import ast
import re
import sys
import tomllib
from collections import Counter
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
import spec_contracts as sc  # noqa: E402

REPO = sc.REPO
TAXONOMY = REPO / "spec" / "contracts-taxonomy.toml"
PAGE = REPO / "doc" / "module-contracts-taxonomy.md"

# ══ the vocabularies ══════════════════════════════════════════════════════════════════════════════
#: Each facet's closed vocabulary, in display order, with the definition the page prints.
SCOPES = {
    "repo": "between repositories or branches: the builder, the constitution branch",
    "package": "a whole package: what it may import or spawn, and what it owns",
    "seam": "one module's output that another module reads as input",
    "unit": "one function, class or file",
    "artifact": "a persisted format: its layout, identity or schema version",
    "corpus": "the rows as a population: a property of every row, or of their distribution",
    "run": "one process's lifecycle: a training run or an evaluation campaign",
    "experiment": "a relation between runs, such as two matched arms",
    "config": "configuration values and their defaults",
    "system": "the whole pipeline, composed from its seams",
    "process": "how evidence is produced: tests, negative controls, gates",
}
TYPES = {
    "shape": "layout, dtype, width or bound of data",
    "identity": "content ids, digests, keys, provenance, immutability",
    "version": "schema majors and compatibility between versions",
    "dependency": "who may import, spawn or call whom",
    "order": "what must happen before what: a state machine or a call order",
    "functional": "the input-to-output relation of a computation, or two implementations agreeing",
    "refusal": "reject rather than default or truncate (fail closed)",
    "determinism": "purity, seeding, bitwise reproducibility",
    "symmetry": "invariance or equivariance under a transformation",
    "soundness": "logical validity of the task: sufficiency, admissibility, verification",
    "coverage": "completeness: every X is in Y, every row is accounted for",
    "statistical": "a measured bound on a population: a rate, uniformity, near-duplicates",
    "termination": "bounded steps or rounds, and progress",
}
CLASSES = {
    "structural": "its content is a relationship between modules or repositories: ownership, "
                  "dependency direction, dataflow (who produces what for whom), division of "
                  "labour, hand-off order, or how the seams compose",
    "intent": "it exists because of SCMD's thesis (C1-C3), its risk register (R1-R11) or its task "
              "definition. Changing it changes what the project claims or measures",
    "boilerplate": "any well-engineered ML or data pipeline would state it. Breaking it is a bug, "
                   "not a threat to a claim",
}
MODES = {
    "normative": "states what must hold",
    "as-is": "models the code's current behaviour, defect included. Its `violated` tag marks the "
             "defect it models, not a failure to model it",
}
CONFORMANCE = {
    "holds": "satisfied, with executable evidence",
    "holds-sampled": "satisfied on a measured sample, not shown for every row or case",
    "holds-unchecked": "satisfied today by reading or by scan; nothing executable checks it",
    "wrong-guard": "the property holds, but the guard that exists checks another expression",
    "unguarded-risk": "nothing checks it, and a configuration that is reachable would break it",
    "defect": "the code does the wrong thing at run time",
    "dependency-breach": "an import or ownership rule is broken",
    "doc-drift": "prose, a docstring or a comment contradicts the code",
    "decision-pending": "no code change can settle it without a maintainer ruling",
    "coverage-gap": "the tests leave part of the statement unexercised",
    "external": "checked only in another repository or branch",
    "planned": "not in force",
}
#: The class rule, applied in this order. It is printed on the page and in the sidecar's header.
CLASS_RULE = (
    "structural, if the clause's content is a relationship between modules or repositories. It "
    "stays structural even with every value in it replaced by an opaque token",
    "otherwise intent, if a well-engineered pipeline without SCMD's claims, risks or task "
    "definition would state it differently, or not at all",
    "otherwise boilerplate",
)
DEPTHS = {
    "P0": "a name, a type or a constant; no Prop, and no theorem touches it",
    "P1": "a Prop that restates the clause; no theorem touches it",
    "P2": "a theorem proves something about it; no `@headline` theorem touches it",
    "P3": "a `@headline` theorem touches it",
}
ROW_KEYS = {"subject", "scope", "type", "class", "also", "mode", "conformance", "why"}
#: Optional: where the judged conformance disagrees with the spec's own tags, say why. Without
#: it, a disagreement is a problem. With it, the disagreement is listed on the page, so it is
#: never silent in either direction.
OPTIONAL_KEYS = {"disputes"}
VIOLATIONS = {"defect", "dependency-breach", "wrong-guard"}


# ══ loading and checking ══════════════════════════════════════════════════════════════════════════
def load(text: str | None = None) -> dict[str, Any]:
    return tomllib.loads(TAXONOMY.read_text(encoding="utf-8") if text is None else text)


def problems(tax_text: str | None = None, spec_text: str | None = None, *,
             page_text: str | None = None) -> list[str]:
    """Every way the sidecar disagrees with the spec or with its own vocabularies. Empty means
    each clause has exactly one well-formed row."""
    try:
        tax = load(tax_text)
    except tomllib.TOMLDecodeError as exc:
        return [f"toml: {exc}"]
    spec = sc.parse(sc.SPEC.read_text(encoding="utf-8") if spec_text is None else spec_text)
    by_id = {d.clause: d for d in spec.clauses}
    rows: dict[str, Any] = tax.get("clause", {})
    out: list[str] = []
    if tax.get("schema") != 1:
        out.append(f"schema must be 1, not {tax.get('schema')!r}")
    out += [f"{cid}: in the spec, but has no taxonomy row" for cid in by_id if cid not in rows]
    out += [f"{cid}: has a taxonomy row, but the spec declares no such clause"
            for cid in rows if cid not in by_id]
    for cid, row in rows.items():
        if cid not in by_id:
            continue
        where = f"{cid}:"
        if not ROW_KEYS <= set(row) <= ROW_KEYS | OPTIONAL_KEYS:
            out.append(f"{where} keys must be {sorted(ROW_KEYS)} plus optionally "
                       f"{sorted(OPTIONAL_KEYS)}; missing {sorted(ROW_KEYS - set(row))}, unknown "
                       f"{sorted(set(row) - ROW_KEYS - OPTIONAL_KEYS)}")
            continue
        disputes = row.get("disputes", [])
        if not isinstance(disputes, list) or not all(str(x).strip() for x in disputes):
            out.append(f"{where} `disputes` must be a list of non-empty reasons")
            disputes = []
        for key, vocab, many in (("scope", SCOPES, False), ("type", TYPES, True),
                                 ("class", CLASSES, False), ("also", CLASSES, True),
                                 ("mode", MODES, False), ("conformance", CONFORMANCE, True)):
            vals = row[key] if many else [row[key]]
            if many and not isinstance(row[key], list):
                out.append(f"{where} {key} must be a list")
                continue
            bad = [v for v in vals if v not in vocab]
            if bad:
                out.append(f"{where} {key} {bad} is outside its vocabulary")
        if not row["type"]:
            out.append(f"{where} type needs at least one value, the primary first")
        if not row["conformance"]:
            out.append(f"{where} conformance needs at least one value, the primary first")
        if row["class"] in row["also"]:
            out.append(f"{where} `also` repeats the primary class {row['class']!r}")
        if not str(row["why"]).strip() or not str(row["subject"]).strip():
            out.append(f"{where} `subject` and `why` must say something")
        # The judged conformance must not contradict the spec's own tags, unless it says why.
        d = by_id[cid]
        tags = {t for t, _ in d.tags}
        conf = set(row["conformance"])
        if "violated" in tags and "holds" in conf and not disputes:
            out.append(f"{where} the spec tags it @violated, so conformance cannot be `holds` "
                       "without `disputes`")
        if "violated" not in tags and conf & VIOLATIONS and not disputes:
            out.append(f"{where} conformance {sorted(conf & VIOLATIONS)} names a violation the "
                       "spec does not tag @violated, and `disputes` does not say why")
        if "external" in conf and not tags & {"upstream", "branch"}:
            out.append(f"{where} `external` needs an @upstream or @branch tag in the spec")
        if "planned" in conf and not tags & {"planned", "branch"}:
            out.append(f"{where} `planned` needs a @planned tag, or a @branch that defers it")
        if row["mode"] == "as-is" and "violated" not in tags:
            out.append(f"{where} an as-is clause models a defect, so the spec must tag it "
                       "@violated")
    if page_text is not None and page_text != render(spec, tax):
        out.append(f"{PAGE.relative_to(REPO)} is stale: run `python tools/contracts_taxonomy.py "
                   "--write`")
    return out


# ══ the derived facets ════════════════════════════════════════════════════════════════════════════
def _blocks(spec: sc.Spec) -> dict[str, str]:
    """Each declaration's code (comments and strings blanked), up to the next declaration."""
    decls = sorted(spec.decls, key=lambda d: d.offset)
    ends = [d.offset for d in decls[1:]] + [len(spec.code)]
    return {d.full: spec.code[d.offset:end] for d, end in zip(decls, ends)}


def _names(block: str, name: str, *, dotted: bool = False) -> bool:
    """`block` mentions `name` as a whole identifier, qualified or not. With `dotted`, a use in
    dot notation also counts: `p.Valid` names `Protocol.Valid`."""
    if re.search(r"(?<![\w'])(?:[\w']+\.)*" + re.escape(name) + r"(?![\w'])", block):
        return True
    last = name.rsplit(".", 1)[-1]
    return dotted and "." in name and re.search(
        r"[\w')\]]\." + re.escape(last) + r"(?![\w'])", block) is not None


def _body(block: str) -> str:
    """A declaration's code without its own keyword and name, so it never names itself."""
    return re.sub(r"^\s*\S+\s+\S+", "", block, count=1)


def depth(spec: sc.Spec) -> dict[str, tuple[str, list[str]]]:
    """Each clause's depth, with the theorems that touch it. Dot notation counts only inside the
    clause's own namespace, where it cannot be another namespace's `Valid`."""
    blocks = _blocks(spec)
    clause_names = {d.full for d in spec.clauses}
    out: dict[str, tuple[str, list[str]]] = {}
    for d in spec.clauses:
        own = blocks[d.full]
        head = re.split(r":=|\bwhere\b", own, maxsplit=1)[0]
        is_prop = re.search(r":\s*Prop\s*$", head.strip()) is not None or "→ Prop" in head
        home = d.full[: -len(d.name)]

        def mentions(decl: sc.Decl, name: str) -> bool:
            return _names(_body(blocks[decl.full]), name, dotted=decl.full.startswith(home))

        helpers = [h.name for h in spec.decls
                   if h.kind != "theorem" and h.full not in clause_names and mentions(h, d.name)]
        touching = [t for t in spec.theorems
                    if d.clause in t.values("serves")
                    or any(mentions(t, n) for n in (d.name, *helpers))]
        if any(t.values("headline") for t in touching):
            level = "P3"
        elif touching:
            level = "P2"
        else:
            level = "P1" if is_prop else "P0"
        out[d.clause] = (level, [t.name for t in touching])
    return out


EXECUTABLE = ("test", "gate", "measured", "order")


def evidence(d: sc.Decl) -> str:
    """What the tree runs to check the clause, from its tags alone."""
    kinds: Counter[str] = Counter()
    for tag, value in d.tags:
        if tag == "enforced":
            kinds["test" if value.startswith("tests/") else "code"] += 1
        elif tag in ("gate", "measured", "order", "prose", "upstream", "branch", "planned"):
            kinds[tag] += 1
    ran = [k for k in EXECUTABLE if kinds[k]]
    if ran:
        return " + ".join(ran)
    for k, label in (("code", "code only"), ("prose", "prose"), ("upstream", "external"),
                     ("branch", "external"), ("planned", "planned")):
        if kinds[k]:
            return label
    return "none"


FALLBACK = ("code only", "prose", "external", "planned", "none")


def _evidence_key(e: str) -> tuple[int, int, str]:
    """Executable evidence first, the most kinds first; then the fallbacks, strongest first."""
    return (1, FALLBACK.index(e), e) if e in FALLBACK else (0, -e.count("+"), e)


# ══ the generated page ════════════════════════════════════════════════════════════════════════════
def _cell(s: Any) -> str:
    return str(s).replace("|", "\\|").replace("\n", " ")


def _crosstab(title: str, rows: list[str], cols: list[str],
              pairs: list[tuple[str, str]]) -> list[str]:
    c = Counter(pairs)
    lines = [f"| {title} | " + " | ".join(cols) + " | total |",
             "|---|" + "---:|" * (len(cols) + 1)]
    for r in rows:
        n = sum(c[(r, k)] for k in cols)
        if n:
            lines.append(f"| {r} | " + " | ".join(str(c[(r, k)] or "·") for k in cols)
                         + f" | {n} |")
    lines.append("| **total** | " + " | ".join(str(sum(c[(r, k)] for r in rows)) for k in cols)
                 + f" | **{len(pairs)}** |")
    return lines


def render(spec: sc.Spec | None = None, tax: dict[str, Any] | None = None) -> str:
    spec = spec or sc.parse(sc.SPEC.read_text(encoding="utf-8"))
    tax = tax if tax is not None else load()
    rows: dict[str, Any] = tax.get("clause", {})
    deep = depth(spec)
    clauses = sorted((d for d in spec.clauses if d.clause in rows),
                     key=lambda d: (sc.AREAS.index(d.clause.split(".")[1]), d.clause))
    classes = list(CLASSES)
    L = [
        "# Module contracts — the taxonomy",
        "",
        "Generated from `spec/SCMDContracts.lean` and `spec/contracts-taxonomy.toml` by `python "
        "tools/contracts_taxonomy.py --write`. Do not edit this page: "
        "`tests/unit/test_contracts_taxonomy.py` fails when it and its inputs disagree. The "
        "judgements are in the sidecar; the review that motivates them is "
        "`doc/module-contracts-review.md`.",
        "",
        f"The sidecar was judged at `{_cell(tax.get('judged_at', '?'))}`. Its scope, type, class, "
        "mode and conformance are judgements. The depth and evidence columns are derived from the "
        "spec, so they cannot drift.",
        "",
        "## The facets",
        "",
        "**Class.** Apply these rules in order; the first that applies decides:",
        "",
        *[f"{i}. {r}." for i, r in enumerate(CLASS_RULE, 1)],
        "",
        "A second class the clause also carries is listed under `also`.",
        "",
    ]
    for title, vocab in (("class", CLASSES), ("scope", SCOPES), ("type", TYPES),
                         ("mode", MODES), ("conformance", CONFORMANCE), ("depth", DEPTHS)):
        L += [f"| {title} | meaning |", "|---|---|"]
        L += [f"| `{k}` | {_cell(v)} |" for k, v in vocab.items()]
        L.append("")
    L += [
        "The evidence column is derived from the spec's tags. It lists every executable kind the "
        "clause cites: `test`, `gate`, `measured` and `order`. Without one of those it falls back "
        "to `code only` (a cited function exists), then `prose`, `external` or `planned`.",
        "",
        "## Counts",
        "",
        *_crosstab("class \\ depth", classes, list(DEPTHS),
                   [(rows[d.clause]["class"], deep[d.clause][0]) for d in clauses]),
        "",
        *_crosstab("scope \\ class", list(SCOPES), classes,
                   [(rows[d.clause]["scope"], rows[d.clause]["class"]) for d in clauses]),
        "",
        *_crosstab("primary type \\ class", list(TYPES), classes,
                   [(rows[d.clause]["type"][0], rows[d.clause]["class"]) for d in clauses]),
        "",
        *_crosstab("primary conformance \\ class", list(CONFORMANCE), classes,
                   [(rows[d.clause]["conformance"][0], rows[d.clause]["class"])
                    for d in clauses]),
        "",
        *_crosstab("evidence \\ class",
                   sorted({evidence(d) for d in clauses}, key=_evidence_key), classes,
                   [(evidence(d), rows[d.clause]["class"]) for d in clauses]),
        "",
    ]
    for cls in classes:
        mine = [d for d in clauses if rows[d.clause]["class"] == cls]
        L += [f"## {cls.capitalize()} clauses ({len(mine)})", "",
              "| id | subject | scope | type | also | depth | evidence | conformance | why |",
              "|---|---|---|---|---|---|---|---|---|"]
        for d in mine:
            r = rows[d.clause]
            mode = " *(as-is)*" if r["mode"] == "as-is" else ""
            L.append(
                f"| `{d.clause}` | {_cell(r['subject'])}{mode} | {r['scope']} | "
                f"{', '.join(r['type'])} | {', '.join(r['also']) or '—'} | "
                f"{deep[d.clause][0]} | {evidence(d)} | {', '.join(r['conformance'])} | "
                f"{_cell(r['why'])} |")
        L.append("")
    disputed = [d for d in clauses if rows[d.clause].get("disputes")]
    L += [f"## Where this taxonomy disagrees with the spec ({len(disputed)})", "",
          "The spec's status is its strongest tag. Each row below is a clause whose judged "
          "conformance says otherwise, and why. Each is a correction the spec should take, or a "
          "judgement the maintainer should overrule.", ""]
    if disputed:
        L += ["| id | the spec says | judged | why |", "|---|---|---|---|"]
        L += [f"| `{d.clause}` | {d.status} | {', '.join(rows[d.clause]['conformance'])} | "
              + "<br>".join(_cell(x) for x in rows[d.clause]["disputes"]) + " |"
              for d in disputed]
    else:
        L.append("None.")
    L.append("")
    return "\n".join(L)


# ══ the measured import graph ═════════════════════════════════════════════════════════════════════
#: The import rules the spec declares, by package pair. Everything else is undeclared.
DECLARED = {
    ("tok", "lean"): "forbidden · MC.TOK.07",
    ("model", "lean"): "forbidden · MC.ARC.09",
    ("model", "data"): "forbidden · MC.ARC.09",
    ("model", "tok"): "forbidden · MC.ARC.09",
    ("train", "lean"): "forbidden · MC.TRN.08",
    ("train", "eval"): "forbidden · MC.TRN.08",
    ("eval", "rl"): "forbidden · MC.EVL.07",
    ("eval", "lean"): "lazy only · MC.EVL.07",
}


def import_graph(root: Path) -> dict[tuple[str, str], dict[str, list[str]]]:
    """Every import of one `scmd` package by another. Each is `top` (module level) or `lazy`
    (inside a function body), with its `file:line`."""
    edges: dict[tuple[str, str], dict[str, list[str]]] = {}
    for f in sorted(root.rglob("*.py")):
        rel = f.relative_to(root.parent)
        if len(rel.parts) < 3:
            continue
        src = rel.parts[1]
        tree = ast.parse(f.read_text(encoding="utf-8"))
        lazy: set[int] = set()
        for fn in ast.walk(tree):
            if isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
                lazy.update(id(n) for n in ast.walk(fn) if n is not fn)
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                mods = [a.name for a in n.names]
            elif isinstance(n, ast.ImportFrom) and n.level:
                base = list(rel.parts[:-1])[: len(rel.parts) - n.level]
                mods = [".".join(base + ([n.module] if n.module else []))]
            elif isinstance(n, ast.ImportFrom) and n.module:
                mods = [n.module]
            else:
                continue
            for m in mods:
                parts = m.split(".")
                if parts[0] == root.name and len(parts) > 1 and parts[1] != src:
                    kind = "lazy" if id(n) in lazy else "top"
                    edges.setdefault((src, parts[1]), {"top": [], "lazy": []})[kind].append(
                        f"{rel}:{n.lineno}")
    return edges


def render_imports(root: Path | None = None) -> str:
    root = root or (REPO / "scmd")
    edges = import_graph(root)
    L = ["| from | to | top-level | lazy | declared | files |", "|---|---|---:|---:|---|---|"]
    for (a, b), v in sorted(edges.items()):
        files = Counter(s.rsplit(":", 1)[0].split("/", 2)[-1] for s in v["top"] + v["lazy"])
        rule = DECLARED.get((a, b), "undeclared")
        breach = (rule.startswith("forbidden")
                  or (rule.startswith("lazy only") and v["top"]))
        L.append(f"| {a} | {b} | {len(v['top'])} | {len(v['lazy'])} | "
                 f"{'**' + rule + '**' if breach else rule} | "
                 + ", ".join(f"`{k}` {n}" for k, n in sorted(files.items())) + " |")
    return "\n".join(L) + "\n"


# ══ CLI ═══════════════════════════════════════════════════════════════════════════════════════════
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--check", action="store_true", help="print every problem; exit 1 on any")
    g.add_argument("--write", action="store_true", help="regenerate the taxonomy page")
    g.add_argument("--imports", action="store_true", help="print the measured import graph")
    args = ap.parse_args(argv)
    if args.imports:
        print(render_imports(), end="")
        return 0
    if args.write:
        PAGE.write_text(render(), encoding="utf-8")
        print(f"wrote {PAGE.relative_to(REPO)}")
        return 0
    probs = problems(page_text=PAGE.read_text(encoding="utf-8") if PAGE.is_file() else "")
    for p in probs:
        print(p)
    print(f"{len(probs)} problem(s)")
    return 1 if probs else 0


if __name__ == "__main__":
    raise SystemExit(main())
