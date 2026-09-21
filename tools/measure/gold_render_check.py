"""Does the GOLD proof block render back to mathlib's own proof source? CPU only, no REPL, no GPU.

NOT A GATED MEASUREMENT. `[S16]`'s five rows are pre-registered and this is not one of them; it
produces no `measurements.json` and satisfies no `required_measurement`.

WHY IT EXISTS. `s16-pass1 --gold-control` substitutes the gold proof block for the sampler and asks
whether the probe can verify a proof known to be right. It came back 354/400 — 23 of 200 targets
failing a control whose only correct answer is 1.0 — and a verdict alone cannot say whether the
STRING handed to Lean was wrong or whether the path around the string was. Those have nothing in
common: one is a renderer defect, the other is a context/assembly defect, and guessing between them
costs an 18-minute REPL pass per guess. This asks the first question by itself, in ~90 seconds.

WHAT AN INEXACT RENDER IS AND IS NOT. Measured over `[S16]`'s 200 `file`-test targets **[m]**:
**99 of 200 render EXACTLY**, 0 raise, and 85 of the 101 differences are pure NAME QUALIFICATION —
`simp [tensorHom]` rendering as `simp [CategoryTheory.…ofChosenFiniteProducts.tensorHom]`. That is
BY DESIGN and is mostly harmless: the eval decodes pointers to real names because it verifies in
real Lean, and a fully-qualified name usually resolves from inside its own namespace. It is not
always harmless, which is the point of measuring it — 2 of the 23 control failures are a case
ALTERNATIVE label expanded the same way (`| basic u hu =>` -> `| TopologicalSpace.GenerateOpen.basic
u hu =>`, "Invalid alternative name"), which is GAP-M4-001's first named defect still live.

So: an inexact render is a lead, not a verdict. Read this beside the control's `failures` rows —
a target that renders exactly and still fails is an assembly defect (that is how `value_sep` was
found), and a target that renders differently and fails is a rendering one.
"""

from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


def classify(gold: str, rendered: str) -> str:
    """`qualification`, `case_label` or `other`, from the opcodes alone.

    `qualification` means every difference is a dotted prefix inserted in front of a name the source
    wrote bare — the render's design. `case_label` is that same insertion in a `| alt =>` position,
    where Lean rejects it outright. `other` is everything the shape does not explain and is where a
    reader should look first.
    """
    sm = difflib.SequenceMatcher(None, gold, rendered)
    qual, case_label = True, False
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        old, new = gold[i1:i2], rendered[j1:j2]
        if tag == "insert" and re.fullmatch(r"[A-Za-z_][\w'.₀-₉]*\.", new):
            if re.search(r"\|\s*$", gold[max(0, i1 - 4):i1]):
                case_label = True
            continue
        if tag == "replace" and new.endswith(old):
            continue
        qual = False
    return "case_label" if case_label else ("qualification" if qual else "other")


def main() -> int:
    from scmd.common.paths import load_host_config
    from scmd.data.cli import _corpus_inputs  # noqa: PLC2701
    from scmd.data.splits import load_assignment
    from scmd.eval.cli import _gate_thresholds  # noqa: PLC2701
    from scmd.eval.harness import render_candidate, specs_from_assembled
    from scmd.eval.smoke import contexts_for, probe_targets
    from scmd.lean.repl import LeanPaths
    from scmd.tok.corpus import iter_blocks
    from scmd.tok.hf import LeanTokenizer
    from scmd.train.run import RunSpec, ShardSource

    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="configs/pilot40m.toml")
    ap.add_argument("--out", default="")
    ap.add_argument("--show", type=int, default=8, help="worst-similarity examples to print")
    args = ap.parse_args()

    cfg = load_host_config()
    gate = _gate_thresholds("S16")
    spec = RunSpec.load(Path(args.config))
    # The SAME draw the probe takes — `probe_targets` with the pre-registered shape — so the two
    # artifacts are about the same 200 targets and can be joined by name.
    src = ShardSource.from_host(cfg, spec, device="cpu")
    reader = src.base.reader
    rows = probe_targets(reader.decls, load_assignment(cfg.shard_root / spec.shard),
                         split=str(gate["pass1_probe_split"]),
                         n=int(gate["pass1_probe_targets"]), seed=spec.seed, side="test")
    names = [reader.decls[i] for i in rows]

    mathlib_root = Path(LeanPaths.from_host(cfg).mathlib_root)
    # A11: the SHARD names its own inputs. Passing it is what stops this pass reading
    # corpus_v2's extraction under another shard, exit 0, with the error invisible in the
    # headline figures (`doc/corpus-review-2026-08-19.md` §8, five instruments).
    _c, records, _d = _corpus_inputs(
        argparse.Namespace(host=cfg.name, records="", deps="", shard=spec.shard))
    contexts = contexts_for(names, records=records, mathlib_root=mathlib_root)
    want = set(names)
    gold_src = {d["full_name"]: d.get("proof_source", "")
                for d in iter_blocks(records) if d.get("full_name") in want}

    tok = LeanTokenizer.from_artifact(spec.tokenizer)
    ds = src.base.epoch(0)
    out: list[dict[str, Any]] = []
    for i, name in zip(rows, names):
        a = ds[i]
        specs = specs_from_assembled([a], contexts)
        try:
            rendered, err = render_candidate(list(a.proof), specs[0], tok.vocab_size,
                                             tokenizer=tok), ""
        except Exception as exc:                                        # noqa: BLE001
            rendered, err = None, f"{type(exc).__name__}: {exc}"
        gold = gold_src.get(name, "")
        exact = rendered is not None and rendered.strip() == gold.strip()
        out.append({"decl": name, "render_error": err, "exact": exact,
                    "class": "" if exact or rendered is None else classify(gold, rendered),
                    "similarity": (difflib.SequenceMatcher(None, rendered, gold).ratio()
                                   if rendered is not None else 0.0),
                    "rendered": (rendered or "")[:600], "gold": gold[:600]})

    n = len(out)
    n_exact = sum(1 for r in out if r["exact"])
    by_class: dict[str, int] = {}
    for r in out:
        if r["class"]:
            by_class[r["class"]] = by_class.get(r["class"], 0) + 1
    print(f"{n_exact}/{n} gold proof blocks render back to mathlib's own proof source EXACTLY",
          file=sys.stderr)
    print(f"{sum(1 for r in out if r['render_error'])}/{n} raised", file=sys.stderr)
    for k, v in sorted(by_class.items(), key=lambda kv: -kv[1]):
        print(f"  {v:4d}  {k}", file=sys.stderr)
    for r in sorted((r for r in out if not r["exact"]), key=lambda r: r["similarity"])[:args.show]:
        print(f"\n### {r['decl']}  sim={r['similarity']:.3f}  {r['class']} {r['render_error']}\n"
              f"  gold: {r['gold'][:200]!r}\n  rend: {r['rendered'][:200]!r}", file=sys.stderr)

    dest = Path(args.out) if args.out else Path(cfg.data_root) / "data" / "s16_v1" / "render.json"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps({"n": n, "n_exact": n_exact, "by_class": by_class, "rows": out},
                               indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"wrote {dest}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
