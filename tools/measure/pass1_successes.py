"""Every VERIFIED candidate as a markdown table: target, accepted proof, gold proof.

WHY THIS EXISTS. `pass1_payload`'s `failures` list records non-verifying candidates only
(`smoke.py` skips `if c.verified`), so until `--dump-candidates` landed the successes were the one
population nobody could look at — a pass@1 with no readable evidence on the side that decides it.
This renders the other side.

NOT A MEASUREMENT. It reads a candidate dump and reformats it; every number in it is already in the
dump, and nothing here can satisfy a `required_measurement`. The tool exists so the table is
re-derivable rather than transcribed by hand.

    python -m tools.measure.pass1_successes --candidates <dump.jsonl> --out doc/pass1-successes.md
"""
from __future__ import annotations

import argparse
import collections
import json
from pathlib import Path
from typing import Any, Sequence


def _cell(s: str, limit: int = 160) -> str:
    """A proof inside a markdown table cell: newlines shown, pipes escaped, backticked."""
    t = (s or "").strip()
    if not t:
        return "*(empty)*"
    t = t.replace("\\", "\\\\").replace("|", "\\|").replace("\n", "⏎ ")
    if len(t) > limit:
        t = t[:limit] + " …"
    return f"`{t}`"


def _load(path: str) -> list[dict[str, Any]]:
    return [json.loads(ln) for ln in Path(path).read_text(encoding="utf-8").splitlines()
            if ln.strip()]


def render(rows: Sequence[dict[str, Any]], *, title: str, note: str) -> str:
    ok = [r for r in rows if r.get("verified")]
    out: list[str] = [f"## {title}", ""]
    out.append(note)
    out.append("")
    n_t = len({r["decl"] for r in ok})
    zg = sum(1 for r in ok if not r.get("n_gold"))
    noptr = sum(1 for r in ok if not r.get("n_ptr") and not r.get("cites_base"))
    lit = collections.Counter(r["source"].strip() for r in ok)
    top, top_n = lit.most_common(1)[0] if lit else ("", 0)
    out += [
        f"**{len(ok)} verified candidates over {n_t} distinct targets** "
        f"of {len(rows)} drawn.",
        "",
        f"- **{top_n}/{len(ok)} ({100 * top_n / len(ok):.1f}%)** are the single string `{top}`.",
        f"- **{len(lit)}** distinct accepted proofs in total.",
        f"- **{zg}/{len(ok)}** are `zero_gold` targets — the gold proof cites no premise, so there "
        "is nothing to select and C1's regime does not apply.",
        f"- **{noptr}/{len(ok)}** emitted **zero pointers and cite no `BASE` name**: proved without "
        "using the presented set at all.",
        "",
        "### Accepted proofs by frequency",
        "",
        "| n | accepted proof |",
        "|---:|---|",
    ]
    out += [f"| {n} | {_cell(s)} |" for s, n in lit.most_common()]
    # The successes that are NOT a copy of gold. Worth its own section: Lean accepts any proof of
    # the statement, so a candidate that differs from gold and still verifies is the model having
    # found its own route rather than reproducing the one it was trained on — the distinction R1 is
    # about. Byte equality is a conservative reading (whitespace counts as a difference), so this
    # UNDERSTATES agreement and cannot overstate novelty.
    diff = [r for r in ok if r["source"].strip() != (r.get("gold_proof") or "").strip()]
    out += ["", "### Successes that are NOT the gold proof", "",
            f"**{len(diff)} of {len(ok)}** accepted proofs differ from gold byte-for-byte — Lean "
            "accepts any proof of the statement, so these are routes the model found rather than "
            "reproduced. (Byte equality is conservative: whitespace counts as a difference, so this "
            "understates agreement and cannot overstate novelty.)",
            "",
            "| target | accepted proof | gold proof |",
            "|---|---|---|"]
    for r in sorted(diff, key=lambda x: (x["decl"], x["draw"])):
        out.append(f"| `{r['decl']}` | {_cell(r['source'])} | {_cell(r.get('gold_proof', ''))} |")

    out += ["", "### Every success", "",
            "`n_gold` is how many premises the gold proof cites; `K` is how many slots `BASE` "
            "presented; `ptr` is how many pointer tokens the accepted proof emitted.",
            "",
            "| # | target | draw | n_gold | K | ptr | accepted proof | gold proof |",
            "|---:|---|---:|---:|---:|---:|---|---|"]
    for i, r in enumerate(sorted(ok, key=lambda x: (x["decl"], x["draw"])), start=1):
        out.append(
            f"| {i} | `{r['decl']}` | {r['draw']} | {r.get('n_gold', 0)} | {r.get('k', 0)} | "
            f"{r.get('n_ptr', 0)} | {_cell(r['source'])} | {_cell(r.get('gold_proof', ''))} |")
    out.append("")
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--candidates", action="append", required=True,
                    help="a --dump-candidates JSONL; repeat for several stages")
    ap.add_argument("--label", action="append", default=[],
                    help="section title per --candidates, in the same order")
    ap.add_argument("--note", action="append", default=[],
                    help="section note per --candidates, in the same order")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    parts = ["# Verified proofs — what the SCMD pilot actually accepted", ""]
    for i, path in enumerate(args.candidates):
        rows = _load(path)
        title = args.label[i] if i < len(args.label) else Path(path).stem
        note = args.note[i] if i < len(args.note) else ""
        parts.append(render(rows, title=title, note=note))
    Path(args.out).write_text("\n".join(parts) + "\n", encoding="utf-8")
    print(f"wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
