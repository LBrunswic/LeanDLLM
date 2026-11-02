"""#2 TokIdDerivesClaim: re-derive the committed cst2k_v6 card's `tokenizer_id` with the code's own function.

`scmd.tok.cst.tokenizer.tokenizer_id_of(card, files)` over the committed `CARD.json` and the three artifact
files (`symbols.json`, `tokens.json`, `tokenizer.json`), as `scmd.tok.cst.fit` computed it when it wrote the card
(`fit.py:271-272`). The hash stays the External's: this records its INPUTS' digests and its OUTPUT, and Lean
compares the output with the pinned id. Read-only.

    PYTHONNOUSERSITE=1 PYTHONPATH=/home/maxbrain/LeanDLLM-lp2 ~/miniconda3/envs/scmd/bin/python \
        lean/scmd-lp/tools/evidence/tok_id.py --artifact /home/maxbrain/LeanDLLM-v6/scmd/tok/artifacts/cst2k_v6 \
        --out /data/scmd/scratch/v6/lp-evidence/tok_id.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--artifact", default="/home/maxbrain/LeanDLLM-v6/scmd/tok/artifacts/cst2k_v6")
    ap.add_argument("--out", default="", help="write the document here too (stdout always)")
    a = ap.parse_args()
    from scmd.tok.artifacts import CARD_FILE, TOKENIZER_FILE
    from scmd.tok.cst.tokenizer import SYMBOLS_FILE, TOKENS_FILE, _canon, tokenizer_id_of

    d = Path(a.artifact)
    card = json.loads((d / CARD_FILE).read_text(encoding="utf-8"))
    files = {n: (d / n).read_bytes() for n in (SYMBOLS_FILE, TOKENS_FILE, TOKENIZER_FILE)}
    canon = _canon({k: v for k, v in card.items() if k != "tokenizer_id"})
    out = {"format": "scmd-lp-evidence/tok-id/1", "artifact": str(d),
           "card_sha256": hashlib.sha256((d / CARD_FILE).read_bytes()).hexdigest(),
           "canon_sha256": hashlib.sha256(canon).hexdigest(),
           "files": {n: hashlib.sha256(b).hexdigest() for n, b in sorted(files.items())},
           "recorded": card["tokenizer_id"], "derived": tokenizer_id_of(card, files)}
    if a.out:
        Path(a.out).write_text(json.dumps(out, sort_keys=True, indent=1) + "\n", encoding="utf-8")
    print(json.dumps(out, sort_keys=True))


if __name__ == "__main__":
    main()
