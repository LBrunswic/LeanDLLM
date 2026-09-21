#!/usr/bin/env python3
"""Benchmark SCMD's tokenizers against standard ones, on the text SCMD actually tokenizes.

    python tools/measure/tokenizer_bench.py train-controls          # vanilla BPE at 16k / 32k
    python tools/measure/tokenizer_bench.py run --out $data_root/tokbench/run-<stamp>

**NOT A GATED MEASUREMENT.** It satisfies no `required_measurement` and sets no threshold. Every
figure is report-only until a stage pre-registers what it would decide.

WHAT IS COMPARED, AND THE ONE CONTROL THAT MAKES THE COMPARISON MEAN SOMETHING
─────────────────────────────────────────────────────────────────────────────
  * `ours:ms16k`, `ours:ms32k` — the shipped artifacts, through their layout codec, exactly as the
    model sees them.
  * `vanilla-bpe:16k`, `vanilla-bpe:32k` — **the matched-vocabulary control.** Textbook byte-level
    BPE (GPT-2's recipe: ByteLevel pre-tokenizer and decoder, no codec, no Lean alphabet, no
    delimiter isolation), trained HERE on the SAME seed-0 train split at the SAME vocab sizes and
    `min_frequency`. Every difference between `ours:ms16k` and `vanilla-bpe:16k` is attributable to
    SCMD's Lean-specific design choices and to nothing else. Without it, a comparison against
    GPT-4's tokenizer mostly measures a 12x vocabulary difference.
  * `bytes` — one token per UTF-8 byte, the ByT5 choice LeanDojo's ReProver made. The floor.
  * `hf:*` — standard tokenizers loaded from a pinned `tokenizer.json` (`EXTERNAL`, sha256-checked).

THE POPULATION IS THE HOLDOUT, DELIBERATELY. SCMD's tokenizers were trained on the seed-0 train
split, so every figure here is read on the 408 held-out FILES and on the statements and proofs
extracted from those files. The external tokenizers were trained on web data that very likely
includes mathlib from GitHub — that contamination favours THEM, and it is stated rather than
corrected, because it cannot be.

WHAT IS MEASURED, and why each one is a property the MODEL pays for rather than a curiosity:
  1. **chars/token** on RAW holdout characters — §4's figure, same definition (raw, not codec text).
  2. **byte-exact round trip** — GAP-TOK-001 was a tokenizer that compressed well and could not
     reproduce indentation; Lean is indentation-sensitive, so a lossy tokenizer cannot emit a proof.
  3. **budget tails** on fragments — the fraction of proofs over `Ly = 384`, statements over
     `Lt = 128` — because a token count is a sequence length and the geometry is fixed.
  4. **tactic-span alignment** — the fraction of tactic spans whose both ends fall on token
     boundaries. §6's tactic masking needs it; `li2025tokdrift` measures subword tokenizers of code
     damaging models exactly where segmentation misses grammar boundaries.
  5. **identifier fragmentation** — tokens per dotted identifier in proofs, and the fraction whose
     boundaries are clean. The pointer head and BASE slots are about names.
  6. **vocabulary cost** — `V` and the embedding parameters at SCMD's `d_model`, because a tokenizer
     that compresses 20% better with 12x the vocabulary spends the difference in the embedding table
     (17.8% of pilot-40M already sits there at V = 16,384).

TWO ALIGNMENT DEFINITIONS. Every row is scored with `raw_boundaries` below; `ours:*` additionally
carry S5's gated `scmd.tok.align.align_spans` (the published 0.9967). The raw rule: a character position is a boundary unless some token starts
both before and after it with non-whitespace on both sides. Whitespace glued to EITHER end of a token
does not break a boundary (see `raw_boundaries` for the asymmetric first draft and what it cost). SCMD's rows are scored
under BOTH (codec offsets mapped back to raw characters for the raw rule), so the two definitions
are compared on one tokenizer rather than assumed equivalent.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import statistics
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Sequence

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

from scmd.common.paths import load_host_config  # noqa: E402
#: HF's own serialisation name, which SCMD's artifacts also use — one spelling, in `artifacts.py`.
from scmd.tok.artifacts import TOKENIZER_FILE  # noqa: E402

#: `name -> (hf repo, revision, sha256 of tokenizer.json)`. Pinned by content, like Tier D: a repo
#: that re-uploads its tokenizer changes a sha, and the run refuses rather than measuring a
#: different artifact under the same name.
EXTERNAL: dict[str, tuple[str, str, str]] = {
    "gpt2": ("openai-community/gpt2", "607a30d783dfa663caf39e06633721c8d4cfcd7e", "8414cab924d8b9b3"),
    "cl100k": ("Xenova/gpt-4", "1d9f1f1b1fae88c0e4df1dab0a397f8de6229075", "239eb2359f79c384"),
    "o200k": ("Xenova/gpt-4o", "7956d98f2a83b2751a98ea7136fdf7fe6cf54e69", "43a3ad4618a6a938"),
    "llama3": ("NousResearch/Meta-Llama-3-8B", "315b20096dc791d381d514deb5f8bd9c8d6d3061",
               "e134af98b985517b"),
    "qwen2.5": ("Qwen/Qwen2.5-7B", "d149729398750b98c0af14eb82c78cfe92750796", "c0382117ea329cdf"),
    "deepseek-prover-v2": ("deepseek-ai/DeepSeek-Prover-V2-7B",
                           "a8d9e14432b2e8dd9df2a4d4e70f1ba9bc8d9b7b", "091b9dadb9845f0e"),
    "starcoder2": ("bigcode/starcoder2-7b", "bb9afde76d7945da5745592525db122d4d729eb1",
                   "6190a6649d90a7fe"),
    "llemma": ("EleutherAI/llemma_7b", "e223eee41c53449e6ea6548c9b71c50865e4a85c", "dcb4337ba92f948b"),
    "deepseek-v3": ("deepseek-ai/DeepSeek-Prover-V2-671B", "a51f899d0599838aa934b21b45b4c1ae7fbce2d3",
                    "621ac2e32d0dba65"),
    "pythia": ("EleutherAI/pythia-2.8b", "2a259cdd96a4beb1cdf467512e3904197345f6a9", "c24618a1b3e6a381"),
    # LOSSY BY DESIGN, and included for exactly that reason. The only released tokenizer trained ON
    # Lean (arXiv 2501.13959's premise retriever, a WordPiece) discards whitespace; flan-t5 is what
    # LeanNavigator (2503.04772) generates with, and it maps Lean Unicode to <unk>. Both can be read
    # on chars/token only — their round-trip column is the finding, not a bug in this harness.
    "leanstatesearch": ("ruc-ai4math/LeanStateSearch2025.3", "b3507394baec2f1cedcc41e320d956b366ece35b",
                        "81243ce3fbd05113"),
    "flan-t5": ("google/flan-t5-base", "7bcac572ce56db69c1ea7c8af255c5d7c9672fc2", "fe2ebbbbde2985be"),
}

#: Which released systems each tokenizer stands for — the provers reuse their base model's
#: tokenizer UNCHANGED (vocab + merges fingerprinted identical, 2026-09-13 survey), so benchmarking
#: the base IS benchmarking the prover. Not measured: InternLM2 (StepProver, Math-Plus, Lean-STaR)
#: ships only a SentencePiece `.model` and this env has no `sentencepiece`.
STANDS_FOR: dict[str, str] = {
    "qwen2.5": "Kimina-Prover, Goedel-Prover-V2, BFS-Prover V1/V2, REAL-Prover, Pythagoras-Prover",
    "deepseek-prover-v2": "DeepSeek-Prover V1/V1.5/V2-7B, Goedel-Prover V1, Leanabell-Prover",
    "deepseek-v3": "DeepSeek-Prover-V2-671B",
    "llemma": "Llemma (= CodeLlama)",
    "pythia": "llmstep",
    "gpt2": "GPT-f, PACT, Thor, Magnushammer (GPT-2/3 BPE)",
    "leanstatesearch": "LeanStateSearch premise retriever (the one Lean-trained tokenizer released)",
    "flan-t5": "LeanNavigator",
}

#: SCMD's fixed geometry. A token count over these is a truncated example.
LY, LT = 384, 128
#: pilot-40M's `d_model`, for the embedding-cost column. Read from the model config at run time
#: when available; this is the fallback and the run says which it used.
D_MODEL_FALLBACK = 512

IDENT = re.compile(r"(?<![\w.'])[A-Za-z_][\w']*(?:\.[A-Za-z_][\w']*)+")


# ══ adapters ═════════════════════════════════════════════════════════════════════════════════════
@dataclass
class Tok:
    name: str
    family: str
    vocab_size: int
    encode: Callable[[str], list[int]]
    decode: Callable[[list[int]], str]
    #: token char offsets on the RAW text.
    offsets: Callable[[str], list[tuple[int, int]]]
    n_unk: Callable[[list[int]], int]
    pin: str


def _hf(name: str, path: Path, family: str, pin: str) -> Tok:
    from tokenizers import Tokenizer
    t = Tokenizer.from_file(str(path))
    unk_ids = {i for i in (t.token_to_id("<unk>"), t.token_to_id("[UNK]")) if i is not None}

    def enc(s: str) -> list[int]:
        return t.encode(s, add_special_tokens=False).ids

    def offs(s: str) -> list[tuple[int, int]]:
        return [tuple(o) for o in t.encode(s, add_special_tokens=False).offsets]

    return Tok(name, family, t.get_vocab_size(with_added_tokens=True), enc,
               lambda ids: t.decode(ids, skip_special_tokens=False), offs,
               lambda ids: sum(1 for i in ids if i in unk_ids), pin)


def _bytes() -> Tok:
    def offs(s: str) -> list[tuple[int, int]]:
        out = []
        for i, ch in enumerate(s):
            out.extend([(i, i + 1)] * len(ch.encode("utf-8")))
        return out
    return Tok("bytes", "used by ReProver / Lean Copilot / LeanAgent (ByT5)", 256, lambda s: list(s.encode("utf-8")),
               lambda ids: bytes(ids).decode("utf-8", errors="replace"), offs, lambda ids: 0,
               "algorithmic")


def _ours(key: str) -> Tok:
    from scmd.tok.hf import LeanTokenizer
    t = LeanTokenizer.from_artifact(key)
    sha = hashlib.sha256(t.path.read_bytes()).hexdigest()[:16]
    unk = t._tok.token_to_id("<unk>")

    def offs(s: str) -> list[tuple[int, int]]:
        # Codec offsets mapped back to RAW characters, so `raw_boundaries` scores ours by the same
        # rule as every external tokenizer. A `↵<n>` marker token maps to the newline+indent it
        # stands for, which is whitespace and so never breaks a boundary under that rule.
        enc, pm = t.codec.encode_with_map(s)
        _ids, o = t.encode_codec_with_offsets(enc)
        # CLAMPED: the codec prepends a space the raw text does not have, and `to_source` maps
        # codec position 0 to raw -1 — which, used as a slice start, silently reads from the END
        # of the string. Found by printing the unclean identifiers: every one at a fragment's
        # first token had decoded to an empty string.
        n = len(s)
        return [(min(max(pm.to_source(a), 0), n), min(max(pm.to_source(b), 0), n)) for a, b in o]

    _OURS_CACHE[f"ours:{key}"] = t
    return Tok(f"ours:{key}", "SCMD (Metaspace BPE + layout codec)", t._tok.get_vocab_size(True),
               t.encode, t.decode, offs, lambda ids: sum(1 for i in ids if i == unk), sha)


def load_all(root: Path, *, only: Sequence[str] = ()) -> list[Tok]:
    toks: list[Tok] = [_ours("ms16k"), _ours("ms32k")]
    for v in ("16k", "32k"):
        p = root / "vanilla" / v / TOKENIZER_FILE
        if p.is_file():
            toks.append(_hf(f"vanilla-bpe:{v}", p, "byte-level BPE, same split + vocab (CONTROL)",
                            hashlib.sha256(p.read_bytes()).hexdigest()[:16]))
        else:
            print(f"NOT MEASURED: vanilla-bpe:{v} — run `train-controls` first", file=sys.stderr)
    toks.append(_bytes())
    for name, (repo, rev, sha) in EXTERNAL.items():
        p = root / "external" / name / TOKENIZER_FILE
        if not p.is_file():
            print(f"NOT MEASURED: hf:{name} — {p} absent", file=sys.stderr)
            continue
        got = hashlib.sha256(p.read_bytes()).hexdigest()[:16]
        if got != sha:
            raise SystemExit(f"hf:{name}: {p} has sha {got}, pinned {sha} ({repo}@{rev[:12]}). "
                             f"A re-uploaded tokenizer is a different artifact; re-pin deliberately.")
        fam = f"used by {STANDS_FOR[name]}" if name in STANDS_FOR else f"standard ({repo})"
        toks.append(_hf(f"hf:{name}", p, fam, f"{repo}@{rev[:12]} sha {sha}"))
    if only:
        toks = [t for t in toks if any(o in t.name for o in only)]
    return toks


# ══ the controls ═════════════════════════════════════════════════════════════════════════════════
def train_controls(root: Path, train_files: Sequence[Path]) -> None:
    """GPT-2's recipe at SCMD's two vocab sizes, on SCMD's train split. Nothing Lean-specific."""
    from tokenizers import Tokenizer, decoders, models, pre_tokenizers, trainers

    from scmd.tok.train_bpe import BPE_MIN_FREQUENCY
    files = [str(p) for p in train_files]
    for v, size in (("16k", 16384), ("32k", 32768)):
        t0 = time.time()
        tok = Tokenizer(models.BPE())
        tok.pre_tokenizer = pre_tokenizers.ByteLevel(add_prefix_space=False)
        tok.decoder = decoders.ByteLevel()
        tok.train(files, trainers.BpeTrainer(
            vocab_size=size, min_frequency=BPE_MIN_FREQUENCY, show_progress=False,
            initial_alphabet=pre_tokenizers.ByteLevel.alphabet(), special_tokens=["<unk>"]))
        out = root / "vanilla" / v
        out.mkdir(parents=True, exist_ok=True)
        tok.save(str(out / TOKENIZER_FILE))
        (out / "CARD.json").write_text(json.dumps({
            "recipe": "ByteLevel pre-tokenizer + ByteLevel decoder + BPE (GPT-2's), no codec",
            "vocab_size": size, "min_frequency": BPE_MIN_FREQUENCY,
            "n_train_files": len(files), "train_wall_s": round(time.time() - t0, 1),
            "why": "the matched-vocabulary control: same split, same size, none of SCMD's choices"},
            indent=2) + "\n", encoding="utf-8")
        print(f"vanilla-bpe:{v} trained in {time.time() - t0:.1f}s -> {out}")


# ══ the measurements ═════════════════════════════════════════════════════════════════════════════
def raw_boundaries(text: str, offs: Sequence[tuple[int, int]]) -> Callable[[int], bool]:
    """`is_boundary(x)`: no token has NON-WHITESPACE content on both sides of x.

    SYMMETRIC IN WHITESPACE, and the first draft was not. It allowed whitespace glued to a token's
    START (Metaspace's `▁x`, GPT-2's ` x`) but counted whitespace glued to its END as a straddle — so
    every tokenizer on the cl100k regex family, which merges a punctuation run with the newline
    after it (`)\n` is one token), read 0.695232 span-exact, identically to six decimals across
    cl100k, o200k, Llama-3 and Qwen2.5. Identical figures across different vocabularies were the
    tell: the rule was measuring a shared pre-tokenizer regex's whitespace habit, not segmentation.
    Layout glued to either side of a token is not content, so neither side breaks a boundary.
    """
    straddled = bytearray(len(text) + 1)
    for a, b in offs:
        if b - a < 2:
            continue
        lo = a
        while lo < b and text[lo].isspace():
            lo += 1
        hi = b
        while hi > lo and text[hi - 1].isspace():
            hi -= 1
        for x in range(lo + 1, hi):          # strictly inside the token's non-whitespace core
            straddled[x] = 1
    return lambda x: not straddled[x] if 0 <= x <= len(text) else False


def _pct(xs: Sequence[int], q: float) -> int:
    if not xs:
        return 0
    s = sorted(xs)
    return s[min(len(s) - 1, int(q * len(s)))]


def holdout_blocks(records: Path, holdout_rel: set[str]) -> list[dict[str, Any]]:
    out = []
    with records.open(encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            if r.get("file") not in holdout_rel:
                continue
            for d in r.get("decls") or ():
                if d.get("is_thm") and d.get("proof_source") and d.get("stmt_source"):
                    out.append(d)
    return out


def measure(tok: Tok, files: Sequence[Path], blocks: Sequence[dict[str, Any]], *,
            parity: bool = False) -> dict[str, Any]:
    t0 = time.time()
    chars = nbytes = ntok = ok = unk = 0
    for p in files:
        s = p.read_text(encoding="utf-8", errors="replace")
        ids = tok.encode(s)
        chars += len(s)
        nbytes += len(s.encode("utf-8"))
        ntok += len(ids)
        unk += tok.n_unk(ids)
        ok += tok.decode(ids) == s
    res: dict[str, Any] = {
        "name": tok.name, "family": tok.family, "vocab_size": tok.vocab_size, "pin": tok.pin,
        "holdout": {"n_files": len(files), "chars": chars, "tokens": ntok,
                    "chars_per_token": round(chars / ntok, 4), "bytes_per_token": round(nbytes / ntok, 4),
                    "roundtrip_files": ok, "unk_tokens": unk}}

    proof_len, stmt_len = [], []
    frag_ok = frag_n = 0
    spans_n = spans_exact = 0
    s5_n = s5_exact = 0
    id_n = id_clean = id_tokens = 0
    for d in blocks:
        stmt, proof = d["stmt_source"], d["proof_source"]
        s_ids, p_ids = tok.encode(stmt), tok.encode(proof)
        stmt_len.append(len(s_ids))
        proof_len.append(len(p_ids))
        frag_n += 2
        frag_ok += (tok.decode(s_ids) == stmt) + (tok.decode(p_ids) == proof)
        spans = d.get("spans") or ()
        base = int(d["char_end"]) - len(proof)
        if tok.name in _OURS_CACHE and spans:
            # S5's gated definition, beside the raw rule below — the parity the docstring promises.
            from scmd.tok.align import AlignError, align_spans
            try:
                al = align_spans(proof, spans, _OURS_CACHE[tok.name], base_offset=base)
                s5_n += len(al.spans)
                s5_exact += sum(1 for x in al.spans if x.exact)
            except AlignError:
                pass
        offs = tok.offsets(proof)
        is_b = raw_boundaries(proof, offs)
        for sp in spans:
            cs, ce = int(sp["char_start"]) - base, int(sp["char_end"]) - base
            if not (0 <= cs <= ce <= len(proof)):
                continue
            spans_n += 1
            spans_exact += is_b(cs) and is_b(ce)
        for m in IDENT.finditer(proof):
            a, b = m.span()
            id_n += 1
            id_clean += is_b(a) and is_b(b)
            id_tokens += sum(1 for (x, y) in offs if x < b and y > a)
    n = len(blocks)
    res["fragments"] = {
        "n_blocks": n,
        "stmt_tokens_mean": round(statistics.fmean(stmt_len), 2) if n else None,
        "proof_tokens_mean": round(statistics.fmean(proof_len), 2) if n else None,
        "proof_tokens_p50_p90_p99": [_pct(proof_len, .5), _pct(proof_len, .9), _pct(proof_len, .99)],
        "frac_proof_over_Ly": round(sum(x > LY for x in proof_len) / n, 6) if n else None,
        "frac_stmt_over_Lt": round(sum(x > LT for x in stmt_len) / n, 6) if n else None,
        "roundtrip_frac": round(frag_ok / frag_n, 6) if frag_n else None,
    }
    res["alignment"] = {"rule": "raw_boundaries", "n_spans": spans_n,
                        "exact_frac": round(spans_exact / spans_n, 6) if spans_n else None}
    if s5_n:
        res["alignment"]["s5_align_spans_exact_frac"] = round(s5_exact / s5_n, 6)
        res["alignment"]["s5_n_spans"] = s5_n
    res["identifiers"] = {"n": id_n, "clean_frac": round(id_clean / id_n, 6) if id_n else None,
                          "tokens_per_identifier": round(id_tokens / id_n, 3) if id_n else None}
    res["lossless"] = res["holdout"]["roundtrip_files"] == len(files)
    res["wall_s"] = round(time.time() - t0, 1)
    return res


_OURS_CACHE: dict[str, Any] = {}


def render_md(rows: Sequence[dict[str, Any]], meta: dict[str, Any], d_model: int) -> str:
    L = [f"# Tokenizer benchmark — {meta['measured_at']}", "",
         "NOT A GATED MEASUREMENT. Population: the seed-0 HOLDOUT (408 mathlib files and the "
         f"{meta['n_blocks']:,} theorem blocks extracted from them); SCMD's tokenizers never saw it, "
         "the external ones very likely did (GitHub).", "",
         f"| tokenizer | family | V | emb params @d={d_model} | chars/tok | round-trip files | "
         "proof tok mean | p99 | >Ly=384 | span-exact | ident clean | tok/ident |",
         "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for r in rows:
        h, f, a, i = r["holdout"], r["fragments"], r["alignment"], r.get("identifiers") or {}
        L.append(f"| `{r['name']}` | {r['family']} | {r['vocab_size']:,} | "
                 f"{r['vocab_size'] * d_model / 1e6:.1f}M | {h['chars_per_token']} | "
                 f"{h['roundtrip_files']}/{h['n_files']} | {f['proof_tokens_mean']} | "
                 f"{f['proof_tokens_p50_p90_p99'][2]} | {f['frac_proof_over_Ly']} | "
                 f"{a['exact_frac']}{' (S5 ' + str(a['s5_align_spans_exact_frac']) + ')' if 's5_align_spans_exact_frac' in a else ''} | "
                 f"{i.get('clean_frac', '—')} | {i.get('tokens_per_identifier', '—')} |")
    L += ["", "span-exact: every row by `raw_boundaries`; SCMD's rows also carry S5's gated "
          "`align_spans` figure in brackets, so the two definitions are compared on one tokenizer.",
          "A tokenizer whose round-trip column is below 408/408 is LOSSY: it cannot emit a Lean proof, "
          "and its other columns describe a text it cannot reproduce."]
    return "\n".join(L) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("train-controls")
    r = sub.add_parser("run")
    r.add_argument("--out", required=True)
    r.add_argument("--only", nargs="*", default=[])
    r.add_argument("--limit-blocks", type=int, default=0)
    r.add_argument("--measured-at", default=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
    a = ap.parse_args()

    cfg = load_host_config(None)
    root = Path(cfg.data_root) / "tokbench"
    from scmd.tok.split import seed0_split
    split = seed0_split(Path(cfg.lean.mathlib_root))
    if a.cmd == "train-controls":
        train_controls(root, split.train)
        return 0

    from scmd.lean.corpus import ARTIFACT_DIRS
    records = Path(cfg.corpus_root) / ARTIFACT_DIRS["extract"] / "records.jsonl"
    mroot = Path(cfg.lean.mathlib_root)
    rel = {str(p.relative_to(mroot)) for p in split.holdout}
    blocks = holdout_blocks(records, rel)
    if a.limit_blocks:
        blocks = blocks[:a.limit_blocks]
    print(f"holdout: {len(split.holdout)} files, {len(blocks)} theorem blocks "
          f"(split sha {split.sha256[:16]})", file=sys.stderr)
    try:
        from scmd.model.scmd import TIERS
        d_model, d_src = int(TIERS["pilot"].d), "scmd.model.scmd.TIERS['pilot'].d"
    except Exception as exc:  # noqa: BLE001 - the column is descriptive; say where it came from
        d_model, d_src = D_MODEL_FALLBACK, f"fallback ({type(exc).__name__})"

    rows = []
    for tok in load_all(root, only=a.only):
        res = measure(tok, split.holdout, blocks)
        rows.append(res)
        print(f"{tok.name:24s} V={tok.vocab_size:>7,} c/t={res['holdout']['chars_per_token']:<7} "
              f"rt={res['holdout']['roundtrip_files']}/{len(split.holdout)} "
              f"proof={res['fragments']['proof_tokens_mean']} >Ly={res['fragments']['frac_proof_over_Ly']} "
              f"span={res['alignment']['exact_frac']} ({res['wall_s']}s)", file=sys.stderr)
    meta = {"measured_at": a.measured_at, "host": cfg.name, "mathlib_rev": cfg.lean.mathlib_rev,
            "split_sha256": split.sha256, "n_files": len(split.holdout), "n_blocks": len(blocks),
            "d_model": d_model, "d_model_source": d_src,
            "not_a_measurement": "tokenizer_bench is report-only; no row here is gated"}
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "bench.json").write_text(json.dumps({"meta": meta, "rows": rows}, indent=2) + "\n",
                                    encoding="utf-8")
    (out / "bench.md").write_text(render_md(rows, meta, d_model), encoding="utf-8")
    print(f"wrote {out / 'bench.json'} and {out / 'bench.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
