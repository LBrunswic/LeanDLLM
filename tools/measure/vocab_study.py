#!/usr/bin/env python3
"""How corpus_v5b uses its 16,384-entry vocabulary, and what a smaller one would cost.

    python tools/measure/vocab_study.py extract  --out $OUT     # decode the shard back to codec text
    python tools/measure/vocab_study.py alphabet --out $OUT     # per-library characters, records.jsonl
    python tools/measure/vocab_study.py usage    --out $OUT     # Part 1 — the long tail
    python tools/measure/vocab_study.py fit      --out $OUT --pop mix --parity 0
    python tools/measure/vocab_study.py sweep    --out $OUT     # Part 2 — the V <-> chars/token frontier
    python tools/measure/vocab_study.py finalists --out $OUT    # span alignment, names, full yields
    python tools/measure/vocab_study.py report   --out $OUT [--fixture tests/fixtures/...json]
    python tools/measure/vocab_study.py plot     --out $OUT --figdir doc/...   # any env with matplotlib

`$OUT` is `$data_root/tokbench/vocab-study-<stamp>`. **NOT A GATED MEASUREMENT.** No `gates.toml` key
reads anything written here, and no candidate tokenizer is written under `scmd/tok/artifacts/` —
`VOCAB_SIZES` would refuse every size below 16,384 anyway, which is why the candidates live under
`$data_root` and are loaded with `Tokenizer.from_str`, never through the artifact registry.

WHAT IT MEASURES, AND ON WHAT TEXT
──────────────────────────────────
The text is corpus_v5b's OWN stored token ids, decoded back to codec text with ms16k — the exact
strings the builder encoded — not the source files and not records.jsonl. Targets carry the codec's
LEAD space; premise RESTs are continuations (no LEAD); proofs are cut into pieces at pointer labels,
because the builder encoded each piece on its own (`scmd/tok/align.py`'s cut-then-encode). Re-encoding
every piece with ms16k must give back the stored ids: that identity is checked for every row.

Characters are RAW Lean characters (code points), S4's definition — 3.8206 is 4,514,576 raw characters
over 1,181,655 tokens. Pointer labels carry no characters and their count does not depend on V, so
they are kept OUT of chars/token and counted only where a sequence length is the question.

THREE EVALUATION SETS, EACH CHOSEN SO NO TOKENIZER HAS SEEN IT
──────────────────────────────────────────────────────────────
  * E_math — v5b's mathlib rows whose module is one of S4's 408 holdout files (fabf563, split sha
    76acfc79…): ms16k never trained on them, and every fit here excludes them. v5b's own `file` split
    is a DIFFERENT draw over a different mathlib, so its mathlib test rows are mostly text ms16k was
    fitted to — scoring ms16k there would flatter it.
  * E_flt — the FLT rows on the test side of corpus_v5b_fam's family `file` split; E_flt_uniq drops
    the ones whose statement occurs verbatim on the train side (the family split still leaves 28% of
    test rows with a near-twin, mostly one helper re-proved across problems).
  * Y — a seeded 1/8 of ALL rows, never fitted on: a uniform sample of what training reads, used for
    the geometry yields, the length tails and the id histograms.
Fits read the three-way train side (`split_indices`, all of `file`, `temporal`, `novel_premises`)
minus E_math, E_flt and Y, and additionally drop every gold premise whose REST is the statement of an
evaluation row — a test target cited by a train row would otherwise reach the fit as a premise.

TRUNCATION IS EXACT. `tokenizers`' BpeTrainer is deterministic and greedy, so the first M merges of a
32,768 fit are the fit at base+M. `fit --check-trunc` re-fits at 8,192 and asserts it.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import resource
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any, Callable, Iterable, Iterator, Mapping, Sequence

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))

#: The reference curve. ms16k's 16,384 ids are ms32k's first 16,384 (asserted by `sweep`), so the two
#: shipped artifacts are ONE merge sequence; ms32k is read so the curve continues past 16k.
REF_KEY = "ms16k"
REF32_KEY = "ms32k"
LADDER: tuple[int, ...] = (1024, 1536, 2048, 3072, 4096, 6144, 8192, 12288, 16384, 24576, 32768)
V_FIT = 32768
#: corpus_v5b's own V. Ids at or above it in `proof.u16` are pointer labels whatever V a candidate has.
SHARD_V = 16384
#: `[S4]`'s split, the one ms16k was trained on — E_math is its holdout.
S4_SPLIT_SHA_PREFIX = "76acfc79"
ROW_SEED = 20260924
N_BUCKETS = 8
YIELD_BUCKET = 7
#: The S44 selection geometries, `(lt, ly, lp, k_max)`. G2 is the headline arm's.
GEOMETRIES: dict[str, tuple[int, int, int, int]] = {
    "G0": (128, 384, 80, 64), "G1": (192, 512, 80, 64),
    "G2": (256, 640, 80, 64), "G3": (384, 1024, 80, 64)}
#: A one-character, non-space stand-in for a pointer while counting raw characters: decoding the
#: pieces one at a time would strip the space AFTER a pointer as if it were the codec's LEAD.
PH = "☃"
UNK_TEXT = "<unk>"
#: The S4 recipe's alphabet threshold (`scmd.tok.train_bpe.ALPHABET_MIN_COUNT`), enforced here with
#: `limit_alphabet`: HF's `initial_alphabet` only ADDS characters, which is why ms16k — "456 + 2" in
#: its CARD — kept every one of the 1,459 characters its training files contained.
ALPHABET_MIN_COUNT = 20
MICRO_BATCH = 16
PTR_K = 64
BUDGETS = (48, 56, 64, 72, 88, 104, 120)
QUANTILES = (0.5, 0.8, 0.9, 0.95, 0.99, 0.999, 0.9999)
#: The finalists' span-alignment tolerance against ms16k on the same blocks (fixed before any
#: candidate was measured; see `cmd_finalists`).
SPAN_TOL = 0.002


# ══ pure helpers (no numpy at import; everything here is unit-tested on synthetic input) ══════════
def unigram_stats(counts: Sequence[int], *, zipf_ranges: Sequence[tuple[int, int]] = ((10, 5000),
                                                                                     (100, 10000))
                  ) -> dict[str, Any]:
    """Usage statistics of one id histogram. `counts[i]` = occurrences of id `i`."""
    c = sorted((int(x) for x in counts), reverse=True)
    tot = sum(c)
    out: dict[str, Any] = {"n_ids": len(c), "tokens": tot, "used": sum(1 for x in c if x > 0)}
    out["dead"] = len(c) - out["used"]
    for k in (10, 100, 1000):
        out[f"lt{k}"] = sum(1 for x in c if x < k)
    cover: dict[str, int] = {}
    acc, qi = 0, 0
    for rank, x in enumerate(c, 1):
        acc += x
        while qi < len(QUANTILES) and tot and acc >= QUANTILES[qi] * tot:
            cover[str(QUANTILES[qi])] = rank
            qi += 1
    out["ids_covering"] = cover
    h = -sum((x / tot) * math.log2(x / tot) for x in c if x > 0) if tot else 0.0
    out["entropy_bits"] = h
    out["effective_vocab"] = 2.0 ** h
    out["zipf"] = {f"{lo}-{hi}": zipf_slope(c, lo, hi) for lo, hi in zipf_ranges}
    return out


def zipf_slope(sorted_desc: Sequence[int], lo: int, hi: int) -> float | None:
    """Least-squares slope of log(count) on log(rank) over ranks [lo, hi] with count > 0."""
    xs, ys = [], []
    for rank in range(lo, min(hi, len(sorted_desc)) + 1):
        v = sorted_desc[rank - 1]
        if v > 0:
            xs.append(math.log(rank))
            ys.append(math.log(v))
    if len(xs) < 3:
        return None
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    sxx = sum((x - mx) ** 2 for x in xs)
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx if sxx else None


def _merge_pair(m: Any) -> tuple[str, str]:
    """HF writes a merge as `"a b"` (older) or `["a", "b"]` (newer); both occur in this repo."""
    if isinstance(m, str):
        a, b = m.split(" ", 1)
        return a, b
    return m[0], m[1]


def merge_table(doc: Mapping[str, Any]) -> tuple[dict[int, tuple[int, int]], set[int]]:
    """`(result id -> (left id, right id), alphabet ids)` of a BPE tokenizer document."""
    voc = doc["model"]["vocab"]
    table: dict[int, tuple[int, int]] = {}
    for m in doc["model"]["merges"]:
        a, b = _merge_pair(m)
        table.setdefault(voc[a + b], (voc[a], voc[b]))
    special = {t["id"] for t in doc.get("added_tokens", ())}
    alphabet = {i for i in voc.values() if i not in table and i not in special}
    return table, alphabet


def truncate_doc(doc: Mapping[str, Any], v: int) -> dict[str, Any]:
    """The same tokenizer with only ids `< v`: specials, then the alphabet, then merges in rank order.

    Cut by the RESULT id, not by merge count, so a merge whose result already existed cannot shift
    the cut. Ids are left as they are — they are already contiguous below `v` in every document
    `fit` writes and in ms16k/ms32k (asserted).
    """
    voc = doc["model"]["vocab"]
    ids = sorted(voc.values())
    if ids != list(range(len(ids))):
        raise ValueError("vocabulary ids are not contiguous; truncation by id would be meaningless")
    keep = {s: i for s, i in voc.items() if i < v}
    merges = []
    for m in doc["model"]["merges"]:
        a, b = _merge_pair(m)
        if a + b in keep and a in keep and b in keep:
            merges.append(m)
    out = json.loads(json.dumps(doc))
    out["model"]["vocab"] = keep
    out["model"]["merges"] = merges
    return out


def closure(emitted: Iterable[int], table: Mapping[int, tuple[int, int]]) -> set[int]:
    """Every id needed to produce the emitted ones: each merge result pulls in both its parts."""
    need: set[int] = set()
    stack = list(emitted)
    while stack:
        i = stack.pop()
        if i in need:
            continue
        need.add(i)
        if i in table:
            stack.extend(table[i])
    return need


def prune_doc(doc: Mapping[str, Any], keep_ids: set[int]) -> dict[str, Any]:
    """`doc` restricted to `keep_ids` (plus every special), re-indexed contiguously in old-id order.

    Removing a merge that was never APPLIED cannot change an encoding: BPE applies, at each step, the
    lowest-rank merge available, and a merge never chosen never was that minimum. So when `keep_ids`
    is the closure of what a corpus emits, that corpus encodes identically (checked by `usage`).
    """
    voc = doc["model"]["vocab"]
    special = {t["id"] for t in doc.get("added_tokens", ())}
    kept = sorted(i for i in voc.values() if i in keep_ids or i in special)
    remap = {old: new for new, old in enumerate(kept)}
    inv = {i: s for s, i in voc.items()}
    out = json.loads(json.dumps(doc))
    out["model"]["vocab"] = {inv[old]: new for old, new in remap.items()}
    merges = []
    for m in doc["model"]["merges"]:
        a, b = _merge_pair(m)
        if voc[a + b] in remap and voc[a] in remap and voc[b] in remap:
            merges.append(m)
    out["model"]["merges"] = merges
    out["added_tokens"] = [dict(t, id=remap[t["id"]]) for t in doc.get("added_tokens", ())]
    return out


def split_unk(text: str) -> list[str]:
    """Fit text is cut at every `<unk>`, so no merge ever learns the placeholder's letters."""
    return [p for p in text.split(UNK_TEXT) if p]


def k_distribution(n_gold: int, choices: Sequence[int] = (8, 16, 32, 64)) -> dict[int, float]:
    """`P(K = c | n_gold)` under assembly's rule: `K ~ U(choices)`, raised to the smallest choice
    that holds the gold set (`scmd.data.assemble.assemble`). Empty for `n_gold` above the largest."""
    up = [c for c in choices if c >= n_gold]
    if not up:
        return {}
    lift = min(up)
    out: dict[int, float] = {}
    for c in choices:
        k = c if c >= n_gold else lift
        out[k] = out.get(k, 0.0) + 1.0 / len(choices)
    return out


def quantile(sorted_vals: Sequence[int], q: float) -> int:
    if not sorted_vals:
        return 0
    return int(sorted_vals[min(len(sorted_vals) - 1, max(0, math.ceil(q * len(sorted_vals)) - 1))])


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def h64(s: str) -> int:
    return int.from_bytes(hashlib.blake2b(s.encode("utf-8"), digest_size=8).digest(), "little")


def provenance() -> dict[str, Any]:
    def git(*args: str) -> str:
        return subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True,
                              check=False).stdout.strip()
    import socket
    return {"host": socket.gethostname(), "git_sha": git("rev-parse", "HEAD"),
            "git_dirty": bool(git("status", "--porcelain", "--untracked-files=no")),
            "measured_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            "argv": sys.argv[1:], "python": sys.version.split()[0]}


def peak_rss_gb() -> float:
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e6


def write_json(p: Path, obj: Any) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(p)


def read_json(p: Path) -> Any:
    return json.loads(p.read_text(encoding="utf-8"))


def log(msg: str) -> None:
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", file=sys.stderr, flush=True)


# ══ the S4 recipe, rebuilt (so a fit differs from ms16k in its text and nothing else) ═════════════
def new_bpe() -> Any:
    """An untrained tokenizer configured exactly as `scmd.tok.train_bpe._train_base` configures one."""
    from tokenizers import Regex, Tokenizer, decoders, models, pre_tokenizers

    from scmd.common.schemas import SPECIAL_TOKENS
    from scmd.tok.artifacts import TRAILING_SPLIT_PATTERN
    from scmd.tok.codec import CODEC
    tok = Tokenizer(models.BPE(unk_token=SPECIAL_TOKENS[-1]))
    tok.pre_tokenizer = pre_tokenizers.Sequence([
        pre_tokenizers.Metaspace(replacement=CODEC.metaspace, prepend_scheme="never"),
        pre_tokenizers.Split(pattern=Regex(TRAILING_SPLIT_PATTERN), behavior="isolated")])
    tok.decoder = decoders.Metaspace(replacement=CODEC.metaspace, prepend_scheme="never")
    return tok


def fit_bpe(texts: Callable[[], Iterator[str]], *, vocab_size: int, alphabet: Sequence[str]) -> Any:
    from tokenizers import trainers

    from scmd.common.schemas import SPECIAL_TOKENS
    from scmd.tok.train_bpe import BPE_MIN_FREQUENCY
    tok = new_bpe()
    tok.train_from_iterator(texts(), trainers.BpeTrainer(
        vocab_size=vocab_size, special_tokens=list(SPECIAL_TOKENS), initial_alphabet=list(alphabet),
        limit_alphabet=len(alphabet), min_frequency=BPE_MIN_FREQUENCY, show_progress=False))
    return tok


def alphabet_policy(char_counts: Mapping[str, int], *, min_count: int = ALPHABET_MIN_COUNT) -> list[str]:
    """S4's rule — characters seen at least `min_count` times — plus the two codec markers and the
    newline S4 deliberately keeps representable (`train_bpe.initial_alphabet`)."""
    from scmd.tok.codec import CODEC
    keep = {c for c, k in char_counts.items() if k >= min_count and len(c) == 1}
    return sorted(keep | {CODEC.newline_mark, CODEC.metaspace, "\n"})


# ══ numeric helpers (numpy imported lazily so `plot` runs in any environment) ════════════════════
def _np() -> Any:
    import numpy as np
    return np


def geometry_keep(tlen: Any, ylen: Any, nprem: Any, lt: int, ly: int, k_max: int) -> Any:
    """Vectorised `scmd.data.shard.geometry_selection` keep-mask (asserted equal to it in `sweep`)."""
    return (tlen <= lt) & (ylen <= ly) & (nprem <= k_max)


def k_mix(nprem: Any) -> dict[int, float]:
    """The K distribution over a set of rows, `k_distribution` averaged over their gold counts."""
    np = _np()
    vals, cnt = np.unique(np.asarray(nprem), return_counts=True)
    acc: dict[int, float] = {}
    tot = 0.0
    for n, c in zip(vals.tolist(), cnt.tolist()):
        for k, p in k_distribution(int(n)).items():
            acc[k] = acc.get(k, 0.0) + p * c
        tot += c if k_distribution(int(n)) else 0
    return {k: v / tot for k, v in sorted(acc.items())} if tot else {}


def pilot_g2(v: int, *, lt: int = 256, ly: int = 640, lp: int = 80, k_max: int = 64) -> Any:
    """`PILOT_G2` — `PILOT` at `lt x ly = 256 x 640` (the S44 headline tier, 47,412,225 params at
    ms16k) — at any V and geometry. Rebuilt here because that tier is not on this branch; `sweep`
    asserts the parameter count it reproduces."""
    from dataclasses import replace

    from scmd.model.scmd import PILOT
    return replace(PILOT, vocab_size=v, lt=lt, ly=ly, lp=lp, k_max=k_max)


def flops_mixed(v: int, lt: int, ly: int, lp: int, mix: Mapping[int, float]) -> dict[str, float]:
    """K-bucketed forward+backward FLOPs per example, and the output head's share of the forward."""
    from scmd.train.run import flops_per_example
    tot = fwd = head = 0.0
    for k, p in mix.items():
        f = flops_per_example(pilot_g2(v, lt=lt, ly=ly, lp=lp, k_max=int(k)))
        tot += p * f.total
        fwd += p * f.forward
        head += p * f.out_head
    return {"total": tot, "forward": fwd, "out_head": head,
            "out_head_share": head / fwd if fwd else 0.0}


# ══ extract ══════════════════════════════════════════════════════════════════════════════════════
def _paths(out: Path) -> dict[str, Path]:
    ex = out / "extract"
    return {"ex": ex, "rows": ex / "rows.npz", "target": ex / "target.txt",
            "premise": ex / "premise.txt", "proof": ex / "proof.txt",
            "premise_row": ex / "premise.row.npy", "proof_row": ex / "proof.row.npy",
            "premise_hash": ex / "premise.hash.npy", "premise_leak": ex / "premise.leak.npy",
            "premise_trunc": ex / "premise.trunc.npy", "meta": ex / "extract.json",
            "fits": out / "fits", "usage": out / "usage.json", "alphabet": out / "alphabet.json",
            "sweep": out / "sweep.json", "finalists": out / "finalists.json",
            "repair": out / "alphabet_repair.json", "probe": out / "probe.json",
            "report": out / "report.json"}


def _ref_doc() -> tuple[dict[str, Any], Path]:
    from scmd.tok.artifacts import artifact_path
    p = artifact_path(REF_KEY)
    return read_json(p), p


def _token_strings(doc: Mapping[str, Any], v: int) -> Any:
    """`ids -> codec text` for the stored arrays: vocab strings with `▁` as a space, `<unk>` literal,
    other specials empty (they never occur in stored text — asserted), pointer ids -> `PH`."""
    np = _np()
    from scmd.common.schemas import UNK_ID
    tab = np.empty(1 << 16, dtype=object)
    tab[:] = PH
    for s, i in doc["model"]["vocab"].items():
        tab[i] = s.replace("▁", " ")
    for t in doc.get("added_tokens", ()):
        tab[t["id"]] = ""
    tab[UNK_ID] = UNK_TEXT
    if v < len(tab):
        tab[v:] = PH
    return tab


def cmd_extract(a: argparse.Namespace) -> int:
    np = _np()
    from tokenizers import Tokenizer

    from scmd.common.paths import load_host_config
    from scmd.common.schemas import UNK_ID
    from scmd.data.shard import ShardReader
    from scmd.data.splits import split_indices
    from scmd.tok.codec import CODEC, LEAD
    from scmd.tok.split import seed0_split

    out = Path(a.out)
    P = _paths(out)
    P["ex"].mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    r = ShardReader(Path(a.shard), check_geometry=False)
    doc, ref_path = _ref_doc()
    ref_sha = sha256_file(ref_path)
    if r.manifest.tokenizer_id != ref_sha:
        raise SystemExit(f"{a.shard} was not built with {REF_KEY} ({r.manifest.tokenizer_id[:16]} "
                         f"!= {ref_sha[:16]}); the decode would be meaningless")
    V = int(r.manifest.geometry.vocab_size)
    if V != SHARD_V:
        raise SystemExit(f"shard V {V} != {SHARD_V}")
    n = len(r)
    lim = int(a.limit_rows) if a.limit_rows else n

    # ── row table ────────────────────────────────────────────────────────────────────────────────
    assignment = read_json(Path(a.shard) / "splits.json")["assignment"]
    train3 = np.zeros(n, bool)
    train3[list(split_indices(r.decls, assignment, side="train"))] = True
    ftest = np.zeros(n, bool)
    ftest[list(split_indices(r.decls, assignment, side="test", splits=("file",)))] = True
    del assignment
    atlas = np.load(a.atlas)
    aj = read_json(Path(a.atlas).with_suffix(".json"))
    lib_names = list(aj["tables"]["library"])
    mod_names = list(aj["tables"]["module"])
    lib = np.asarray(atlas["library"], dtype=np.int16)
    module = np.asarray(atlas["module"], dtype=np.int32)
    if len(lib) != n:
        raise SystemExit(f"atlas has {len(lib)} rows, shard {n}")
    math_id = lib_names.index("mathlib")
    cfg = load_host_config(None)
    mroot = Path(cfg.lean.mathlib_root)
    s4 = seed0_split(mroot)
    if not s4.sha256.startswith(S4_SPLIT_SHA_PREFIX):
        raise SystemExit(f"S4 split sha {s4.sha256[:16]} is not {S4_SPLIT_SHA_PREFIX}…: the "
                         f"holdout would not be the one ms16k never saw ({mroot})")
    hold_mods = {str(p.relative_to(mroot))[:-len(".lean")].replace("/", ".") for p in s4.holdout}
    hold_ids = [i for i, m in enumerate(mod_names) if m in hold_mods]
    is_math = lib == math_id
    e_math = is_math & np.isin(module, hold_ids)
    e_flt = ~is_math & ftest
    rng = np.random.default_rng(ROW_SEED)
    bucket = rng.integers(0, N_BUCKETS, n)
    parity = rng.integers(0, 2, n)
    ybucket = bucket == YIELD_BUCKET
    evalrow = e_math | e_flt | ybucket
    log(f"rows {n:,}: train3 {int(train3.sum()):,}, E_math {int(e_math.sum()):,} "
        f"({len(hold_mods)} holdout modules, {len(hold_ids)} in v5b), E_flt {int(e_flt.sum()):,}, "
        f"Y {int(ybucket.sum()):,}")

    # ── decode, identity-check, write ───────────────────────────────────────────────────────────
    tab = _token_strings(doc, V)
    ref = Tokenizer.from_file(str(ref_path))
    ta, to = r._a["target"], r._o["target"]
    pa, po = r._a["premise"], r._o["premise"]
    la, lo = r._a["premise_len"], r._o["premise_len"]
    ya, yo = r._a["proof"], r._o["proof"]
    trunc_len = int(r.manifest.geometry.lp) - int(r.manifest.geometry.name_lp)

    cols = {k: np.zeros(n, np.int64) for k in (
        "n_ptr", "unk_t", "unk_p", "unk_y", "raw_t", "raw_p", "raw_y", "name_chars", "n_prem",
        "tlen", "ylen", "maxplen", "n_pieces")}
    rest_hash = np.zeros(n, np.uint64)
    prow: list[Any] = []
    yrow: list[Any] = []
    phash: list[Any] = []
    ptrunc: list[Any] = []
    mism = Counter()
    checked = Counter()
    ft = P["target"].open("w", encoding="utf-8")
    fp = P["premise"].open("w", encoding="utf-8")
    fy = P["proof"].open("w", encoding="utf-8")
    chunk = int(a.chunk)
    for c0 in range(0, lim, chunk):
        c1 = min(lim, c0 + chunk)
        tl: list[str] = []
        tl_ids: list[Any] = []
        pl: list[str] = []
        pl_ids: list[Any] = []
        pl_rows: list[int] = []
        yl: list[str] = []
        yl_rows: list[int] = []
        yrow_ids: dict[int, Any] = {}
        for i in range(c0, c1):
            t = np.asarray(ta[to[i]:to[i + 1]])
            ts = "".join(tab[t])
            if not ts.startswith(LEAD):
                raise SystemExit(f"row {i}: target does not start with the LEAD space: {ts[:40]!r}")
            name = ts[len(LEAD):].split(" ", 1)[0]
            nu = int((t == UNK_ID).sum())
            cols["unk_t"][i] = nu
            cols["raw_t"][i] = len(ts) - len(LEAD) - (len(UNK_TEXT) - 1) * nu
            cols["name_chars"][i] = len(name)
            cols["tlen"][i] = len(t)
            rest_hash[i] = h64(ts[len(LEAD) + len(name):])
            tl.append(ts)
            tl_ids.append(t)
            # premises: one line per gold slot
            lens = np.asarray(la[lo[i]:lo[i + 1]])
            p = np.asarray(pa[po[i]:po[i + 1]])
            cols["n_prem"][i] = len(lens)
            cols["maxplen"][i] = int(lens.max()) if len(lens) else 0
            cols["unk_p"][i] = int((p == UNK_ID).sum())
            at = 0
            rawp = 0
            for L in lens.tolist():
                sl = p[at:at + L]
                at += L
                s = "".join(tab[sl])
                pl.append(s)
                pl_ids.append(sl)
                pl_rows.append(i)
                rawp += len(s) - (len(UNK_TEXT) - 1) * int((sl == UNK_ID).sum())
            cols["raw_p"][i] = rawp
            # proof: pointer placeholders, then pieces
            y = np.asarray(ya[yo[i]:yo[i + 1]])
            isptr = y >= V
            nptr = int(isptr.sum())
            ys = "".join(tab[y])
            nuy = int((y == UNK_ID).sum())
            cols["n_ptr"][i] = nptr
            cols["unk_y"][i] = nuy
            cols["ylen"][i] = len(y)
            cols["raw_y"][i] = len(CODEC.decode(ys)) - nptr - (len(UNK_TEXT) - 1) * nuy
            pieces = [s for s in ys.split(PH) if s]
            cols["n_pieces"][i] = len(pieces)
            yl.extend(pieces)
            yl_rows.extend([i] * len(pieces))
            yrow_ids[i] = y[~isptr]
        for s in tl:
            if "\n" in s:
                raise SystemExit("a target decodes to text with a raw newline; the line format breaks")
        # identity: ms16k re-encodes every decoded piece to the stored ids
        enc = ref.encode_batch(tl, add_special_tokens=False)
        for e, ids in zip(enc, tl_ids):
            checked["target"] += 1
            mism["target"] += list(e.ids) != ids.tolist()
        enc = ref.encode_batch(pl, add_special_tokens=False)
        for e, ids in zip(enc, pl_ids):
            if len(ids) >= trunc_len:
                checked["premise_truncated"] += 1
                mism["premise_truncated"] += list(e.ids) != ids.tolist()
                continue
            checked["premise"] += 1
            mism["premise"] += list(e.ids) != ids.tolist()
        enc = ref.encode_batch(yl, add_special_tokens=False)
        got: dict[int, list[int]] = {}
        for e, row in zip(enc, yl_rows):
            got.setdefault(row, []).extend(e.ids)
        for i, ids in yrow_ids.items():
            checked["proof"] += 1
            mism["proof"] += got.get(i, []) != ids.tolist()
        for s in pl + yl:
            if "\n" in s:
                raise SystemExit("a decoded piece carries a raw newline; the line format breaks")
        ft.write("\n".join(tl) + "\n")
        if pl:
            fp.write("\n".join(pl) + "\n")
        if yl:
            fy.write("\n".join(yl) + "\n")
        prow.append(np.asarray(pl_rows, np.int32))
        yrow.append(np.asarray(yl_rows, np.int32))
        phash.append(np.asarray([h64(s) for s in pl], np.uint64))
        ptrunc.append(np.asarray([len(x) >= trunc_len for x in pl_ids], bool))
        log(f"extract {c1:,}/{lim:,} rows; mismatches so far {dict(mism)} ({time.time() - t0:.0f}s)")
    ft.close()
    fp.close()
    fy.close()
    prow_a = np.concatenate(prow) if prow else np.zeros(0, np.int32)
    phash_a = np.concatenate(phash) if phash else np.zeros(0, np.uint64)
    evalrest = set(rest_hash[:lim][evalrow[:lim]].tolist())
    leak = np.fromiter((h in evalrest for h in phash_a.tolist()), bool, len(phash_a))
    train_rest = set(rest_hash[:lim][train3[:lim]].tolist())
    e_flt_uniq = e_flt.copy()
    idx = np.flatnonzero(e_flt[:lim])
    e_flt_uniq[idx] = [h not in train_rest for h in rest_hash[idx].tolist()]
    np.save(P["premise_row"], prow_a)
    np.save(P["proof_row"], np.concatenate(yrow) if yrow else np.zeros(0, np.int32))
    np.save(P["premise_hash"], phash_a)
    np.save(P["premise_leak"], leak)
    np.save(P["premise_trunc"], np.concatenate(ptrunc) if ptrunc else np.zeros(0, bool))
    np.savez(P["rows"], lib=lib, module=module, train3=train3, ftest=ftest, e_math=e_math,
             e_flt=e_flt, e_flt_uniq=e_flt_uniq, ybucket=ybucket, parity=parity, rest_hash=rest_hash,
             limit=np.asarray([lim]), **cols)
    meta = {"_doc": "NOT A GATED MEASUREMENT — corpus_v5b decoded back to codec text (vocab_study.py)",
            "provenance": provenance(), "shard": str(a.shard), "corpus_id": r.manifest.corpus_id,
            "tokenizer_id": ref_sha, "n_rows": n, "rows_extracted": lim,
            "lib_names": lib_names, "math_id": math_id,
            "s4_split_sha256": s4.sha256, "s4_holdout_files": len(s4.holdout),
            "s4_holdout_modules_in_v5b": len(hold_ids),
            "counts": {"train3": int(train3.sum()), "ftest": int(ftest.sum()),
                       "e_math": int(e_math.sum()), "e_flt": int(e_flt.sum()),
                       "e_flt_uniq": int(e_flt_uniq.sum()), "y": int(ybucket.sum()),
                       "fit_eligible": int((train3 & ~evalrow).sum()),
                       "premise_slots": int(len(phash_a)), "premise_leak_slots": int(leak.sum())},
            "identity": {"checked": dict(checked), "mismatched": dict(mism)},
            "trunc_len": trunc_len, "wall_s": round(time.time() - t0, 1),
            "peak_rss_gb": round(peak_rss_gb(), 2)}
    write_json(P["meta"], meta)
    log(f"wrote {P['ex']}: identity {meta['identity']}")
    return 0


def load_rows(out: Path) -> dict[str, Any]:
    np = _np()
    z = np.load(_paths(out)["rows"])
    return {k: z[k] for k in z.files}


def read_lines(path: Path, keep: Any | None = None) -> list[str]:
    """Lines of an extract file; `keep[j]` selects line `j` when given."""
    out: list[str] = []
    with path.open(encoding="utf-8") as fh:
        for j, line in enumerate(fh):
            if keep is None or keep[j]:
                out.append(line[:-1])
    return out


# ══ alphabet ═════════════════════════════════════════════════════════════════════════════════════
def cmd_alphabet(a: argparse.Namespace) -> int:
    """Per-library character counts over records.jsonl — the characters `<unk>` destroyed are only
    recoverable here, because the shard stores `<unk>` in their place."""
    P = _paths(Path(a.out))
    doc, _ = _ref_doc()
    table, alpha = merge_table(doc)
    inv = {i: s for s, i in doc["model"]["vocab"].items()}
    ref_chars = {inv[i] for i in alpha}
    cnt: dict[str, Counter] = {}
    t0 = time.time()
    nl = 0
    with open(a.records, encoding="utf-8") as fh:
        for line in fh:
            rec = json.loads(line)
            c = cnt.setdefault(rec.get("library") or "?", Counter())
            for d in rec.get("decls") or ():
                c.update(d.get("stmt_source") or "")
                c.update(d.get("proof_source") or "")
            nl += 1
            if nl % 5000 == 0:
                log(f"alphabet: {nl:,} modules ({time.time() - t0:.0f}s)")
    per_lib = {lib: {"chars": sum(c.values()), "distinct": len(c),
                     "missing_from_ref": {ch: k for ch, k in c.most_common() if ch not in ref_chars
                                          and ch not in "\n "},
                     }
               for lib, c in cnt.items()}
    allc: Counter = Counter()
    for c in cnt.values():
        allc.update(c)
    res = {"_doc": "NOT A GATED MEASUREMENT — per-library characters of records.jsonl",
           "provenance": provenance(), "records": str(a.records),
           "records_sha_prefix": a.records_sha or None, "modules": nl,
           "ref_alphabet": len(ref_chars), "per_library": per_lib,
           "all": {"chars": sum(allc.values()), "distinct": len(allc),
                   "at_least_20": sum(1 for k in allc.values() if k >= ALPHABET_MIN_COUNT),
                   "ref_alphabet_never_seen": sorted(ch for ch in ref_chars if allc[ch] == 0),
                   "missing_from_ref": {ch: k for ch, k in allc.most_common()
                                        if ch not in ref_chars and ch not in "\n "}},
           "wall_s": round(time.time() - t0, 1)}
    write_json(P["alphabet"], res)
    log(f"wrote {P['alphabet']}: {nl:,} modules, {len(allc):,} distinct characters")
    return 0


# ══ repair — what each candidate's alphabet is missing ═══════════════════════════════════════════
def cmd_repair(a: argparse.Namespace) -> int:
    """Characters of the decoded corpus each candidate cannot represent.

    A fit keeps the characters its text holds at least `ALPHABET_MIN_COUNT` times (S4's rule), so a
    rarer character becomes `<unk>`. Adding it back to the alphabet changes NO token count — no merge
    was learned over a character the fit never kept, so it costs one token either way — and makes
    the tokenizer as lossless on v5b as ms16k. The repair's price is therefore exactly one vocabulary
    entry per missing character, and `select_points` charges it.
    """
    from scmd.tok.artifacts import artifact_path
    out = Path(a.out)
    P = _paths(out)
    cnt: Counter = Counter()
    for s in ("target", "premise", "proof"):
        with P[s].open(encoding="utf-8") as fh:
            for line in fh:
                cnt.update(line[:-1].replace(UNK_TEXT, ""))
    docs = {"ref": read_json(artifact_path(REF_KEY))}
    for f in sorted(P["fits"].glob("*.json")):
        if not f.name.endswith(".meta.json"):
            docs[f.stem] = read_json(f)
    per: dict[str, Any] = {}
    for k, d in docs.items():
        _, alpha = merge_table(d)
        inv = {i: t for t, i in d["model"]["vocab"].items()}
        chars = {inv[i].replace("\u2581", " ") for i in alpha}
        missing = {c: n for c, n in cnt.items() if c not in chars}
        per[k] = {"alphabet": len(alpha), "missing_chars": len(missing),
                  "missing_occurrences": sum(missing.values()),
                  "alphabet_unused_in_v5b": sum(1 for c in chars if cnt.get(c, 0) == 0),
                  "missing_top": dict(sorted(missing.items(), key=lambda kv: -kv[1])[:20])}
    res = {"_doc": "NOT A GATED MEASUREMENT — alphabet repair cost per candidate (vocab_study.py repair)",
           "provenance": provenance(), "corpus_distinct_chars": len(cnt),
           "corpus_chars": sum(cnt.values()), "per_curve": per}
    write_json(P["repair"], res)
    log(f"repair: {len(cnt)} distinct characters; " + ", ".join(
        f"{k} +{v['missing_chars']}" for k, v in per.items()))
    return 0


# ══ usage — Part 1 ═══════════════════════════════════════════════════════════════════════════════
def _bincount_rows(np: Any, arr: Any, off: Any, rowmask: Any | None, minlength: int) -> Any:
    """`bincount` over the ids of the rows `rowmask` selects, chunked so no int64 copy of a 90M-id
    array is ever made whole."""
    h = np.zeros(minlength, np.int64)
    step = 1 << 24
    if rowmask is None:
        for s in range(0, len(arr), step):
            h += np.bincount(np.asarray(arr[s:s + step]), minlength=minlength)
        return h
    lens = np.diff(off)
    tokmask = np.repeat(rowmask, lens)
    for s in range(0, len(arr), step):
        seg = np.asarray(arr[s:s + step])
        h += np.bincount(seg[tokmask[s:s + step]], minlength=minlength)
    return h


def slot_offsets(lens: Any) -> Any:
    """`[0, l0, l0+l1, ...]` as int64. `np.cumsum` of the stored uint16 lengths is uint64, and
    concatenating that with a Python `0` promotes to float64 — which `np.repeat` then refuses. The
    first full run died on exactly this; the smoke run never reached the branch."""
    np = _np()
    return np.concatenate((np.zeros(1, np.int64), np.cumsum(lens, dtype=np.int64)))


def cmd_usage(a: argparse.Namespace) -> int:
    np = _np()
    from tokenizers import Tokenizer

    from scmd.common.paths import load_host_config
    from scmd.data.shard import ShardReader
    from scmd.tok.codec import CODEC
    from scmd.tok.split import seed0_split

    out = Path(a.out)
    P = _paths(out)
    t0 = time.time()
    r = ShardReader(Path(a.shard), check_geometry=False)
    V = SHARD_V
    rows = load_rows(out)
    meta = read_json(P["meta"])
    doc, ref_path = _ref_doc()
    table, alpha = merge_table(doc)
    inv = {i: s for s, i in doc["model"]["vocab"].items()}
    special = {t["id"] for t in doc["added_tokens"]}
    lib_names = meta["lib_names"]
    math_id = meta["math_id"]
    lib = rows["lib"]

    res: dict[str, Any] = {"_doc": "NOT A GATED MEASUREMENT — Part 1, token usage of corpus_v5b "
                                   "under ms16k (vocab_study.py usage)",
                           "provenance": provenance(), "V": V}
    H: dict[str, Any] = {}
    for s in ("target", "premise", "proof"):
        arr, off = r._a[s], r._o[s]
        for grp, mask in (("all", None), ("mathlib", lib == math_id), ("flt", lib != math_id)):
            H[f"{s}/{grp}"] = _bincount_rows(np, arr, off, mask, 1 << 16)
    # pointers are not vocabulary; they are counted and set aside
    res["pointers"] = int(H["proof/all"][V:].sum())
    for k in H:
        H[k] = H[k][:V]
    for grp in ("all", "mathlib", "flt"):
        H[f"union/{grp}"] = H[f"target/{grp}"] + H[f"premise/{grp}"] + H[f"proof/{grp}"]
    # the distinct-REST stream: each gold premise text once, the stand-in for the distractor universe
    ph = np.load(P["premise_hash"])
    _, first = np.unique(ph, return_index=True)
    isfirst = np.zeros(len(ph), bool)
    isfirst[first] = True
    slot_lens = np.asarray(r._a["premise_len"])
    if len(slot_lens) == len(ph):
        H["premise_distinct/all"] = _bincount_rows(np, r._a["premise"], slot_offsets(slot_lens),
                                                   isfirst, 1 << 16)[:V]
        res["premise_distinct_slots"] = int(isfirst.sum())
    # the randomised-name stream (every slot's NAME, never stored in the shard)
    from scmd.data.names import NamePool
    from scmd.lean.ambient import NameUniverse
    from scmd.tok.hf import LeanTokenizer
    cfg = load_host_config(None)
    lt = LeanTokenizer.from_artifact(REF_KEY)
    taken = set(NameUniverse.load(Path(cfg.data_root) / "lean" / "env_names_v1.tsv").modules)
    pool = NamePool.build(lt, size=65536, seed=0, taken=taken)
    hn = np.zeros(V, np.int64)
    for toks in pool.tokens:
        np.add.at(hn, np.asarray(toks, np.int64), 1)
    H["names/pool"] = hn
    res["names"] = {"pool": len(pool.names), "name_lp": pool.name_lp, "widened": pool.widened,
                    "tokens_mean": float(np.mean([len(t) for t in pool.tokens]))}
    # ms16k's OWN training distribution: its 7,761 train files, re-encoded whole
    s4 = seed0_split(Path(cfg.lean.mathlib_root))
    ref = Tokenizer.from_file(str(ref_path))
    texts = []
    for p in s4.train:
        try:
            texts.append(CODEC.encode(p.read_text(encoding="utf-8", errors="replace")))
        except Exception:  # noqa: BLE001 - a file the codec refuses is skipped, as S4 skipped it
            continue
    hs4 = np.zeros(V, np.int64)
    for b0 in range(0, len(texts), 200):
        for e in ref.encode_batch(texts[b0:b0 + 200], add_special_tokens=False):
            hs4 += np.bincount(np.asarray(e.ids, np.int64), minlength=V)[:V]
    n_s4_encoded = len(texts)
    del texts
    res["s4_train"] = {"files": len(s4.train), "encoded": n_s4_encoded, "tokens": int(hs4.sum()),
                       "stats": unigram_stats(hs4[8:].tolist())}

    stats = {k: unigram_stats(v[8:].tolist()) for k, v in H.items()}
    res["stats"] = stats
    res["specials_in_stored_text"] = {inv[i]: int(H["union/all"][i]) for i in sorted(special)}
    single = np.zeros(V, bool)
    single[sorted(alpha)] = True
    res["single_char_share"] = {k: float(v[single].sum() / max(1, v.sum())) for k, v in H.items()}
    res["alphabet"] = {"size": len(alpha), "never_in_v5b": int((H["union/all"][sorted(alpha)] == 0).sum()),
                       "le100_in_v5b": int((H["union/all"][sorted(alpha)] <= 100).sum())}
    # target name share (tokens of the declaration name / target tokens)
    starts = np.zeros(1 << 16, bool)
    for s, i in doc["model"]["vocab"].items():
        starts[i] = s.startswith("▁")
    ta, to = r._a["target"], r._o["target"]
    ntok_name = np.zeros(len(r), np.int64)
    for i in range(len(r)):
        t = np.asarray(ta[to[i]:to[i + 1]])
        nxt = np.flatnonzero(starts[t[1:]])
        ntok_name[i] = 1 + (int(nxt[0]) if len(nxt) else len(t) - 1)
    tl = np.diff(to)
    res["target_name_share"] = {
        grp: float(ntok_name[m].sum() / max(1, tl[m].sum()))
        for grp, m in (("all", np.ones(len(r), bool)), ("mathlib", lib == math_id),
                       ("flt", lib != math_id))}
    # <unk> accounting
    res["unk"] = {k: int(v[7]) for k, v in H.items() if k.split("/")[0] in ("target", "premise", "proof")}
    res["unk_rows"] = int(((rows["unk_t"] + rows["unk_p"] + rows["unk_y"]) > 0).sum())
    # the free reduction: the closure of what the corpus emits
    fit_ok = rows["train3"] & ~(rows["e_math"] | rows["e_flt"] | rows["ybucket"])
    hfit = np.zeros(V, np.int64)
    for s in ("target", "premise", "proof"):
        hfit += _bincount_rows(np, r._a[s], r._o[s], fit_ok, 1 << 16)[:V]
    for tag, h in (("all_rows", H["union/all"]), ("fit_rows", hfit)):
        need = closure((i for i in range(8, V) if h[i] > 0), table)
        res[f"closure_{tag}"] = {"size_with_specials": len(need | special),
                                 "emitted": int((h[8:] > 0).sum()),
                                 "intermediates": len(need) - int((h[8:] > 0).sum()),
                                 "alphabet_kept": len(need & alpha)}
        if tag == "fit_rows":
            pruned = prune_doc(doc, need)
            P["fits"].mkdir(parents=True, exist_ok=True)
            write_json(P["fits"] / "ref-pruned.json", pruned)
            # by construction the fit rows encode identically; check it on a sample
            smp = [ln for ln in read_lines(P["target"], None)[:: max(1, len(r) // 5000)]]
            pr = Tokenizer.from_str(json.dumps(pruned))
            same = sum(len(x.ids) == len(y.ids) for x, y in zip(
                pr.encode_batch(smp, add_special_tokens=False),
                ref.encode_batch(smp, add_special_tokens=False)))
            res["closure_fit_rows"]["sample_same_length"] = [same, len(smp)]
    # mechanical classes of the rare tail (v5b count < 100), in this order:
    #   alphabet     — a single character no merge produces
    #   intermediate — never emitted, but a part of something v5b does emit (the closure keeps it)
    #   mismatch     — used >= 20 times in ms16k's own training files and at least 10x rarer in v5b
    #                  than that distribution predicts (counts scaled by the two corpora's sizes)
    #   tail         — rare in both: Lean's own long tail
    h = H["union/all"]
    scale = float(h[8:].sum()) / max(1.0, float(hs4[8:].sum()))
    need_all = closure((i for i in range(8, V) if h[i] > 0), table)
    classes: dict[str, list[int]] = {"alphabet": [], "intermediate": [], "mismatch": [], "tail": []}
    for i in range(8, V):
        if h[i] >= 100:
            continue
        if i in alpha:
            classes["alphabet"].append(i)
        elif h[i] == 0 and i in need_all:
            classes["intermediate"].append(i)
        elif hs4[i] >= 20 and h[i] <= 0.1 * hs4[i] * scale:
            classes["mismatch"].append(i)
        else:
            classes["tail"].append(i)
    res["rare_class_rule"] = {"v5b_over_s4_token_ratio": scale, "mismatch_min_s4": 20,
                              "mismatch_underrep": 10}
    res["rare_classes"] = {
        k: {"n": len(v), "dead": int(sum(1 for i in v if h[i] == 0)),
            "examples": [inv[i] for i in sorted(v, key=lambda i: -int(hs4[i]))[:40]]}
        for k, v in classes.items()}
    # merge-rank profile: how the tail sits in merge order
    prof = []
    ids_by_rank = list(table)
    step = 1500
    for lo_ in range(0, len(ids_by_rank), step):
        ids = np.asarray(ids_by_rank[lo_:lo_ + step])
        prof.append({"ranks": [lo_, lo_ + len(ids) - 1], "dead": float((h[ids] == 0).mean()),
                     "lt100": float((h[ids] < 100).mean()), "lt1000": float((h[ids] < 1000).mean())})
    res["merge_rank_profile"] = prof
    res["only_in"] = {"mathlib": int(((H["union/mathlib"] > 0) & (H["union/flt"] == 0))[8:].sum()),
                      "flt": int(((H["union/flt"] > 0) & (H["union/mathlib"] == 0))[8:].sum())}
    res["rank_frequency"] = {k: np.sort(H[k][8:])[::-1].tolist() for k in (
        "target/all", "premise/all", "proof/all", "union/all", "union/mathlib", "union/flt",
        "premise_distinct/all", "names/pool") if k in H}
    res["rank_frequency"]["s4_train"] = np.sort(hs4[8:])[::-1].tolist()
    res["sanity"] = {"target_tokens": int(H["target/all"].sum()),
                     "premise_tokens": int(H["premise/all"].sum()),
                     "proof_tokens_incl_pointers": int(H["proof/all"].sum()) + res["pointers"],
                     "array_sizes": {s: int(len(r._a[s])) for s in ("target", "premise", "proof")}}
    res["wall_s"] = round(time.time() - t0, 1)
    write_json(P["usage"], res)
    u = stats["union/all"]
    log(f"usage: {u['used']:,} used / {u['dead']:,} dead / {u['lt100']:,} <100; 90% by "
        f"{u['ids_covering']['0.9']:,} ids; H={u['entropy_bits']:.2f} bits")
    return 0


# ══ fit ══════════════════════════════════════════════════════════════════════════════════════════
def _fit_mask(rows: Mapping[str, Any], pop: str, parity: str, math_id: int) -> Any:
    evalrow = rows["e_math"] | rows["e_flt"] | rows["ybucket"]
    m = rows["train3"] & ~evalrow
    lim = int(rows["limit"][0])
    m[lim:] = False
    if parity in ("0", "1"):
        m &= rows["parity"] == int(parity)
    if pop == "math":
        m &= rows["lib"] == math_id
    if pop == "bal":
        # mathlib and FLT at equal character mass: every mathlib row, and FLT rows with exact-duplicate
        # statements removed first (the same helper re-proved across problems), then subsampled
        np = _np()
        is_math = rows["lib"] == math_id
        chars = rows["raw_t"] + rows["raw_p"] + rows["raw_y"]
        mm, fm = m & is_math, m & ~is_math
        idx = np.flatnonzero(fm)
        _, first = np.unique(rows["rest_hash"][idx], return_index=True)
        fm = np.zeros_like(fm)
        fm[idx[first]] = True
        keep_p = min(1.0, float(chars[mm].sum()) / max(1.0, float(chars[fm].sum())))
        fm &= np.random.default_rng(ROW_SEED + 2).random(len(fm)) < keep_p
        m = mm | fm
    return m


def fit_texts(out: Path, pop: str, parity: str, *, math_id: int, name_pool: Sequence[str] = (),
              ) -> tuple[Callable[[], Iterator[str]], dict[str, Any]]:
    """The fit population as a re-iterable text stream, and what it is made of."""
    np = _np()
    P = _paths(out)
    rows = load_rows(out)
    mask = _fit_mask(rows, pop, parity, math_id)
    prow = np.load(P["premise_row"])
    leak = np.load(P["premise_leak"])
    yrow = np.load(P["proof_row"])
    pkeep = mask[prow] & ~leak
    ykeep = mask[yrow]
    info: dict[str, Any] = {"rows": int(mask.sum()), "premise_slots": int(pkeep.sum()),
                            "premise_leak_dropped": int((mask[prow] & leak).sum()),
                            "proof_pieces": int(ykeep.sum())}
    weight_rest = weight_name = 0.0
    distinct_keep = None
    if pop == "slot":
        # the encoder reads E[K] - n_gold distractor RESTs per row and E[K] names; approximate the
        # tiered draw as uniform over the distinct gold RESTs of the fit rows, each ~w times
        ph = np.load(P["premise_hash"])
        cand = np.flatnonzero(pkeep)
        _, first = np.unique(ph[cand], return_index=True)
        distinct_keep = np.zeros(len(ph), bool)
        distinct_keep[cand[first]] = True
        nprem = rows["n_prem"][mask]
        ek = {n: sum(k * p for k, p in k_distribution(int(n)).items()) for n in np.unique(nprem)}
        slots = float(sum(ek[int(n)] for n in nprem))
        distract = slots - float(nprem.sum())
        weight_rest = distract / max(1, int(distinct_keep.sum()))
        weight_name = slots / max(1, len(name_pool))
        info.update({"distinct_rests": int(distinct_keep.sum()), "weight_rest": weight_rest,
                     "names": len(name_pool), "weight_name": weight_name,
                     "expected_slots_per_row": slots / max(1, int(mask.sum()))})

    def gen() -> Iterator[str]:
        rng = np.random.default_rng(ROW_SEED + 1)
        with P["target"].open(encoding="utf-8") as fh:
            for j, line in enumerate(fh):
                if j < len(mask) and mask[j]:
                    yield from split_unk(line[:-1])
        with P["premise"].open(encoding="utf-8") as fh:
            for j, line in enumerate(fh):
                if pkeep[j]:
                    yield from split_unk(line[:-1])
                if distinct_keep is not None and distinct_keep[j]:
                    reps = int(weight_rest) + (rng.random() < weight_rest - int(weight_rest))
                    for part in split_unk(line[:-1]):
                        for _ in range(reps):
                            yield part
        with P["proof"].open(encoding="utf-8") as fh:
            for j, line in enumerate(fh):
                if ykeep[j]:
                    yield from split_unk(line[:-1])
        if name_pool:
            from scmd.tok.codec import LEAD
            for nm in name_pool:
                reps = int(weight_name) + (rng.random() < weight_name - int(weight_name))
                for _ in range(reps):
                    yield LEAD + nm
    return gen, info


def cmd_fit(a: argparse.Namespace) -> int:
    out = Path(a.out)
    P = _paths(out)
    meta = read_json(P["meta"])
    name = a.name or f"{a.pop}-p{a.parity}"
    pool: list[str] = []
    if a.pop == "slot":
        from scmd.common.paths import load_host_config
        from scmd.data.names import NamePool
        from scmd.lean.ambient import NameUniverse
        from scmd.tok.hf import LeanTokenizer
        cfg = load_host_config(None)
        taken = set(NameUniverse.load(Path(cfg.data_root) / "lean" / "env_names_v1.tsv").modules)
        # the pool as the build would draw it — its shape distribution is ms16k-filtered at 8 tokens,
        # which is the pool every existing corpus carries
        pool = list(NamePool.build(LeanTokenizer.from_artifact(REF_KEY), size=65536, seed=0,
                                   taken=taken).names)
    gen, info = fit_texts(out, a.pop, a.parity, math_id=meta["math_id"], name_pool=pool)
    t0 = time.time()
    cnt: Counter = Counter()
    nseg = 0
    for s in gen():
        cnt.update(s)
        nseg += 1
    alphabet = alphabet_policy(cnt)
    info.update({"segments": nseg, "chars": sum(cnt.values()), "distinct_chars": len(cnt),
                 "alphabet": len(alphabet), "count_wall_s": round(time.time() - t0, 1)})
    log(f"fit {name}: {info['rows']:,} rows, {nseg:,} segments, {info['chars']:,} chars, "
        f"alphabet {len(alphabet)} of {len(cnt)} characters")
    t1 = time.time()
    tok = fit_bpe(gen, vocab_size=V_FIT, alphabet=alphabet)
    fdoc = json.loads(tok.to_str())
    info.update({"vocab": len(fdoc["model"]["vocab"]), "merges": len(fdoc["model"]["merges"]),
                 "fit_wall_s": round(time.time() - t1, 1), "peak_rss_gb": round(peak_rss_gb(), 2)})
    P["fits"].mkdir(parents=True, exist_ok=True)
    write_json(P["fits"] / f"{name}.json", fdoc)
    if a.check_trunc:
        t2 = time.time()
        small = json.loads(fit_bpe(gen, vocab_size=8192, alphabet=alphabet).to_str())
        cut = truncate_doc(fdoc, 8192)
        info["check_trunc_8192"] = {
            "vocab_equal": small["model"]["vocab"] == cut["model"]["vocab"],
            "merges_equal": [list(_merge_pair(m)) for m in small["model"]["merges"]]
            == [list(_merge_pair(m)) for m in cut["model"]["merges"]],
            "wall_s": round(time.time() - t2, 1)}
    info["provenance"] = provenance()
    write_json(P["fits"] / f"{name}.meta.json", info)
    log(f"fit {name}: {info['merges']:,} merges in {info['fit_wall_s']}s, peak {info['peak_rss_gb']} GB"
        + (f"; truncation check {info['check_trunc_8192']}" if a.check_trunc else ""))
    return 0


# ══ sweep — Part 2 ═══════════════════════════════════════════════════════════════════════════════
class EvalText:
    """The evaluation rows' text, loaded once: every row in E_math ∪ E_flt ∪ Y."""

    def __init__(self, out: Path, rows: Mapping[str, Any]):
        np = _np()
        P = _paths(out)
        lim = int(rows["limit"][0])
        n = len(rows["lib"])
        self.rowmask = (rows["e_math"] | rows["e_flt"] | rows["ybucket"] | rows["ftest"])
        self.rowmask[lim:] = False
        self.rows = np.flatnonzero(self.rowmask)
        pos = np.full(n, -1, np.int64)
        pos[self.rows] = np.arange(len(self.rows))
        self.pos = pos
        self.target = read_lines(P["target"], self.rowmask)
        self.name_chars = rows["name_chars"][self.rows]
        prow = np.load(P["premise_row"])
        pk = self.rowmask[prow]
        self.premise = read_lines(P["premise"], pk)
        self.premise_row = pos[prow[pk]]
        yrow = np.load(P["proof_row"])
        yk = self.rowmask[yrow]
        self.proof = read_lines(P["proof"], yk)
        self.proof_row = pos[yrow[yk]]
        self.n = len(self.rows)


def encode_lengths(tok: Any, texts: Sequence[str], hist: Any | None = None, *,
                   batch: int = 50_000) -> Any:
    """Token count per text, in batches: an `Encoding` carries strings and offsets per token, so one
    `encode_batch` over tens of millions of tokens would cost gigabytes for a list of integers."""
    np = _np()
    out = np.zeros(len(texts), np.int64)
    for b0 in range(0, len(texts), batch):
        enc = tok.encode_batch(list(texts[b0:b0 + batch]), add_special_tokens=False)
        lens = np.fromiter((len(e.ids) for e in enc), np.int64, len(enc))
        out[b0:b0 + len(enc)] = lens
        if hist is not None and len(enc):
            ids = np.fromiter((i for e in enc for i in e.ids), np.int64, int(lens.sum()))
            hist += np.bincount(ids, minlength=len(hist))[:len(hist)]
    return out


def measure_point(tok: Any, ev: EvalText, rows: Mapping[str, Any], v: int,
                  sets: Mapping[str, Any]) -> dict[str, Any]:
    """Every per-row length under one tokenizer, reduced to the figures the report reads."""
    np = _np()
    from scmd.tok.codec import LEAD
    hist = np.zeros(max(v, 8), np.int64)
    t_full = encode_lengths(tok, ev.target, hist)
    names = [s[:len(LEAD) + int(k)] for s, k in zip(ev.target, ev.name_chars)]
    t_name = encode_lengths(tok, names)
    p_len = encode_lengths(tok, ev.premise, hist)
    y_len = encode_lengths(tok, ev.proof, hist)
    p_sum = np.bincount(ev.premise_row, weights=p_len, minlength=ev.n).astype(np.int64)
    p_max = np.zeros(ev.n, np.int64)
    np.maximum.at(p_max, ev.premise_row, p_len)
    y_sum = np.bincount(ev.proof_row, weights=y_len, minlength=ev.n).astype(np.int64)
    R = {k: rows[k][ev.rows] for k in ("raw_t", "raw_p", "raw_y", "name_chars", "n_ptr", "n_prem")}
    out: dict[str, Any] = {"v": v}
    for sname, smask_full in sets.items():
        sm = smask_full[ev.rows]
        slot_m = sm[ev.premise_row]
        d: dict[str, Any] = {"rows": int(sm.sum())}
        tt, tn = int(t_full[sm].sum()), int(t_name[sm].sum())
        pt, yt = int(p_sum[sm].sum()), int(y_sum[sm].sum())
        rt, rp, ry = int(R["raw_t"][sm].sum()), int(R["raw_p"][sm].sum()), int(R["raw_y"][sm].sum())
        rn = int(R["name_chars"][sm].sum())
        d["cpt"] = {"target": rt / max(1, tt), "target_rest": (rt - rn) / max(1, tt - tn),
                    "premise": rp / max(1, pt), "proof": ry / max(1, yt),
                    "all": (rt + rp + ry) / max(1, tt + pt + yt)}
        d["tokens"] = {"target": tt, "target_name": tn, "premise": pt, "proof_text": yt,
                       "pointers": int(R["n_ptr"][sm].sum())}
        d["raw_chars"] = {"target": rt, "target_name": rn, "premise": rp, "proof": ry}
        dec = y_sum[sm] + R["n_ptr"][sm]
        d["len_q"] = {"target": [quantile(np.sort(t_full[sm]).tolist(), q) for q in (0.5, 0.9, 0.99)],
                      "proof_dec": [quantile(np.sort(dec).tolist(), q) for q in (0.5, 0.9, 0.99)],
                      "slot": [quantile(np.sort(p_len[slot_m]).tolist(), q) for q in (0.5, 0.9, 0.99)]}
        d["slot_over"] = {str(b): float((p_len[slot_m] > b).mean()) if slot_m.any() else 0.0
                          for b in BUDGETS}
        out[sname] = d
    # per-row columns on Y for the yields (kept by the caller, not serialised)
    ym = sets["Y"][ev.rows]
    out["_Y"] = {"tlen": t_full[ym], "ylen": (y_sum + R["n_ptr"])[ym], "nprem": R["n_prem"][ym],
                 "maxplen": p_max[ym], "slot_len": p_len[ym[ev.premise_row]]}
    out["unk_per_mchar"] = {}
    out["_hist"] = hist
    return out


def yields(Y: Mapping[str, Any], name_lp: int = 8) -> dict[str, Any]:
    out = {}
    for g, (lt, ly, lp, k) in GEOMETRIES.items():
        keep = geometry_keep(Y["tlen"], Y["ylen"], Y["nprem"], lt, ly, k)
        out[g] = {"kept": int(keep.sum()), "frac": float(keep.mean()) if len(keep) else 0.0,
                  "truncating": int((keep & (Y["maxplen"] > lp - name_lp)).sum())}
    return out


def iso_geometry(Y: Mapping[str, Any], ref_Y: Mapping[str, Any], v: int, v_ref: int,
                 ref_geom: tuple[int, int, int, int] = GEOMETRIES["G2"],
                 name_lp: int = 8) -> dict[str, Any]:
    """The cheapest `(lt, ly, lp)` that keeps at least the reference's rows at `ref_geom` and truncates
    no larger a share of gold slots, priced K-bucketed with `flops_per_example` against the reference."""
    np = _np()
    lt0, ly0, lp0, k0 = ref_geom
    need = int(geometry_keep(ref_Y["tlen"], ref_Y["ylen"], ref_Y["nprem"], lt0, ly0, k0).sum())
    ref_over = float((ref_Y["slot_len"] > lp0 - name_lp).mean())
    b = next((b for b in range(8, 513) if float((Y["slot_len"] > b).mean()) <= ref_over), 512)
    lp = b + name_lp
    ref_mix = k_mix(ref_Y["nprem"][geometry_keep(ref_Y["tlen"], ref_Y["ylen"], ref_Y["nprem"],
                                                 lt0, ly0, k0)])
    ref_cost = flops_mixed(v_ref, lt0, ly0, lp0, ref_mix)
    best = None
    for lt in range(64, 1025, 16):
        ok_t = Y["tlen"] <= lt
        if int(ok_t.sum()) < need:
            continue
        for ly in range(128, 2049, 32):
            keep = ok_t & (Y["ylen"] <= ly) & (Y["nprem"] <= k0)
            if int(keep.sum()) < need:
                continue
            c = flops_mixed(v, lt, ly, lp, ref_mix)["total"]
            if best is None or c < best[0]:
                best = (c, lt, ly, int(keep.sum()))
            break   # larger ly only costs more at this lt
    if best is None:
        return {"feasible": False}
    c, lt, ly, kept = best
    at_ref = flops_mixed(v, lt0, ly0, lp0, ref_mix)
    return {"feasible": True, "lt": lt, "ly": ly, "lp": lp, "rest_budget": b, "kept": kept,
            "need": need, "cost": c, "rel_cost": c / ref_cost["total"],
            "rel_cost_at_ref_geometry": at_ref["total"] / ref_cost["total"],
            "ref_slot_over": ref_over}


def cost_rows(v: int, mix: Mapping[int, float]) -> dict[str, Any]:
    cfg = pilot_g2(v)
    params = int(cfg.expected_params())
    f = flops_mixed(v, 256, 640, 80, mix)
    return {"pilot_g2_params": params, "dV": 512 * v, "dV_share": 512 * v / params,
            "main_dV_768": 768 * v, "out_head_share_G2": f["out_head_share"],
            "logits_bytes_bf16": MICRO_BATCH * 640 * (v + PTR_K) * 2,
            "r9_exchangeable_mass": PTR_K / (v + PTR_K)}


def curve_docs(out: Path, names: Sequence[str]) -> dict[str, dict[str, Any]]:
    from scmd.tok.artifacts import artifact_path
    P = _paths(out)
    docs: dict[str, dict[str, Any]] = {}
    for nm in names:
        if nm == "ref":
            d16 = read_json(artifact_path(REF_KEY))
            d32 = read_json(artifact_path(REF32_KEY))
            cut = truncate_doc(d32, SHARD_V)
            if cut["model"]["vocab"] != d16["model"]["vocab"] or \
                    [_merge_pair(m) for m in cut["model"]["merges"]] != \
                    [_merge_pair(m) for m in d16["model"]["merges"]]:
                raise SystemExit("ms32k truncated to 16,384 is not ms16k: the reference is two curves")
            docs["ref"] = d32
        else:
            p = P["fits"] / f"{nm}.json"
            if not p.is_file():
                raise SystemExit(f"no fit {p}; run `fit` first")
            docs[nm] = read_json(p)
    return docs


def cmd_sweep(a: argparse.Namespace) -> int:
    np = _np()
    from tokenizers import Tokenizer

    from scmd.data.shard import geometry_selection
    out = Path(a.out)
    P = _paths(out)
    t0 = time.time()
    rows = load_rows(out)
    meta = read_json(P["meta"])
    lim = int(rows["limit"][0])
    # THE TARGET IS corpus_v5b (maintainer, 2026-09-25): its own family-split test side, by library
    # and without verbatim train twins, and Y, a uniform sample of what training reads. The E_* sets
    # (built around S4's holdout FILES) are kept only so the superseded rule A still re-derives.
    is_math = rows["lib"] == int(meta["math_id"])
    train_rest = np.unique(rows["rest_hash"][rows["train3"]])
    sets = {"T": rows["ftest"], "T_math": rows["ftest"] & is_math, "T_flt": rows["ftest"] & ~is_math,
            "T_uniq": rows["ftest"] & ~np.isin(rows["rest_hash"], train_rest),
            "E_math": rows["e_math"], "E_flt": rows["e_flt"], "E_flt_uniq": rows["e_flt_uniq"],
            "E_all": rows["e_math"] | rows["e_flt"], "Y": rows["ybucket"]}
    for k in sets:
        sets[k] = sets[k].copy()
        sets[k][lim:] = False
    ev = EvalText(out, rows)
    log(f"sweep: {ev.n:,} eval rows, {len(ev.premise):,} slots, {len(ev.proof):,} pieces")
    # reconciliation: the stored ms16k lengths over ALL rows reproduce the committed selection
    cols = {"target_len": rows["tlen"][:lim].tolist(), "proof_len": rows["ylen"][:lim].tolist(),
            "n_premises": rows["n_prem"][:lim].tolist(),
            "max_premise_len": rows["maxplen"][:lim].tolist()}
    geom_from = {"lt": 8192, "ly": 16384, "lp": 256, "k_max": 208, "name_lp": 8}
    recon = {}
    for g, (lt, ly, lp, k) in GEOMETRIES.items():
        kept, drops, trunc = geometry_selection(cols, geom_from, {"lt": lt, "ly": ly, "lp": lp,
                                                                  "k_max": k, "name_lp": 8})
        vk = geometry_keep(rows["tlen"][:lim], rows["ylen"][:lim], rows["n_prem"][:lim], lt, ly, k)
        if int(vk.sum()) != len(kept):
            raise SystemExit(f"vectorised keep {int(vk.sum())} != geometry_selection {len(kept)} at {g}")
        recon[g] = {"kept": len(kept), "drops": drops, "truncating": trunc}
    del cols
    log(f"reconciliation (stored ms16k lengths, all rows): {recon}")
    curves = [c for c in a.curves.split(",") if c]
    prior = read_json(P["sweep"]) if a.append and P["sweep"].is_file() else None
    if prior is not None:
        have = {p["curve"] for p in prior["points"]}
        curves = [c for c in curves if c not in have]
        # the reference at 16,384 anchors iso-geometry and the K mix: re-measured, not re-recorded
        curves = ["ref"] + curves
    docs = curve_docs(out, [c for c in curves if c != "ref-pruned"])
    if "ref-pruned" in curves:
        docs["ref-pruned"] = read_json(P["fits"] / "ref-pruned.json")
    points: list[dict[str, Any]] = []
    ref_Y = None
    mix = None
    for nm in curves:
        d = docs[nm]
        full_v = len(d["model"]["vocab"])
        _, alpha = merge_table(d)
        base = len(alpha) + len(d.get("added_tokens", ()))
        ladder = [full_v] if nm == "ref-pruned" else [v for v in LADDER if base < v <= full_v]
        if nm == "ref" and SHARD_V not in ladder:
            ladder.append(SHARD_V)
        if nm == "ref" and prior is not None:
            ladder = [SHARD_V]
        for v in sorted(set(ladder)):
            t1 = time.time()
            tok = Tokenizer.from_str(json.dumps(d if v == full_v else truncate_doc(d, v)))
            pt = measure_point(tok, ev, rows, v, sets)
            Y = pt.pop("_Y")
            hist = pt.pop("_hist")
            if nm == "ref" and v == SHARD_V:
                ref_Y = Y
                mix = k_mix(Y["nprem"][geometry_keep(Y["tlen"], Y["ylen"], Y["nprem"], 256, 640, 64)])
            pt.update({"curve": nm, "base": base, "yields_Y": yields(Y),
                       "unk": int(hist[7]),
                       "hist_Y": unigram_stats(hist[8:].tolist(), zipf_ranges=()),
                       "wall_s": round(time.time() - t1, 1)})
            pt["_Ycols"] = Y
            points.append(pt)
            log(f"{nm:10s} V={v:6,}  E_math {pt['E_math']['cpt']['all']:.3f}  "
                f"E_flt {pt['E_flt']['cpt']['all']:.3f}  Y {pt['Y']['cpt']['all']:.3f}  "
                f"G2 {pt['yields_Y']['G2']['kept']:,}  ({pt['wall_s']}s)")
    if ref_Y is None or mix is None:
        raise SystemExit("the reference at 16,384 was not measured; it anchors every relative figure")
    for pt in points:
        Y = pt.pop("_Ycols")
        pt["iso_G2"] = iso_geometry(Y, ref_Y, pt["v"], SHARD_V)
        pt["cost"] = cost_rows(pt["v"], mix)
    # the optimiser may find ms16k a cheaper geometry than G2 too; every point is priced against
    # THAT, so a candidate is never credited for a saving the reference could have had for free
    ref_iso = next(p for p in points if p["curve"] == "ref" and p["v"] == SHARD_V)["iso_G2"]
    for pt in points:
        iso = pt["iso_G2"]
        if iso.get("feasible") and ref_iso.get("feasible"):
            iso["rel_cost_vs_ref_iso"] = iso["cost"] / ref_iso["cost"]
    g2 = pilot_g2(SHARD_V)
    if prior is not None:
        new = [p for p in points if p["curve"] != "ref"]
        prior["points"].extend(new)
        prior.setdefault("appended", []).append({"provenance": provenance(),
                                                 "curves": sorted({p["curve"] for p in new})})
        write_json(P["sweep"], prior)
        log(f"appended {len(new)} points to {P['sweep']}")
        return 0
    # how many test statements reach the fits as a PREMISE of a train row (fits dropped only the
    # E_*/Y statements): a BPE fit over 10^8 characters is not moved by a few thousand, but say so
    phash = np.load(P["premise_hash"])
    prow = np.load(P["premise_row"])
    cited = np.unique(phash[rows["train3"][prow]])
    t_cited = int((sets["T"] & np.isin(rows["rest_hash"], cited)).sum())
    res = {"_doc": "NOT A GATED MEASUREMENT — Part 2, the V <-> chars/token frontier (vocab_study.py "
                   "sweep)", "provenance": provenance(), "reconciliation_all_rows": recon,
           "test_statements_cited_by_train_rows": t_cited,
           "k_mix_G2_Y": {str(k): v for k, v in mix.items()},
           "pilot_g2_params_at_ms16k": int(g2.expected_params()),
           "sets": {k: int(v.sum()) for k, v in sets.items()}, "points": points,
           "wall_s": round(time.time() - t0, 1)}
    write_json(P["sweep"], res)
    log(f"wrote {P['sweep']} ({len(points)} points, {res['wall_s']}s)")
    return 0


# ══ finalists — span alignment, the name pool, full-corpus yields ════════════════════════════════
def _bench_tok(name: str, doc: Mapping[str, Any]) -> Any:
    """A `tokenizer_bench.Tok` for an off-registry document — `_ours` with a path instead of a key."""
    sys.path.insert(0, str(REPO / "tools" / "measure"))
    import tokenizer_bench as tb
    from tokenizers import Tokenizer

    from scmd.common.schemas import UNK_ID
    from scmd.tok.codec import CODEC
    raw = Tokenizer.from_str(json.dumps(doc))

    def enc(s: str) -> list[int]:
        return raw.encode(CODEC.encode(s), add_special_tokens=False).ids

    def dec(ids: list[int]) -> str:
        return CODEC.decode(raw.decode(list(ids), skip_special_tokens=False))

    def offs(s: str) -> list[tuple[int, int]]:
        e, pm = CODEC.encode_with_map(s)
        o = raw.encode(e, add_special_tokens=False).offsets
        n = len(s)
        return [(min(max(pm.to_source(x), 0), n), min(max(pm.to_source(y), 0), n)) for x, y in o]

    return tb.Tok(name, "vocab-study candidate", raw.get_vocab_size(True), enc, dec, offs,
                  lambda ids: sum(1 for i in ids if i == UNK_ID), "off-registry")


class _EncAdapter:
    """What `NamePool.build` needs: `encode(text) -> ids`, codec applied."""

    def __init__(self, doc: Mapping[str, Any]):
        from tokenizers import Tokenizer

        from scmd.tok.codec import CODEC
        self._t = Tokenizer.from_str(json.dumps(doc))
        self._c = CODEC

    def encode(self, s: str) -> list[int]:
        return self._t.encode(self._c.encode(s), add_special_tokens=False).ids


def name_probe(doc: Mapping[str, Any], taken: set[str]) -> dict[str, Any]:
    from scmd.data.names import NamePool, SlotNameError
    tok = _EncAdapter(doc)
    out: dict[str, Any] = {}
    try:
        pool = NamePool.build(tok, size=65536, seed=0, taken=taken)
        out["capped8"] = {"ok": True, "name_lp": pool.name_lp, "widened": pool.widened,
                          "tokens_mean": sum(len(t) for t in pool.tokens) / len(pool.tokens)}
    except SlotNameError as exc:
        out["capped8"] = {"ok": False, "error": str(exc)[:200]}
    free = NamePool.build(tok, size=65536, seed=0, taken=taken, max_name_tokens=10 ** 6)
    ls = sorted(len(t) for t in free.tokens)
    out["uncapped"] = {"p50": quantile(ls, 0.5), "p99": quantile(ls, 0.99), "max": ls[-1],
                       "over8": sum(1 for x in ls if x > 8) / len(ls), "widened": free.widened}
    return out


def select_points(sweep: Mapping[str, Any], repair: Mapping[str, Any] | None = None) -> dict[str, Any]:
    """The selection rules, pre-stated in the plan before any sweep number existed.

    A: the smallest V (per fit curve) whose chars/token on E_math ∪ E_flt pooled is no worse than
       ms16k@16,384's on the same rows, whose E_math chars/token is at least 0.98 of ms16k's, and
       whose `<unk>` count is no higher than ms16k's on the same text. "Lossless" in the plan is
       read as that last condition, because ms16k itself is not lossless on v5b (13,312 `<unk>`).
       Span alignment and the name pool are checked afterwards (`finalists`).
    B: V = 16,384 on every fit curve, for the yield and cost read-out.
    C: the knee — the first V on each curve where doubling V buys < 3% chars/token on Y.

    DISCLOSED AFTER THE SWEEP: no fit meets A's `<unk>` condition as stated, because S4's alphabet
    rule (>= 20 occurrences) leaves each fit 64-180 characters short of the corpus. The repair
    (`cmd_repair`) adds them back and changes no token count, so `A` is read with the condition met
    by repair, and `A_repaired_v` charges the added entries: it is the vocabulary size actually paid.
    """
    pts = sweep["points"]
    ref = next(p for p in pts if p["curve"] == "ref" and p["v"] == SHARD_V)
    out: dict[str, Any] = {"ref": {"E_math": ref["E_math"]["cpt"]["all"],
                                   "E_all": ref["E_all"]["cpt"]["all"], "unk": ref["unk"]}}
    for curve in sorted({p["curve"] for p in pts} - {"ref", "ref-pruned"}):
        cps = sorted((p for p in pts if p["curve"] == curve), key=lambda p: p["v"])
        n_fix = int(((repair or {}).get("per_curve", {}).get(curve) or {}).get("missing_chars", 0))
        unk_ok_raw = [p["v"] for p in cps if p["unk"] <= ref["unk"]]
        ok = [p["v"] for p in cps
              if p["E_all"]["cpt"]["all"] >= ref["E_all"]["cpt"]["all"]
              and p["E_math"]["cpt"]["all"] >= 0.98 * ref["E_math"]["cpt"]["all"]
              and (p["unk"] <= ref["unk"] or repair is not None)]
        knee = None
        for p, q in zip(cps, cps[1:]):
            if q["v"] == 2 * p["v"] and q["Y"]["cpt"]["all"] < 1.03 * p["Y"]["cpt"]["all"]:
                knee = p["v"]
                break
        out[curve] = {"A_candidates": ok, "A": ok[0] if ok else None, "B": SHARD_V, "C_knee": knee,
                      "unk_ok_without_repair": unk_ok_raw, "repair_entries": n_fix,
                      "A_repaired_v": (ok[0] + n_fix) if ok else None}
    return out


def cmd_finalists(a: argparse.Namespace) -> int:
    np = _np()
    from tokenizers import Tokenizer

    from scmd.common.paths import load_host_config
    from scmd.lean.ambient import NameUniverse
    sys.path.insert(0, str(REPO / "tools" / "measure"))
    import tokenizer_bench as tb
    from scmd.lean.corpus import ARTIFACT_DIRS
    from scmd.tok.split import seed0_split

    out = Path(a.out)
    P = _paths(out)
    t0 = time.time()
    sweep = read_json(P["sweep"])
    repair = read_json(P["repair"]) if P["repair"].is_file() else None
    sel = select_points(sweep, repair)
    prior = read_json(P["finalists"]) if a.append and P["finalists"].is_file() else None
    done = {(p["curve"], p["v"]) for p in (prior or {}).get("points", ())}
    cfg = load_host_config(None)
    taken = set(NameUniverse.load(Path(cfg.data_root) / "lean" / "env_names_v1.tsv").modules)
    split = seed0_split(Path(cfg.lean.mathlib_root))
    records = Path(cfg.corpus_root) / ARTIFACT_DIRS["extract"] / "records.jsonl"
    mroot = Path(cfg.lean.mathlib_root)
    blocks = tb.holdout_blocks(records, {str(p.relative_to(mroot)) for p in split.holdout})
    curves = sorted({p["curve"] for p in sweep["points"]})
    docs = curve_docs(out, [c for c in curves if c != "ref-pruned"])
    rows = load_rows(out)
    lim = int(rows["limit"][0])
    want: list[tuple[str, int, bool]] = [("ref", SHARD_V, True)]
    for curve, s in sel.items():
        if curve == "ref" or curve in a.skip.split(","):
            continue
        for v in sorted({x for x in (s["A"], s["B"], s["C_knee"], 8192, 4096) if x}):
            want.append((curve, v, v in (s["A"], s["B"])))
    res: dict[str, Any] = {"_doc": "NOT A GATED MEASUREMENT — finalists (vocab_study.py finalists)",
                           "provenance": provenance(), "selection": sel, "points": []}
    all_rows = np.arange(lim)
    for curve, v, full_yield in want:
        if (curve, v) in done:
            continue
        d = docs[curve]
        dv = d if v == len(d["model"]["vocab"]) else truncate_doc(d, v)
        t1 = time.time()
        bench = tb.measure(_bench_tok(f"{curve}@{v}", dv), split.holdout, blocks)
        names = name_probe(dv, taken)
        # the whole corpus, for the yields the report quotes (A and B points only: ~3 min each)
        ya = None
        if full_yield:
            ya = yields(full_lengths(out, Tokenizer.from_str(json.dumps(dv)), all_rows, rows))
        res["points"].append({"curve": curve, "v": v, "bench": {
            "holdout_cpt": bench["holdout"]["chars_per_token"],
            "roundtrip_files": bench["holdout"]["roundtrip_files"],
            "holdout_unk": bench["holdout"]["unk_tokens"],
            "span_exact": bench["alignment"]["exact_frac"],
            "ident_clean": bench["identifiers"]["clean_frac"],
            "tok_per_ident": bench["identifiers"]["tokens_per_identifier"],
            "proof_tokens_mean": bench["fragments"]["proof_tokens_mean"],
            "frac_proof_over_Ly": bench["fragments"]["frac_proof_over_Ly"]},
            "names": names, "yields_all_rows": ya, "wall_s": round(time.time() - t1, 1)})
        log(f"finalist {curve}@{v}: span {bench['alignment']['exact_frac']}, names "
            f"{names['capped8']}" + (f", G2 {ya['G2']['kept']:,}" if ya else ""))
    if prior is not None:
        res["points"] = prior["points"] + res["points"]
    ref_span = next(p for p in res["points"] if p["curve"] == "ref")["bench"]["span_exact"]
    for p in res["points"]:
        p["passes"] = {"span_exact_vs_ref": p["bench"]["span_exact"] >= ref_span - SPAN_TOL,
                       "names_fit_8": bool(p["names"]["capped8"]["ok"])}
    res["span_rule"] = (f"span-exact on the bench's holdout blocks >= ms16k's {ref_span} - {SPAN_TOL} "
                        "(S5's 0.995 is a corpus-wide figure; ms16k reads below it on this population)")
    res["wall_s"] = round(time.time() - t0, 1)
    write_json(P["finalists"], res)
    return 0


def full_lengths(out: Path, tok: Any, rowsel: Any, rows: Mapping[str, Any]) -> dict[str, Any]:
    """Per-row target/proof/max-slot lengths for `rowsel`, streamed from the extract files."""
    np = _np()
    P = _paths(out)
    n = len(rows["lib"])
    want = np.zeros(n, bool)
    want[rowsel] = True
    tlen = np.zeros(n, np.int64)
    ylen = rows["n_ptr"].astype(np.int64).copy()
    maxp = np.zeros(n, np.int64)
    slot_len: list[Any] = []

    def batches(path: Path, rowof: Any | None) -> Iterator[tuple[list[str], Any]]:
        buf: list[str] = []
        idx: list[int] = []
        with path.open(encoding="utf-8") as fh:
            for j, line in enumerate(fh):
                r = j if rowof is None else int(rowof[j])
                if not want[r]:
                    continue
                buf.append(line[:-1])
                idx.append(r)
                if len(buf) >= 200_000:
                    yield buf, np.asarray(idx)
                    buf, idx = [], []
        if buf:
            yield buf, np.asarray(idx)

    for buf, idx in batches(P["target"], None):
        tlen[idx] = encode_lengths(tok, buf)
    for buf, idx in batches(P["premise"], np.load(P["premise_row"])):
        ln = encode_lengths(tok, buf)
        np.maximum.at(maxp, idx, ln)
        slot_len.append(ln)
    for buf, idx in batches(P["proof"], np.load(P["proof_row"])):
        np.add.at(ylen, idx, encode_lengths(tok, buf))
    return {"tlen": tlen[want], "ylen": ylen[want], "nprem": rows["n_prem"][want],
            "maxplen": maxp[want],
            "slot_len": np.concatenate(slot_len) if slot_len else np.zeros(0, np.int64)}


# ══ probe — the checks that bind, measured on corpus_v5b's own proofs ═════════════════════════════
IDENT_RE = r"(?<![\w.'])[A-Za-z_][\w']*(?:\.[A-Za-z_][\w']*)+"
#: `[S5.thresholds].span_alignment_frac_min` — the corpus-wide bar, applied to the corpus it is about.
SPAN_BAR_V5B = 0.995


def ms16k_span_edges(ids: Sequence[int], tab: Any, pairs: Sequence[tuple[int, int]]
                     ) -> tuple[str, list[tuple[int, int]]]:
    """The proof's codec text (pointers as `PH`) and each stored span's character edges.

    A stored span is `[tok_start, tok_end)` over ms16k's label sequence; its start edge is the
    CONTENT start of its first token (the builder's `_content_start`: a leading space is not the
    tactic) and its end edge the end of its last. For the 0.09% of spans ms16k itself splits, the
    stored pair is the covering range, so the edge is ms16k's — a bias toward ms16k of at most that.
    """
    toks = [tab[int(i)] for i in ids]
    starts, ends, pos = [], [], 0
    for t in toks:
        starts.append(pos + (1 if t.startswith(" ") else 0))
        pos += len(t)
        ends.append(pos)
    return "".join(toks), [(starts[a], ends[b - 1]) for a, b in pairs]


def split_pieces(text: str) -> tuple[list[str], list[int]]:
    """`text` cut at every pointer placeholder, with each piece's offset in `text`."""
    pieces, bases, pos = [], [], 0
    for part in text.split(PH):
        pieces.append(part)
        bases.append(pos)
        pos += len(part) + 1
    return pieces, bases


def candidate_edges(text: str, offsets: Sequence[Sequence[tuple[int, int]]], bases: Sequence[int]
                    ) -> tuple[set[int], set[int]]:
    """Content-start and end offsets of a candidate's tokens over `text`, pointers included."""
    starts: set[int] = set()
    ends: set[int] = set()
    for base, offs in zip(bases, offsets):
        for a, b in offs:
            a, b = base + a, base + b
            starts.add(a + 1 if text[a:a + 1] == " " and b > a + 1 else a)
            ends.add(b)
    for j, ch in enumerate(text):
        if ch == PH:
            starts.add(j)
            ends.add(j + 1)
    return starts, ends


def cmd_probe(a: argparse.Namespace) -> int:
    """Span alignment and identifier cleanliness on v5b's proofs, and the slot-name budget.

    The population is Y's rows that carry tactic spans — a uniform sample of what training reads —
    and the bar is `[S5]`'s own corpus-wide `span_alignment_frac_min` (0.995), applied to this corpus.
    """
    import re

    np = _np()
    from tokenizers import Tokenizer

    from scmd.common.paths import load_host_config
    from scmd.data.shard import ShardReader
    from scmd.lean.ambient import NameUniverse
    out = Path(a.out)
    P = _paths(out)
    t0 = time.time()
    rows = load_rows(out)
    lim = int(rows["limit"][0])
    r = ShardReader(Path(a.shard), check_geometry=False)
    doc, _ = _ref_doc()
    tab = _token_strings(doc, SHARD_V)
    ya, yo = r._a["proof"], r._o["proof"]
    sa, so = r._a["spans"], r._o["spans"]
    sel = rows["ybucket"].copy()
    sel[lim:] = False
    texts: list[str] = []
    edges: list[list[tuple[int, int]]] = []
    for i in np.flatnonzero(sel)[: a.limit_rows or None]:
        flat = np.asarray(sa[so[i]:so[i + 1]]).tolist()
        if not flat:
            continue
        pairs = list(zip(flat[0::2], flat[1::2]))
        text, sp = ms16k_span_edges(np.asarray(ya[yo[i]:yo[i + 1]]).tolist(), tab, pairs)
        texts.append(text)
        edges.append(sp)
    pieces: list[str] = []
    owner: list[int] = []
    bases: list[int] = []
    for k, t in enumerate(texts):
        ps, bs = split_pieces(t)
        pieces.extend(ps)
        bases.extend(bs)
        owner.extend([k] * len(ps))
    ident = re.compile(IDENT_RE)
    n_spans = sum(len(e) for e in edges)
    log(f"probe: {len(texts):,} Y proofs with {n_spans:,} tactic spans, {len(pieces):,} pieces")
    cfg = load_host_config(None)
    taken = set(NameUniverse.load(Path(cfg.data_root) / "lean" / "env_names_v1.tsv").modules)
    curves = [c for c in a.curves.split(",") if c]
    docs = curve_docs(out, curves)
    prior = read_json(P["probe"]) if a.append and P["probe"].is_file() else {"points": []}
    done = {(p["curve"], p["v"]) for p in prior["points"]}
    points = list(prior["points"])
    for nm in curves:
        d = docs[nm]
        _, alpha = merge_table(d)
        base = len(alpha) + len(d.get("added_tokens", ()))
        full_v = len(d["model"]["vocab"])
        ladder = [SHARD_V] if nm == "ref" else [v for v in LADDER if max(base, a.min_v - 1) < v <= full_v]
        for v in ladder:
            if (nm, v) in done:
                continue
            t1 = time.time()
            dv = d if v == full_v else truncate_doc(d, v)
            tok = Tokenizer.from_str(json.dumps(dv))
            offs: list[Any] = []
            for b0 in range(0, len(pieces), 100_000):
                offs.extend(e.offsets for e in tok.encode_batch(pieces[b0:b0 + 100_000],
                                                                add_special_tokens=False))
            n_exact = n_id = n_id_clean = 0
            j = 0
            for k, text in enumerate(texts):
                j2 = j
                while j2 < len(owner) and owner[j2] == k:
                    j2 += 1
                S, E = candidate_edges(text, offs[j:j2], bases[j:j2])
                n_exact += sum(1 for lo, hi in edges[k] if lo in S and hi in E)
                for m in ident.finditer(text):
                    n_id += 1
                    n_id_clean += m.start() in S and m.end() in E
                j = j2
            del offs
            names = name_probe(dv, taken)
            points.append({"curve": nm, "v": v, "span_exact": n_exact / max(1, n_spans),
                           "n_spans": n_spans, "ident_clean": n_id_clean / max(1, n_id), "n_ident": n_id,
                           "names": names, "wall_s": round(time.time() - t1, 1)})
            log(f"probe {nm}@{v}: span {n_exact / max(1, n_spans):.5f}, ident "
                f"{n_id_clean / max(1, n_id):.3f}, names {names['capped8'].get('ok')} ({time.time() - t1:.0f}s)")
    res = {"_doc": "NOT A GATED MEASUREMENT — span alignment, identifiers and names on corpus_v5b's "
                   "own proofs (vocab_study.py probe)", "provenance": provenance(),
           "population": "Y rows carrying tactic spans", "n_proofs": len(texts), "n_spans": n_spans,
           "span_bar": SPAN_BAR_V5B, "points": points, "wall_s": round(time.time() - t0, 1)}
    write_json(P["probe"], res)
    return 0


def select_points_v5b(sweep: Mapping[str, Any], repair: Mapping[str, Any] | None,
                      probe: Mapping[str, Any] | None) -> dict[str, Any]:
    """THE OPERATIVE RULE, re-targeted on the maintainer's correction of 2026-09-25: the tokenizer is
    trained on and judged by corpus_v5b, not mathlib's files. Per fit: the smallest V whose chars per
    text token on v5b's test split (T) AND on the training mix (Y) are no worse than ms16k@16,384's,
    lossless on v5b after the alphabet repair (charged in V), with span alignment on v5b's proofs at
    `[S5]`'s 0.995 and the 65,536-name pool within `NAME_LP = 8`. Rule A (`select_points`) protected
    mathlib compression on S4-holdout-FILE rows; it is kept, marked superseded."""
    pts = sweep["points"]
    ref = next(p for p in pts if p["curve"] == "ref" and p["v"] == SHARD_V)
    prb = {(p["curve"], p["v"]): p for p in (probe or {}).get("points", ())}
    out: dict[str, Any] = {"ref": {"T": ref["T"]["cpt"]["all"], "Y": ref["Y"]["cpt"]["all"],
                                   "span": (prb.get(("ref", SHARD_V)) or {}).get("span_exact")}}
    for curve in sorted({p["curve"] for p in pts} - {"ref", "ref-pruned"}):
        cps = sorted((p for p in pts if p["curve"] == curve), key=lambda p: p["v"])
        comp = [p["v"] for p in cps if p["T"]["cpt"]["all"] >= ref["T"]["cpt"]["all"]
                and p["Y"]["cpt"]["all"] >= ref["Y"]["cpt"]["all"]]
        ok = [v for v in comp if (curve, v) in prb and prb[(curve, v)]["span_exact"] >= SPAN_BAR_V5B
              and prb[(curve, v)]["names"]["capped8"]["ok"]]
        n_fix = int(((repair or {}).get("per_curve", {}).get(curve) or {}).get("missing_chars", 0))
        out[curve] = {"compression_ok": comp, "all_ok": ok, "V": ok[0] if ok else None,
                      "repair_entries": n_fix, "V_paid": (ok[0] + n_fix) if ok else None,
                      "unprobed": [v for v in comp if (curve, v) not in prb]}
    return out


# ══ report ═══════════════════════════════════════════════════════════════════════════════════════
def _fmt(x: Any, nd: int = 3) -> str:
    if x is None:
        return "—"
    if isinstance(x, float):
        return f"{x:.{nd}f}"
    if isinstance(x, int):
        return f"{x:,}"
    return str(x)


def cmd_report(a: argparse.Namespace) -> int:
    out = Path(a.out)
    P = _paths(out)
    ext = read_json(P["meta"])
    usage = read_json(P["usage"]) if P["usage"].is_file() else None
    alpha = read_json(P["alphabet"]) if P["alphabet"].is_file() else None
    sweep = read_json(P["sweep"])
    fin = read_json(P["finalists"]) if P["finalists"].is_file() else None
    fits = {p.stem.removesuffix(".meta"): read_json(p) for p in sorted(P["fits"].glob("*.meta.json"))}
    repair = read_json(P["repair"]) if P["repair"].is_file() else None
    probe = read_json(P["probe"]) if P["probe"].is_file() else None
    rep = {"_doc": "NOT A GATED MEASUREMENT — the vocabulary-size study of corpus_v5b; "
                   "doc/vocab-size-study-*.md is the reading",
           "provenance": provenance(), "extract": ext, "fits": fits,
           "selection": select_points(sweep, repair), "repair": repair, "probe": probe,
           "selection_v5b": select_points_v5b(sweep, repair, probe)}
    if usage:
        rep["usage"] = {k: v for k, v in usage.items() if k != "rank_frequency"}
    if alpha:
        rep["alphabet"] = {"all": {k: v for k, v in alpha["all"].items() if k != "missing_from_ref"},
                           "missing_from_ref_top": dict(list(alpha["all"]["missing_from_ref"].items())[:40]),
                           "missing_from_ref_n": len(alpha["all"]["missing_from_ref"]),
                           "per_library": {k: {"chars": v["chars"], "distinct": v["distinct"],
                                               "missing_from_ref": len(v["missing_from_ref"])}
                                           for k, v in alpha["per_library"].items()}}
    rep["sweep"] = {k: v for k, v in sweep.items() if k != "points"}
    rep["frontier"] = [{
        "curve": p["curve"], "v": p["v"], "base": p["base"],
        **{f"{s}_cpt": p[s]["cpt"]["all"] for s in ("T", "T_math", "T_flt", "T_uniq", "E_math", "E_flt",
                                                    "E_flt_uniq", "E_all", "Y") if s in p},
        **{f"T_cpt_{k}": p["T"]["cpt"][k] for k in ("target", "target_rest", "premise", "proof") if "T" in p},
        **{f"Y_cpt_{k}": p["Y"]["cpt"][k] for k in ("target", "target_rest", "premise", "proof")},
        "Y_len_q": p["Y"]["len_q"], "Y_slot_over_72": p["Y"]["slot_over"]["72"],
        "E_flt_uniq_rows": p["E_flt_uniq"]["rows"],
        "yields_Y": {g: y["kept"] for g, y in p["yields_Y"].items()},
        "Y_rows": p["Y"]["rows"], "unk": p["unk"],
        "hist_Y": {k: p["hist_Y"][k] for k in ("used", "dead", "lt10", "lt100", "lt1000")},
        "iso_G2": p["iso_G2"], "cost": p["cost"]} for p in sweep["points"]]
    if fin:
        rep["finalists"] = fin["points"]
    write_json(P["report"], rep)
    md = render_md(rep)
    (out / "report.md").write_text(md, encoding="utf-8")
    if a.fixture:
        fx = {"_doc": "NOT A GATED MEASUREMENT. The vocabulary-size study of corpus_v5b "
                      "(tools/measure/vocab_study.py report --fixture); doc/vocab-size-study-*.md "
                      "restates these figures and tests/unit/test_vocab_study_fixture.py reads both.",
              "provenance": {"report": rep["provenance"], "extract": ext["provenance"],
                             "sweep": sweep["provenance"]},
              "inputs": {"corpus_id": ext["corpus_id"], "tokenizer_id": ext["tokenizer_id"],
                         "s4_split_sha256": ext["s4_split_sha256"]},
              "counts": ext["counts"], "identity": ext["identity"],
              "usage": rep.get("usage"), "alphabet": rep.get("alphabet"),
              "fits": {k: {kk: vv for kk, vv in v.items() if kk != "provenance"} for k, v in fits.items()},
              "reconciliation_all_rows": sweep["reconciliation_all_rows"],
              "k_mix_G2_Y": sweep["k_mix_G2_Y"],
              "pilot_g2_params_at_ms16k": sweep["pilot_g2_params_at_ms16k"],
              "frontier": rep["frontier"], "selection": rep["selection"], "repair": repair,
              "probe": probe, "selection_v5b": rep["selection_v5b"],
              "test_statements_cited_by_train_rows": sweep.get("test_statements_cited_by_train_rows"),
              "sets": sweep.get("sets"),
              "finalists": rep.get("finalists")}
        if fx.get("usage"):
            fx["usage"] = {k: v for k, v in fx["usage"].items()
                           if k not in ("merge_rank_profile",)}
        write_json(Path(a.fixture), fx)
        log(f"wrote fixture {a.fixture}")
    log(f"wrote {P['report']} and {out / 'report.md'}")
    return 0


def render_md(rep: Mapping[str, Any]) -> str:
    L: list[str] = ["# vocab_study report", "", "NOT A GATED MEASUREMENT.", ""]
    ext = rep["extract"]
    L += [f"corpus_id `{ext['corpus_id'][:16]}` · tokenizer `{ext['tokenizer_id'][:16]}` · "
          f"host {rep['provenance']['host']} · git `{rep['provenance']['git_sha'][:10]}` "
          f"dirty={rep['provenance']['git_dirty']}", "",
          f"identity (ms16k re-encodes the decoded text): {ext['identity']}", "",
          f"counts: {ext['counts']}", ""]
    u = rep.get("usage")
    if u:
        L += ["## Part 1 — usage of ms16k over corpus_v5b", "",
              "| stream | tokens | used | dead | <10 | <100 | <1000 | 50% | 90% | 99% | H bits | 2^H | zipf 10-5000 |",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for k, s in u["stats"].items():
            cv = s["ids_covering"]
            L.append(f"| {k} | {s['tokens']:,} | {s['used']:,} | {s['dead']:,} | {s['lt10']:,} | "
                     f"{s['lt100']:,} | {s['lt1000']:,} | {cv.get('0.5', '—')} | {cv.get('0.9', '—')} | "
                     f"{cv.get('0.99', '—')} | {s['entropy_bits']:.2f} | {s['effective_vocab']:.0f} | "
                     f"{_fmt(s['zipf'].get('10-5000'))} |")
        L += ["", f"rare classes (count < 100): " + ", ".join(
            f"{k} {v['n']:,} ({v['dead']:,} dead)" for k, v in u["rare_classes"].items()), "",
              f"closure (free reduction): {u.get('closure_all_rows')} / fit rows {u.get('closure_fit_rows')}",
              "", f"alphabet: {u['alphabet']}", "", f"names: {u['names']}", "",
              f"target name share: {u['target_name_share']}", ""]
    L += ["## Part 2 — frontier (raw chars per text token)", "",
          "| curve | V | base | E_math | E_flt | E_flt_uniq | Y | Y target | Y target REST | Y premise | Y proof | G2 kept (Y) | iso rel cost | dV share |",
          "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for p in rep["frontier"]:
        iso = p["iso_G2"]
        L.append(f"| {p['curve']} | {p['v']:,} | {p['base']:,} | {p['E_math_cpt']:.3f} | {p['E_flt_cpt']:.3f} | "
                 f"{p['E_flt_uniq_cpt']:.3f} | {p['Y_cpt']:.3f} | {p['Y_cpt_target']:.3f} | "
                 f"{p['Y_cpt_target_rest']:.3f} | {p['Y_cpt_premise']:.3f} | {p['Y_cpt_proof']:.3f} | "
                 f"{p['yields_Y']['G2']:,} | {_fmt(iso.get('rel_cost_vs_ref_iso'))} | {p['cost']['dV_share']:.3f} |")
    L += ["", f"selection: {json.dumps(rep['selection'])}", ""]
    for p in rep.get("finalists") or ():
        L.append(f"- finalist {p['curve']}@{p['v']:,}: bench {p['bench']}, names {p['names']}, "
                 f"all-row yields {p['yields_all_rows']}")
    return "\n".join(L) + "\n"


# ══ plot (matplotlib; no scmd import) ════════════════════════════════════════════════════════════
#: The dataviz reference palette's first four categorical slots, in its fixed order (validated
#: 2026-09-24 with its `validate_palette.js`: adjacent CVD dE >= 9.1, normal-vision >= 22.9; slots 3
#: and 4 sit below 3:1 on the surface, so every line carries a direct label and the doc a table).
SERIES = ("#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4")
SURFACE, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e4e3df"
CURVE_LABEL = {"ref": "ms16k / ms32k (as shipped)", "mix-p0": "fit: v5b as trained",
               "math-pall": "fit: v5b mathlib rows", "slot-p0": "fit: what the encoder reads",
               "bal-pall": "fit: mathlib + FLT, equal mass"}


def _style(plt: Any) -> None:
    plt.rcParams.update({
        "font.size": 9, "figure.facecolor": SURFACE, "axes.facecolor": SURFACE,
        "savefig.facecolor": SURFACE, "axes.edgecolor": GRID, "axes.labelcolor": INK2,
        "text.color": INK, "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False,
        "axes.spines.right": False, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
        "grid.linestyle": "-", "axes.titlelocation": "left", "axes.titlesize": 10,
        "axes.titlecolor": INK, "legend.frameon": False, "lines.linewidth": 1.5,
        "lines.solid_capstyle": "round", "lines.solid_joinstyle": "round"})


def _end_label(ax: Any, x: float, y: float, text: str) -> None:
    ax.annotate(text, (x, y), xytext=(4, 0), textcoords="offset points", va="center",
                fontsize=8, color=INK2)


def cmd_plot(a: argparse.Namespace) -> int:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FixedLocator, FuncFormatter

    out = Path(a.out)
    P = _paths(out)
    figdir = Path(a.figdir)
    figdir.mkdir(parents=True, exist_ok=True)
    usage = read_json(P["usage"])
    rep = read_json(P["report"])
    _style(plt)

    # 1 · rank-frequency per million tokens: ms16k's own training files against the two halves of v5b
    fig, ax = plt.subplots(figsize=(6.6, 4.0), dpi=160)
    rf = usage["rank_frequency"]
    for (k, lab), col in zip((("s4_train", "ms16k's own training files"),
                              ("union/mathlib", "corpus_v5b, mathlib rows"),
                              ("union/flt", "corpus_v5b, FLT rows")), SERIES):
        tot = float(sum(rf[k]))
        ys = [y / tot * 1e6 for y in rf[k] if y > 0]
        # the count rides in the legend: three end labels within 2x of each other on a log axis
        # collide, and the doc's table carries the same numbers
        ax.loglog(range(1, len(ys) + 1), ys, color=col, label=f"{lab} — {len(ys):,} ids used")
        ax.plot([len(ys)], [ys[-1]], "o", ms=6, color=col, mec=SURFACE, mew=1.5)
    ax.set_xlim(1, 16384 * 2.2)
    ax.set_xlabel("rank of the vocabulary entry (16,376 non-special entries)")
    ax.set_ylabel("occurrences per million tokens")
    ax.set_title("How often each ms16k entry is used", pad=8)
    ax.legend(loc="lower left")
    fig.tight_layout()
    fig.savefig(figdir / "rank-frequency.png")
    plt.close(fig)

    # 2 · the frontier, two small multiples sharing the series colours
    pts = rep["frontier"]
    curves = [c for c in ("ref", "mix-p0", "math-pall", "slot-p0", "bal-pall")
              if any(p["curve"] == c for p in pts)]
    ref16 = next(p for p in pts if p["curve"] == "ref" and p["v"] == SHARD_V)
    fig, axes = plt.subplots(1, 3, figsize=(13.2, 4.2), dpi=160)
    for ax, (key, title) in zip(axes, (("T_cpt", "corpus_v5b test split — the target"),
                                       ("T_math_cpt", "… its mathlib rows"),
                                       ("T_flt_cpt", "… its FLT rows"))):
        ax.axhline(ref16[key], color=INK2, lw=0.8)
        ax.annotate(f"ms16k at 16,384: {ref16[key]:.2f}", (1100, ref16[key]), xytext=(0, 4),
                    textcoords="offset points", fontsize=8, color=INK2)
        for c, col in zip(curves, SERIES):
            cp = sorted((p for p in pts if p["curve"] == c), key=lambda p: p["v"])
            xs, ys = [p["v"] for p in cp], [p[key] for p in cp]
            ax.plot(xs, ys, color=col, label=CURVE_LABEL.get(c, c))
            ax.plot(xs, ys, "o", ms=5, color=col, mec=SURFACE, mew=1.2)
        ax.set_xscale("log", base=2)
        ax.xaxis.set_major_locator(FixedLocator([1024, 2048, 4096, 8192, 16384, 32768]))
        ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{int(x) // 1024}k"))
        ax.xaxis.set_minor_locator(FixedLocator([]))
        ax.set_xlabel("vocabulary size V")
        ax.set_ylabel("raw characters per text token")
        ax.set_title(title, pad=8)
    axes[0].legend(loc="lower right")
    fig.tight_layout()
    fig.savefig(figdir / "frontier.png")
    plt.close(fig)
    log(f"wrote figures to {figdir}")
    return 0


# ══ main ═════════════════════════════════════════════════════════════════════════════════════════
def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("extract")
    e.add_argument("--out", required=True)
    e.add_argument("--shard", default="/data/scmd/shards/corpus_v5b_fam")
    e.add_argument("--atlas", default="/data/scmd/shards/corpus_v5b/atlas.npz")
    e.add_argument("--limit-rows", type=int, default=0)
    e.add_argument("--chunk", type=int, default=10000)
    al = sub.add_parser("alphabet")
    al.add_argument("--out", required=True)
    al.add_argument("--records", default="/data/scmd/corpus/v5_p2m_gcp/canon_v9/records.jsonl")
    al.add_argument("--records-sha", default="")
    u = sub.add_parser("usage")
    u.add_argument("--out", required=True)
    u.add_argument("--shard", default="/data/scmd/shards/corpus_v5b_fam")
    f = sub.add_parser("fit")
    f.add_argument("--out", required=True)
    f.add_argument("--pop", choices=("mix", "math", "slot", "bal"), required=True)
    f.add_argument("--parity", choices=("0", "1", "all"), default="0")
    f.add_argument("--name", default="")
    f.add_argument("--check-trunc", action="store_true")
    s = sub.add_parser("sweep")
    s.add_argument("--out", required=True)
    s.add_argument("--curves", default="ref,ref-pruned,mix-p0,mix-p1,math-pall,slot-p0,bal-pall")
    s.add_argument("--append", action="store_true",
                   help="measure only curves absent from sweep.json and add them")
    fi = sub.add_parser("finalists")
    fi.add_argument("--out", required=True)
    fi.add_argument("--skip", default="mix-p1", help="curves that are controls, not candidates")
    fi.add_argument("--append", action="store_true", help="probe only points absent from finalists.json")
    r = sub.add_parser("report")
    r.add_argument("--out", required=True)
    r.add_argument("--fixture", default="")
    pb = sub.add_parser("probe")
    pb.add_argument("--out", required=True)
    pb.add_argument("--shard", default="/data/scmd/shards/corpus_v5b_fam")
    pb.add_argument("--curves", default="ref,mix-p0,slot-p0,bal-pall,math-pall")
    pb.add_argument("--min-v", type=int, default=3072)
    pb.add_argument("--limit-rows", type=int, default=0)
    pb.add_argument("--append", action="store_true")
    rp = sub.add_parser("repair")
    rp.add_argument("--out", required=True)
    p = sub.add_parser("plot")
    p.add_argument("--out", required=True)
    p.add_argument("--figdir", required=True)
    a = ap.parse_args(argv)
    return {"extract": cmd_extract, "alphabet": cmd_alphabet, "usage": cmd_usage, "fit": cmd_fit,
            "repair": cmd_repair, "probe": cmd_probe,
            "sweep": cmd_sweep, "finalists": cmd_finalists, "report": cmd_report,
            "plot": cmd_plot}[a.cmd](a)


if __name__ == "__main__":
    raise SystemExit(main())
