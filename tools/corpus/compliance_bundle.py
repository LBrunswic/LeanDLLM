"""Assemble the compliance subset's rows from a shard, as `RowView`s the constitution's checks read.

    python tools/corpus/compliance_bundle.py \
        --subset  tests/fixtures/compliance_subset.json \
        --shard   /data/scmd/shards/corpus_v5b \
        --records /data/scmd/corpus/v5_p2m_gcp/canon_v9/records.jsonl \
        --deps    /data/scmd/corpus/v5_p2m_gcp/canon_v9/deps.jsonl \
        --out     /data/scmd/compliance/<corpus_id>/bundle.json

A bundle is the SUBJECT of `tests/compliance/`: every shard row whose declaration is a subset member
— positionally, every row carrying that name (Article 9; `decls.txt` repeats names by construction)
— decoded with the tokenizer the shard declares, each pointer replaced by the sentinel, plus the
scope (`opens`, `prefix_source`, module) its record carries and the deps record the build read, or
`null` where it had none. Nothing is judged here; judging is the tests' job.

The bundle names the shard's `corpus_id` and the subset's sha256, so a test can refuse a bundle
built from another subset. A member the shard does not contain is listed in `absent`, not skipped:
the build refusing a row is an outcome the constitution cares about (Article 6), so absence is data.

Since amendment row 5 (Article 13), a bundle also carries every row's `slots`, decoded in the same
way. It also records the tokenizer the shard declares, by `tokenizer_id` and artifact key, because
Article 13 reads the model's whole input: the slots as well as the target and proof, and the text
the tokenizer was fit to. A bundle built before the amendment has neither key. The suite refuses
such a bundle instead of reading it as comment-free.

Since amendment row 7 a bundle has a KIND:
- `shard`: everything above, and every bundle built before the row (a bundle with no `kind` is one);
- `database`: the subset's rows as a scmdb/4 DATABASE stores them (`--database <release>`). That is
  each statement and proof as text with its reference spans, the database's `database_id` and
  declared ambient list, and the slice of the database's name table its texts could spell. It
  carries NO tokenizer: a database bundle with a tokenizer key is refused, and so is one without a
  `database_id` or without spans. `tests/compliance/test_database.py` reads it.

    python tools/corpus/compliance_bundle.py --subset tests/fixtures/compliance_subset.json \
        --database <scmdb release> --ambient <json list> --out <bundle.json>
"""
from __future__ import annotations

import argparse
import hashlib
import json
import multiprocessing as mp
import os
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scmd.data.compliance import POINTER_SENTINEL  # noqa: E402
from scmd.data.shard import ShardReader  # noqa: E402
from scmd.tok import artifacts  # noqa: E402
from scmd.tok.pure import PureTokenizer  # noqa: E402

_WANT: set[str] = set()


#: The fields of corpus_v5c's module-level `deps_stamp` (`scmd.data.ilean_deps.Stamp.as_dict`): the
#: boundary rule, the boundary, the digests of the two inputs it was resolved under, and the code
#: revision — Article 5(a)'s "records the digests of the inputs … and the code revision". A stamp
#: missing any of them records no boundary, so it digests to None exactly as an absent one does.
_STAMP_FIELDS = ("rule", "boundary", "occurrences_sha", "ambient_sha", "code_rev")


def _boundary_digest(rec: dict[str, Any]) -> str | None:
    """The boundary digest ONE deps record carries: a `boundary_digest` string, or a complete
    `deps_stamp` (corpus_v5c) reduced to the sha256 of its canonical JSON. Anything else is None."""
    if rec.get("boundary_digest"):
        return str(rec["boundary_digest"])
    st = rec.get("deps_stamp")
    if isinstance(st, dict) and all(isinstance(st.get(k), str) and st[k] for k in _STAMP_FIELDS):
        canon = json.dumps({k: st[k] for k in sorted(st)}, sort_keys=True, ensure_ascii=False)
        return "deps_stamp:sha256:" + hashlib.sha256(canon.encode("utf-8")).hexdigest()
    return None


def _tokenizer_key(tokenizer_id: str) -> str:
    """The committed artifact key whose bytes hash to `tokenizer_id` — the key Article 13 reads the
    tokenizer's card by."""
    for key in artifacts.ARTIFACTS:
        try:
            if artifacts.tokenizer_id(key) == tokenizer_id:
                return key
        except Exception:  # noqa: BLE001 — a legacy artifact without a tokenizer file
            continue
    raise SystemExit(f"no committed tokenizer has id {tokenizer_id[:16]}")


def _tokenizer_for(tokenizer_id: str) -> PureTokenizer:
    return PureTokenizer.from_file(artifacts.artifact_path(_tokenizer_key(tokenizer_id)))


def _decode(tok: PureTokenizer, ids: list[int], vocab: int) -> tuple[str, int]:
    parts, run, n = [], [], 0
    for x in ids:
        if x >= vocab:
            n += 1
            if run:
                parts.append(tok.decode(run))
                run = []
            parts.append(POINTER_SENTINEL)
        else:
            run.append(x)
    if run:
        parts.append(tok.decode(run))
    return "".join(parts), n


def _scan(rng: tuple[str, int, int]) -> dict[str, dict[str, Any]]:
    path, lo, hi = rng
    out: dict[str, dict[str, Any]] = {}
    with open(path, "rb") as f:
        f.seek(lo)
        if lo:
            f.readline()
        while f.tell() <= hi:
            off = f.tell()
            raw = f.readline()
            if not raw:
                break
            if not any(w.encode() in raw for w in _WANT):
                continue
            r = json.loads(raw)
            for d in r.get("decls", ()):
                if d.get("full_name") in _WANT:
                    out[d["full_name"]] = {"_off": off, "module": d.get("module", r.get("module")),
                                           "source_name": d.get("source_name", ""),
                                           "opens": d.get("opens") or [],
                                           "prefix_source": d.get("prefix_source") or ""}
    return out


def _init(want: set[str]) -> None:
    _WANT.update(want)


def _scan_file(path: str, want: set[str], workers: int) -> dict[str, dict[str, Any]]:
    size = os.path.getsize(path)
    step = size // (workers * 8) + 1
    got: dict[str, dict[str, Any]] = {}
    with mp.Pool(workers, initializer=_init, initargs=(want,)) as pool:
        for part in pool.imap_unordered(_scan, [(path, i, min(i + step, size))
                                                for i in range(0, size, step)]):
            for k, v in part.items():
                # An append log: the last line wins (WR-128).
                if k not in got or v["_off"] > got[k]["_off"]:
                    got[k] = v
    return got


def join_rows(rows_in: list[tuple[int, str, int | None]],
              by_ord: dict[int, dict[str, Any]], by_name: dict[str, dict[str, Any]],
              deps_by_key: dict[tuple[str, str], dict[str, Any]],
              deps_by_name: dict[str, dict[str, Any]]) -> list[tuple[int, str, dict, dict | None]]:
    """`(row, name, record, deps record)` for each `(row, name, decl_ord)` a shard shows.

    POSITIONAL when the shard carries provenance (`decl_ord`, the row's index among all of
    `records.jsonl`'s declarations): the record is the row's OWN, and its deps record is the one
    keyed `(module, name)`. A name is not a key on this corpus. On corpus_v5c 1,351 names are
    declared in several FLT environments, and a name-keyed join hands a row another declaration's
    module, opens and deps (Article 9). Without provenance, the name-keyed join is all there is.
    """
    out = []
    for row, name, ordv in rows_in:
        if ordv is not None and ordv in by_ord:
            rec = by_ord[ordv]
            d = deps_by_key.get((str(rec.get("module") or ""), name))
        else:
            rec = by_name.get(name, {})
            d = deps_by_name.get(name)
        out.append((row, name, rec, d))
    return out


def _scan_ords(path: str, ords: set[int]) -> dict[int, dict[str, Any]]:
    """The records of the given declaration ordinals, by one sequential pass (`iter_blocks`)."""
    from scmd.tok.corpus import iter_blocks
    got: dict[int, dict[str, Any]] = {}
    for d in iter_blocks(path, with_ord=True):
        o = int(d["_decl_ord"])
        if o in ords:
            got[o] = {"module": d.get("module", ""), "source_name": d.get("source_name", ""),
                      "opens": d.get("opens") or [], "prefix_source": d.get("prefix_source") or ""}
    return got


def database_bundle(database: str, members: dict[tuple[str, str], list[str]] | None,
                    subset_sha: str | None) -> dict[str, Any]:
    """Row 7's database bundle: every member's row as the database stores it (`members=None` takes
    every row, for a small database such as a fixture)."""
    from scmd.data.view.source import ScmdbTextLayer
    from scmd.lean.deps import lean_atoms

    fmt = json.loads((Path(database) / "MANIFEST.json").read_text(encoding="utf-8")).get("format")
    if fmt == "scmdb/5":
        # the Phase B release (v5e): the same text layer, read by the scmdb/5 layer the view reads
        from scmd.data.view.source2 import Scmdb5Layer
        layer = Scmdb5Layer(database)
    else:
        layer = ScmdbTextLayer(database)
    db = layer.db
    trows = {t["row"]: t for t in db.text_rows()}
    rows, found, atoms = [], set(), set()
    for r in (_rows5(layer, members) if fmt == "scmdb/5" else layer.rows()):
        name = layer.constant(r.const_id).name
        key = (r.module, name)
        if members is not None and key not in members:
            continue
        found.add(key)
        t = trows[r.row]
        st = db.render(t["c"], t["stmt"]) if t.get("stmt") else None
        local_names = sorted({_display(loc[3]) for loc in (st or {}).get("locals") or ()} |
                             {b for _, b in (t.get("renamed") or ())})
        rec = {"row": r.row, "name": name, "module": r.module, "status": r.status,
               "classes": [] if members is None else members[key],
               "target": None if r.statement is None else r.statement.text,
               "target_refs": None if r.statement is None else
               [[x.start, x.end, x.const_id, x.kind] for x in r.statement.refs],
               "proof": None if r.proof is None else r.proof.text,
               "proof_refs": None if r.proof is None else [[x.start, x.end, x.const_id, x.kind] for x in r.proof.refs],
               "locals": local_names}
        for text in (rec["target"], rec["proof"]):
            if text:
                atoms.update(a.text for a in lean_atoms(text))
        rows.append(rec)
    # the slice of the name table these texts could spell: a name equal to an atom, or ending in one
    table: dict[str, str] = {}
    n_consts = layer.consts.n if fmt == "scmdb/5" else len(db.constants)
    for i in range(n_consts):
        n = layer.name(i)
        parts = n.split(".")
        if any(".".join(parts[k:]) in atoms for k in range(len(parts))):
            table[n] = layer.module_of(i) if fmt == "scmdb/5" else db.constants[i]["module"]
    m = db.manifest
    return {"kind": "database", "database_id": db.database_id, "format": m.get("format"),
            "subset_sha256": subset_sha, "database": str(database),
            "declared_ambient": sorted((m.get("boundary") or {}).get("ambient_constants")
                                       or (list(layer.declared_ambient()) if fmt == "scmdb/5" else [])),
            "rows": rows, "absent": sorted(f"{mod}:{n}" for mod, n in set(members or ()) - found),
            "name_table": dict(sorted(table.items()))}


def _term_text(tok, ids) -> str:
    """A term-family stream as the checks read it: its symbols spaced, each name slot the sentinel,
    each S-expression keyword and each annotation payload written `%`. The keywords are a closed
    grammar class of 24 and an annotation payload's only words are option keys (`scmd.tok.cst.term`;
    `cst2k_spelled_constants` checks those keys against every constant's name), so neither can spell a
    constant; written out, Article 1's lexer would read `%lam` as the identifier `lam`."""
    syms = tok.decode_term([int(x) for x in ids])
    out = []
    for k, x in enumerate(syms):
        if x == "P":
            out.append(POINTER_SENTINEL)
        elif str(x).startswith("%") or (k and syms[k - 1] == "%mdata"):
            out.append("%")
        else:
            out.append(str(x))
    return " ".join(out)


#: The syntax classes a v5e view row's `syntax_spans` covers: those cst2k's spelled-constant
#: certification exempts (`tools/measure/cst2k_release.py` SPELLED_EXEMPT, minus `local`): a token of
#: Lean's table, a tactic name at a tactic head, and D6's declared words.
EXEMPT_CLASSES = frozenset({"token", "tactic", "label", "named_arg", "case", "option"})


def view_bundle(view: str, database: str, members: dict[tuple[str, str], list[str]],
                subset_sha: str, ambient: list[str], ambient_source: str) -> dict[str, Any]:
    """A v5e VIEW bundle (kind `view`): every subset member the view serves, as the MODEL reads it.

    - target and proof: the shard's streams decoded by the view's own tokenizer (cst2k), every name
      slot (pointer, core token, index token, `⟨self⟩`) the sentinel; a term-family target per
      `_term_text`;
    - slots: the example's slots at the reference load (arm `none`, seed 0, epoch 0; BASE and the
      context), each decoded segment by segment (its own view, then each companion), handles and
      markers as sentinels;
    - deps: the names of the constants the load shows as slots, which is what a v5e example carries
      as BASE (W, the distractors and the context); the arm `none` has no core;
    - deps_boundary_digest: the database the view reads, whose premise rule set the boundary
      (`database:<database_id>:<premise rule>`);
    - opens: the namespaces the declaration has active (`oracle2.row_namespaces`), for Article 1's
      resolver. Members the view does not serve are `absent`, by their database status."""
    import json as _json
    from scmd.data.view import splits2 as S
    from scmd.data.view.assemble2 import Arm, V5eAssembler
    from scmd.data.view.build2 import vocab_size
    from scmd.data.view.oracle2 import row_namespaces
    from scmd.data.view.shard2 import Shard2
    from scmd.data.view.source2 import Scmdb5Layer
    shard = Shard2(view, verify=True)
    man = shard.manifest
    layer = Scmdb5Layer(database, expect_database_id=man["view"]["database_id"])
    tok = shard.tokenizer()
    from scmd.data.view.spec2 import ViewSpec2
    vspec = ViewSpec2.from_dict(man["view"]["spec"])
    doc = _json.loads((Path(view) / "splits.json").read_text(encoding="utf-8"))
    # the reference load's distractor pool: a v5e view's rows train-side in `file` (the S43e subject);
    # a v6 view's splits are the five slices and carry no `file`, so its rows train-side in every
    # slice, the v6 run's own `data.split` (V01-g01)
    names = list(S.splits_of(doc)) if doc.get("format") == S.FORMAT_SLICES else ["file"]
    train = S.train_rows(doc, shard, names)
    # the view's own spec: its geometry (H, k_max) as before, and now its cutoff, buckets and draw
    # too, which on 545a1e67 are exactly the defaults this site used to rely on
    asm = V5eAssembler.from_spec(shard, Arm("none", ()), vspec, vocab_size=vocab_size(tok),
                                 self_id=tok.self_id, pool_rows=train, strict=False)
    pos = {int(c): i for i, c in enumerate(shard.const.tolist())}
    by_key = {(layer.module_of(c), layer.name(c)): c for c in pos}
    # the text rows of the members' constants only (a present member's opens, an absent one's
    # database status): a dict of every row of the v6a release (981,826) does not fit beside the view
    want = {by_key[k] if k in by_key else layer.by_display().get(k[1]) for k in members} - {None}
    status = {int(t["c"]): t for t in layer.db.text_rows() if int(t["c"]) in want}

    from scmd.tok.cst.decode import ids_to_symbols
    from scmd.tok.cst.symbols import render_spans
    from scmd.tok.cst.tokenizer import DEFAULT_DIR
    from scmd.data.vendor.scmdb_reader import display_parts
    art = Path(man["tokenizer"].get("artifact") or DEFAULT_DIR)
    sym = _json.loads((art / "symbols.json").read_text(encoding="utf-8"))
    cls_of = dict(zip(sym.get("keys", []), sym.get("classes", [])))
    if tok.alphabet.keys != sym.get("keys"):
        raise SystemExit("the committed cst2k symbols are not the view's tokenizer's")

    def text_spans(ids, family: int) -> tuple[str, list]:
        """The text, and the spans of the syntax symbols cst2k's certification exempts
        (`cst2k_release.SPELLED_EXEMPT`'s classes): `RowView.syntax_spans`."""
        ids = [int(x) for x in ids]
        if family == 1:
            return _term_text(tok, ids), []
        keys, slots = ids_to_symbols(ids, tok.alphabet, tok.token_view, tok.self_id)
        out, spans = render_spans(keys, [POINTER_SENTINEL] * len(slots))
        assert out == tok.decode(ids, [POINTER_SENTINEL] * len(slots))
        syn = [list(sp) for k, sp in zip(keys, spans)
               if k[0] == "s" and cls_of.get(k) in EXEMPT_CLASSES and any(ch.isalpha() for ch in k[1:])]
        return out, syn

    def text(ids, family: int) -> str:
        return text_spans(ids, family)[0]

    def slot_text(c: int) -> str:
        ids = shard.u("view", c)
        return " ".join(text(ids[a:b], int(f)) for a, b, _h, f, _cc in shard.segments(c))

    prule = "premise_rule_v3" if "premise_rule_v3" in layer.features else "premise_rule"
    rows, absent, absent_why = [], [], {}
    for (mod, name), classes in sorted(members.items()):
        c = by_key.get((mod, name))
        if c is None:
            cc = layer.by_display().get(name)
            st = status.get(cc, {}).get("status") if cc is not None else None
            absent.append(name)
            absent_why[name] = f"{mod}: " + (f"database status {st}" if st else "no database row")
            if st == "ok":
                absent_why[name] += " (refused by the view, counted in its accounting)"
            continue
        i = pos[c]
        a = asm.assemble(i, seed=0, epoch=0)
        proof_ids = [int(x) for x in shard.ex("proof", i)]
        t_text, t_syn = text_spans(shard.ex("target", i), int(shard.family[i]))
        p_text, p_syn = text_spans(proof_ids, 0)
        rows.append({
            "row": int(shard.row[i]), "name": name, "classes": classes, "module": mod,
            "source_name": name.rpartition(".")[2],
            "opens": sorted(row_namespaces(layer, status[c])), "prefix_source": "",
            "family": "print" if int(shard.family[i]) == 0 else "term",
            "target": t_text, "proof": p_text, "n_pointers": len(tok.name_slots(proof_ids)),
            "syntax_spans": {"target": t_syn, "proof": p_syn},
            "slots": [slot_text(x) for x in a.slot_consts],
            # each shown constant by its printed name and, for a private one, its kernel name too
            # (`_private.<module>.0.<name>`), the form an elaborator-side report keys it by
            "deps": sorted({layer.name(x) for x in a.slot_consts}
                           | {display_parts(layer.parts(x)) for x in a.slot_consts}),
            "deps_boundary_digest": f"database:{layer.database_id}:{prule}"})
    return {"kind": "view", "subset_sha256": subset_sha, "view": str(view),
            "view_id": man["view"]["view_id"], "database": str(database), "database_id": layer.database_id,
            "tokenizer_id": man["tokenizer"]["tokenizer_id"], "tokenizer_key": "cst2k",
            "load": {"arm": "none", "seed": 0, "epoch": 0},
            "declared_ambient": sorted(set(ambient)), "declared_ambient_source": ambient_source,
            "join": "(module, name) against the view's database", "rows": rows, "absent": sorted(absent),
            "absent_why": absent_why, "no_record_found": []}


def _rows5(layer, members):
    """The scmdb/5 rows of `members` only (`Scmdb5Layer.rows` builds every row of the release,
    an hour on Phase B): each member's statement and proof with their reference spans."""
    from types import SimpleNamespace
    from scmd.data.view.source import ScmdbTextLayer, _render_refs
    db = layer.db
    for t in db.text_rows():
        c = int(t["c"])
        if members is not None and (t["module"], layer.name(c)) not in members:
            continue
        recs = db.proof_records_of(t, ("occ", "tactic")) if t["status"] == "ok" else None
        proof = ScmdbTextLayer._proof(layer, t, recs)[0] if recs is not None else None
        r = layer.render(c, t["stmt"]) if t.get("stmt") else None
        st = None if r is None or r.get("text") is None else _render_refs(r)
        yield SimpleNamespace(row=int(t["row"]), const_id=c, module=t["module"], status=t["status"],
                              statement=st, proof=proof)


def _display(parts: Any) -> str:
    from scmd.data.vendor.scmdb_reader import display_parts
    return display_parts(parts)


def refuse_kind(body: dict[str, Any]) -> str | None:
    """Row 7(v): why a bundle is refused for its kind, or None. A database bundle carries no
    tokenizer, and does carry its `database_id` and spans; a shard or view bundle names its tokenizer."""
    kind = body.get("kind", "shard")
    if kind == "database":
        if "tokenizer_key" in body or "tokenizer_id" in body:
            return "a database bundle carries a tokenizer key: a database is tokenizer-agnostic (row 7)"
        if not body.get("database_id"):
            return "a database bundle without its database_id"
        if any(r.get("target_refs") is None for r in body.get("rows", ()) if r.get("target") is not None):
            return "a database bundle row without reference spans"
        return None
    if kind in ("shard", "view"):
        return None if body.get("tokenizer_key") else f"a {kind} bundle names no tokenizer"
    return f"unknown bundle kind {kind!r}"


def main() -> int:
    if "--view" in sys.argv:
        ap = argparse.ArgumentParser(description="a v5e view bundle (kind `view`)")
        ap.add_argument("--view", required=True)
        ap.add_argument("--database", required=True)
        ap.add_argument("--subset", required=True)
        ap.add_argument("--ambient", required=True, help="a JSON list of exact names ([] for none)")
        ap.add_argument("--out", required=True)
        a = ap.parse_args()
        subset = json.loads(Path(a.subset).read_text(encoding="utf-8"))
        members: dict[tuple[str, str], list[str]] = {}
        for cls, c in subset["classes"].items():
            for mm in c["members"]:
                members.setdefault((mm["module"], mm["full_name"]), []).append(cls)
        declared = json.loads(Path(a.ambient).read_text(encoding="utf-8"))
        body = view_bundle(a.view, a.database, members, subset["sha256"], declared, str(a.ambient))
        why = refuse_kind(body)
        if why:
            raise SystemExit(why)
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(body, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"view bundle: rows={len(body['rows'])} absent={len(body['absent'])} -> {a.out}")
        return 0
    if "--database" in sys.argv:
        ap = argparse.ArgumentParser(description="a database bundle (amendment row 7)")
        ap.add_argument("--database", required=True)
        ap.add_argument("--out", required=True)
        ap.add_argument("--subset", default=None)
        ap.add_argument("--all-rows", action="store_true", help="every row, for a small database")
        a = ap.parse_args()
        if bool(a.subset) == bool(a.all_rows):
            raise SystemExit("give exactly one of --subset and --all-rows")
        members, sha = None, None
        if a.subset:
            subset = json.loads(Path(a.subset).read_text(encoding="utf-8"))
            sha = subset["sha256"]
            members = {}
            for cls, c in subset["classes"].items():
                for mm in c["members"]:
                    members.setdefault((mm["module"], mm["full_name"]), []).append(cls)
        body = database_bundle(a.database, members, sha)
        why = refuse_kind(body)
        if why:
            raise SystemExit(why)
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(body, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        print(f"database bundle: rows={len(body['rows'])} absent={len(body['absent'])} "
              f"names={len(body['name_table'])} -> {a.out}")
        return 0
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    for k in ("subset", "shard", "records", "deps", "out"):
        ap.add_argument(f"--{k}", required=True)
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--ambient", default=None,
                    help="the corpus's declared ambient constants (Article 2(a)2): a JSON list of "
                         "exact names. REQUIRED: pass a file holding [] for a corpus that declares "
                         "none — every corpus built before amendment row 3")
    a = ap.parse_args()
    if a.ambient is None:
        raise SystemExit("--ambient is required (Article 6: a missing declaration is not an empty one)")
    declared = json.loads(Path(a.ambient).read_text(encoding="utf-8"))
    if not (isinstance(declared, list) and all(isinstance(x, str) for x in declared)):
        raise SystemExit("--ambient must hold a JSON list of exact constant names")

    subset = json.loads(Path(a.subset).read_text(encoding="utf-8"))
    member_class: dict[str, list[str]] = {}
    for cls, c in subset["classes"].items():
        for m in c["members"]:
            member_class.setdefault(m["full_name"], []).append(cls)
    want = set(member_class)

    manifest = json.loads(Path(a.shard, "manifest.json").read_text(encoding="utf-8"))
    vocab = int(manifest["geometry"]["vocab_size"])
    tok = _tokenizer_for(manifest["tokenizer_id"])
    reader = ShardReader(a.shard, check_geometry=False)

    records = _scan_file(a.records, want, a.workers)
    ords = reader.decl_ords()
    shown = [(i, n, None if ords is None else int(ords[i]))
             for i, n in enumerate(reader.decls) if n in want]
    by_ord = _scan_ords(a.records, {o for _, _, o in shown if o is not None}) if ords is not None else {}
    deps: dict[str, dict[str, Any]] = {}
    deps_by_key: dict[tuple[str, str], dict[str, Any]] = {}
    digest_by_key: dict[tuple[str, str], str | None] = {}
    digest: dict[str, str | None] = {}
    with open(a.deps, encoding="utf-8") as f:
        for line in f:
            if not any(w in line for w in want):
                continue
            r = json.loads(line)
            line_digest = _boundary_digest(r)
            for d in r.get("decls", ()):
                if d["full_name"] in want:
                    deps[d["full_name"]] = d
                    # The digest of the record the deps came from, never another line's.
                    digest[d["full_name"]] = _boundary_digest(d) or line_digest
                    key = (str(d.get("module") or r.get("module") or ""), d["full_name"])
                    deps_by_key[key] = d
                    digest_by_key[key] = _boundary_digest(d) or line_digest

    rows: list[dict[str, Any]] = []
    found: set[str] = set()
    for i, name, rec, d in join_rows(shown, by_ord, records, deps_by_key, deps):
        found.add(name)
        ex = reader.example(i)
        proof, n_ptr = _decode(tok, [int(x) for x in ex["proof"]], vocab)
        target, _ = _decode(tok, [int(x) for x in ex["target"]], vocab)
        slots = [_decode(tok, [int(x) for x in p], vocab)[0] for p in ex["premises"]]
        dkey = (str(rec.get("module") or ""), name)
        rows.append({
            "row": i, "name": name, "classes": member_class[name],
            "module": rec.get("module", ""), "source_name": rec.get("source_name", ""),
            "opens": rec.get("opens", []), "prefix_source": rec.get("prefix_source", ""),
            "target": target, "proof": proof, "n_pointers": n_ptr, "slots": slots,
            "deps": None if d is None else list(d.get("deps", [])),
            "deps_boundary_digest": (None if d is None else
                                     digest_by_key.get(dkey, digest.get(name))),
        })
    body = {"kind": "shard", "subset_sha256": subset["sha256"], "corpus_id": manifest["corpus_id"],
            "tokenizer_id": manifest["tokenizer_id"],
            "tokenizer_key": _tokenizer_key(manifest["tokenizer_id"]),
            "shard": str(a.shard), "records": str(a.records), "deps": str(a.deps),
            "declared_ambient": sorted(set(declared)), "declared_ambient_source": str(a.ambient),
            "join": "decl_ord" if ords is not None else "name",
            "rows": rows, "absent": sorted(want - found),
            "no_record_found": sorted(n for n in found if n not in records)}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(body, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"rows={len(rows)} members={len(want)} absent={len(body['absent'])} "
          f"no_record={len(body['no_record_found'])} -> {a.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
