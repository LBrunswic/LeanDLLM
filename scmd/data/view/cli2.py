"""The v5e view, end to end (`scmd-view/2`):

    python -m scmd.data.view.cli2 build  --spec <toml> --database <release> --out <view> [--limit N]
    python -m scmd.data.view.cli2 splits --spec <toml> --view <view>
    python -m scmd.data.view.cli2 cores  --view <view> [--split file] [--out config/views/cores]
    python -m scmd.data.view.cli2 audit  --spec <toml> --view <view> --database <release> [--rows N]
    python -m scmd.data.view.cli2 probes --spec <toml> --view <view> [--rows N]

`build` writes the shard (pre-assembly streams and the universe) and, with the stand-in tokenizer,
its frozen inventory under `<view>/tokenizer/`. `splits` assigns `splits.json` (α-classes on the
alpha digest, Q5's effect size). `cores` builds the three D7 arms' lists from the train side and
writes them (`config/views/cores/` by default, to be committed with their recipe). `audit` and
`probes` measure the `[S43e]` keys (`doc/v5e-S43e-draft-2026-10-04.md`) and write
`<view>/audit.json` and `<view>/probes.json`.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

REPO = Path(__file__).resolve().parents[3]


def _log(*a) -> None:
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def cmd_build(args) -> int:
    from scmd.data.view.build2 import ViewBuilder2
    from scmd.data.view.source2 import Scmdb5Layer
    from scmd.data.view.spec2 import ViewSpec2
    from scmd.data.view.standin import StandinTokenizer
    spec = ViewSpec2.load(args.spec)
    if spec.tokenizer != "standin-base":
        raise SystemExit(f"tokenizer {spec.tokenizer!r}: only the stand-in exists until corpus/v5e-tok "
                         "delivers scmd/tok/cst (design §3)")
    layer = Scmdb5Layer(args.database, expect_database_id=spec.database_id)
    tok = StandinTokenizer.base()
    b = ViewBuilder2(layer, spec, tok, log=_log)
    man = b.build(args.out, limit=args.limit, every=args.every)
    _log(json.dumps({"view_id": man["view"]["view_id"], "n_examples": man["n_examples"],
                     "n_universe": man["n_universe"], "stats": man["stats"]})[:4000])
    return 0


def cmd_splits(args) -> int:
    from scmd.data.view import splits2 as S
    from scmd.data.view.shard2 import Shard2
    from scmd.data.view.spec2 import ViewSpec2
    spec = ViewSpec2.load(args.spec)
    sp = spec.splits
    shard = Shard2(args.view)
    rows = S.split_rows(shard)
    frozen = S.frozen_names(REPO / sp.get("frozen", "tests/fixtures/eval_populations.json"),
                            exclude=tuple(sp.get("frozen_exclude", ("train400",))))
    doc = S.assign(rows, seed=int(sp.get("seed", 20261004)), frac_file=float(sp.get("file_frac", 0.05)),
                   frac_novel=float(sp.get("novel_frac", 0.05)), frozen=frozen,
                   novel_auc_max=float(sp.get("novel_auc_max", 0.05)))
    S.write(args.view, doc)
    doc["audit"] = S.audit(rows, doc)
    S.write(args.view, doc)
    _log(json.dumps(doc["stats"]), json.dumps(doc["audit"]))
    return 0


def cmd_cores(args) -> int:
    from scmd.data.view import core as C
    from scmd.data.view import splits2 as S
    from scmd.data.view.shard2 import Shard2
    shard = Shard2(args.view)
    doc = json.loads((Path(args.view) / "splits.json").read_text(encoding="utf-8"))
    train = S.train_rows(doc, shard, [args.split])
    consts = shard.consts
    rows = ({"w": [int(x) for x in shard.ex("w", i)],
             "holes": [int(x) for x in shard.ex("target_holes", i)] + [int(x) for x in shard.ex("proof_holes", i)]}
            for i in train)
    lists = C.build_lists(rows, name_of={c: v["name"] for c, v in consts.items()},
                          uid_of={c: v["uid"] for c, v in consts.items()},
                          package_of={c: v["package"] for c, v in consts.items()}, n_train=len(train),
                          source={"database_id": shard.manifest["view"]["database_id"],
                                  "view_id": shard.manifest["view"]["view_id"], "split": args.split,
                                  "side": "train"})
    out = C.write_lists(lists, args.out)
    _log("wrote", [str(p) for p in out], {k: len(v["constants"]) for k, v in lists.items()})
    return 0


def cmd_audit(args) -> int:
    from scmd.data.view.audit2 import audit
    doc = audit(args.spec, args.view, args.database, n_rows=args.rows, cores_dir=args.cores, log=_log)
    p = Path(args.view) / "audit.json"
    p.write_text(json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    _log("wrote", p)
    return 0


def cmd_probes(args) -> int:
    from scmd.data.view.probes2 import run
    doc = run(args.spec, args.view, n_rows=args.rows, cores_dir=args.cores, log=_log)
    p = Path(args.view) / "probes.json"
    p.write_text(json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    _log("wrote", p)
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="scmd.data.view.cli2")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    b.add_argument("--spec", required=True)
    b.add_argument("--database", required=True)
    b.add_argument("--out", required=True)
    b.add_argument("--limit", type=int, default=None)
    b.add_argument("--every", type=int, default=10000)
    b.set_defaults(func=cmd_build)
    s = sub.add_parser("splits")
    s.add_argument("--spec", required=True)
    s.add_argument("--view", required=True)
    s.set_defaults(func=cmd_splits)
    c = sub.add_parser("cores")
    c.add_argument("--view", required=True)
    c.add_argument("--split", default="file")
    c.add_argument("--out", default=str(REPO / "config" / "views" / "cores"))
    c.set_defaults(func=cmd_cores)
    a = sub.add_parser("audit")
    a.add_argument("--spec", required=True)
    a.add_argument("--view", required=True)
    a.add_argument("--database", required=True)
    a.add_argument("--rows", type=int, default=20000)
    a.add_argument("--cores", default=str(REPO / "config" / "views" / "cores"))
    a.set_defaults(func=cmd_audit)
    p = sub.add_parser("probes")
    p.add_argument("--spec", required=True)
    p.add_argument("--view", required=True)
    p.add_argument("--rows", type=int, default=20000)
    p.add_argument("--cores", default=str(REPO / "config" / "views" / "cores"))
    p.set_defaults(func=cmd_probes)
    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.path.insert(0, str(REPO))
    raise SystemExit(main())
