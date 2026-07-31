"""`python -m scmd.tok.cli` — retrain the tokenizers and re-derive every §4 figure.

Same rule as `scmd.lean.cli`: a number that reaches a stage report comes from a command here, so it
is re-runnable rather than remembered.

    python -m scmd.tok.cli train                       # retrain ms32k + ms16k on the seed-0 split
    python -m scmd.tok.cli verify --holdout            # 4.809 / 4.238 / 3.941, round-trip 100%
    python -m scmd.tok.cli roundtrip-corpus            # all 182,250 statements and proofs
    python -m scmd.tok.cli artifact-path ms32k         # where an artifact lives (the Makefile asks)

`verify` needs mathlib on disk but no Lean toolchain — it reads `.lean` files as text.
`roundtrip-corpus` reads S2's `records.jsonl`, so it runs where the extraction ran.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

from scmd.common.paths import load_host_config, repo_root
from scmd.tok.artifacts import (ARTIFACTS, MEASURE_DIRS, TRAINABLE, artifact, artifact_path,
                                measure_dir)
from scmd.tok.codec import CODEC
from scmd.tok.measure import (corpus_roundtrip_measurements, failing, format_rows,
                              holdout_measurements)
from scmd.tok.split import seed0_split


def _gate_thresholds(stage: str = "S4") -> dict[str, Any]:
    """The PRE-REGISTERED numbers, from `config/gates.toml` and never from a literal here."""
    import tomllib
    with (repo_root() / "config" / "gates.toml").open("rb") as fh:
        return (tomllib.load(fh).get(stage) or {}).get("thresholds", {})


def _mathlib_root(args: argparse.Namespace) -> tuple[Path, Any]:
    cfg = load_host_config(args.host or None)
    root = Path(args.mathlib or cfg.lean.mathlib_root)
    if not root.is_dir():
        raise SystemExit(f"mathlib_root {root} is not a directory")
    return root, cfg


# ══ train ════════════════════════════════════════════════════════════════════════════════════════
def cmd_train(args: argparse.Namespace) -> int:
    from scmd.tok.train_bpe import train_all

    root, cfg = _mathlib_root(args)
    scratch = Path(args.scratch) if args.scratch else Path(cfg.data_root) / "tok"
    scratch.mkdir(parents=True, exist_ok=True)
    keys = [k.strip() for k in args.which.split(",") if k.strip()]
    for k in keys:
        if not artifact(k).retrainable:
            raise SystemExit(f"{k} is not retrainable: {artifact(k).why}")
    reports = train_all(root, scratch, keys=keys, mathlib_rev=cfg.lean.mathlib_rev,
                        host=cfg.name, on_progress=lambda m: print(m, file=sys.stderr, flush=True))
    for r in reports:
        print(json.dumps(r.as_dict(), indent=2, sort_keys=True))
        print(f"wrote {artifact_path(r.key)} and {artifact(r.key).card_path}")
    return 0


# ══ verify ═══════════════════════════════════════════════════════════════════════════════════════
def _open_tokenizer(key: str, *, pure: bool):
    if pure:
        from scmd.tok.pure import PureTokenizer
        return PureTokenizer.from_artifact(key)
    from scmd.tok.hf import LeanTokenizer
    return LeanTokenizer.from_artifact(key)


def measure_legacy(holdout, path: Path) -> dict[str, Any]:
    """§4's 4.809, and the destruction that makes it unusable. Both, from the same artifact.

    The legacy artifact has `decoder: null`, so `Tokenizer.decode` falls back to joining tokens with
    single spaces. The compression is real and the text is unrecoverable, and reporting one without
    the other is how GAP-TOK-001 stayed open for a whole stage.
    """
    from tokenizers import Tokenizer

    tok = Tokenizer.from_file(str(path))
    chars = tokens = ok = 0
    for p in holdout:
        text = p.read_text(encoding="utf-8", errors="replace")
        enc = tok.encode(text)
        chars += len(text)
        tokens += len(enc.ids)
        ok += tok.decode(enc.ids) == text
    return {"chars": chars, "tokens": tokens, "chars_per_token": chars / tokens,
            "roundtrip_files": ok, "n_files": len(holdout)}


def cmd_verify(args: argparse.Namespace) -> int:
    root, cfg = _mathlib_root(args)
    split = seed0_split(root)
    print(f"split: {len(split.train)} train / {len(split.holdout)} holdout "
          f"(sha {split.sha256[:16]})", file=sys.stderr)
    gate = _gate_thresholds()
    out: dict[str, Any] = {"split": {"n_train": len(split.train), "n_holdout": len(split.holdout),
                                     "sha256": split.sha256},
                           "host": cfg.name, "mathlib_rev": cfg.lean.mathlib_rev}

    legacy = measure_legacy(split.holdout, artifact_path("legacy"))
    out["legacy"] = legacy
    print(f"legacy  {legacy['chars_per_token']:.4f} chars/token   "
          f"round-trip {legacy['roundtrip_files']}/{legacy['n_files']}  <- GAP-TOK-001")

    for key in TRAINABLE:
        tok = _open_tokenizer(key, pure=args.pure)
        chars = tokens = ok = unk = 0
        for p in split.holdout:
            text = p.read_text(encoding="utf-8", errors="replace")
            ids = tok.encode(text)
            chars += len(text)
            tokens += len(ids)
            unk += tok.count_unk(ids)
            ok += tok.decode(ids) == text
        out[key] = {"chars": chars, "tokens": tokens, "chars_per_token": chars / tokens,
                    "roundtrip_files": ok, "n_files": len(split.holdout), "unk": unk,
                    "vocab_size": tok.vocab_size}
        print(f"{key:7s} {chars / tokens:.4f} chars/token   round-trip {ok}/{len(split.holdout)}  "
              f"unk {unk}  vocab {tok.vocab_size}")

    card = artifact("ms32k").card_path
    if card.is_file():
        out["initial_alphabet"] = json.loads(card.read_text(encoding="utf-8"))["initial_alphabet"]

    ms = holdout_measurements(out, gate)
    format_rows(ms, print)
    _write_pass("holdout", args, cfg, ms, out)
    return 1 if failing(ms) else 0


def _write_pass(key: str, args: argparse.Namespace, cfg: Any, ms: list[dict[str, Any]],
                detail: dict[str, Any]) -> None:
    """`measurements.json` is the LIST `merge-measurements` reads; `SUMMARY.json` keeps the rest.

    Same split as the corpus passes, so `make report-S4` interpolates a path from the CLI rather
    than spelling one — and so a pass that ran on the other host travels as its output.
    """
    out_dir = Path(args.out) if args.out else measure_dir(key, cfg.data_root)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "measurements.json").write_text(json.dumps(ms, indent=2, sort_keys=True) + "\n",
                                               encoding="utf-8")
    (out_dir / "SUMMARY.json").write_text(
        json.dumps({"measurements": ms, "detail": detail, "host": cfg.name,
                    "mathlib_rev": cfg.lean.mathlib_rev}, indent=2, sort_keys=True) + "\n",
        encoding="utf-8")
    print(f"wrote {out_dir / 'measurements.json'} and {out_dir / 'SUMMARY.json'}")


# ══ the corpus round-trip ════════════════════════════════════════════════════════════════════════
def cmd_roundtrip_corpus(args: argparse.Namespace) -> int:
    """All 182,250 statements and proofs, byte-exact. S4's acceptance criterion, on the population.

    Reads S2's `records.jsonl` — the text is already extracted and re-elaborating 8,169 files to
    answer a question about strings would be the expensive way round, the same argument the
    canonicalisation pass made at S3.

    THE POPULATION IS S2's, EXACTLY. `parsed_pairs` — a theorem with BOTH halves recovered — which
    is what `corpus.parsed_blocks_v2` counted and what §3.2's 182,250 refers to. Counting every
    declaration instead would make the denominator bigger and the claim different, and it would be
    the kind of quiet population change `gates.toml`'s S2 notes exist to prevent.
    """
    from scmd.lean.corpus import ARTIFACT_DIRS

    cfg = load_host_config(args.host or None)
    records = Path(args.records) if args.records else \
        Path(cfg.corpus_root) / ARTIFACT_DIRS["extract"] / "records.jsonl"
    if not records.is_file():
        raise SystemExit(f"missing {records}. Run `make corpus` on the host that has it.")
    toks = {k: _open_tokenizer(k, pure=args.pure) for k in TRAINABLE}
    n = {k: 0 for k in toks}
    ok = {k: 0 for k in toks}
    unk = {k: 0 for k in toks}
    tokens = {k: 0 for k in toks}
    lead = {k: 0 for k in toks}
    skipped = 0
    blocks = 0
    t0 = time.time()
    failures: list[dict[str, Any]] = []
    for line in records.open(encoding="utf-8"):
        rec = json.loads(line)
        for d in rec.get("decls") or ():
            if not (d.get("is_thm") and d.get("proof_source")):
                continue
            blocks += 1
            for field in ("stmt_source", "proof_source"):
                text = d.get(field)
                if not text:
                    continue
                try:
                    CODEC.check(text)
                except Exception as exc:
                    skipped += 1
                    if len(failures) < 20:
                        failures.append({"tok": "codec", "name": d.get("full_name"),
                                         "why": str(exc)[:200]})
                    continue
                for k, tok in toks.items():
                    ids = tok.encode(text)
                    n[k] += 1
                    unk[k] += tok.count_unk(ids)
                    tokens[k] += len(ids)
                    # The fragment penalty: what `prepend_scheme="never"` costs on a text that
                    # starts at position 0. Report-only, and measured rather than argued about.
                    lead[k] += len(tok.encode(" " + text)) - 1
                    if tok.decode(ids) == text:
                        ok[k] += 1
                    elif len(failures) < 20:
                        failures.append({"tok": k, "name": d.get("full_name"), "text": text[:200]})
        if args.limit and blocks >= args.limit:
            break
        if args.progress_every and blocks and blocks % args.progress_every < 2:
            print(f"{blocks} blocks, {time.time() - t0:.0f}s", file=sys.stderr, flush=True)
    detail: dict[str, Any] = {k: {"n": n[k], "roundtrip": ok[k], "unk": unk[k],
                                  "tokens": tokens[k], "tokens_with_leading_space": lead[k],
                                  "frac": (ok[k] / n[k]) if n[k] else 0.0} for k in toks}
    detail["parsed_blocks"] = blocks
    detail["skipped_uncodable"] = skipped
    detail["wall_s"] = round(time.time() - t0, 1)
    detail["failures"] = failures
    detail["host"] = cfg.name
    detail["records"] = str(records)
    ms = corpus_roundtrip_measurements(detail, _gate_thresholds())
    print(json.dumps(detail, indent=2, sort_keys=True))
    format_rows(ms, print)
    _write_pass("roundtrip", args, cfg, ms, detail)
    return 1 if failing(ms) else 0


def cmd_tok_path(args: argparse.Namespace) -> int:
    """Where a measurement pass writes. The `Makefile` asks this instead of spelling a directory."""
    cfg = load_host_config(args.host or None)
    d = measure_dir(args.key, cfg.data_root)
    print(d / args.file if args.file else d)
    return 0


def cmd_artifact_path(args: argparse.Namespace) -> int:
    spec = artifact(args.key)
    print(spec.card_path if args.card else spec.path)
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m scmd.tok.cli", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", default="", help="override host config selection")
    ap.add_argument("--mathlib", default="", help="override mathlib_root")
    ap.add_argument("--pure", action="store_true",
                    help="use PureTokenizer (stdlib) instead of the tokenizers backend")
    sub = ap.add_subparsers(dest="cmd", required=True)

    tr = sub.add_parser("train", help="retrain the layout-codec artifacts")
    tr.add_argument("--which", default=",".join(TRAINABLE))
    tr.add_argument("--scratch", default="", help="where the codec-encoded train text goes")
    tr.set_defaults(func=cmd_train)

    vf = sub.add_parser("verify", help="re-derive every §4 holdout figure")
    vf.add_argument("--holdout", action="store_true", help="accepted and implied; kept for the docs")
    vf.add_argument("--out", default="", help="output dir (default `tok-path holdout`)")
    vf.set_defaults(func=cmd_verify)

    rc = sub.add_parser("roundtrip-corpus", help="all statements and proofs, byte-exact")
    rc.add_argument("--records", default="", help="S2's records.jsonl")
    rc.add_argument("--limit", type=int, default=0, help="stop after N parsed blocks")
    rc.add_argument("--progress-every", type=int, default=0)
    rc.add_argument("--out", default="", help="output dir (default `tok-path roundtrip`)")
    rc.set_defaults(func=cmd_roundtrip_corpus)

    tp = sub.add_parser("tok-path", help="resolve a measurement dir (the Makefile uses this)")
    tp.add_argument("key", choices=sorted(MEASURE_DIRS))
    tp.add_argument("--file", default="", help="append a filename, e.g. measurements.json")
    tp.set_defaults(func=cmd_tok_path)

    apx = sub.add_parser("artifact-path", help="where an artifact lives (the Makefile asks)")
    apx.add_argument("key", choices=sorted(ARTIFACTS))
    apx.add_argument("--card", action="store_true")
    apx.set_defaults(func=cmd_artifact_path)

    args = ap.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
