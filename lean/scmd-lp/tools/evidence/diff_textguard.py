"""Differential harness for `Scmd.Verify.textGuardRefinesClaim` (#22).

Writes one line per distinct text: hex(utf-8 text) TAB (hex(text_guard(text)) | -), the replay log
`Smoke/DiffTextGuard.lean` reads through `Scmd.Evidence.DiffTextGuard.observable`.

Texts:
  * a seeded fuzz (`--fuzz N`, seed `--seed`): random strings over an alphabet weighted towards what
    separates the two guards — the forbidden tokens themselves, ASCII and Unicode letters (Greek,
    Latin-1, mathematical alphanumerics), the subscript ranges `_IDENT` continues on (U+2080-2089,
    U+2090-209C, U+1D62-1D6A, U+2C7C), Unicode digits, guillemets, `#`, `.`, `'`, `!`, `?`, `+`,
    spaces and newlines, and `+ native` spelled with spaces;
  * every distinct `text` of every `draws.jsonl` named in `--draws-list` (one path per line);
  * every name in `--names` files (one per line), for the dense-name scan of #21.

Read-only on every input. Run (node1):

    PYTHONNOUSERSITE=1 PYTHONPATH=/home/maxbrain/LeanDLLM-lp2 ~/miniconda3/envs/scmd/bin/python \
        tools/evidence/diff_textguard.py --fuzz 200000 --draws-list LIST --out OUT
"""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from pathlib import Path

from scmd.lean.v5e_verify import FORBIDDEN_TOKENS, text_guard

PIECES = sorted(FORBIDDEN_TOKENS) + ["+native", "+ native", "+  nat", "ive", "nat", "sorr", "y"]
CHARS = (list("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_")
         + list("αβγδεζηθλμπστφχψωΓΔΛΣΦΨΩ") + list("éèàüöñçÅØæ")
         + [chr(c) for c in range(0x2080, 0x208A)] + [chr(c) for c in range(0x2090, 0x209D)]
         + [chr(c) for c in range(0x1D62, 0x1D6B)] + ["ⱼ", "ᴬ", "ⁱ", "ⁿ"]
         + ["𝔸", "𝕜", "ℝ", "ℕ", "ᵒ", "ᵖ", "٣", "５", "²", "½"]
         + list("«»#.'!?+ ()[]{}:=,;\n\t-→↦⟨⟩∀∃λ$@`\"\\"))


def fuzz_text(rng: random.Random) -> str:
    out = []
    for _ in range(rng.randint(1, 12)):
        r = rng.random()
        if r < 0.35:
            out.append(rng.choice(PIECES))
        elif r < 0.9:
            out.append("".join(rng.choice(CHARS) for _ in range(rng.randint(1, 4))))
        else:
            out.append("«" + rng.choice(PIECES + ["x", ""]) + rng.choice(["»", ""]))
    return "".join(out)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--fuzz", type=int, default=0)
    ap.add_argument("--seed", type=int, default=20261024)
    ap.add_argument("--draws-list", default=None)
    ap.add_argument("--names", action="append", default=[])
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    rng = random.Random(a.seed)
    texts: dict[str, str] = {}
    for _ in range(a.fuzz):
        texts.setdefault(fuzz_text(rng), "fuzz")
    n_files = n_lines = 0
    if a.draws_list:
        for p in Path(a.draws_list).read_text().splitlines():
            p = p.strip()
            if not p or not p.endswith("draws.jsonl"):
                continue
            try:
                fh = open(p, encoding="utf-8")
            except OSError:
                continue
            n_files += 1
            with fh:
                for line in fh:
                    try:
                        t = json.loads(line).get("text")
                    except (ValueError, AttributeError):
                        continue
                    if isinstance(t, str):
                        n_lines += 1
                        texts.setdefault(t, "draw")
    n_names = 0
    for f in a.names:
        for nm in Path(f).read_text(encoding="utf-8").splitlines():
            if nm:
                n_names += 1
                texts.setdefault(nm, "name")
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    kinds: dict[str, int] = {}
    refused: dict[str, int] = {}
    h = hashlib.sha256()
    with open(out, "w", encoding="ascii") as fh:
        fh.write(f"# diff_textguard: fuzz={a.fuzz} seed={a.seed} draw_files={n_files} draw_texts={n_lines} "
                 f"names={n_names}\n")
        for t, k in texts.items():
            g = text_guard(t)
            kinds[k] = kinds.get(k, 0) + 1
            if g is not None:
                refused[k] = refused.get(k, 0) + 1
            line = t.encode("utf-8").hex() + "\t" + ("-" if g is None else g.encode("utf-8").hex()) + "\n"
            h.update(line.encode("ascii"))
            fh.write(line)
    print(json.dumps({"out": str(out), "distinct": len(texts), "by_kind": kinds,
                      "python_refused_by_kind": refused, "draw_files": n_files, "draw_texts": n_lines,
                      "body_sha256": h.hexdigest()}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
