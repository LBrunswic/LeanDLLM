"""X-094 WP-X1: the exporter. PROMPT records per (population, condition), and the unique-prompt sets the
generators read. NOT A GATED MEASUREMENT (doc §0.5, D5).

    python tools/x094/export.py build --pin v5e      # v5e_test1000, OPEN + BASE + ANON
    python tools/x094/export.py build --pin v6b      # the five v6b slices (ANON on mathlib only)
    python tools/x094/export.py sets                 # headline / all / pilot sets + the count check
    python tools/x094/export.py identity             # U-6 against SCMD's own recorded slots

WHAT ONE RECORD IS (`tools/x094/contract.py` PROMPT_FIELDS; `validate_prompt` on every record, a
record that fails it REFUSES the whole export, never a skipped row):
- `name` is what the verifier writes after `theorem`: the declaration's declId text with its universe
  parameters cut (`ScmdOracle/RowCheck.lean` `checkOne`: `(declId text).splitOn ".{"`), read off the
  release's own source through `Database.proof_alignment` (the decl record the verifier's row check
  located the row by). `name` therefore elaborates in `preamble`'s namespace exactly as the row does.
- `statement` is the release's canonical render (`text/renders.jsonl`, the form the text row's `stmt`
  names): the binders and type with the canonical binder names the kernel header carries
  (`RowCheck.lean` 211-219, `StoredType.header`).
- `preamble` is the scope the verifier elaborates the row in (`checkText`: the declaration's
  namespace, `open`s and options, NO `variable`s), as source commands: every `namespace` / `open` /
  `set_option` in force at the declaration's start (`scope_preamble`, the walk
  `scmd.tok.cst.scopes.active_namespaces` makes, keeping the commands rather than the namespaces), the
  `set_option … in` / `open … in` wrappers inside the declaration's own command, and then
  `universe <lparams>` — the line `checkText` writes from the constant's level parameters.
- `imports` are the module's own header imports (`module_imports`), never `import Mathlib`.
- `base` (BASE/ANON) is the plan SCMD's draw uses: `V5eAssembler.assemble(row, seed=LOAD_SEED,
  epoch=LOAD_EPOCH).slot_consts` on the arm's own config (`v5e-draw`'s `--gold` path,
  `scmd/eval/v5e_cli.py` 750-790), in slot order. Each entry is `{name, full, render, c, tier, handle}`;
  `name` is the constant's name AS SCMD'S DECODER WRITES IT in the target's scope (`decode2.decode_proof`:
  `_root_.N` unless the bare full name `N` resolves to itself there — `bare_resolver` over
  `oracle2.row_namespaces`; measured 2026-10-29: 471 of v5e's 59,440 slots, in 302 of 1,000 targets,
  are captured by a namespace the target has active, e.g. `map_add` inside `namespace AddMonoidHom`);
  `render` is the constant's `stmt` render (else `sig`, `Database.render`'s rule) on one line. Under
  ANON `name` is the slot's index-token handle `η<π(c)>` (`assemble2` step 6, `index.draw_injection`:
  the per-load random name SCMD reads the slot by), the real name where the slot is a core row
  (handle −1, a NAMED token), and `anon_map` maps it back to the decoder's spelling — the ANON gold path's
  first pass (plain full names) lost 8 of 997 v5e golds to exactly that capture.
- `gold_proof` is the release's gold proof text (`text/rows.jsonl` `proof`, canonical binder names):
  the verifier's suffix.
- `strata` are WP-S1's M1 keys (gold-length bucket, D0/NEAR1 twin status) from the campaign strata
  file, plus `complement` (v5e: not floor-reachable) and `stmt_identical` (v6b mathlib carry flag).
Beside each population file `<pop>/<cond>.jsonl` the pin manifest `pins/<pin>.json` records what the
job writer needs and the generator must not see: the release the VERIFIER reads, the arm's whole core
(`v5e_draw.core_list`, the citation check's `core`), the load, the view and the code identity.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import subprocess
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

REPO = Path(__file__).resolve().parents[2]
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

import importlib.util as _ilu  # noqa: E402

_spec = _ilu.spec_from_file_location("x094_contract", REPO / "tools" / "x094" / "contract.py")
C = sys.modules.get("x094_contract")
if C is None:
    C = _ilu.module_from_spec(_spec)
    sys.modules["x094_contract"] = C
    _spec.loader.exec_module(C)

OUT_ROOT = Path("/data/scmd/data/x094/prompts")
FORMAT = "x094-prompts/1"

#: The pins: the arm config SCMD's reference draws use, the release the VERIFIER pins (`floor.json` /
#: `gold.verdicts` metas for v5e; `tools/v6_draw_queue.py` for v6b), the copy the exporter may READ
#: (the NVMe copy of the same bytes, `database_id` checked), and the campaign strata.
PINS: dict[str, dict[str, Any]] = {
    "v5e": {"config": "configs/pilot40m-v5e-none.toml", "sets": ["seed=1"],
            "release": "/data/scmd/scratch/v5e/ml/release-b5",
            "read_release": "/home/maxbrain/ssd-scmd/scratch/v5e/ml/release-b5",
            "fixture": "tests/fixtures/eval_populations_v5e.json",
            "strata": {"v5e_test1000": "/data/scmd/scratch/v6/science/wp-s1/val/strata_v5e_test1000.json"},
            "floor": "/data/scmd/data/s43f_v1/floor/floor.json",
            "pops": {"v5e_test1000": "test1000"}},
    "v6b": {"config": "configs/pilot40m-v6-none.toml", "sets": ["seed=1"],
            "release": "/data/scmd-bench/releases-v6b/v6a-2a5b22d52b99f0da",
            "read_release": "/data/scmd-bench/releases-v6b/v6a-2a5b22d52b99f0da",
            "fixture": "tests/fixtures/eval_populations_v6.json",
            "strata": {f"v6b_{s}": f"/data/scmd/scratch/v6/science/wp-s1/dry/camp/strata/{s}.json"
                       for s in ("mathlib", "p2m", "ns_euler", "init", "std")},
            "floor": None,
            "pops": {"v6b_mathlib": "mathlib", "v6b_p2m": "p2m", "v6b_ns_euler": "ns_euler",
                     "v6b_init": "init", "v6b_std": "std"}},
}
#: The pre-registration's scopes (`tests/fixtures/x094_prereg.json` arms): ANON runs on the headline
#: set only (DSP-nc-ANON, Hk-ANON); OPEN and BASE on every population.
HEADLINE = ("v5e_test1000", "v6b_mathlib")
PILOT_SEED = 20261029
PILOT_N = 25
PILOT_RULE = ("rng = random.Random(20261029); v5e = rng.sample(sorted(v5e floor complement keys), 25); "
              "v6b = rng.sample(sorted(v6b_mathlib keys), 25) -- the same rng, in that order")


class ExportError(RuntimeError):
    pass


# ══ the Lean text of one declaration (pure) ═════════════════════════════════════════════════════
_IMPORT = re.compile(r"^(?:public\s+)?(?:meta\s+)?import\s+(?:all\s+)?([^\s]+)", re.M)


def module_imports(src: str) -> list[str]:
    """The module's header imports, in order, from its (comment-blanked) source: every `import M`,
    `public import M`, `public meta import M`, `import all M` before the first non-header command."""
    out: list[str] = []
    for line in src.splitlines():
        s = line.strip()
        if not s or s in ("module", "prelude"):
            continue
        m = _IMPORT.match(s)
        if m is None:
            break
        out.append(m.group(1))
    return out


def blank_doc(src: str) -> str:
    """Every `/- … -/` (nested) and `-- …` comment replaced by spaces, newlines kept: the source the
    scope walk reads (a commented-out `open` opens nothing). Strings are not comments."""
    out = list(src)
    i, n, depth, start = 0, len(src), 0, -1
    in_str = False
    while i < n:
        if depth == 0 and not in_str and src[i] == '"':
            in_str = True
            i += 1
            continue
        if in_str:
            if src[i] == "\\":
                i += 2
                continue
            if src[i] == '"':
                in_str = False
            i += 1
            continue
        if src.startswith("/-", i):
            if depth == 0:
                start = i
            depth += 1
            i += 2
            continue
        if depth and src.startswith("-/", i):
            depth -= 1
            i += 2
            if depth == 0:
                for k in range(start, i):
                    if out[k] != "\n":
                        out[k] = " "
            continue
        if depth == 0 and src.startswith("--", i):
            j = src.find("\n", i)
            j = n if j < 0 else j
            for k in range(i, j):
                out[k] = " "
            i = j
            continue
        i += 1
    if depth:
        for k in range(start, n):
            if out[k] != "\n":
                out[k] = " "
    return "".join(out)


_MODS = r"(?:@\[[^\]\n]*\]\s*)*(?:(?:public|private|protected|noncomputable|meta|nonrec|unsafe|partial)\s+)*"
_SCOPE_CMD = re.compile(rf"^{_MODS}(namespace|section|end|mutual|open|set_option)\b(.*)$", re.S)


def _commands(src: str, lo: int, hi: int) -> list[tuple[int, str]]:
    """`(offset, text)` of every command in `src[lo:hi]` that starts at column 0 (Mathlib's layout,
    the rule `scopes.active_namespaces` reads by), each running to the next column-0 line."""
    starts = [m.start() for m in re.finditer(r"(?m)^\S", src[lo:hi])]
    out = []
    for j, a in enumerate(starts):
        b = starts[j + 1] if j + 1 < len(starts) else hi - lo
        out.append((lo + a, src[lo + a:lo + b].rstrip()))
    return out


def _wrapper_split(text: str) -> tuple[str, bool]:
    """`(command, is_in)`: a command that wraps the next with `… in` keeps its text before the `in`."""
    flat = " ".join(text.split())
    m = re.match(r"^(.*?)\s+in$", flat)
    if m:
        return m.group(1), True
    m = re.match(r"^(.*?)\s+in\s+\S", flat)
    if m and not flat.startswith(("namespace", "section", "end")):
        return m.group(1), True
    return flat, False


def scope_preamble(src: str, decl_start: int, declid_start: int) -> list[str]:
    """The scope commands in force for the declaration whose command starts at `decl_start` (its
    declId at `declid_start`) in `src` (comments blanked: `blank_doc`), as Lean source lines.

    The walk is `scmd.tok.cst.scopes.active_namespaces`' (a command per column-0 line; `namespace
    A.B` opens one level per component, `section`/`mutual` one, `end [N]` closes N's components or
    one), keeping per level the `open` and `set_option` COMMANDS rather than the namespaces they
    activate. An `open … in` / `set_option … in` at column 0 applies to the next command only; the
    wrappers inside the declaration's own command (`decl_start .. declid_start`, where the release
    records `set_option backward… in` above a docstring) apply to it. Emitted outermost first:
    `namespace <component>` for a namespace level, then that level's commands, then the wrappers."""
    stack: list[dict[str, Any]] = [{"ns": None, "cmds": []}]
    pending: list[str] = []
    for _off, text in _commands(src, 0, decl_start):
        m = _SCOPE_CMD.match(text)
        if m is None:
            pending = []
            continue
        kw, rest = m.group(1), m.group(2)
        if kw in ("open", "set_option"):
            cmd, is_in = _wrapper_split(f"{kw}{rest}")
            if is_in:
                pending.append(cmd)
            else:
                stack[-1]["cmds"].append(cmd)
                pending = []
            continue
        pending = []
        words = rest.split()
        if kw == "namespace":
            for p in (words[0].split(".") if words else []):
                stack.append({"ns": p, "cmds": []})
        elif kw in ("section", "mutual"):
            stack.append({"ns": None, "cmds": []})
        elif kw == "end":
            k = len(words[0].split(".")) if words else 1
            for _ in range(k):
                if len(stack) > 1:
                    stack.pop()
    out: list[str] = []
    for lvl in stack:
        if lvl["ns"] is not None:
            out.append(f"namespace {lvl['ns']}")
        out.extend(lvl["cmds"])
    out.extend(pending)
    # the wrappers inside the declaration's own command (before its keyword)
    head = src[decl_start:declid_start]
    for _off, text in _commands(src, decl_start, declid_start):
        m = _SCOPE_CMD.match(text)
        if m is None or m.group(1) not in ("open", "set_option"):
            continue
        cmd, is_in = _wrapper_split(f"{m.group(1)}{m.group(2)}")
        if is_in:
            out.append(cmd)
    del head
    return out


#: Amendment 2: the OPEN prefix keeps the LAST this-many characters of the file's earlier source.
PREFIX_LIMIT = 24000


def header_end(src: str) -> int:
    """The offset just past the module's header — `module` / `prelude` and every import line — in `src`
    (comments blanked: `blank_doc`), where the file's own declarations begin."""
    end = pos = 0
    for line in src.splitlines(keepends=True):
        st = line.strip()
        if not st:
            pos += len(line)
            continue
        if st in ("module", "prelude") or _IMPORT.match(st):
            pos += len(line)
            end = pos
            continue
        break
    return end


def file_prefix(src: str, start: int, stop: int, *, limit: int = PREFIX_LIMIT) -> tuple[str, bool]:
    """Amendment 2's OPEN prefix: the VERBATIM source `src[start:stop]` — from just after the import block
    (`header_end`) to the declaration's command start (its decl record's `s`: before its own `… in`
    wrappers, docstring and attributes, so neither its docstring nor its proof is shown) — with blank lines
    trimmed at both ends, front-truncated at a line boundary to the last `limit` characters. Returns
    `(prefix, truncated)`."""
    lines = src[start:stop].split("\n")
    while lines and not lines[0].strip():
        lines.pop(0)
    text = "\n".join(lines).rstrip()
    if len(text) <= limit:
        return text, False
    k = len(text) - limit
    if text[k - 1] != "\n":
        j = text.find("\n", k)
        k = len(text) if j < 0 else j + 1
    return text[k:], True


def _nows(s: str) -> str:
    return re.sub(r"\s+", "", s or "")


_SINGLE_IDENT = re.compile(r"^@?[^\s()\[\]{}⟨⟩,:]+$")


def leak_check(rec: Mapping[str, Any], *, source_value: str | None = None, full_name: str | None = None,
               min_chars: int = 20) -> dict[str, Any]:
    """Amendment 2's leakage check on one OPEN record's RENDER (`contract.render_lean_file`) minus its final
    theorem lines (the head the model reads before the statement):
    - `decl_in_render`: the declaration itself — `theorem`/`lemma` followed by its written or full name;
    - `name_assign`: its written or full name directly followed by `:=`;
    - `gold_in_render`: its gold proof body, whitespace-free. `gold_trivial` marks a body too short to mean
      anything (`< min_chars`: `rfl`, `by simp`) or a SINGLE identifier — a proof that cites one earlier lemma
      of the file (`toOpenₗ_top_bijective`), which is the context the prefix exists to show, not a leak;
    - `source_value_in_render`: the same for the source's own value text (original binder names).
    A leak is `decl_in_render`, `name_assign`, or a NON-trivial gold or source value in the render."""
    src = C.render_lean_file(dict(rec))
    head = src[: src.rfind("theorem ")]
    hn = _nows(head)
    gold = re.sub(r"^\s*:=", "", str(rec["gold_proof"])).strip()
    body = _nows(gold)
    trivial = len(body) < min_chars or bool(_SINGLE_IDENT.match(gold))
    out = {"gold_in_render": bool(body) and body in hn, "gold_trivial": trivial,
           "source_value_in_render": False, "decl_in_render": False, "name_assign": False}
    if source_value:
        sv = re.sub(r"^\s*:=", "", source_value).strip()
        out["source_value_in_render"] = (len(_nows(sv)) >= min_chars and not _SINGLE_IDENT.match(sv)
                                         and _nows(sv) in hn)
    for nm in {rec["name"], full_name or rec["name"]}:
        if re.search(rf"(?<![\w.'!?]){re.escape(nm)}\s*:=", head):
            out["name_assign"] = True
        if re.search(rf"(?m)\b(?:theorem|lemma)\s+{re.escape(nm)}(?![\w.'!?₀-₉])", head):
            out["decl_in_render"] = True
    out["leak"] = (out["decl_in_render"] or out["name_assign"] or out["source_value_in_render"]
                   or (out["gold_in_render"] and not trivial))
    return out


def written_name(src: str, declid: Sequence[int]) -> str:
    """What the verifier writes after `theorem`: the declId's text, universe parameters cut
    (`RowCheck.lean` `checkOne`: `(… extract declId).splitOn ".{" |>.head!`)."""
    return src[int(declid[0]):int(declid[1])].split(".{")[0].strip()


def universe_line(lparams: Sequence[str]) -> str | None:
    """`checkText`'s universe line (`"universe " ++ " ".intercalate levelParams`), or None."""
    return ("universe " + " ".join(lparams)) if lparams else None


def one_line(text: str) -> str:
    """A render on one line (a premise is shown as a `--` comment): every whitespace run -> one space."""
    return " ".join(str(text).split())


_SUB = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")


def anon_name(handle: int) -> str:
    """The index token SCMD reads slot handle `h` by, spelled as a Lean identifier: `η₁₇`."""
    return "η" + str(int(handle)).translate(_SUB)


def gold_bucket(n: int | None) -> str | None:
    if n is None:
        return None
    return "1-7" if n <= 7 else "8-15" if n <= 15 else "16-23" if n <= 23 else ">=24"


def make_record(*, pop: str, pin: str, cond: str, target: str, c: int, module: str, family: str,
                imports: Sequence[str], preamble: str, name: str, statement: str,
                base: Sequence[Mapping[str, Any]], gold_proof: str, strata: Mapping[str, Any],
                file_prefix: str = "", file_prefix_truncated: bool = False) -> dict:
    """One PROMPT record, content-addressed and validated (a malformed one raises). `file_prefix` is kept under
    OPEN only (amendment 2); BASE and ANON always carry "" / False."""
    base = [dict(b) for b in base] if cond != "OPEN" else []
    anon_map: dict[str, str] = {}
    if cond == "ANON":
        shown = []
        for b in base:
            real = b["real"]
            nm = anon_name(b["handle"]) if b.get("handle", -1) is not None and int(b.get("handle", -1)) >= 0 else real
            if nm != real:
                anon_map[nm] = real
            shown.append({**{k: v for k, v in b.items() if k != "real"}, "name": nm})
        base = shown
        if not anon_map:
            raise ExportError(f"{pop}/{target}: ANON with no randomised slot (every slot a core row)")
    else:
        base = [{**{k: v for k, v in b.items() if k != "real"}, "name": b["real"]} for b in base]
    rec = {"pop": pop, "pin": pin, "cond": cond, "target": target, "c": int(c), "module": module,
           "family": family, "imports": list(imports), "preamble": preamble, "name": name,
           "statement": statement, "base": base, "anon_map": anon_map, "gold_proof": gold_proof,
           "strata": dict(strata),
           "file_prefix": file_prefix if cond == "OPEN" else "",
           "file_prefix_truncated": bool(file_prefix_truncated) if cond == "OPEN" and file_prefix else False}
    rec["prompt_id"] = C.prompt_id(rec)
    C.validate_prompt(rec)
    return rec


def unique_by_prompt(records: Iterable[Mapping[str, Any]]) -> dict[str, dict]:
    """prompt_id -> the first record carrying it, with `occurrences` = every `[pop, pin, target]`
    the one generation serves (doc §2.1: the identical statements share one OPEN prompt)."""
    out: dict[str, dict] = {}
    for r in records:
        pid = r["prompt_id"]
        if pid not in out:
            out[pid] = {**r, "occurrences": []}
        out[pid]["occurrences"].append([r["pop"], r["pin"], r["target"]])
    return out


def pilot_targets(v5e_complement: Iterable[str], v6b_mathlib: Iterable[str], *, seed: int = PILOT_SEED,
                  n: int = PILOT_N) -> tuple[list[str], list[str]]:
    """`PILOT_RULE`: one rng, v5e first, each a sample of `n` over the SORTED keys."""
    rng = random.Random(int(seed))
    a = rng.sample(sorted(set(v5e_complement)), n)
    b = rng.sample(sorted(set(v6b_mathlib)), n)
    return a, b


def write_jsonl(path: Path, rows: Iterable[Mapping[str, Any]]) -> tuple[int, str]:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    n = 0
    with open(tmp, "w", encoding="utf-8") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")
            n += 1
    tmp.replace(path)
    sha = hashlib.sha256(path.read_bytes()).hexdigest()
    Path(str(path) + ".sha256").write_text(f"{sha}  {path.name}\n", encoding="utf-8")
    return n, sha


def git_identity() -> dict[str, Any]:
    def g(*a: str) -> str:
        return subprocess.run(["git", "-C", str(REPO), *a], capture_output=True, text=True).stdout.strip()
    return {"git_sha": g("rev-parse", "HEAD"), "git_dirty": bool(g("status", "--porcelain", "--", "tools/x094"))}


# ══ the data side (reads the view, the release; not unit-tested) ═══════════════════════════════
def _log(msg: str) -> None:
    print(f"[x094-export {time.strftime('%H:%M:%S')}] {msg}", file=sys.stderr, flush=True)


def _source(pin: str) -> Any:
    from scmd.eval.v5e_cli import _source as source
    p = PINS[pin]
    ns = argparse.Namespace(host="", config=str(REPO / p["config"]), set=list(p["sets"]), ablation="")
    return source(ns)


def _scan(path: Path, want: set[int], key: Any) -> dict:
    """One pass over a release JSONL, keeping the lines whose `c` is wanted (`key(o)` -> dict key)."""
    out: dict = {}
    pat = re.compile(r'"c":(\d+)[,}]')
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            # the keys are sorted, so `"c":<id>` is the first `"c":` of the line (rows: after
            # `after_colon`; renders: first): parse only the wanted lines
            m = pat.search(line, 0, 400)
            if m is not None and int(m.group(1)) not in want:
                continue
            o = json.loads(line)
            if int(o["c"]) in want:
                out.setdefault(key(o), o)
    return out


def _complement(floor_path: str | None, keys: Sequence[str]) -> dict[str, bool]:
    if not floor_path:
        return {}
    reach = set(json.loads(Path(floor_path).read_text("utf-8"))["reachable"])
    return {k: k not in reach for k in keys}


def build_pin(pin: str, out_root: Path, *, pops: Sequence[str] | None = None,
              limit: int | None = None) -> dict[str, Any]:
    """Every population of `pin`, every condition its scope admits -> `<out>/<pop>/<cond>.jsonl`, and
    `<out>/pins/<pin>.json`. Refuses (raises) on any record `validate_prompt` refuses."""
    from scmd.data.vendor.scmdb_reader import blank_comments
    from scmd.eval import v5e_draw as D
    from scmd.eval import v5e_population as P
    from scmd.eval.v5e_cli import _layer
    from scmd.lean.v5e_verify import family_of_module

    p = PINS[pin]
    t0 = time.time()
    _cfg, spec, src = _source(pin)
    vman = src.shard.manifest["view"]
    layer = _layer(p["read_release"], vman["database_id"])
    db = layer.db
    from scmd.data.view.decode2 import bare_resolver
    from scmd.data.view.oracle2 import row_namespaces
    names = layer.by_display()
    core = D.core_list(src)
    doc = P.load_fixture(str(REPO / p["fixture"]))
    splits = src.splits_doc or json.loads((src.shard.dir / "splits.json").read_text("utf-8"))
    pops = [x for x in p["pops"] if pops is None or x in pops]
    targets: dict[str, list[tuple[str, int, int]]] = {}
    for pop in pops:
        e = P.population_entry(doc, p["pops"][pop], where=p["fixture"])
        keys = list(e["names"])[: (limit or None)]
        tg = D.rows_for(src.shard, splits, keys)
        fx = dict(zip(e["names"], e["const_ids"]))
        rows = []
        for k, r in tg:
            c = int(src.shard.const[int(r)])
            if int(fx[k]) != c:
                raise ExportError(f"{pop}/{k}: the fixture says const {fx[k]}, the view's row {r} is {c}")
            rows.append((k, int(r), c))
        targets[pop] = rows
    _log(f"{pin}: source + layer + {sum(len(v) for v in targets.values())} targets ({time.time() - t0:.0f}s)")
    # the plans, at the eval load (v5e-draw --gold's path)
    plans: dict[int, Any] = {}
    for pop, rows in targets.items():
        for k, r, c in rows:
            if c not in plans:
                a = src.asm.assemble(r, seed=D.LOAD_SEED, epoch=D.LOAD_EPOCH)
                if int(a.const_id) != c:
                    raise ExportError(f"{pop}/{k}: row {r} assembles const {a.const_id}")
                plans[c] = a
    want_c = {c for rows in targets.values() for _k, _r, c in rows}
    want_r = want_c | {int(x) for a in plans.values() for x in a.slot_consts}
    _log(f"{pin}: {len(plans)} plans, {len(want_r)} constants to render ({time.time() - t0:.0f}s)")
    rel = Path(p["read_release"])
    trows = _scan(rel / "text" / "rows.jsonl", want_c, lambda o: int(o["c"]))
    _log(f"{pin}: {len(trows)} text rows ({time.time() - t0:.0f}s)")
    rends = _scan(rel / "text" / "renders.jsonl", want_r, lambda o: (int(o["c"]), o["form"]))
    _log(f"{pin}: {len(rends)} renders ({time.time() - t0:.0f}s)")

    def render_of(c: int, form: str | None = None) -> dict | None:
        for f in ((form,) if form else ("stmt", "sig")):
            if (c, f) in rends:
                return rends[(c, f)]
        return None

    strata: dict[str, dict] = {}
    for pop in pops:
        sp = p["strata"].get(pop)
        strata[pop] = json.loads(Path(sp).read_text("utf-8"))["targets"] if sp and Path(sp).is_file() else {}
    carry: dict[str, bool] = {}
    if pin == "v6b":
        for ce in doc["populations"]["mathlib"].get("carry_entries") or ():
            carry[ce["key"]] = bool(ce.get("stmt_identical"))
    stats: dict[str, Counter] = defaultdict(Counter)
    leaks: dict[str, list] = defaultdict(list)
    lens: dict[str, list[int]] = defaultdict(list)
    rlens: dict[str, list[int]] = defaultdict(list)
    blanked: dict[str, str] = {}
    out_counts: dict[str, dict[str, int]] = {}
    for pop, rows in targets.items():
        comp = _complement(p["floor"], [k for k, _r, _c in rows]) if pop == "v5e_test1000" else {}
        recs: dict[str, list[dict]] = {"OPEN": [], "OPEN-nofile": [], "BASE": [], "ANON": []}
        # module order (each module's records are read once), written back in population order
        order = {k: i for i, (k, _r, _c) in enumerate(rows)}
        for k, r, c in sorted(rows, key=lambda x: (trows[x[2]]["module"] if x[2] in trows else "", order[x[0]])):
            t = trows.get(c)
            if t is None or t.get("status") != "ok":
                raise ExportError(f"{pop}/{k}: no ok text row for const {c}")
            _al, _s0, _e0, m, d = db.proof_alignment(t)
            module = t["module"]
            if module not in blanked:
                blanked.clear()
                blanked[module] = blank_doc(blank_comments(m["src"], 0, m["comments"]))
            bsrc = blanked[module]
            did = d["regions"]["declId"]
            name = written_name(m["src"], did)
            lps = [".".join(str(x) for _k2, x in layer.dag.names.parts(int(i))) for i in layer.consts.lparams[c]]
            pre = scope_preamble(bsrc, int(d["s"]), int(did[0]))
            ul = universe_line(lps)
            if ul:
                pre.append(ul)
            st = render_of(c, t.get("stmt"))
            if st is None:
                raise ExportError(f"{pop}/{k}: no `{t.get('stmt')}` render for const {c}")
            stats[pop][f"stmt_render_{st.get('status')}"] += 1
            stats[pop]["renamed_rows"] += bool(t.get("renamed"))
            stats[pop][f"gold_starts_{t['proof'][:2]!r}"] += 1
            stats[pop][f"protected={'protected' in d['regions']}"] += 1
            a = plans[c]
            base = []
            # a slot's name as SCMD's decoder writes it in THIS declaration's scope
            # (`decode2.decode_proof`: `_root_.N` unless the bare `N` resolves to itself, `bare_resolver`
            # over `oracle2.row_namespaces`), so a premise named in a proof means the slot's constant
            bare = bare_resolver(names.__contains__, row_namespaces(layer, t))
            for sc, tier, h in zip(a.slot_consts, a.tiers, a.slot_handle):
                rr = render_of(int(sc))
                if rr is None:
                    stats[pop]["slot_without_render"] += 1
                    txt = ""
                else:
                    stats[pop][f"slot_render_{rr.get('form')}_{rr.get('status')}"] += 1
                    txt = one_line(rr["text"])
                full = layer.name(int(sc))
                spelled = full if bare(full) else "_root_." + full
                stats[pop]["slot_root_qualified"] += spelled != full
                base.append({"real": spelled, "full": full, "render": txt, "c": int(sc), "tier": str(tier),
                             "handle": int(h)})
            s = strata[pop].get(k) or {}
            stv = {"bucket": s.get("bucket"), "gold_len": s.get("gold_len"),
                   "D0": (s.get("twin") or {}).get("D0"), "NEAR1": (s.get("twin") or {}).get("NEAR1"),
                   "n_slots": len(base), "n_gold_slots": sum(1 for b in base if b["tier"] == "gold"),
                   "renamed": bool(t.get("renamed")), "release_check": t.get("check")}
            if comp:
                stv["complement"] = comp[k]
            if pop == "v6b_mathlib":
                stv["stmt_identical"] = carry.get(k)
            common = dict(pop=pop, pin=pin, target=k, c=c, module=module, family=family_of_module(module),
                          imports=module_imports(bsrc), preamble="\n".join(pre), name=name,
                          statement=st["text"], gold_proof=t["proof"], strata=stv)
            # amendment 2: OPEN shows the file's own earlier source (the raw text, never the blanked one)
            fp, trunc = file_prefix(m["src"], header_end(bsrc), int(d["s"]))
            if not int(d["s"]) <= int(did[0]):          # the cut precedes the declaration's own name
                raise ExportError(f"{pop}/{k}: decl start {d['s']} after its declId {did[0]}")
            conds = ["OPEN", "BASE"] + (["ANON"] if pop in HEADLINE else [])
            for cond in conds:
                if cond == "ANON" and all(b["handle"] < 0 for b in base):
                    stats[pop]["anon_no_handle"] += 1
                if cond == "OPEN":
                    nofile = make_record(cond=cond, base=base, **common)
                    recs["OPEN-nofile"].append(nofile)
                    r = make_record(cond=cond, base=base, file_prefix=fp, file_prefix_truncated=trunc, **common)
                    v = d["regions"].get("value")
                    lk = leak_check(r, source_value=m["src"][int(v[0]):int(d["e"])] if v else None,
                                    full_name=layer.name(c))
                    for kk, vv in lk.items():
                        if kk != "gold_trivial" and vv:
                            key = f"leak_{kk}" + ("_trivial" if kk == "gold_in_render" and lk["gold_trivial"] else "")
                            stats[pop][key] += 1
                    if lk["leak"]:
                        leaks[pop].append([k, {kk: vv for kk, vv in lk.items() if vv}])
                    # the in-file context as a stratum (R-4): never in the prompt_id
                    r["strata"]["prefix"] = {
                        "chars": len(fp), "truncated": trunc,
                        "same_name_decl": lk["decl_in_render"], "name_assign": lk["name_assign"],
                        "same_proof_text": lk["source_value_in_render"] or (lk["gold_in_render"] and not lk["gold_trivial"]),
                        "flagged": lk["leak"]}
                    stats[pop]["prefix_truncated"] += trunc
                    stats[pop]["prefix_empty"] += not fp
                    stats[pop]["prefix_has_fence"] += "```" in fp
                    lens[pop].append(len(fp))
                    rlens[pop].append(len(C.render_lean_file(r)))
                    recs[cond].append(r)
                    continue
                recs[cond].append(make_record(cond=cond, base=base, **common))
        out_counts[pop] = {}
        for cond, rs in recs.items():
            if not rs:
                continue
            rs.sort(key=lambda x: order[x["target"]])
            n, sha = write_jsonl(out_root / pop / f"{cond}.jsonl", rs)
            out_counts[pop][cond] = n
            _log(f"{pop}/{cond}: {n} records, {len({r['prompt_id'] for r in rs})} prompt ids")
    man = {"format": FORMAT, "pin": pin, "release": p["release"], "read_release": p["read_release"],
           "database_id": vman["database_id"], "view_id": vman["view_id"], "config": p["config"],
           "sets": p["sets"], "arm": src.info.get("arm"), "core_sha256": src.info.get("core_sha256"),
           "core": core, "load": [D.LOAD_SEED, D.LOAD_EPOCH],
           "base_rule": "V5eAssembler.assemble(row, seed=LOAD_SEED, epoch=LOAD_EPOCH).slot_consts on the "
                        "arm's config (v5e-draw --gold's path), slot order",
           "anon_rule": "slot name = index token eta_{pi(c)} (assemble2 step 6, slot_handle); a core slot "
                        "(handle -1) keeps its real name",
           "populations": {pop: {"key": PINS[pin]["pops"][pop], "n": len(targets[pop]),
                                 "written": out_counts.get(pop, {})} for pop in pops},
           "stats": {k: dict(sorted(v.items())) for k, v in stats.items()},
           "open_prefix": {pop: {"prefix_chars": _dist(lens[pop]), "open_render_chars": _dist(rlens[pop]),
                                 "truncated": stats[pop]["prefix_truncated"], "n": len(lens[pop]),
                                 "limit": PREFIX_LIMIT, "leak_hits": leaks[pop]} for pop in lens},
           "limit": limit, "wall_s": round(time.time() - t0, 1), **git_identity()}
    (out_root / "pins").mkdir(parents=True, exist_ok=True)
    (out_root / "pins" / f"{pin}.json").write_text(json.dumps(man, indent=1, sort_keys=True) + "\n", "utf-8")
    return man


def _dist(xs: Sequence[int]) -> dict[str, Any]:
    if not xs:
        return {}
    v = sorted(xs)
    return {"median": v[len(v) // 2], "p90": v[min(len(v) - 1, int(0.9 * len(v)))], "max": v[-1], "min": v[0]}


def build_sets(out_root: Path, prereg: Mapping[str, Any]) -> dict[str, Any]:
    """The unique-prompt sets, the pilot set, and the headline count check against the
    pre-registration (`headline_set`): measured, reported, never forced."""
    def read(pop: str, cond: str) -> list[dict]:
        f = out_root / pop / f"{cond}.jsonl"
        return list(C.read_jsonl(f)) if f.is_file() else []

    allpops = [pp for pin in PINS.values() for pp in pin["pops"]]
    res: dict[str, Any] = {"format": FORMAT, "sets": {}}
    # amendment 2: the pre-amendment OPEN sets (no file prefix) are KEPT as `*-OPEN-nofile.jsonl`, byte for
    # byte as the running pilot read them; recorded here, never rewritten
    for setname in ("headline", "all", "pilot"):
        f = out_root / "sets" / f"{setname}-OPEN-nofile.jsonl"
        if f.is_file():
            res["sets"][f"{setname}-OPEN-nofile"] = {
                "unique_prompts": sum(1 for ln in f.read_text("utf-8").splitlines() if ln.strip()),
                "sha256": hashlib.sha256(f.read_bytes()).hexdigest(),
                "note": "pre-amendment-2 OPEN (imports + scope preamble, no file prefix), preserved byte-identical"}
    for cond in ("OPEN", "BASE", "ANON"):
        for setname, members in (("headline", HEADLINE), ("all", allpops)):
            recs = [r for pop in members for r in read(pop, cond)]
            if not recs:
                continue
            u = unique_by_prompt(recs)
            n, sha = write_jsonl(out_root / "sets" / f"{setname}-{cond}.jsonl",
                                 [u[k] for k in sorted(u)])
            res["sets"][f"{setname}-{cond}"] = {"records": len(recs), "unique_prompts": n, "sha256": sha,
                                               "members": [m for m in members if read(m, cond)]}
    # the pilot (doc §9: 25 from the v5e complement, 25 from v6b mathlib)
    v5 = read("v5e_test1000", "OPEN")
    v6 = read("v6b_mathlib", "OPEN")
    if v5 and v6:
        a, b = pilot_targets([r["target"] for r in v5 if r["strata"].get("complement")],
                             [r["target"] for r in v6])
        res["pilot"] = {"rule": PILOT_RULE, "v5e": a, "v6b": b}
        for cond in ("OPEN", "BASE"):
            pick = [r for r in read("v5e_test1000", cond) if r["target"] in set(a)] + \
                   [r for r in read("v6b_mathlib", cond) if r["target"] in set(b)]
            u = unique_by_prompt(pick)
            n, sha = write_jsonl(out_root / "sets" / f"pilot-{cond}.jsonl", [u[k] for k in sorted(u)])
            res["sets"][f"pilot-{cond}"] = {"records": len(pick), "unique_prompts": n, "sha256": sha}
    hs = prereg["headline_set"]
    got_open = res["sets"].get("headline-OPEN", {}).get("unique_prompts")
    got_base = res["sets"].get("headline-BASE", {}).get("unique_prompts")
    res["headline_check"] = {"unique_open_prompts": {"prereg": hs["unique_open_prompts"], "measured": got_open},
                             "base_prompts": {"prereg": hs["base_prompts"], "measured": got_base},
                             "rederives": got_open == hs["unique_open_prompts"] and got_base == hs["base_prompts"]}
    if v5 and v6:
        res["headline_check"]["open_overlap"] = overlap_report(v5, v6)
    (out_root / "sets").mkdir(parents=True, exist_ok=True)
    (out_root / "sets" / "SETS.json").write_text(json.dumps(res, indent=1, sort_keys=True) + "\n", "utf-8")
    return res


def overlap_report(v5: Sequence[Mapping[str, Any]], v6: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    """Why the v5e/v6b OPEN prompts of the same target do or do not coincide: per target present in
    both (by key), which shown field differs. The prereg's 793 is the statement-identical count."""
    a = {r["target"]: r for r in v5}
    diff: Counter = Counter()
    n_both = n_same = 0
    ident = Counter()
    for r in v6:
        q = a.get(r["target"])
        if q is None:
            continue
        n_both += 1
        si = r["strata"].get("stmt_identical")
        ident[str(si)] += 1
        if q["prompt_id"] == r["prompt_id"]:
            n_same += 1
            continue
        fields = [f for f in ("imports", "preamble", "name", "statement") if q[f] != r[f]]
        diff["+".join(fields) + f"|stmt_identical={si}"] += 1
    return {"targets_in_both": n_both, "same_prompt": n_same, "stmt_identical_flags": dict(ident),
            "differing_fields": dict(diff.most_common())}


def leakcheck(out_root: Path) -> dict[str, Any]:
    """`leak_check` over every exported OPEN record's render (no release needed), per population, with the
    flagged targets. REPORT-ONLY. The target's OWN command cannot be shown: the prefix is `src[header_end :
    s]` and the command occupies `[s, e)`. So a flagged `decl_in_render` is a NAMESAKE declared earlier in
    another namespace (`GrpCat.isZero_iff_subsingleton` before `CommGrpCat.…`), a `name_assign` a
    same-named structure field (`inv_mem := …`), and a non-trivial gold in the render an earlier sibling's
    identical proof — in-file context the verifier also has, recorded per record as `strata.prefix`."""
    out: dict[str, Any] = {}
    for f in sorted(out_root.glob("*/OPEN.jsonl")):
        pop = f.parent.name
        cnt: Counter = Counter()
        hits = []
        for r in C.read_jsonl(f):
            lk = leak_check(r)
            cnt["n"] += 1
            cnt["truncated"] += bool(r.get("file_prefix_truncated"))
            for k, v in lk.items():
                if v and k not in ("gold_trivial",):
                    cnt[k + ("_trivial" if k == "gold_in_render" and lk["gold_trivial"] else "")] += 1
            if lk["leak"]:
                hits.append([r["target"], [k for k, v in lk.items() if v and k != "leak"]])
        out[pop] = {**dict(sorted(cnt.items())), "hits": hits}
    return out


def _first_draws(path: str | Path) -> Iterable[dict]:
    """The draw-0 records of a (possibly large, tree-carrying) draws.jsonl: a line is parsed only when it
    names draw 0 (sorted keys: `"draw": 0,` precedes `slot_consts`)."""
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if '"draw": 0,' in line or '"draw":0,' in line:
                yield json.loads(line)


def identity_check(out_root: Path, refs: Mapping[str, str], *, sample: int = 0) -> dict[str, Any]:
    """U-6 (X-022 `dump_identity`): for every target of `refs[pop]`'s draw job (a `draws.jsonl` whose
    records carry `slot_consts`, drawn by SCMD at the eval load), the exported BASE's const list must be
    the recorded `slot_consts`, in slot order. Every target compared, or the first `sample`."""
    out: dict[str, Any] = {}
    for pop, path in refs.items():
        base = {r["target"]: [int(b["c"]) for b in r["base"]] for r in C.read_jsonl(out_root / pop / "BASE.jsonl")}
        rec: dict[str, list[int]] = {}
        load = set()
        for d in _first_draws(path):
            if "slot_consts" in d:
                rec.setdefault(d["target"], [int(x) for x in d["slot_consts"]])
                load.add(tuple(d.get("load") or ()))
        keys = sorted(rec)[: sample or None]
        missing = [k for k in keys if k not in base]
        differ = [k for k in keys if k in base and base[k] != rec[k]]
        out[pop] = {"reference": path, "n_compared": len(keys) - len(missing), "missing": missing[:5],
                    "n_missing": len(missing), "n_differ": len(differ), "differ": differ[:5],
                    "reference_loads": sorted(list(x) for x in load),
                    "identical": not missing and not differ and bool(keys)}
    return out


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--pin", choices=sorted(PINS), required=True)
    b.add_argument("--pops", default="", help="comma list (default: every population of the pin)")
    b.add_argument("--limit", type=int, default=0, help="DEVELOPMENT: the first N targets per population")
    b.add_argument("--out", default=str(OUT_ROOT))
    s = sub.add_parser("sets")
    s.add_argument("--out", default=str(OUT_ROOT))
    s.add_argument("--prereg", default=str(REPO / "tests" / "fixtures" / "x094_prereg.json"))
    lc = sub.add_parser("leakcheck", help="amendment 2: leak_check over the exported OPEN records' renders")
    lc.add_argument("--out", default=str(OUT_ROOT))
    i = sub.add_parser("identity")
    i.add_argument("--out", default=str(OUT_ROOT))
    i.add_argument("--ref", action="append", default=[], help="POP=draws.jsonl (records with slot_consts)")
    i.add_argument("--sample", type=int, default=0)
    a = ap.parse_args(argv)
    if a.cmd == "build":
        man = build_pin(a.pin, Path(a.out), pops=[x for x in a.pops.split(",") if x] or None,
                        limit=a.limit or None)
        print(json.dumps({k: man[k] for k in ("pin", "populations", "stats", "wall_s")}, indent=1))
    elif a.cmd == "leakcheck":
        res = leakcheck(Path(a.out))
        Path(a.out, "leakcheck.json").write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", "utf-8")
        print(json.dumps({p: {k: v for k, v in r.items() if k != "hits"} for p, r in res.items()}, indent=1))
        return 0
    elif a.cmd == "sets":
        res = build_sets(Path(a.out), json.loads(Path(a.prereg).read_text("utf-8")))
        print(json.dumps(res, indent=1))
    else:
        refs = dict(x.split("=", 1) for x in a.ref)
        res = identity_check(Path(a.out), refs, sample=a.sample)
        Path(a.out, "identity.json").write_text(json.dumps(res, indent=1) + "\n", "utf-8")
        print(json.dumps(res, indent=1))
        return 0 if all(v["identical"] for v in res.values()) else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
