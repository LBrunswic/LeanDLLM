"""§4's measurement rows. Stdlib only, so node1 can produce them from `PureTokenizer`.

Every threshold is read from `config/gates.toml` and passed in — never written as a literal here.
That is the anti-p-hacking rule the project runs on: moving a number requires a commit that says
why, and a number that lives in two places can be moved in one of them.

THE ROW THAT MATTERS MOST IS THE ONE THAT MUST BE ZERO
──────────────────────────────────────────────────────
`tok.legacy_roundtrip` asserts the legacy artifact round-trips **0** of 408 holdout files. It is a
negative test, and it is the only mechanical record of GAP-TOK-001 that survives the fix. Without
it the gap becomes a paragraph in a report, and a paragraph does not fail when someone points a
config at `legacy` because it happens to compress better.
"""

from __future__ import annotations

from typing import Any, Callable

#: What a row's `source` says when the figure is descriptive rather than gated.
REPORT_ONLY = "report-only"


def _row(key: str, measured: Any, target: Any, tol: str, source: str,
         ok: bool | None = None) -> dict[str, Any]:
    return {"key": key, "measured": measured, "target": target, "tol": tol, "source": source,
            "verdict": "pass" if (ok is None or ok) else "fail"}


def _near(measured: float, target: float, tol: float) -> bool:
    return abs(measured - target) <= tol


def holdout_measurements(detail: dict[str, Any], gate: dict[str, Any]) -> list[dict[str, Any]]:
    """The 408-file holdout: compression, decodability, and the legacy artifact's failure.

    `detail` is what `scmd.tok.cli verify` collects — one block per artifact with `chars`, `tokens`,
    `chars_per_token`, `roundtrip_files` and `unk`.
    """
    ltol = float(gate["legacy_tol"])
    ntol = float(gate["new_tol"])
    n = int(detail["split"]["n_holdout"])
    hold = f"{n}-file seed-0 holdout, chars counted on RAW source"
    ms: list[dict[str, Any]] = [
        _row("tok.legacy_chars_per_token", round(detail["legacy"]["chars_per_token"], 4),
             gate["legacy_chars_per_token"], f"+/-{ltol}",
             f"{hold}; §4's published 4.809, from the vendored read-only artifact",
             _near(detail["legacy"]["chars_per_token"], float(gate["legacy_chars_per_token"]),
                   ltol)),
        _row("tok.legacy_roundtrip", detail["legacy"]["roundtrip_files"], 0, "== 0",
             "GAP-TOK-001, as a measurement: WhitespaceSplit + decoder:null recovers NO file. The "
             "compression above is real and the text is unrecoverable — both are true, and the "
             "second is why this artifact is never trained on",
             detail["legacy"]["roundtrip_files"] == 0),
    ]
    for key, target in (("ms32k", "ms32k_chars_per_token"), ("ms16k", "ms16k_chars_per_token")):
        d = detail[key]
        ms += [
            _row(f"tok.{key}_chars_per_token", round(d["chars_per_token"], 4), gate[target],
                 f"+/-{ntol}", f"{hold}; layout codec + Metaspace, {d['vocab_size']} vocab",
                 _near(d["chars_per_token"], float(gate[target]), ntol)),
            _row(f"tok.holdout_roundtrip_{key}", d["roundtrip_files"], n, "exact",
                 "decode(encode(file)) is the file, byte for byte", d["roundtrip_files"] == n),
            _row(f"tok.unk_{key}", d["unk"], int(gate["unk_rate_max"]), "<=",
                 "the 456-codepoint alphabet plus merges covers the holdout with no <unk>",
                 d["unk"] <= int(gate["unk_rate_max"])),
            _row(f"tok.vocab_{key}", d["vocab_size"], d["vocab_size"], "exact",
                 "asserted structurally by check_vocab_layout: specials at 0..7, no <ptr:*>, "
                 "contiguous ids"),
        ]
    total = detail.get("initial_alphabet")
    if total is not None:
        ms.append(_row("tok.initial_alphabet", total - 2, int(gate["initial_alphabet"]), "exact",
                       f"codepoints occurring >= 20x in the 7,761-file TRAIN half. The trainer was "
                       f"given {total}: these plus `↵` and `▁`, which are not corpus characters "
                       f"(0 occurrences in all 8,169 files) and so are not part of §4's count",
                       total - 2 == int(gate["initial_alphabet"])))
    ms.append(_row("tok.compression_cost_pct",
                   round(100 * (1 - detail["ms32k"]["chars_per_token"]
                                / detail["legacy"]["chars_per_token"]), 2),
                   "—", REPORT_ONLY,
                   "what decodability costs at 32k. §4's headline against cl100k's 2.86 falls from "
                   "+68% to +48%, and a proof that cannot be compiled is worth neither"))
    return ms


def corpus_roundtrip_measurements(detail: dict[str, Any],
                                  gate: dict[str, Any]) -> list[dict[str, Any]]:
    """The population criterion: all 182,250 statements and proofs, byte-exact, `<unk>` rate 0."""
    want = float(gate["roundtrip_frac"])
    # Named in every row this pass contributes. It ran where `records.jsonl` is — a different host
    # from the one that emits the report — and a measurement whose host is only in a sibling file is
    # a measurement whose provenance a report reader does not have.
    on = f" [{detail['host']}]" if detail.get("host") else ""
    ms: list[dict[str, Any]] = []
    for key in ("ms32k", "ms16k"):
        d = detail[key]
        ms += [
            _row(f"tok.roundtrip_frac_{key}", round(d["frac"], 6), want, ">=",
                 f"{d['n']} statements and proofs from S2's records.jsonl{on}; "
                 f"{d['n'] - d['roundtrip']} failure(s)",
                 d["frac"] >= want),
            _row(f"tok.corpus_unk_{key}", d["unk"], int(gate["unk_rate_max"]), "<=",
                 "an <unk> in a proof is a character the model can never emit",
                 d["unk"] <= int(gate["unk_rate_max"])),
        ]
    #: The key `[S4].required_measurements` pre-registers. It is the WORSE of the two artifacts, so
    #: a regression in either one moves it — an average would let 16k hide behind 32k.
    worst = min(detail[k]["frac"] for k in ("ms32k", "ms16k"))
    ms.insert(0, _row("tok.roundtrip_frac", round(worst, 6), want, ">=",
                      "the lower of ms32k and ms16k over all statements and proofs; a mean would "
                      "let one artifact hide behind the other", worst >= want))
    ms.append(_row("tok.uncodable_texts", detail.get("skipped_uncodable", 0), 0, "== 0",
                   "texts the codec refuses — a marker character or unsupported whitespace. Any "
                   "at all would mean part of the corpus cannot be represented exactly",
                   int(detail.get("skipped_uncodable", 0)) == 0))
    for key in ("ms32k", "ms16k"):
        d = detail[key]
        if d.get("tokens") and d.get("tokens_with_leading_space"):
            pct = 100 * (d["tokens"] - d["tokens_with_leading_space"]) / d["tokens"]
            ms.append(_row(f"tok.lead_invariance_pct_{key}", round(pct, 3), 0.0, "== 0",
                           "a fragment costs the same whether or not a space precedes it — the "
                           "property `LayoutCodec.LEAD` buys. Without it every statement and proof "
                           "paid the unmerged bare form of its first word: 5.767% at 32k, measured "
                           "on the pre-lead artifact, and 2.74% realised after retraining",
                           abs(pct) < 1e-9))
    blocks = detail.get("parsed_blocks")
    if blocks is not None:
        floor = int(gate.get("parsed_blocks_min", 0))
        ms.append(_row("tok.parsed_blocks_seen", blocks, floor or "—",
                       ">=" if floor else REPORT_ONLY,
                       f"the population, re-counted{on} rather than assumed: theorems with BOTH "
                       "halves recovered, which is S2's `corpus.parsed_blocks_v2` and §3.2's "
                       "182,250. Two texts per block, so the round-trip denominators are 2x this",
                       blocks >= floor if floor else None))
    return ms


def merged(*groups: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Concatenate row groups, refusing a duplicated key rather than letting one shadow the other."""
    out: list[dict[str, Any]] = []
    seen: dict[str, dict[str, Any]] = {}
    for g in groups:
        for row in g:
            if row["key"] in seen:
                raise ValueError(f"duplicate measurement key {row['key']!r}")
            seen[row["key"]] = row
            out.append(row)
    return out


def verdict_counts(ms: list[dict[str, Any]]) -> dict[str, int]:
    out: dict[str, int] = {}
    for m in ms:
        out[m["verdict"]] = out.get(m["verdict"], 0) + 1
    return out


def failing(ms: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [m for m in ms if m["verdict"] == "fail"]


#: Convenience for the CLI's stdout, kept here so both commands print the same shape.
def format_rows(ms: list[dict[str, Any]], write: Callable[[str], None]) -> None:
    for m in ms:
        write(f"  {m['verdict'].upper():4s} {m['key']:32s} {m['measured']!s:>12s} "
              f"{m['tol']} {m['target']}")
