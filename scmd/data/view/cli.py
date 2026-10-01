"""`python -m scmd.data.view.cli build --spec <view.toml> --database <release> --out <dir>`

One view, end to end:
1. the shard and its universe sidecar (`build_view`);
2. the splits named by the view spec's `[splits] spec`, assigned and written beside the shard;
3. the audit, which re-derives the view from its database, and the surface probes.
Each artifact sits beside the shard (`view_audit.json`, `surface_probes.json`). `s43d-gate
--view-audit/--surface-probes` reads them.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
import tomllib
from pathlib import Path


def cmd_build(args: argparse.Namespace) -> int:
    from scmd.common.ids import tokenizer_id
    from scmd.data.view import splits as S
    from scmd.data.view.audit import audit_splits, audit_view
    from scmd.data.view.build import build_view
    from scmd.data.view.source import ScmdbTextLayer
    from scmd.data.view.spec import ViewSpec
    from scmd.tok.artifacts import artifact_path
    from scmd.tok.pure import PureTokenizer

    repo = Path(__file__).resolve().parents[3]
    spec = ViewSpec.load(args.spec)
    split_path = repo / spec.split_spec if spec.split_spec else None
    split_raw = tomllib.loads(split_path.read_text(encoding="utf-8")) if split_path else {}
    split_sha = hashlib.sha256(split_path.read_bytes()).hexdigest() if split_path else ""
    drop = tuple((split_raw.get("filters") or {}).get("drop_module_prefixes", ()))
    layer = ScmdbTextLayer(args.database, expect_database_id=spec.database_id)
    tok = PureTokenizer.from_artifact(spec.tokenizer)
    out = Path(args.out)
    man, stats = build_view(layer, spec, tok, out, vocab_size=tok.vocab_size,
                            tokenizer_id=tokenizer_id(artifact_path(spec.tokenizer)),
                            split_spec_sha=split_sha, drop_module_prefixes=drop)
    print(json.dumps({"view_id": man.extra["view"]["view_id"], "stats": stats.as_dict()})[:2000])
    if split_raw:
        sp = split_raw["splits"]
        doc = S.assign(S.split_rows(out, layer), seed=int(sp["seed"]),
                       frac_file=float(split_raw["file"]["frac"]),
                       frac_novel=float(split_raw["novel_premises"]["frac"]),
                       frozen_names=S.frozen_names(repo / split_raw["frozen"]["populations"],
                                                   exclude=tuple(split_raw["frozen"].get("exclude", ()))))
        S.write(out, doc)
        print(json.dumps(doc["stats"]))
    if not args.no_audit:
        a = audit_view(out, layer, tok)
        from scmd.data.compliance import tokenizer_fit_violation
        from scmd.tok.artifacts import artifact
        card = artifact(spec.tokenizer).card_path
        a["tokenizer"] = {"key": spec.tokenizer, "fit_violation": (
            tokenizer_fit_violation(json.loads(card.read_text(encoding="utf-8"))) if card.is_file()
            else f"no card at {card}")}
        if split_raw:
            a["splits"] = audit_splits(out, layer, repo / split_raw["frozen"]["populations"])
        (out / "view_audit.json").write_text(json.dumps(a, indent=1, sort_keys=True, ensure_ascii=False) + "\n",
                                             encoding="utf-8")
        print(json.dumps({k: v for k, v in a.items() if k not in ("bad",)})[:2000])
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="scmd.data.view.cli")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--spec", required=True)
    b.add_argument("--database", required=True)
    b.add_argument("--out", required=True)
    b.add_argument("--no-audit", action="store_true")
    b.set_defaults(func=cmd_build)
    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
    raise SystemExit(main())
