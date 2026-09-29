"""T4 — how much of ms16k's vocabulary is COMMENT vocabulary, and does corpus_v5c use it?

    cd ~/LeanDLLM/.claude/worktrees/v5c && PYTHONPATH=$PWD PYTHONNOUSERSITE=1 OMP_NUM_THREADS=4 \
      nice -n 10 ~/miniconda3/envs/scmd/bin/python /data/scmd/scratch/v5c-review/tmp/tokenization/t4_commentvocab.py

ms16k was fit to WHOLE mathlib files at fabf563a (CARD.json: 7,761 train files; 21.11% of fit
characters are comments per the constitution's Article 13 measurement). This re-tokenises the
tokenizer's OWN train half (scmd.tok.split.seed0_split — the one definition) exactly as it was fit
(whole files), attributes every token to COMMENT or CODE by where its first character sits
(comment spans from the constitution's lexer, copied in common.py), and joins the per-id counts
with corpus_v5c's per-id usage from T1. No Lean. Analysis, not evidence.
"""
import collections, json, sys, time
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path.cwd()))
sys.path.insert(0, "/data/scmd/scratch/v5c-review/tmp/tokenization")
from common import OUT, comment_spans
from scmd.tok.split import seed0_split
from scmd.tok.hf import LeanTokenizer
from scmd.tok.codec import CODEC

T0 = time.time()
MATHLIB_FIT = "/data/scmd/lean/library-v4.31.0/.lake/packages/mathlib"
tok = LeanTokenizer.from_artifact("ms16k")
raw = tok.raw
V = 16384
sp = seed0_split(MATHLIB_FIT)
train = [Path(p) for p in sp.train]
print("train files", len(train), "split sha", sp.sha256[:8], file=sys.stderr)
cnt_comment = np.zeros(V, np.int64)
cnt_code = np.zeros(V, np.int64)
chars_comment = chars_code = 0
tok_comment = tok_code = 0
n_files = 0
for f in train:
    src = f.read_text(encoding="utf-8")
    try:
        enc, pm = CODEC.encode_with_map(src)
    except Exception:
        continue
    n_files += 1
    mask = np.zeros(len(src) + 1, bool)
    for c in comment_spans(src):
        mask[c.start:c.end] = True
    chars_comment += int(mask[:len(src)].sum())
    chars_code += len(src) - int(mask[:len(src)].sum())
    e = raw.encode(enc)
    # codec offset -> source offset for each token's first character
    for tid, (a, _b) in zip(e.ids, e.offsets):
        s = pm.to_source(a)
        # a token starting on a ▁ belongs with the character after it
        if s < len(src) and src[s] == " " and s + 1 < len(src):
            s += 1
        if mask[min(s, len(src))]:
            cnt_comment[tid] += 1
            tok_comment += 1
        else:
            cnt_code[tid] += 1
            tok_code += 1
print("tokenised", n_files, round(time.time() - T0, 1), file=sys.stderr)
v5c = np.load(Path(OUT) / "t1_vocab_counts.npy").sum(axis=0)   # target+proof+premise, ids < V
tot = cnt_comment + cnt_code
share_c = np.where(tot > 0, cnt_comment / np.maximum(1, tot), 0.0)
comment_vocab = (tot > 0) & (share_c >= 0.9)
mostly_comment = (tot > 0) & (share_c >= 0.5)
code_used = cnt_code > 0
inv = [None] * V
for t_, i in tok.raw.get_vocab().items():
    inv[i] = t_
res = {
    "fit_files_tokenised": n_files, "split_sha": sp.sha256,
    "fit_chars": {"comment": chars_comment, "code": chars_code,
                  "comment_frac": round(chars_comment / (chars_comment + chars_code), 4)},
    "fit_tokens": {"comment": tok_comment, "code": tok_code,
                   "comment_frac": round(tok_comment / (tok_comment + tok_code), 4)},
    "cpt_comment": round(chars_comment / tok_comment, 4), "cpt_code": round(chars_code / tok_code, 4),
    "ids_seen_in_fit": int((tot > 0).sum()),
    "ids_never_in_fit_text": int((tot == 0).sum()),
    "ids_ge90pct_comment": int(comment_vocab.sum()),
    "ids_ge50pct_comment": int(mostly_comment.sum()),
    "ids_only_in_comments": int(((cnt_code == 0) & (cnt_comment > 0)).sum()),
    "v5c_tokens_total": int(v5c.sum()),
    "v5c_tokens_on_ge90pct_comment_ids": int(v5c[comment_vocab].sum()),
    "v5c_tokens_on_ge50pct_comment_ids": int(v5c[mostly_comment].sum()),
    "ge90pct_comment_ids_unused_in_v5c": int((comment_vocab & (v5c == 0)).sum()),
    "ge90pct_comment_ids_used_lt10_in_v5c": int((comment_vocab & (v5c < 10)).sum()),
    "ids_unused_in_v5c": int((v5c[8:] == 0).sum()),
    "ids_unused_in_v5c_that_are_ge90pct_comment": int((comment_vocab & (v5c == 0)).sum()),
    "ids_unused_in_v5c_that_are_code_used": int((code_used & (v5c == 0))[8:].sum()),
    "examples_comment_vocab_top": [(inv[i], int(cnt_comment[i]), int(v5c[i]))
                                   for i in np.argsort(-cnt_comment * comment_vocab)[:40]],
    "examples_comment_vocab_used_in_v5c": [(inv[i], int(cnt_comment[i]), int(cnt_code[i]), int(v5c[i]))
                                           for i in np.argsort(-(v5c * comment_vocab))[:30]],
    "elapsed_s": round(time.time() - T0, 1),
}
(Path(OUT) / "t4_commentvocab.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
np.save(Path(OUT) / "t4_fit_counts.npy", np.stack([cnt_comment, cnt_code]))
print(json.dumps(res, indent=1, ensure_ascii=False))
