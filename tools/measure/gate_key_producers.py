#!/usr/bin/env python3
"""Which `required_measurements` keys nothing in the tree can produce.

    python tools/measure/gate_key_producers.py            # the unsatisfiable list
    python tools/measure/gate_key_producers.py --all      # every key with how it was matched

WHY THIS EXISTS. `config/gates.toml` declares `required_measurements` per stage, and a key nothing
computes makes its stage permanently INCOMPLETE — WR-79's shape, filed as a BLOCKER once. The guard
written for it, `test_every_gate_with_required_measurements_is_satisfiable`
(`tests/unit/test_harness_report.py`), asserts:

    assert all(isinstance(k, str) and "." in k for k in keys)

i.e. that a key contains a dot. It cannot detect a key with no producer, which is how `[S31]` came
to declare its own decision rule (`eval.pointer_mrr_delta_*`) against nothing — WR-121. This pass is
the missing half, and `tests/unit/test_gate_key_producers.py` is what makes it bite.

HOW A KEY IS JUDGED SATISFIABLE. Three ways, in order, over every `.py` under `scmd/` and `tools/`:

  1. the full key appears as a string literal — `row("shard.near_dup_frac", …)`;
  2. its SUFFIX appears as a literal — the namespace is often applied by the emitter, e.g.
     `scmd/model/cli.py` carries `"perm_rel_err_fp64"` and prefixes `model.`;
  3. it matches an f-string TEMPLATE — `f"run.smoke_steps_{side}"` produces `run.smoke_steps_pilot`
     and `run.smoke_steps_main`, and a literal grep is wrong about every key in such a family
     (WR-116 makes exactly this point).

WHAT IT CANNOT DO, STATED SO THE NUMBER IS READ CORRECTLY. This is a heuristic over source text and
it errs toward SATISFIABLE in both directions of vagueness:

  * an over-broad template blesses a whole namespace. `f"lean.{label}"` matches every `lean.*` key
    there is, so `[S1]`'s three `lean.*` rows clear on a template that proves nothing about them
    specifically. Reported by `--all`, because a reader should be able to see which keys cleared on
    a wildcard rather than on their own name.
  * rule 2 is loose by construction: a suffix that happens to be a literal somewhere unrelated
    clears the key.

So a key this pass calls UNSATISFIABLE has no producer under any of three generous rules, which
makes the positive finding strong even though the negative one is weak. That asymmetry is the whole
design: it is a guard against a gap, not a proof of coverage.

NOT A GATE. `tools/measure/` cannot satisfy a `required_measurement` (WR-45), which is a pleasing
recursion here and is also the reason this ships as a tool plus a unit test rather than as a row.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import tomllib
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]

#: An f-string key template: `f"<ns>.<something>{<expr>}…"`. Anchored on a lowercase namespace and a
#: dot so ordinary interpolated prose is not mistaken for a measurement key.
_TEMPLATE = re.compile(r'f"([a-z][a-z_0-9]*\.[a-z_0-9{}]*\{[^"]*)"')


def _template_regex(key: str) -> re.Pattern[str]:
    """`run.smoke_steps_{side}` -> `^run\\.smoke_steps_.+$`, escaping only the literal pieces.

    Built by splitting on the braces rather than by `re.escape` on the whole string: escaping first
    leaves a backslash immediately before the substituted `.+`, which silently turns the wildcard
    into "a literal dot then one-or-more" and made an earlier draft of this pass report 62
    unsatisfiable keys instead of 12.
    """
    parts = re.split(r"\{[^}]*\}", key)
    return re.compile("^" + ".+".join(re.escape(p) for p in parts) + "$")


def _via(key0: str, key: str) -> str:
    return "" if key0 == key else f" (via stage_keys as {key!r})"


def scan(repo: Path = REPO) -> dict[str, object]:
    sources = {p: p.read_text(encoding="utf-8", errors="replace")
               for d in ("scmd", "tools") for p in (repo / d).rglob("*.py")}
    blob = "\n".join(sources.values())
    templates = [(_template_regex(m.group(1)), m.group(1), str(p.relative_to(repo)))
                 for p, s in sources.items() for m in _TEMPLATE.finditer(s)]

    gates = tomllib.loads((repo / "config" / "gates.toml").read_text())
    rows: list[dict[str, str]] = []
    # THE FOURTH RULE, a RENAME rather than a match: `v5e-score --stage <S>` (`scmd.eval.v5e_cli.
    # stage_keys`) emits the [S43f] scorer's rows under stage <S>'s prefix — `eval.s43f_x` becomes
    # `eval.<s>_x`, `train.s43f_x` becomes `train.<s>_x`. A key of a later v5e stanza is therefore
    # produced iff its [S43f] spelling is, and is checked as that spelling. The map is the scorer's
    # own: `v5e_cli.py` must still carry `stage_keys` for the rule to apply.
    renames = "def stage_keys(" in sources.get(repo / "scmd" / "eval" / "v5e_cli.py", "")
    for stage, block in gates.items():
        if not isinstance(block, dict):
            continue
        for key in block.get("required_measurements", []):
            low = stage.lower()
            for fam in ("eval", "train"):
                if renames and stage != "S43f" and low.startswith("s43") and \
                        key.startswith(f"{fam}.{low}_"):
                    key0 = key
                    key = f"{fam}.s43f_" + key[len(f"{fam}.{low}_"):]
                    break
            else:
                key0 = key
            if f'"{key}"' in blob:
                rows.append({"stage": stage, "key": key0, "how": "literal" + _via(key0, key)})
                continue
            suffix = key.split(".", 1)[1] if "." in key else key
            if f'"{suffix}"' in blob:
                rows.append({"stage": stage, "key": key0, "how": f"suffix literal {suffix!r}" + _via(key0, key)})
                continue
            hit = next(((t, f) for r, t, f in templates if r.match(key)), None)
            if hit:
                rows.append({"stage": stage, "key": key0,
                             "how": f"template {hit[0]!r} in {hit[1]}" + _via(key0, key)})
                continue
            rows.append({"stage": stage, "key": key0, "how": "NONE"})
    unsat = sorted((r["stage"], r["key"]) for r in rows if r["how"] == "NONE")
    return {"n_keys": len(rows), "n_templates": len(templates),
            "unsatisfiable": [{"stage": s, "key": k} for s, k in unsat], "rows": rows}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--all", action="store_true", help="print every key and how it matched")
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    got = scan()
    if args.all:
        for r in got["rows"]:                                   # type: ignore[index]
            print(f"{r['stage']:<6} {r['key']:<45} {r['how']}")
    else:
        print(f"{got['n_keys']} required_measurement keys, {got['n_templates']} f-string templates")
        print(f"UNSATISFIABLE: {len(got['unsatisfiable'])}")     # type: ignore[arg-type]
        for r in got["unsatisfiable"]:                           # type: ignore[index]
            print(f"  {r['stage']:<6} {r['key']}")
    if args.out:
        args.out.write_text(json.dumps(got, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
