#!/usr/bin/env python3
"""`[S20]`'s four rows: the multi-source refactor landed INERT, measured rather than argued.

WHY A MEASUREMENT AND NOT A REVIEW
──────────────────────────────────
S20 turned a scalar `mathlib_root` into an ordered list of `CorpusSource`, a premise-module prefix
string into a per-source set, and a single-revision `corpus_id` into one keyed on `(name, rev)`
pairs. Every one of those is a change to something a committed report depends on, and the claim
being made is that with a ONE-SOURCE list none of it moved.

`[S20]`'s stop clause is explicit that the claim has to be measured: *"a refactor whose correctness
is argued rather than measured is a refactor that moved something."* That is the discipline the
adopted stack paid for at S9, where the ported throughput pass returned 341.906 against a pin of
341.916 with the flags OFF — so the port provably changed nothing before anything turned it on.

WHAT EACH ROW CATCHES
─────────────────────
  * `corpus.legacy_ids_stable` — the one that matters. `6776fcb5c8fd4521` and `9831f3a0501bc66a`
    are content hashes of corpus_v1 and corpus_v2, and every report in `reports/` plus R4's two
    completed arms is keyed to them. `corpus_id` now takes a `sources` argument; the encoding omits
    the key entirely for `[("mathlib", mathlib_rev)]`, which is what keeps them still. Re-derived
    from `LEGACY_CORPORA` through the LIVE function, both with and without the argument, because
    "the default path is unchanged" and "the one-source path is equivalent to the default" are two
    different claims and only the second is new.
  * `corpus.v2_reverify_exit` — `tools/scoreboard.py verify` re-derives all nineteen committed
    reports from the artifacts on disk. Exit 0 is the whole-repo statement that nothing moved.
  * `sources.configured_count` / `sources.premise_prefix_count` — the refactor's own shape on this
    host. One and one today: the host TOMLs carry no `[[lean.sources]]`, so `_parse_sources`
    SYNTHESISES the mathlib source from the scalars, which is the code path that makes every
    existing config keep working. A count of 1 here is the inert state, not a missing feature.

`premise_prefix_is_a_set` is asserted in the unit tier rather than here — it is a property of the
types, and a measurement pass is the wrong instrument for "no scalar survives beside the set".
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO))


def measure(cfg_host: str | None, *, run_verify: bool) -> list[dict[str, Any]]:
    from scmd.common.paths import load_host_config
    from scmd.common.ids import corpus_id
    from scmd.common.schemas import AMBIENT_VERSION
    from scmd.data.build import LEGACY_CORPORA
    from scmd.lean.ambient import AMBIENT_V1
    from scmd.tok.artifacts import artifact_path

    cfg = load_host_config(cfg_host)
    srcs = cfg.lean.sources
    prefixes = cfg.lean.premise_prefixes

    def row(key, measured, target, tol, source, ok=None):
        return {"key": key, "measured": measured, "target": target, "tol": tol, "source": source,
                "verdict": "pass" if (ok is None or ok) else "fail"}

    # ── legacy ids, re-derived through the live function, two ways ───────────────────────────────
    from scmd.common.ids import tokenizer_id
    stable: dict[str, dict[str, str]] = {}
    for want, spec in LEGACY_CORPORA.items():
        common = dict(mathlib_rev=spec["mathlib_rev"], repl_commit=spec["repl_commit"],
                      ambient_version=spec["ambient_version"],
                      tokenizer_id_=tokenizer_id(artifact_path(spec["tokenizer_key"])),
                      build_config=spec["build_config"])
        stable[want] = {
            "no_sources": corpus_id(**common)[:16],
            "one_source": corpus_id(**common, sources=[("mathlib", spec["mathlib_rev"])])[:16],
        }
    ids_ok = all(v["no_sources"] == want and v["one_source"] == want for want, v in stable.items())

    # A second source MUST move the id — the other half of the claim, and the half that would make
    # the encoding a bug rather than a compatibility shim if it did not hold.
    probe = next(iter(LEGACY_CORPORA.items()))
    two = corpus_id(mathlib_rev=probe[1]["mathlib_rev"], repl_commit=probe[1]["repl_commit"],
                    ambient_version=probe[1]["ambient_version"],
                    tokenizer_id_=tokenizer_id(artifact_path(probe[1]["tokenizer_key"])),
                    build_config=probe[1]["build_config"],
                    sources=[("mathlib", probe[1]["mathlib_rev"]), ("batteries", "9647daaa8c")])[:16]
    widens = two != probe[0]

    verify_exit = -1
    if run_verify:
        verify_exit = subprocess.run([sys.executable, str(REPO / "tools" / "scoreboard.py"),
                                      "verify", str(REPO / "reports")],
                                     capture_output=True, text=True, cwd=REPO).returncode

    detail = "; ".join(f"{k} -> {v['no_sources']}/{v['one_source']}" for k, v in stable.items())
    return [
        row("sources.configured_count", len(srcs), 1, ">=",
            f"`[[lean.sources]]` entries resolved for host `{cfg.name}`: "
            + ", ".join(f"{s.name}@{s.rev[:9]}" for s in srcs)
            + ". ONE is the inert state and not a missing feature: neither host TOML carries the "
            "array, so `_parse_sources` synthesises the mathlib source from the `mathlib_root` / "
            "`mathlib_rev` scalars — the path that keeps every existing config working unchanged",
            len(srcs) >= 1),
        row("sources.premise_prefix_count", len(prefixes), 1, ">=",
            f"distinct premise-module prefixes over all sources: {list(prefixes)}. This is the "
            "corpus_v3 hazard's own counter — an undeclared library's declarations become part of "
            "the ambient theory `A`, free and never occupying one of K=64 BASE slots, with no error "
            "and no log line. It is a union over sources, order-preserving, and `AMBIENT_V1` keeps "
            f"its digest {AMBIENT_V1.digest} because the wire format stayed singular and "
            "comma-joined while the type became a tuple",
            len(prefixes) >= 1),
        row("corpus.legacy_ids_stable", bool(ids_ok), True, "==",
            f"corpus_v1 and corpus_v2 ids re-derived through the LIVE `corpus_id`, with no "
            f"`sources` argument and with the explicit one-source list — two different claims, and "
            f"only the second is new. {detail}. A second source moves the id to {two} "
            f"({'as required' if widens else 'IT DID NOT, WHICH IS THE BUG'}), because a corpus "
            "drawn from a different set of libraries is a different task and not a bigger one. "
            f"Ambient version still {AMBIENT_VERSION}",
            ids_ok and widens),
        row("corpus.v2_reverify_exit", verify_exit, 0, "==",
            "`tools/scoreboard.py verify reports` — all nineteen committed reports re-derived from "
            "the artifacts on disk, with the one expected S7b stale-gate warning. This is the "
            "whole-repo form of the inert claim: not that the new code is careful, but that every "
            "figure the project has published still comes out of it unchanged"
            + ("" if run_verify else ". NOT RUN — pass --verify"),
            verify_exit == 0),
    ]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", default=None, help="config host name (default: this machine)")
    ap.add_argument("--out", type=Path, help="write the measurement rows here")
    ap.add_argument("--no-verify", action="store_true",
                    help="skip the scoreboard re-derivation (it re-reads every report)")
    args = ap.parse_args()

    ms = measure(args.host, run_verify=not args.no_verify)
    for m in ms:
        print(f"{m['verdict']:5s} {m['key']:34s} {str(m['measured']):>10s}  "
              f"{m['tol']} {m['target']}")
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(ms, indent=1) + "\n", encoding="utf-8")
        print(f"wrote {args.out}")
    return 1 if any(m["verdict"] == "fail" for m in ms) else 0


if __name__ == "__main__":
    raise SystemExit(main())
