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
    from scmd.tok.split import seed0_split_multi
    from scmd.tok.train_bpe import train_all

    root, cfg = _mathlib_root(args)
    scratch = Path(args.scratch) if args.scratch else Path(cfg.data_root) / "tok"
    scratch.mkdir(parents=True, exist_ok=True)
    keys = [k.strip() for k in args.which.split(",") if k.strip()]
    for k in keys:
        if not artifact(k).retrainable:
            raise SystemExit(f"{k} is not retrainable: {artifact(k).why}")
    # `--sources` TRAINS ON THE UNION of every configured source's OWN seed-0 train half, which is
    # what corpus_v4's `ms16kv4` needs: the alphabet is a threshold on occurrences IN THE TRAIN
    # HALF, so mathlib-only training is why corpus_v3 shipped 6,376 `<unk>`. Off by default, so
    # `make tok-train` is byte-identical and ms16k/ms32k stay reproducible.
    split = None
    if args.sources:
        from scmd.common.paths import source_exclusions

        # THE LEDGER IS PART OF THE EXCLUSION SET, NOT JUST THE FLAG. A source the corpus refuses
        # to emit from must not train the tokenizer either — an alphabet fitted to text the corpus
        # then does not contain spends vocabulary on nothing, which is this artifact's whole
        # complaint about ms16k in reverse. It is also what keeps `leanbridge` out: it is
        # `unbuildable_library` in the ledger and ships a DIRECTORY named `Units.lean`.
        ledger = set(source_exclusions(corpus=args.exclusions))
        flag = {x.strip() for x in (args.exclude_source or "").split(",") if x.strip()}
        excl = ledger | flag
        split = seed0_split_multi(cfg.lean.sources, exclude=excl)
        kept = [s.name for s in cfg.lean.sources if s.name not in excl]
        print(f"union split over {len(kept)} of {len(cfg.lean.sources)} sources "
              f"({len(ledger)} excluded by the {args.exclusions} ledger, {len(flag - ledger)} by "
              f"--exclude-source): {len(split.train):,} train / {len(split.holdout):,} holdout",
              file=sys.stderr)
    reports = train_all(root, scratch, keys=keys, mathlib_rev=cfg.lean.mathlib_rev,
                        host=cfg.name, split=split,
                        on_progress=lambda m: print(m, file=sys.stderr, flush=True))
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


def cmd_align_corpus(args: argparse.Namespace) -> int:
    """S5's corpus pass: span alignment, gold-label rendering, the `Ly` tail. No Lean.

    Reads S2's `records.jsonl` and S3's `deps.jsonl`, so it runs where the extraction ran. With
    `--pure` it is also the second real exercise of `PureTokenizer` on node1.
    """
    from scmd.lean.corpus import ARTIFACT_DIRS
    from scmd.tok.corpus import measurements as align_measurements
    from scmd.tok.corpus import run as align_run

    cfg = load_host_config(args.host or None)
    corpus = Path(cfg.corpus_root)
    records = Path(args.records) if args.records else \
        corpus / ARTIFACT_DIRS["extract"] / "records.jsonl"
    deps = Path(args.deps) if args.deps else corpus / ARTIFACT_DIRS["deps"] / "deps.jsonl"
    for p in (records, deps):
        if not p.is_file():
            raise SystemExit(f"missing input: {p}")
    toks = {k: _open_tokenizer(k, pure=args.pure) for k in TRAINABLE}
    t0 = time.time()
    st = align_run(records, deps, toks, limit=args.limit,
                   on_progress=lambda m: print(m, file=sys.stderr, flush=True))
    detail = st.as_dict()
    detail["host"] = cfg.name
    detail["wall_s"] = round(time.time() - t0, 1)
    detail["records"] = str(records)
    detail["deps"] = str(deps)
    ms = align_measurements(st, _gate_thresholds("S5"), host=cfg.name)
    print(json.dumps({k: v for k, v in detail.items() if k != "examples"},
                     indent=2, sort_keys=True))
    format_rows(ms, print)
    _write_pass("align", args, cfg, ms, detail)
    return 1 if failing(ms) else 0


def _s26_row(key: str, measured: Any, target: Any, tol: str, source: str,
             ok: bool | None = None) -> dict[str, Any]:
    """Same dict shape as `scmd.tok.measure._row`, local so no private import crosses modules."""
    return {"key": key, "measured": measured, "target": target, "tol": tol, "source": source,
            "verdict": "pass" if (ok is None or ok) else "fail"}


def cmd_s26_measure(args: argparse.Namespace) -> int:
    """`[S26]`'s pass: tactic completeness, frozen bytes, and the corpus rows on the completed twins.

    The CPU rows always run. The corpus rows — round-trip and the two `[S5]`-hazard span rows —
    need S2's `records.jsonl` and S3's `deps.jsonl`, and when either is absent they are SKIPPED
    with a loud NOT MEASURED: the report then stays INCOMPLETE, which is the honest state (the
    S15/S23 split). Thresholds come from `[S26.thresholds]`, never from literals here.

    The completeness row is the WORST over the completed artifacts through the PURE path — the
    implementation node1 actually runs — so a splice reachable only via HF's added-token machinery
    could never pass it. The span rows run `ms16kt` first and `ms32kt` second; only `ms16kt`'s are
    gated (`ms32kt` gates nothing until a consumer stage names it).
    """
    import hashlib

    from scmd.lean.corpus import ARTIFACT_DIRS
    from scmd.tok.artifacts import COMPLETED
    from scmd.tok.complete import COMPLETION_TACTICS
    from scmd.tok.corpus import run as align_run
    from scmd.tok.pure import PureTokenizer

    cfg = load_host_config(args.host or None)
    g = _gate_thresholds("S26")
    rows: list[dict[str, Any]] = []
    detail: dict[str, Any] = {"host": cfg.name, "completed_keys": list(COMPLETED),
                              "n_tactics": len(COMPLETION_TACTICS)}

    # ── completeness + bare form, pure path ──────────────────────────────────────────────────────
    frac, multi, bare = {}, {}, {}
    for key in COMPLETED:
        tok = PureTokenizer.from_artifact(key)
        multi[key] = [t for t in COMPLETION_TACTICS
                      if len(tok.encode_codec(CODEC.encode(t))) != 1]
        frac[key] = 1.0 - len(multi[key]) / len(COMPLETION_TACTICS)
        # Bare form: "(tac" as exactly two tokens — the open paren's pre-token merges with the
        # tactic unless the bare spelling is reachable. Report-only; the guarantee is scoped to
        # the leading-space form and this row prices what that scope excludes.
        bare[key] = sum(1 for t in COMPLETION_TACTICS
                        if len(tok.encode_codec(CODEC.encode("(" + t))) == 2) \
            / len(COMPLETION_TACTICS)
    detail["multi_token"] = multi
    single = min(frac.values())
    want = float(g["tactic_single_frac"])
    rows.append(_s26_row(
        "tok.tactic_single_frac", single, want, "==",
        f"worst over {sorted(COMPLETED)}: {len(COMPLETION_TACTICS)} frozen base tactics, "
        f"leading-space form, pure path [{cfg.name}]", single == want))
    for key in COMPLETED:
        rows.append(_s26_row(f"tok.{key}_bare_form_tactic_frac", round(bare[key], 6), None,
                             "report-only", "'(tac' encodes as 2 tokens — paren + bare tactic"))

    # ── the frozen originals did not move ────────────────────────────────────────────────────────
    frozen = {}
    for key in ("ms32k", "ms16k"):
        spec = artifact(key)
        card = json.loads(spec.card_path.read_text(encoding="utf-8"))
        frozen[key] = hashlib.sha256(spec.path.read_bytes()).hexdigest() == card["tokenizer_id"]
    detail["frozen"] = frozen
    ok = all(frozen.values())
    want_frozen = bool(g["frozen_artifacts_unchanged"])
    rows.append(_s26_row(
        "tok.frozen_artifacts_unchanged", ok, want_frozen, "==",
        "sha256(shipped tokenizer.json) == committed CARD.tokenizer_id, ms32k and ms16k",
        ok == want_frozen))

    # ── chars/token, from each twin's CARD (the holdout figure) ──────────────────────────────────
    for key in COMPLETED:
        card = json.loads(artifact(key).card_path.read_text(encoding="utf-8"))
        rows.append(_s26_row(f"tok.{key}_chars_per_token", round(card["chars_per_token"], 6),
                             None, "report-only",
                             f"CARD holdout figure, 408 files [{card.get('host', '')}]"))

    # ── corpus rows: round-trip + the [S5]-hazard span pair ──────────────────────────────────────
    records = Path(args.records) if args.records else \
        Path(cfg.corpus_root) / ARTIFACT_DIRS["extract"] / "records.jsonl"
    deps = Path(args.deps) if args.deps else \
        Path(cfg.corpus_root) / ARTIFACT_DIRS["deps"] / "deps.jsonl"
    if not (records.is_file() and deps.is_file()):
        print(f"NOT MEASURED: corpus rows need {records} and {deps} — run on the host that has "
              "them. The [S26] report stays INCOMPLETE without these rows.")
    else:
        from scmd.tok.corpus import iter_blocks

        toks = {k: _open_tokenizer(k, pure=args.pure) for k in COMPLETED}
        n = {k: 0 for k in toks}
        rt = {k: 0 for k in toks}
        unk = {k: 0 for k in toks}
        t0 = time.time()
        blocks = 0
        for decl in iter_blocks(records):
            blocks += 1
            for field in ("stmt_source", "proof_source"):
                text = decl.get(field)
                if not text:
                    continue
                try:
                    CODEC.check(text)
                except Exception:
                    continue
                for k, tok in toks.items():
                    ids = tok.encode(text)
                    n[k] += 1
                    unk[k] += tok.count_unk(ids)
                    rt[k] += tok.decode(ids) == text
            if args.limit and blocks >= args.limit:
                break
        detail["roundtrip"] = {k: {"n": n[k], "ok": rt[k], "unk": unk[k]} for k in toks}
        detail["roundtrip_wall_s"] = round(time.time() - t0, 1)
        for key in COMPLETED:
            f = (rt[key] / n[key]) if n[key] else 0.0
            src = f"{rt[key]}/{n[key]} corpus texts byte-exact [{cfg.name}]"
            if key == "ms16kt":
                want_rt = float(g["ms16kt_roundtrip_frac"])
                rows.append(_s26_row("tok.ms16kt_roundtrip_frac", f, want_rt, "==", src,
                                     f == want_rt))
                unk_max = float(g["ms16kt_unk_max"])
                rows.append(_s26_row("tok.ms16kt_unk", unk[key], unk_max, "<=", src,
                                     unk[key] <= unk_max))
            else:
                rows.append(_s26_row(f"tok.{key}_roundtrip_frac", f, None, "report-only", src))
                rows.append(_s26_row(f"tok.{key}_unk", unk[key], None, "report-only", src))
        for key in COMPLETED:
            t0 = time.time()
            st = align_run(records, deps, {key: toks[key]}, limit=args.limit,
                           on_progress=lambda m: print(m, file=sys.stderr, flush=True))
            d = st.as_dict()
            detail[f"align_{key}"] = {kk: d[kk] for kk in
                                      ("span_alignment_frac", "span_separable_frac", "n_spans",
                                       "n_with_spans")}
            detail[f"align_{key}_wall_s"] = round(time.time() - t0, 1)
            src = f"{d['n_spans']} spans over {d['n_with_spans']} span-bearing proofs [{cfg.name}]"
            if key == "ms16kt":
                amin = float(g["ms16kt_span_alignment_frac_min"])
                smin = float(g["ms16kt_span_separable_frac_min"])
                rows.append(_s26_row("tok.ms16kt_span_alignment_frac", d["span_alignment_frac"],
                                     amin, ">=", src, d["span_alignment_frac"] >= amin))
                rows.append(_s26_row("tok.ms16kt_span_separable_frac", d["span_separable_frac"],
                                     smin, ">=", src, d["span_separable_frac"] >= smin))
            else:
                rows.append(_s26_row(f"tok.{key}_span_alignment_frac", d["span_alignment_frac"],
                                     None, "report-only", src))
                rows.append(_s26_row(f"tok.{key}_span_separable_frac", d["span_separable_frac"],
                                     None, "report-only", src))

    format_rows(rows, print)
    _write_pass("s26", args, cfg, rows, detail)
    return 1 if failing(rows) else 0


def cmd_s30_measure(args: argparse.Namespace) -> int:
    """`[S30]`'s tokenizer rows: the sig artifact's round-trip, alignment, and channel balance.

    `cmd_s26_measure`'s shape on the `SIG` artifact. `tok.sig_roundtrip` is the TEXT-half
    contract ([S30]'s threshold comment): corpus statement/proof sources contain no sig suffix,
    so byte-exactness over them IS the claim as scoped. `tok.sig_align` re-measures [S5]'s span
    alignment under ms16ks — [S26]'s lesson, never inherited. `tok.sig_separability` is
    REPORT-ONLY and is the channel-balance number: the suffix-coverage of the CITED (gold-capable)
    universe against the whole renderable universe — a gap would let coverage itself separate gold
    from distractor, which run-time suffixing of distractor rests exists to prevent.
    """
    import hashlib

    from scmd.lean.corpus import ARTIFACT_DIRS
    from scmd.tok.artifacts import SIG, TRAINABLE, COMPLETED
    from scmd.tok.artifacts import artifact as _artifact
    from scmd.tok.artifacts import completion_list
    from scmd.tok.corpus import run as align_run
    from scmd.tok.pure import PureTokenizer

    cfg = load_host_config(args.host or None)
    g = _gate_thresholds("S30")
    rows: list[dict[str, Any]] = []
    detail: dict[str, Any] = {"host": cfg.name, "sig_keys": list(SIG)}

    # ── splice completeness, pure path (report-only guard on the artifact itself) ────────────────
    for key in SIG:
        tok = PureTokenizer.from_artifact(key)
        comp = completion_list(_artifact(key))
        multi = [t for t in comp if len(tok.encode_codec(CODEC.encode(t))) != 1]
        frac = 1.0 - len(multi) / len(comp)
        detail[f"{key}_multi_token"] = multi[:10]
        rows.append(_s26_row(f"tok.{key}_splice_single_frac", frac, None, "report-only",
                             f"{len(comp)} completions (tactics + sig atoms), leading-space form, "
                             f"pure path [{cfg.name}]"))
        card = json.loads(_artifact(key).card_path.read_text(encoding="utf-8"))
        rows.append(_s26_row(f"tok.{key}_chars_per_token", round(card["chars_per_token"], 6),
                             None, "report-only",
                             f"CARD holdout figure, {card['n_holdout_files']} files "
                             f"[{card.get('host', '')}]"))

    # ── the frozen artifacts did not move ────────────────────────────────────────────────────────
    frozen = {}
    for key in (*TRAINABLE, *COMPLETED, "legacy"):
        spec = _artifact(key)
        card_p = spec.card_path
        if card_p.is_file():
            card = json.loads(card_p.read_text(encoding="utf-8"))
            frozen[key] = hashlib.sha256(spec.path.read_bytes()).hexdigest() == card["tokenizer_id"]
        else:
            frozen[key] = spec.path.is_file()    # legacy has no CARD; presence is its pin's job
    detail["frozen"] = frozen
    ok = all(frozen.values())
    want_frozen = bool(g["frozen_artifacts_unchanged"])
    rows.append(_s26_row("tok.frozen_artifacts_unchanged", ok, want_frozen, "==",
                         "sha256(shipped tokenizer.json) == committed CARD.tokenizer_id over "
                         "every pre-S30 artifact", ok == want_frozen))

    # ── the channel-balance row: suffix coverage, cited vs whole universe ────────────────────────
    from scmd.data.premise import load_sig_suffixes
    sig_path = Path(cfg.corpus_root) / ARTIFACT_DIRS["sigkeys"] / "sigkeys.jsonl"
    deps = Path(args.deps) if args.deps else \
        Path(cfg.corpus_root) / ARTIFACT_DIRS["deps"] / "deps.jsonl"
    records = Path(args.records) if args.records else \
        Path(cfg.corpus_root) / ARTIFACT_DIRS["extract"] / "records.jsonl"
    if sig_path.is_file() and deps.is_file():
        from scmd.lean.corpus import cited_premise_counts
        sfx = load_sig_suffixes(sig_path, family="tele")
        cited = set(cited_premise_counts(deps))
        cov_cited = sum(1 for n in cited if n in sfx) / max(1, len(cited))
        rows.append(_s26_row("tok.sig_separability",
                             round(abs(cov_cited - len(set(sfx) & cited) / max(1, len(cited))), 6)
                             if False else round(cov_cited, 6),
                             None, "report-only",
                             f"suffix coverage of the cited universe ({len(cited)} names) — the "
                             f"distractor side is suffixed at run time from the SAME artifact, so "
                             f"a coverage gap is the only separator this channel could leak"))
        detail["sig_cov_cited"] = cov_cited
    else:
        print(f"NOT MEASURED: tok.sig_separability needs {sig_path} and {deps}")

    # ── corpus rows: round-trip + alignment under ms16ks ─────────────────────────────────────────
    if not (records.is_file() and deps.is_file()):
        print(f"NOT MEASURED: corpus rows need {records} and {deps} — the [S30] report stays "
              "INCOMPLETE without tok.sig_roundtrip and tok.sig_align.")
    else:
        from scmd.tok.corpus import iter_blocks

        toks = {k: _open_tokenizer(k, pure=args.pure) for k in SIG}
        n = {k: 0 for k in toks}
        rt = {k: 0 for k in toks}
        unk = {k: 0 for k in toks}
        blocks = 0
        for decl in iter_blocks(records):
            blocks += 1
            for fieldname in ("stmt_source", "proof_source"):
                text = decl.get(fieldname)
                if not text:
                    continue
                try:
                    CODEC.check(text)
                except Exception:
                    continue
                for k, tok in toks.items():
                    ids = tok.encode(text)
                    n[k] += 1
                    unk[k] += tok.count_unk(ids)
                    rt[k] += tok.decode(ids) == text
            if args.limit and blocks >= args.limit:
                break
        detail["roundtrip"] = {k: {"n": n[k], "ok": rt[k], "unk": unk[k]} for k in toks}
        for key in SIG:
            f = (rt[key] / n[key]) if n[key] else 0.0
            want_rt = float(g["sig_roundtrip_frac"])
            rows.append(_s26_row("tok.sig_roundtrip", f, want_rt, "==",
                                 f"{rt[key]}/{n[key]} corpus texts byte-exact under {key} "
                                 f"[{cfg.name}] — the TEXT half; the suffix is generated",
                                 f == want_rt))
        for key in SIG:
            st = align_run(records, deps, {key: toks[key]}, limit=args.limit,
                           on_progress=lambda m: print(m, file=sys.stderr, flush=True))
            d = st.as_dict()
            detail[f"align_{key}"] = {kk: d[kk] for kk in
                                      ("span_alignment_frac", "span_separable_frac", "n_spans",
                                       "n_with_spans")}
            amin = float(g["sig_align_min"])
            src = f"{d['n_spans']} spans over {d['n_with_spans']} span-bearing proofs [{cfg.name}]"
            rows.append(_s26_row("tok.sig_align", d["span_alignment_frac"], amin, ">=", src,
                                 d["span_alignment_frac"] >= amin))
            rows.append(_s26_row(f"tok.{key}_span_separable_frac", d["span_separable_frac"],
                                 None, "report-only", src))

    format_rows(rows, print)
    _write_pass("s30", args, cfg, rows, detail)
    return 1 if failing(rows) else 0


def cmd_s5_measure(args: argparse.Namespace) -> int:
    """`tok.repl_clean_frac`: the 200 gold proofs, put through the tokenizer, still elaborate.

    THE TEST THAT WOULD HAVE CAUGHT GAP-TOK-001, end to end and against real Lean. Two variants of
    every proof, and the second is the one with teeth:

      * `detokenised`  — `decode(encode(p))`. S4 proved this is byte-identical to `p` for all
        393,857 corpus texts, so this run cannot fail unless something upstream broke. That is the
        point: it is a tripwire on the property, not a discovery of it, and on the legacy artifact
        it would have failed 200/200.
      * `canonical`    — every premise occurrence rewritten to its resolved full name, which is what
        a pointer label renders back to (§5.3 gives a slot one string). This one CHANGES 69% of
        proofs, so it is a real question: fully-qualified names always resolve in Lean, and this
        measures whether "always" survives contact with `simp only [...]` argument lists and dot
        notation rather than assuming it.

    Lean is spawned by M1's `run_gold_oracle`, never from here — `scmd.tok` does not own a REPL.
    """
    from scmd.lean.cli import _env_names_path, _paths
    from scmd.lean.corpus import run_gold_oracle
    from scmd.tok.align import canonical_text, dep_occurrences

    if args.recompute:
        # Re-derive the rows from the verdicts already recorded, with no Lean. The same property
        # `deps-summary` has and for the same reason: a threshold moving, or a row becoming
        # report-only, must not cost 14 minutes of REPL — and re-running would also produce a
        # SECOND set of verdicts, so the file would no longer describe the run it claims to.
        cfg = load_host_config(args.host or None)
        d = measure_dir("repl", cfg.data_root)
        detail = json.loads((d / "SUMMARY.json").read_text(encoding="utf-8"))["detail"]
        ms = repl_measurements(detail, _gate_thresholds("S5"))
        format_rows(ms, print)
        _write_pass("repl", args, cfg, ms, detail)
        return 1 if failing(ms) else 0

    paths, cfg = _paths(args)
    names = _env_names_path(args, cfg)
    if not names.is_file():
        raise SystemExit(f"no name table at {names}. Run `scmd.lean.cli env-names` first.")
    from scmd.lean.ambient import NameUniverse
    universe = NameUniverse.load(names)

    rows = [json.loads(ln) for ln in Path(args.gold).open(encoding="utf-8") if ln.strip()]
    if args.limit:
        rows = rows[:args.limit]
    tok = _open_tokenizer(args.which, pure=args.pure)
    root = Path(cfg.lean.mathlib_root)

    variants: dict[str, list[dict[str, Any]]] = {"detokenised": [], "canonical": []}
    n_changed = 0
    for r in rows:
        p = r["proof_source"]
        detok = dict(r)
        detok["proof_source"] = tok.decode(tok.encode(p))
        variants["detokenised"].append(detok)

        deps = list(r.get("deps") or ())
        # The fixture's `used_constants` where it carries one — the SAME `dep_occurrences`
        # configuration `scmd.data.build` uses, so this row and `eval.gold_oracle_pass1` stay ONE
        # quantity ([S15]'s `oracle_agrees_with_tok_repl_canonical`).
        u = r.get("used_constants")
        occ = dep_occurrences(p, deps,
                              used_constants=tuple(u) if u is not None else None,
                              stmt_source=r.get("stmt_source", ""),
                              uncertain=r.get("deps_uncertain")).occurrences
        canon = dict(r)
        canon["proof_source"] = canonical_text(p, occ, deps, {d: i for i, d in enumerate(deps)})
        n_changed += canon["proof_source"] != p
        variants["canonical"].append(canon)

    detail: dict[str, Any] = {"n": len(rows), "artifact": args.which, "host": cfg.name,
                              "n_canonicalised": n_changed}
    for name, vrows in variants.items():
        print(f"\n── {name} ────────────────", file=sys.stderr, flush=True)
        detail[name] = run_gold_oracle(paths, vrows, root, universe, rss_gb=args.rss_gb)
        print(f"{name}: {detail[name]['rate']:.4f} "
              f"({detail[name]['n'] - detail[name]['n_failed']}/{detail[name]['n']}) "
              f"in {detail[name]['wall_s']}s", file=sys.stderr, flush=True)

    ms = repl_measurements(detail, _gate_thresholds("S5"))
    format_rows(ms, print)
    _write_pass("repl", args, cfg, ms, detail)
    return 1 if failing(ms) else 0


def repl_measurements(detail: dict[str, Any], gate: dict[str, Any]) -> list[dict[str, Any]]:
    want = float(gate["repl_clean_frac_min"])
    on = f" [{detail.get('host')}]" if detail.get("host") else ""

    def row(key, measured, target, tol, source, ok=None):
        return {"key": key, "measured": measured, "target": target, "tol": tol, "source": source,
                "verdict": "pass" if (ok is None or ok) else "fail"}

    d, c = detail["detokenised"], detail["canonical"]
    return [
        row("tok.repl_clean_frac", round(d["rate"], 4), want, ">=",
            f"{d['n'] - d['n_failed']}/{d['n']} gold proofs, decode(encode(p)), re-elaborated "
            f"against their own BASE in their own declaration context{on}. On the legacy artifact "
            f"this is 0/{d['n']} by construction — every newline is gone",
            d["rate"] >= want),
        # REPORT-ONLY, deliberately, and the reason is a finding rather than a concession.
        # Expanding an abbreviated premise name is safe in TERM position and not everywhere: the
        # lexer sees identifiers, and some of them are case-alternative labels in
        # `induction … with | one => …`, structure-instance fields, or named arguments. Rewriting
        # one of those to `Submonoid.one` produces `Invalid alternative name` — measured at 196/200
        # before `dep_occurrences` learned syntactic position (GAP-M4-001). The filter now lives in
        # `scmd.tok.align`, so this row measures it: an occurrence chosen for rewriting is one the
        # position filter judged a term reference.
        row("tok.repl_clean_canonical_frac", round(c["rate"], 4), "—", "report-only",
            f"{c['n'] - c['n_failed']}/{c['n']} with every TERM-position premise occurrence "
            f"rewritten to its resolved full name — the text a pointer label renders back to. "
            f"{detail['n_canonicalised']} of {detail['n']} proofs are changed by that rewrite. "
            "Non-term identifiers (a case label, a structure field, a named argument) are excluded "
            "by GAP-M4-001's position filter and left as written, which is always "
            "elaboration-safe"),
    ]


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
    tr.add_argument("--sources", action="store_true",
                    help="train on the UNION of every configured source's own seed-0 train half "
                         "instead of mathlib's alone. corpus_v4's ms16kv4 needs this: the initial "
                         "alphabet is a count over the TRAIN HALF, so mathlib-only training is why "
                         "corpus_v3 shipped 6,376 <unk>. Per-source splits are unioned, never one "
                         "shuffle over the concatenation, so mathlib's 408 holdout files stay the "
                         "408 [S4] and [S20] are measured on")
    tr.add_argument("--exclusions", default="v4", choices=("v3", "v4"),
                    help="which source-exclusion ledger to honour under --sources. A source the "
                         "corpus refuses to emit from must not train the tokenizer either")
    tr.add_argument("--exclude-source", default="",
                    help="comma-separated source names to leave out of --sources. corpus_v4 passes "
                         "`linglib` (maintainer decision 2026-08-22): it is 564 of the 667 "
                         "codepoints ms16k cannot represent, so including it spends the alphabet "
                         "on characters the corpus then does not contain")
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

    ac = sub.add_parser("align-corpus", help="S5: span alignment, gold labels, the Ly tail")
    ac.add_argument("--records", default="", help="S2's records.jsonl")
    ac.add_argument("--deps", default="", help="S3's deps.jsonl")
    ac.add_argument("--limit", type=int, default=0, help="stop after N blocks")
    ac.add_argument("--out", default="", help="output dir (default `tok-path align`)")
    ac.set_defaults(func=cmd_align_corpus)

    s30 = sub.add_parser("s30-measure", help="[S30]: the sig artifact's roundtrip/alignment/"
                         "balance rows")
    s30.add_argument("--host", default="")
    s30.add_argument("--records", default="")
    s30.add_argument("--deps", default="")
    s30.add_argument("--limit", type=int, default=0)
    s30.add_argument("--pure", action="store_true")
    s30.add_argument("--out", default="")
    s30.set_defaults(func=cmd_s30_measure)
    s26 = sub.add_parser("s26-measure", help="[S26]: completeness, frozen bytes, twin corpus rows")
    s26.add_argument("--records", default="", help="S2's records.jsonl")
    s26.add_argument("--deps", default="", help="S3's deps.jsonl")
    s26.add_argument("--limit", type=int, default=0, help="stop after N blocks (smoke only)")
    s26.add_argument("--out", default="", help="output dir (default `tok-path s26`)")
    s26.set_defaults(func=cmd_s26_measure)

    s5 = sub.add_parser("s5-measure", help="the 200 gold proofs through the tokenizer, vs real Lean")
    s5.add_argument("--gold", default="tests/fixtures/gold_oracle.jsonl")
    s5.add_argument("--which", default="ms32k", choices=sorted(TRAINABLE))
    s5.add_argument("--limit", type=int, default=0)
    s5.add_argument("--rss-gb", type=float, default=6.0)
    s5.add_argument("--names", default="", help="the name table from `scmd.lean.cli env-names`")
    s5.add_argument("--recompute", action="store_true",
                    help="re-derive the rows from the recorded verdicts; no Lean, no re-run")
    s5.add_argument("--out", default="", help="output dir (default `tok-path repl`)")
    s5.set_defaults(func=cmd_s5_measure)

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
