"""The v5e view, end to end (`scmd-view/2`):

    python -m scmd.data.view.cli2 build  --spec <toml> --database <release> --out <view> [--limit N]
    python -m scmd.data.view.cli2 splits --spec <toml> --view <view>
    python -m scmd.data.view.cli2 cores  --view <view> [--split file] [--out config/views/cores]
    python -m scmd.data.view.cli2 audit  --spec <toml> --view <view> --database <release> [--rows N]
    python -m scmd.data.view.cli2 probes --spec <toml> --view <view> [--rows N]
    python -m scmd.data.view.cli2 dv-dump --view <view> --out <dir> [--rows N]   (A6, X-083 phase 1)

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
from typing import Any

REPO = Path(__file__).resolve().parents[3]


def _log(*a) -> None:
    print(time.strftime("%H:%M:%S"), *a, flush=True)


class NamedTokenizer:
    """A tokenizer as the builder records it: its name and the artifact it was loaded from, the rest
    delegated (so `hasattr(tok, "symbolise_term")` still answers for the tokenizer itself)."""

    def __init__(self, tok, name: str, artifact_dir: str):
        self._tok, self.name, self.artifact_dir = tok, name, artifact_dir

    def __getattr__(self, k):
        return getattr(self._tok, k)


def load_tokenizer(spec):
    """`[tokenizer] key`: `standin-base` (the stand-in, interning every symbol it meets) or `cst2k`
    (`artifact`, default `scmd/tok/artifacts/cst2k`; `stage = "symbols"` is `Cst2k.base()`, one id per
    base symbol, and `"encode"` is the fitted `Cst2k.load()`)."""
    from scmd.data.view.standin import StandinTokenizer
    if spec.tokenizer == "standin-base":
        return StandinTokenizer.base()
    if spec.tokenizer == "cst2k":
        from scmd.tok.cst.tokenizer import Cst2k
        art = str(REPO / ((spec.raw.get("tokenizer") or {}).get("artifact") or "scmd/tok/artifacts/cst2k"))
        tok = Cst2k.base(art) if spec.stage == "symbols" else Cst2k.load(art)
        return NamedTokenizer(tok, "cst2k", art)
    raise SystemExit(f"tokenizer {spec.tokenizer!r}: 'standin-base' or 'cst2k'")


def cmd_build(args) -> int:
    from scmd.data.view.build2 import ViewBuilder2
    from scmd.data.view.source2 import Scmdb5Layer
    from scmd.data.view.spec2 import ViewSpec2
    spec = ViewSpec2.load(args.spec)
    layer = Scmdb5Layer(args.database, expect_database_id=spec.database_id)
    tok = load_tokenizer(spec)
    b = ViewBuilder2(layer, spec, tok, log=_log)
    man = b.build(args.out, limit=args.limit, every=args.every)
    _log(json.dumps({"view_id": man["view"]["view_id"], "n_examples": man["n_examples"],
                     "n_universe": man["n_universe"], "stats": man["stats"]})[:4000])
    return 0


def merge_view_of_ids(tok, ids) -> str:
    """The merge view (`Cst2k.merge_view`) of a stream `Cst2k.base()` encoded: one id per base
    symbol, so each id's view character, and `P` at each hole."""
    from scmd.data.view.shard2 import HOLE_ID
    from scmd.tok.cst.encode import NAME_CHAR
    return "".join(NAME_CHAR if int(x) == HOLE_ID else tok.token_view[int(x)] for x in ids)


def fit_text_sidecar(out: str | Path) -> Path:
    """Where `python -m scmd.tok.cst.fit --fit-text F` reads F's record: `F.with_suffix(".json")`."""
    out = Path(out)
    if out.suffix == ".json":
        raise SystemExit(f"{out}: the fit text's record is its path with the suffix .json, so the fit "
                         "text cannot itself end in .json")
    return out.with_suffix(".json")


def write_fit_text(shard, spec, train, out: str | Path, *, epoch: int, seed: int,
                   population: dict | None = None) -> dict:
    """cst2k's fit text (its note §6) from a shard `Cst2k.base()` encoded: the merge view of every
    text the curriculum's endpoint load serves from the rows `train`, one per line: each example's
    target and proof, and every slot segment that load shows (arm `none`), in example order, print
    and term family alike (cst2k's O1: a term stream's merge view is its symbols', as for a print).

    Its record goes where `scmd.tok.cst.fit` reads it (`fit_text_sidecar`): `comment_free_checked`
    is the number of texts `scmd.data.compliance.comment_spans` finds comment-free. Every text is
    written, so one with a comment makes that number fall short of the line count, and the fit
    refuses the text (Article 13) rather than the fit text dropping it quietly."""
    import hashlib
    from scmd.data.compliance import comment_spans
    from scmd.data.view.assemble2 import Arm, V5eAssembler
    tok = shard.tokenizer()
    if not hasattr(tok, "token_view") or (shard.manifest["tokenizer"].get("stage") != "base"):
        raise SystemExit("fit-text reads a shard encoded by Cst2k.base(): one id per base symbol")
    out = Path(out)
    side_path = fit_text_sidecar(out)
    asm = V5eAssembler.from_spec(shard, Arm("none", ()), spec, vocab_size=tok.V, self_id=tok.self_id,
                                 pool_rows=train, strict=False)

    def text_of(ids, family: int) -> str:
        ids = [int(x) for x in ids]
        names = ["x"] * len(tok.name_slots(ids))
        return tok.decode(ids, names) if family == 0 else tok.term_text(ids, names)
    out.parent.mkdir(parents=True, exist_ok=True)
    h = hashlib.sha256()
    if not hasattr(tok, "term_text"):
        raise SystemExit("fit-text needs a tokenizer with a term-family entry (cst2k's O1)")
    n = {"targets": 0, "targets_term": 0, "proofs": 0, "slot_segments": 0, "slot_segments_term": 0,
         "with_a_comment": 0}
    lines = comment_free = 0
    with open(out, "w", encoding="utf-8") as fh:
        def put(ids, family: int = 0) -> None:
            nonlocal lines, comment_free
            if comment_spans(text_of(ids, family)):
                n["with_a_comment"] += 1
            else:
                comment_free += 1
            line = merge_view_of_ids(tok, ids)
            fh.write(line + "\n")
            h.update(line.encode("utf-8") + b"\n")
            lines += 1
        for i in train:
            fam = int(shard.family[i])
            put(shard.ex("target", i), fam)
            n["targets"] += 1
            n["targets_term"] += fam
            put(shard.ex("proof", i))
            n["proofs"] += 1
            a = asm.assemble(i, seed=seed, epoch=epoch)
            for c in a.slot_consts:
                ids = shard.u("view", c)
                for s_, e_, _h0, f, _cc in shard.segments(c):
                    put(ids[s_:e_], int(f))
                    n["slot_segments"] += 1
                    n["slot_segments_term"] += int(f)
    side = {"comment_free_checked": comment_free, "n_texts": lines, "sha256": h.hexdigest(), "counts": n,
            "base_tokenizer_id": tok.tokenizer_id,
            "population": {"view_id": shard.manifest["view"]["view_id"],
                           "database_id": shard.manifest["view"]["database_id"],
                           **(population or {}), "n_rows": len(train), "epoch": epoch, "seed": seed,
                           "arm": "none", "texts": "each train example's target and proof, and every "
                                                   "slot segment its endpoint load shows, print and "
                                                   "term family"}}
    side_path.write_text(json.dumps(side, indent=1) + "\n", encoding="utf-8")
    return side


def cmd_fit_text(args) -> int:
    """`write_fit_text` over the rows train-side in every split named (default: both, so no
    novel-premises test row's proof is in the fit)."""
    from scmd.data.view import splits2 as S
    from scmd.data.view.shard2 import Shard2
    from scmd.data.view.spec2 import ViewSpec2
    spec = ViewSpec2.load(args.spec)
    shard = Shard2(args.view)
    doc = json.loads((Path(args.view) / "splits.json").read_text(encoding="utf-8"))
    splits = [x for x in args.split.split(",") if x]
    train = S.train_rows(doc, shard, splits)
    side = write_fit_text(shard, spec, train, args.out, epoch=args.epoch, seed=args.seed,
                          population={"splits": splits, "side": "train in every one"})
    _log(json.dumps(side))
    return 0


def cmd_term_symbols(args) -> int:
    """The term family's symbols for cst2k's O1: every term-family stream of a stand-in view (targets
    and slot segments), as JSON lines of symbols with each hole written `P`, and the census of the
    non-hole symbols (what rows cst2k's base would need)."""
    import collections
    from scmd.data.view.shard2 import HOLE_ID, Shard2
    shard = Shard2(args.view)
    tok = shard.tokenizer()
    if not (hasattr(tok, "id_to_symbol") or hasattr(tok, "decode_term")):
        raise SystemExit("term-symbols reads a view whose tokenizer carries the term family")
    census: collections.Counter = collections.Counter()
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    n = 0
    with open(out, "w", encoding="utf-8") as fh:
        def put(ids, where):
            nonlocal n
            if hasattr(tok, "decode_term"):
                syms = [str(x) for x in tok.decode_term([int(x) for x in ids])]
            else:
                syms = ["P" if int(x) == HOLE_ID else tok.id_to_symbol(int(x)) for x in ids]
            census.update(x for x in syms if x != "P")
            fh.write(json.dumps({"where": where, "symbols": syms}, ensure_ascii=False) + "\n")
            n += 1
        for i in range(len(shard)):
            if int(shard.family[i]) == 1:
                put(shard.ex("target", i), f"target:{int(shard.const[i])}")
        for c in shard.u_ids.tolist():
            ids = shard.u("view", c)
            for s_, e_, _h0, f, cc in shard.segments(c):
                if f == 1:
                    put(ids[s_:e_], f"slot:{c}:{cc}")
    kinds = collections.Counter()
    for s_, k in census.items():
        cls = ("keyword" if s_.startswith("%") else "bracket" if s_ in ("(", ")") else
               "local" if s_[:1] in ("x", "h", "u", "_") and (len(s_) == 1 or all("₀" <= ch <= "₉" for ch in s_[1:]))
               else "numeral" if s_.isdigit() else "literal" if s_.startswith(('"', "[")) else "other")
        kinds[cls] += k
    doc = {"streams": n, "distinct_symbols": len(census), "occurrences_by_class": dict(kinds),
           "symbols": dict(census.most_common())}
    Path(str(out) + ".census.json").write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n",
                                               encoding="utf-8")
    _log(json.dumps({k: v for k, v in doc.items() if k != "symbols"}))
    return 0


def carry_entries(fixture: str | Path, key: str = "test1000", view: str | Path | None = None) -> list[dict]:
    """The v6 `mathlib` slice's carried population: the fixture's `populations[key].names` as
    `{key, decl_uid, alpha}` entries. `view` (the v5e view the fixture was drawn on, whose const ids
    the fixture's `const_ids` index) supplies each entry's `decl_uid` (`consts.jsonl`) and its
    statement alpha digest (`examples/alpha.b16` at the row of that const); without it both are
    unknown and the carry records neither match (review F6: the carry is by name AND statement)."""
    import numpy as np
    doc = json.loads(Path(fixture).read_text(encoding="utf-8"))
    e = doc["populations"][key]
    uid_of: dict[int, str] = {}
    alpha_of: dict[int, str] = {}
    if view is not None:
        view = Path(view)
        want = {int(c) for c in e.get("const_ids") or ()}
        with open(view / "consts.jsonl", encoding="utf-8") as fh:
            for line in fh:
                o = json.loads(line)
                if int(o["c"]) in want:
                    uid_of[int(o["c"])] = str(o.get("uid") or "")
        const = np.fromfile(view / "examples" / "const.i64", dtype=np.int64)
        alpha = np.frombuffer((view / "examples" / "alpha.b16").read_bytes(), dtype=np.uint8).reshape(-1, 16)
        for i, c in enumerate(const.tolist()):
            if int(c) in want:
                alpha_of[int(c)] = bytes(alpha[i]).hex()
    ids = list(e.get("const_ids") or [None] * len(e["names"]))
    return [{"key": str(k), "decl_uid": uid_of.get(int(c), "") if c is not None else "",
             "alpha": alpha_of.get(int(c), "") if c is not None else ""}
            for k, c in zip(e["names"], ids)]


def design_a_docs(spec: Any, view_rows: list[dict], *, carry_view: str | Path | None, layer: Any = None,
                  log=None) -> tuple[dict, dict | None]:
    """Design A's assignment for a view (`doc/v6b-holdout-2026-10-24.md`): `(the view's document,
    the database-level document or None)`. With `layer` (the release), over every candidate
    (`database_candidates(premises=True)`), each view row judged by its own write-set
    (`overlay_view_rows`), then RESTRICTED to the view's rows; without, over the view's rows. Module
    draws count the view's rows. The v5e view (`carry_view`) must be the spec's `v5e_view_id`; the
    tokenizer's fit exposure is re-derived from its card's split source and refused undeclared."""
    import hashlib
    from scmd.data.view import splits2 as S
    p = S.design_a_params(spec.splits)
    if carry_view is None:
        raise SystemExit("design A reads v5e's hold-out and carry: pass --carry-view <the v5e view>")
    h = S.v5e_holdout(carry_view)
    if h["view_id"] != p["v5e_view_id"]:
        raise SystemExit(f"--carry-view is view {h['view_id'][:16]}, the spec pins v5e_view_id "
                         f"{p['v5e_view_id'][:16]}")
    carry = carry_entries(REPO / p["carry"], key=p["carry_key"], view=carry_view)
    over = view_rows
    if layer is not None:
        over = S.database_candidates(layer, spec, log=log, premises=True)
        if log is not None:
            log(f"database candidates: {len(over)} rows; the view holds {len(view_rows)}")
        over = S.overlay_view_rows(over, view_rows)
    doc_db = S.assign_slices_a(over, seed=p["seed"], carry=carry, p2m_families=p["p2m_families"],
                               module_sizes=p["module_sizes"], held_families=h["families"],
                               held_premise_names=h["premise_names"],
                               count_ids=[int(r["c"]) for r in view_rows])
    doc_db["v5e_holdout"] = {"view_id": h["view_id"], "n_families": len(h["families"]),
                             "n_premises": h["n_premises"], "n_premises_named": len(h["premise_names"]),
                             "n_premises_unresolved": h["n_premises_unresolved"]}
    if layer is not None:
        doc_db["assigned_over"] = {"database_id": spec.database_id, "n_candidates": len(over),
                                   "rule": "every row the spec's [filters] pass with a served text status"}
        doc = S.restrict(doc_db, view_rows, source=f"database {spec.database_id} (design A)")
    else:
        doc, doc_db = doc_db, None
    # the tokenizer's fit exposure, re-derived from the split its card names (Article 13's fit record)
    art = REPO / (spec.tokenizer_artifact or "scmd/tok/artifacts/cst2k")
    card = json.loads((art / "CARD.json").read_text(encoding="utf-8"))
    src = ((card.get("population") or {}).get("split") or {})
    raw = Path(str(src["source"])).read_bytes() if src.get("source") and Path(str(src["source"])).is_file() else b""
    sha = hashlib.sha256(raw).hexdigest()
    if not raw or sha != src.get("sha256"):
        raise SystemExit(f"the tokenizer card's fit split {src.get('source')!r} is absent or its sha256 is not "
                         f"the card's ({str(src.get('sha256'))[:16]}): the fit exposure cannot be counted")
    fx = S.fit_exposure(doc, json.loads(raw), source=str(src["source"]), sha256=sha)
    fx["tokenizer_id"] = card.get("tokenizer_id")
    exc = p["tokenizer_fit_exception"]
    if fx["evaluated_rows_in_fit"] and not exc:
        raise SystemExit(f"{fx['evaluated_rows_in_fit']} evaluated rows were in the tokenizer's fit text and the "
                         "spec declares no [splits] tokenizer_fit_exception: refit, or disclose the exception")
    fx["exception"] = exc or None
    doc["tokenizer_fit_exposure"] = fx
    if doc_db is not None:
        doc_db["tokenizer_fit_exposure"] = fx
    return doc, doc_db


def cmd_splits(args) -> int:
    import hashlib
    from scmd.data.view import splits2 as S
    from scmd.data.view.shard2 import Shard2
    from scmd.data.view.spec2 import ViewSpec2
    spec = ViewSpec2.load(args.spec)
    sp = spec.splits
    shard = Shard2(args.view)
    rows = S.split_rows(shard)
    if args.reuse:
        # the reference view's sides (`splits2.restrict`): one database, one split
        ref = json.loads(Path(args.reuse).read_text(encoding="utf-8"))
        ref_man = json.loads((Path(args.reuse).parent / "manifest.json").read_text(encoding="utf-8"))
        if ref_man["view"]["database_id"] != shard.manifest["view"]["database_id"]:
            raise SystemExit(f"{args.reuse} splits another database")
        held_alpha: set[str] = set()
        if args.admit_missing_as_train:
            # the reference view's held-out rows' statement alphas, for the newcomers' twin check
            ref_shard = Shard2(Path(args.reuse).parent)
            rside = ref["assignment_by_id"]
            rnames = S.splits_of(ref)
            for i, c in enumerate(ref_shard.const.tolist()):
                v = rside.get(str(int(c)))
                # held out = not trainable (`test`, or design A's `held`; the same rows on a /3 split)
                if v is not None and any(v[k] != "train" for k in rnames):
                    held_alpha.add(bytes(ref_shard.alpha[i]).hex())
        doc = S.restrict(ref, rows, source=f"{ref_man['view']['name']} {ref_man['view']['view_id']}",
                         admit_missing=bool(args.admit_missing_as_train), held_alpha=held_alpha)
        if args.admit_missing_as_train:
            _log("admitted missing rows train-side:", doc["stats"]["admitted_missing"],
                 "held out as twins:", doc["stats"]["missing_twin_refused"])
    elif sp.get("scheme") == "slices" and sp.get("design") == "A":
        # design A (the v6b encode view, doc/v6b-holdout-2026-10-24.md): over the release's candidates
        # with `--database` (the view's own rows otherwise), restricted to the view's rows
        layer = None
        if args.database:
            from scmd.data.view.source2 import Scmdb5Layer
            layer = Scmdb5Layer(args.database, expect_database_id=spec.database_id)
        doc, doc_db = design_a_docs(spec, rows, carry_view=args.carry_view, layer=layer, log=_log)
        bad = {k: v for k, v in S.audit(rows, doc).items()
               if k in ("v5e.cross_split_alpha_twins", "v6b.held_premise_gold_in_train",
                        "v6b.same_module_train_siblings") and v}
        if bad:
            raise SystemExit(f"design A's guards re-counted over the view's rows are not 0: {bad}")
        if args.database_out:
            if doc_db is None:
                raise SystemExit("--database-out writes the database-level document: pass --database")
            Path(args.database_out).write_text(json.dumps(doc_db, indent=1, sort_keys=True) + "\n",
                                               encoding="utf-8")
            _log("wrote", args.database_out, doc_db["stats"]["n_rows"], "candidates")
    elif sp.get("scheme") == "slices":
        # the v6 five-slice assignment (option C), at the DATABASE level: every filtered ok row of the
        # release (`--database`), so every later view of it restricts to the same sides whatever its
        # tokenizer refuses or de-duplicates; without `--database`, the view's own emitted rows
        carry = carry_entries(REPO / sp.get("carry", "tests/fixtures/eval_populations_v5e.json"),
                              key=str(sp.get("carry_key", "test1000")), view=args.carry_view)
        sizes = {k: int(sp[k]) for k in S.SLICE_SIZES if k in sp}
        over = rows
        if args.database:
            from scmd.data.view.source2 import Scmdb5Layer
            layer = Scmdb5Layer(args.database, expect_database_id=spec.database_id)
            over = S.database_candidates(layer, spec, log=_log)
            _log(f"database candidates: {len(over)} rows; the view holds {len(rows)}")
            missing = {int(r["c"]) for r in rows} - {int(r["c"]) for r in over}
            if missing:
                raise SystemExit(f"{len(missing)} view rows are not database candidates (first "
                                 f"{sorted(missing)[:5]}): the view and the spec's filters disagree")
        doc = S.assign_slices(over, seed=int(sp.get("seed", S.SLICE_SEED)), carry=carry,
                              sizes={**S.SLICE_SIZES, **sizes})
        if args.database:
            doc["assigned_over"] = {"database_id": spec.database_id, "n_candidates": len(over),
                                    "rule": "every row the spec's [filters] pass with a served text status"}
    else:
        frozen = S.frozen_names(REPO / sp.get("frozen", "tests/fixtures/eval_populations.json"),
                                exclude=tuple(sp.get("frozen_exclude", ("train400",))))
        doc = S.assign(rows, seed=int(sp.get("seed", 20261004)), frac_file=float(sp.get("file_frac", 0.05)),
                       frac_novel=float(sp.get("novel_frac", 0.05)), frozen=frozen,
                       novel_auc_max=float(sp.get("novel_auc_max", 0.05)))
    S.write(args.view, doc)
    doc["audit"] = S.audit(rows, doc)
    p = S.write(args.view, doc)
    _log(json.dumps(doc["stats"]), json.dumps(doc["audit"]))
    if args.population_fixture:
        fx = S.population_fixture(doc, shard.manifest, splits_sha256=hashlib.sha256(p.read_bytes()).hexdigest())
        Path(args.population_fixture).write_text(json.dumps(fx, indent=1, ensure_ascii=False) + "\n",
                                                 encoding="utf-8")
        _log("wrote", args.population_fixture, {k: v["n"] for k, v in fx["populations"].items()})
    return 0


def cmd_cores(args) -> int:
    from scmd.data.view import core as C
    from scmd.data.view import splits2 as S
    from scmd.data.view.shard2 import Shard2
    shard = Shard2(args.view)
    doc = json.loads((Path(args.view) / "splits.json").read_text(encoding="utf-8"))
    # the train side: the rows train-side in every split named, default EVERY split the view has
    # (v5e's `file,novel_premises`; v6's five slices), so no split name is hard-wired here
    split_names = [x for x in (args.split or "").split(",") if x] or list(S.splits_of(doc))
    train = S.train_rows(doc, shard, split_names)
    consts = shard.consts
    src = {"database_id": shard.manifest["view"]["database_id"], "view_id": shard.manifest["view"]["view_id"],
           "split": ",".join(split_names), "side": "train"}
    if getattr(args, "recipe", "arms") == "ambient500":
        # v6: the release's 500 ambient constants as ONE shown static core, in AMBIENT order
        if not args.database:
            raise SystemExit("--recipe ambient500 reads the release's ambient.jsonl: pass --database")
        doc_a = C.build_ambient_list(Path(args.database), consts, n_train=len(train), source=src)
        Path(args.out).mkdir(parents=True, exist_ok=True)
        p = Path(args.out) / f"{C.AMBIENT_ARM}.json"
        p.write_text(json.dumps(doc_a, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        _log("wrote", str(p), len(doc_a["constants"]), "unresolved", doc_a["n_unresolved"],
             "in_view_consts", doc_a["n_in_view_consts"])
        return 0
    if getattr(args, "recipe", "arms") == "init1164":
        # [S43h] arm 2: ONE list, written alone; the three [S43f] lists are never rewritten here.
        lean = json.loads((Path(args.out) / "lean_core.json").read_text(encoding="utf-8"))
        rows_i = ({"holes": [int(x) for x in shard.ex("target_holes", i)]
                   + [int(x) for x in shard.ex("proof_holes", i)]} for i in train)
        doc_i = C.build_init_list(rows_i, lean_core=lean,
                                  name_of={c: v["name"] for c, v in consts.items()},
                                  uid_of={c: v["uid"] for c, v in consts.items()},
                                  package_of={c: v["package"] for c, v in consts.items()},
                                  module_of={c: v.get("module", "") for c, v in consts.items()},
                                  n_train=len(train), source=src)
        p = Path(args.out) / f"{C.INIT_ARM}.json"
        p.write_text(json.dumps(doc_i, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        _log("wrote", str(p), len(doc_i["constants"]), "floor_rows", doc_i["floor_rows"])
        return 0
    rows = ({"w": [int(x) for x in shard.ex("w", i)],
             "holes": [int(x) for x in shard.ex("target_holes", i)] + [int(x) for x in shard.ex("proof_holes", i)]}
            for i in train)
    lists = C.build_lists(rows, name_of={c: v["name"] for c, v in consts.items()},
                          uid_of={c: v["uid"] for c, v in consts.items()},
                          package_of={c: v["package"] for c, v in consts.items()}, n_train=len(train),
                          source=src)
    out = C.write_lists(lists, args.out)
    _log("wrote", [str(p) for p in out], {k: len(v["constants"]) for k, v in lists.items()})
    return 0


def cmd_audit(args) -> int:
    from scmd.data.view.audit2 import audit
    doc = audit(args.spec, args.view, args.database, n_rows=args.rows, cores_dir=args.cores, log=_log,
                opaque=args.opaque or None)
    p = Path(args.view) / "audit.json"
    p.write_text(json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    _log("wrote", p)
    return 0


def cmd_probes(args) -> int:
    from scmd.data.view.probes2 import run
    doc = run(args.spec, args.view, n_rows=args.rows, cores_dir=args.cores, log=_log, h_rows=args.h_rows,
              draws=[d for d in args.draws.split(",") if d] or None)
    p = Path(args.view) / (args.out_name or "probes.json")
    p.write_text(json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    _log("wrote", p)
    return 0


def cmd_oracle_sample(args) -> int:
    """`[S43e]`'s gold-oracle sample, drawn from the DATABASE before the view it will check
    (`oracle2.draw_sample`); commit the file before running `oracle`."""
    from scmd.data.view.oracle2 import draw_sample
    from scmd.data.view.source2 import Scmdb5Layer
    layer = Scmdb5Layer(args.database)
    doc = draw_sample(layer, n=args.n, seed=args.seed)
    Path(args.out).write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    _log("wrote", args.out, doc["n"], "of", doc["of_ok_rows"])
    return 0


def cmd_oracle(args) -> int:
    """The kernel-mode gold oracle over the pinned sample (`oracle2.run`): writes `<view>/oracle.json`
    and the verdicts beside it. `--no-lean` decodes only."""
    from scmd.data.view.oracle2 import run
    sample = json.loads(Path(args.sample).read_text(encoding="utf-8"))
    check = pins = None
    if not args.no_lean:
        from scmd.lean import v5e_verify as VV
        p = VV.check_pins(args.scmd_bench, args.bench_spec, args.database,
                          expect_database_id=sample["database_id"])
        pins = p.as_dict()
        check = VV.bound_rowcheck(p, jobs=args.jobs, cap_gb=args.cap_gb, heavy_cap_gb=args.heavy_cap_gb,
                                  slice_cap_gb=args.slice_cap_gb, python=sys.executable,
                                  timeout_s=args.timeout_s)
    out = Path(args.view) / "oracle.json"
    doc = run(args.view, args.database, sample, check=check, pins=pins, spec_path=args.spec, log=_log,
              out=None if args.no_lean else str(Path(args.view) / "oracle.verdicts.jsonl"))
    doc["sample"]["path"] = str(args.sample)
    out.write_text(json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    _log("wrote", out, json.dumps({k: doc[k] for k in ("outcomes", "v5e.gold_oracle_whole_view_frac")}))
    return 0


def cmd_dv_dump(args) -> int:
    """A6's dynamic-vocabulary dump (X-083 phase 1) for scmd-bench's `lc check view`."""
    from scmd.data.view.allocate import write_dump
    rows = None if args.rows is not None and args.rows <= 0 else args.rows
    cap = args.capacity
    if cap is None and args.capacity_from:
        cap = json.loads(Path(args.capacity_from).read_text(encoding="utf-8")).get("dynamic_size")
    write_dump(args.view, args.out, artifact=args.artifact, rows=rows, sample_seed=args.sample_seed,
               seed=args.seed, epoch=args.epoch, q5=args.q5, capacity=cap, log=_log)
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
    f = sub.add_parser("fit-text")
    f.add_argument("--spec", required=True)
    f.add_argument("--view", required=True)
    f.add_argument("--out", required=True)
    f.add_argument("--split", default="file,novel_premises",
                   help="comma-separated: a row is in the fit text when it is train-side in each")
    f.add_argument("--epoch", type=int, default=99)
    f.add_argument("--seed", type=int, default=0)
    f.set_defaults(func=cmd_fit_text)
    ts = sub.add_parser("term-symbols")
    ts.add_argument("--view", required=True)
    ts.add_argument("--out", required=True)
    ts.set_defaults(func=cmd_term_symbols)
    s = sub.add_parser("splits")
    s.add_argument("--spec", required=True)
    s.add_argument("--view", required=True)
    s.add_argument("--reuse", default=None,
                   help="another view's splits.json (same database, a superset of this view's rows): take its sides")
    s.add_argument("--admit-missing-as-train", action="store_true",
                   help="with --reuse: a row the reference view does not hold is admitted train-side in "
                        "every slice after the twin check (a twin of a held-out row is held out in its own slice)")
    s.add_argument("--database", default=None,
                   help="v6 slices: assign over every filtered ok row of this release (database level), "
                        "not only the view's emitted rows")
    s.add_argument("--carry-view", default=None,
                   help="v6 slices: the v5e view the carried test1000 was drawn on (its consts.jsonl, "
                        "examples/const.i64 and alpha.b16), so each entry's decl_uid and statement alpha are known")
    s.add_argument("--population-fixture", default=None,
                   help="v6 slices: write the per-slice evaluation populations (tests/fixtures/eval_populations_v6.json)")
    s.add_argument("--database-out", default=None,
                   help="design A with --database: also write the UNRESTRICTED database-level document "
                        "(every candidate's side) beside the view, the reference a later view --reuses")
    s.set_defaults(func=cmd_splits)
    c = sub.add_parser("cores")
    c.add_argument("--view", required=True)
    c.add_argument("--split", default="",
                   help="comma-separated split names whose train side builds the list (default: every split the view has)")
    c.add_argument("--out", default=str(REPO / "config" / "views" / "cores"))
    c.add_argument("--recipe", choices=("arms", "init1164", "ambient500"), default="arms",
                   help="arms: rewrite the three [S43f] lists; init1164: write [S43h]'s init_core.json alone; "
                        "ambient500: write the v6 ambient500.json alone (needs --database)")
    c.add_argument("--database", default=None, help="the release (ambient500: its ambient.jsonl)")
    c.set_defaults(func=cmd_cores)
    a = sub.add_parser("audit")
    a.add_argument("--spec", required=True)
    a.add_argument("--view", required=True)
    a.add_argument("--database", required=True)
    a.add_argument("--rows", type=int, default=20000)
    a.add_argument("--cores", default=str(REPO / "config" / "views" / "cores"))
    a.add_argument("--opaque", default="", help="the 4C stage's OPAQUE.jsonl (v5e.definitional_share)")
    a.set_defaults(func=cmd_audit)
    p = sub.add_parser("probes")
    p.add_argument("--spec", required=True)
    p.add_argument("--view", required=True)
    p.add_argument("--rows", type=int, default=20000)
    p.add_argument("--h-rows", type=int, default=5000, help="rows for the retrieval-hard tier (BM25 is slow)")
    p.add_argument("--draws", default="", help="comma-separated draws only (default: the spec's, plus F's strata)")
    p.add_argument("--out-name", default="", help="file name under the view (default probes.json)")
    p.add_argument("--cores", default=str(REPO / "config" / "views" / "cores"))
    p.set_defaults(func=cmd_probes)
    os_ = sub.add_parser("oracle-sample")
    os_.add_argument("--database", required=True)
    os_.add_argument("--out", required=True)
    os_.add_argument("--n", type=int, default=2000)
    os_.add_argument("--seed", type=int, default=20261005)
    os_.set_defaults(func=cmd_oracle_sample)
    o = sub.add_parser("oracle")
    o.add_argument("--spec", required=True)
    o.add_argument("--view", required=True)
    o.add_argument("--database", required=True)
    o.add_argument("--sample", default=str(REPO / "tests" / "fixtures" / "v5e_gold_oracle_sample.json"))
    o.add_argument("--scmd-bench", default="/home/maxbrain/scmd-bench-probe")
    o.add_argument("--bench-spec", default="/home/maxbrain/scmd-bench-probe/corpora/v5e-mathlibonly.toml")
    o.add_argument("--jobs", type=int, default=2)
    o.add_argument("--cap-gb", type=int, default=8)
    o.add_argument("--heavy-cap-gb", type=int, default=12)
    o.add_argument("--slice-cap-gb", type=int, default=20)
    o.add_argument("--timeout-s", type=float, default=None)
    o.add_argument("--no-lean", action="store_true")
    o.set_defaults(func=cmd_oracle)
    dv = sub.add_parser("dv-dump", help="A6's dynamic-vocabulary dump for `lc check view` (X-083 phase 1)")
    dv.add_argument("--view", required=True)
    dv.add_argument("--out", required=True)
    dv.add_argument("--rows", type=int, default=64, help="train rows drawn uniformly (0: all of them)")
    dv.add_argument("--sample-seed", type=int, default=0)
    dv.add_argument("--seed", type=int, default=1, help="the load's seed")
    dv.add_argument("--epoch", type=int, default=0, help="the load's epoch")
    dv.add_argument("--q5", default="stub", choices=("refuse", "stub", "target_stub", "closure_stub"),
                    help="a named, unshown constant: refuse, or declare it by a stub (the design note's proposal)")
    dv.add_argument("--artifact", default=str(REPO / "scmd" / "tok" / "artifacts" / "cst2k_v6"),
                    help="the cst2k artifact the view was encoded with (its id is checked)")
    dv.add_argument("--capacity", type=int, default=None, help="|D|: an example above it is refused (dynamic_capacity)")
    dv.add_argument("--capacity-from", default="", help="config/views/dv_capacity.json: take |D| from its dynamic_size")
    dv.set_defaults(func=cmd_dv_dump)
    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.path.insert(0, str(REPO))
    raise SystemExit(main())
