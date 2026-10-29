"""The `[S43e]` keys of a built v5e view, measured by paths the builder does not take
(draft gate `doc/v5e-S43e-draft-2026-10-04.md`; the keys are named as it names them).

- **The database**: its id, its own validation (`VALIDATE.json`), its features, the share of text
  rows with a colon split, and of referenced definitions with equation lemmas.
- **Identity** (Q1, D10). A print-family target or slot is re-read from the database's render and
  must carry an identity verdict at level 0. A term-family stream is PARSED BACK from the shard's
  bytes (tokenizer symbols, holes as constants: `term.SExpr.parse`), its universe names renamed back,
  and its alpha digest must be the database's (`dag/alpha.b16`).
- **Article 14, per arm**: on assembled examples, every constant the proof writes must be a slot, a
  core token or the target, where W is re-derived from the DATABASE's occurrence records (the
  denoting spans of `proof_records_of`), not read from the shard.
- **The cutoff is independent of the proof** (NC-20): the context, recomputed from the target and BASE
  alone with the proof and W withheld (and BASE shuffled), is the assembled context.
- **Names**: every hole filled with its constant's name and spanned, NC-11's check over the decoded
  proof and print target finds no other constant; the proof's holes are its denoting spans one for
  one (`reference_violations`); `⟨c⟩` never stands for a shown constant.
- **Hygiene and context**: comments in decoded streams, `<unk>`, shown definitions carrying their
  equations, index overflow; report-only figures (families, out-of-context indices, context rows by
  role, K buckets, lengths, H by D1's rule, V).

The database re-derivations read whole MODULES: a seeded sample of modules, every emitted row of each
(`module_frac`), so each module's records are parsed once. The assembled measurements run on a seeded
sample of `n_rows` examples. Both samples are stated in the output.
"""
from __future__ import annotations

import collections
import json
import random
from pathlib import Path
from typing import Any, Sequence

from scmd.data.view import roles as RL
from scmd.data.view import term as T


def _q(xs, ps=(0.5, 0.9, 0.99, 1.0)):
    import numpy as np
    if len(xs) == 0:
        return None
    a = np.sort(np.asarray(xs))
    return [int(a[min(len(a) - 1, int(p * len(a)))]) if p < 1 else int(a[-1]) for p in ps]


def context_mismatch(asm, a, *, seed: int = 0, epoch: int = 0, shuffle_seed: int | None = None) -> bool:
    """NC-20 for one assembled load `a`, under WHATEVER cutoff policy `asm` runs: the context dealt
    again through `asm.context` from the target and BASE alone — the proof and W withheld, BASE
    re-handed as a shuffled set — then filtered and cut as `plan` does, differs from the load's
    context tier. Computed for every policy (`[S43e]` `cutoff_proof_independent`); before 2026-10-13
    it ran only under `sym_total` and read `true` for any other policy without checking anything."""
    s = asm.s
    base = [c for c, t in zip(a.slot_consts, a.tiers) if t != "context"]
    random.Random(a.i if shuffle_seed is None else shuffle_seed).shuffle(base)
    ctx = asm.context(a.i, a.const_id, frozenset(base), seed=seed, epoch=epoch)
    ctx = [x for x in ctx if x in s.u_pos and x != a.const_id][:asm.k_max - len(base)]
    got = {c for c, t in zip(a.slot_consts, a.tiers) if t == "context"}
    return set(ctx) != got


def parse_back(tok, ids, holes, layer, lparams) -> T.Store:
    """A term-family stream read back into a store, its universe names renamed back (`term`)."""
    syms, k = [], 0
    if hasattr(tok, "decode_term"):                 # cst2k: merged ids, its own inverse (O1)
        syms = tok.decode_term([int(x) for x in ids], [T.Hole(int(h)) for h in holes])
    else:
        for x in ids:
            x = int(x)
            if x == -1:
                syms.append(T.Hole(int(holes[k])))
                k += 1
            else:
                syms.append(tok.id_to_symbol(x))
    st = T.Store(layer.dag.names)
    r = T.SExpr().parse(syms, st, name_of_hole=lambda c: int(layer.consts.name[c]))
    inv = {T.universe_name(i): int(p) for i, p in enumerate(lparams)}
    st2, r2 = T.rename_levels(st, r, inv)
    return st2, r2


def definitional_share(opaque_path: str, shard) -> dict[str, Any]:
    """D5's bucket (`v5e.definitional_share`): the share of the view's rows whose proof NEEDS A BODY,
    i.e. fails with every candidate definition made opaque (the 4C stage's `opaque.all` is not
    `ok`; scmd-bench `scmdb/opaque.py`), over every row the view serves, and per family."""
    import hashlib
    raw = Path(opaque_path).read_bytes()
    needs: dict[int, bool] = {}
    for line in raw.splitlines():
        if line.strip():
            o = json.loads(line)
            needs[int(o["const"])] = str((o.get("opaque") or {}).get("all", "")) != "ok"
    fam = shard.family
    out: dict[str, Any] = {"path": str(opaque_path), "sha256": hashlib.sha256(raw).hexdigest(),
                           "level": "all (every candidate opaque)", "n_opaque_rows": len(needs)}
    counts = {"print": [0, 0], "term": [0, 0]}
    missing = 0
    for i, c in enumerate(shard.const.tolist()):
        v = needs.get(int(c))
        if v is None:
            missing += 1
            continue
        f = "print" if int(fam[i]) == 0 else "term"
        counts[f][0] += 1
        counts[f][1] += v
    n = sum(a for a, _ in counts.values())
    out.update({"rows": n, "rows_without_a_record": missing,
                "all": round(sum(b for _, b in counts.values()) / n, 6) if n else None,
                **{f: round(b / a, 6) if a else None for f, (a, b) in counts.items()},
                "needs_body_rows": {f: b for f, (_a, b) in counts.items()}})
    return out


#: the arms whose core is SHOWN (`V5eAssembler(core_shown=True)`, [S43h]'s switch): the v6
#: `ambient500` arm presents its 500 ambient constants like any other constant, so its audit is
#: assembled that way; every [S43f] arm hides its core
SHOWN_ARMS: tuple[str, ...] = ("ambient500",)


def audit(spec_path: str, view: str, database: str, *, n_rows: int = 20000, module_frac: float = 0.05,
          cores_dir: str | None = None, seed: int = 20261004, log=print,
          opaque: str | None = None, shown_arms: Sequence[str] = SHOWN_ARMS) -> dict[str, Any]:
    import numpy as np
    from scmd.data.compliance import RowView, comment_spans, unreferenced_occurrences
    from scmd.data.view import core as C
    from scmd.data.view import splits2 as S
    from scmd.data.view.assemble2 import Arm, V5eAssembler
    from scmd.data.view.build import _disjoint, written_span
    from scmd.data.view.shard2 import Shard2
    from scmd.data.view.source import ScmdbTextLayer, _render_refs
    from scmd.data.view.source2 import FAITHFUL, Scmdb5Layer
    from scmd.data.view.spec2 import ViewSpec2
    from scmd.lean.ambient import NameUniverse

    spec = ViewSpec2.load(spec_path)
    shard = Shard2(view, verify=True)
    man = shard.manifest
    layer = Scmdb5Layer(database, expect_database_id=man["view"]["database_id"])
    tok = shard.tokenizer()
    from scmd.data.view.build2 import vocab_size
    V = vocab_size(tok)
    from scmd.common.schemas import SPECIAL_TOKENS
    unk_id = getattr(tok, "unk_id", SPECIAL_TOKENS.index("<unk>"))
    out: dict[str, Any] = {"view_id": man["view"]["view_id"], "database_id": layer.database_id,
                           "tokenizer": man["tokenizer"], "stage": man["stage"],
                           "fallbacks": man["fallbacks"]}
    # ---- the database -------------------------------------------------------------------------
    val = json.loads((layer.path / "VALIDATE.json").read_text(encoding="utf-8"))
    out["v5e.database_id"] = layer.database_id
    out["v5e.db_verify_ok"] = bool(val.get("_summary", {}).get("ok"))
    out["v5e.db_row_check_kernel"] = "row_check_kernel" in layer.features
    n_seen = n_ac = n_ok = n_ok_ac = 0
    for t in layer.db.text_rows():
        if t["status"] in ("ok", "refused"):
            n_seen += 1
            n_ac += int(t.get("after_colon", -1)) >= 0
        if t["status"] == "ok":
            n_ok += 1
            n_ok_ac += int(t.get("after_colon", -1)) >= 0
    # over the SERVED rows (`ok`, the only ones a view can serve; ruled 2026-10-05). The reading over
    # `ok` and `refused` rows is kept beside it: a row refused `no_split` has no split by definition
    out["v5e.db_after_colon_frac"] = round(n_ok_ac / n_ok, 6) if n_ok else None
    out["db_after_colon_frac_ok_and_refused"] = round(n_ac / n_seen, 6) if n_seen else None
    out["db_after_colon_rows"] = {"ok": n_ok, "ok_with_split": n_ok_ac, "ok_and_refused": n_seen,
                                  "ok_and_refused_with_split": n_ac}
    k = layer.consts
    # D4's population, as scmd-bench's reader counts it (`referenced_definitions_have_equations`,
    # 248efc6) and the gate's "31,091 of 31,096" reads it: the showable definitions any row references
    # (any side), and one step down, the showable definitions in the statement of a constant a row
    # references. A definition has equations when `relations/equations.jsonl` lists it.
    eqs = layer.equations
    referenced: set[int] = set()
    shown: set[int] = set()
    stmt_defs: set[int] = set()
    for r in layer.db.rows():
        for c, role, side in r.get("references") or ():
            c = int(c)
            referenced.add(c)
            if role == "definition" and k.showable_definition(c):
                shown.add(c)
                if side & 1:
                    stmt_defs.add(c)
    step = {int(y) for x in referenced for y in k.type_refs(x).tolist()
            if k.showable_definition(int(y)) and k.db_role(int(y)) == "definition"} - shown
    pop = shown | step
    missing = sorted(c for c in pop if not eqs.get(c))
    out["v5e.db_referenced_definitions_with_equations_frac"] = round(1 - len(missing) / len(pop), 6) if pop else None
    out["db_referenced_definitions"] = {"referenced": len(shown), "statement_step": len(step),
                                        "missing": len(missing),
                                        "missing_first": [layer.name(c) for c in missing[:12]],
                                        "with_an_eqns_record": sum(1 for c in pop if k.eqns.get(c)),
                                        "validate": val.get("referenced_definitions_have_equations")}
    # the 4A audit's narrower reading (statement-side references only), kept for continuity
    out["db_statement_referenced_definitions_with_equations_frac"] = round(
        sum(1 for c in stmt_defs if eqs.get(c)) / len(stmt_defs), 6) if stmt_defs else None
    # the structures table, re-derived by the reader's verify that the release ships (VALIDATE.json)
    sr = val.get("structures_rederived")
    out["v5e.db_structures_rederived"] = None if sr is None else bool(sr.get("ok"))
    # rows the kernel-type check refused, by verdict (never served: the view takes `ok` rows only)
    by_check: dict[str, int] = {}
    for t in layer.db.text_rows():
        if t["status"] == "refused":
            by_check[str(t.get("check"))] = by_check.get(str(t.get("check")), 0) + 1
    out["db_refused_rows_by_check"] = dict(sorted(by_check.items(), key=lambda x: -x[1]))
    # ---- accounting (Article 7) ------------------------------------------------------------------
    st = man["stats"]
    out["accounting"] = {"rows_read": st["n_rows"], "emitted": st["n_emitted"], "refusals": st["refusals"],
                         "identity": st["n_rows"] == st["n_emitted"] + sum(st["refusals"].values())}
    log("database keys done")
    universe = NameUniverse(modules=dict(layer.name_table()), protected=frozenset(), private_modules={})
    from scmd.data.compliance import Ref as CRef

    def decoded(ids, holes):
        """A stream as text, every hole written as its constant's name, with the spans it stands at."""
        if hasattr(tok, "alphabet"):                # cst2k: render with each name, spans by symbol
            from scmd.tok.cst.decode import ids_to_symbols
            from scmd.tok.cst.symbols import render_spans
            keys, _slots = ids_to_symbols([int(x) for x in ids], tok.alphabet, tok.token_view, tok.self_id)
            names = [layer.name(int(h)) for h in holes]
            text, sp = render_spans(keys, names)
            hole_at = [sp[j] for j, k_ in enumerate(keys) if k_ == "P"]
            return text, tuple(CRef(a, b, int(h), "term") for (a, b), h in zip(hole_at, holes))
        text_, spans_, at, kk = [], [], 0, 0
        for x in ids:
            x = int(x)
            if x == -1:
                nm = layer.name(int(holes[kk]))
                spans_.append(CRef(at, at + len(nm), int(holes[kk]), "term"))
                kk += 1
            else:
                nm = tok.id_to_symbol(x)
            text_.append(nm)
            at += len(nm)
        return "".join(text_), tuple(spans_)

    def spells(c, text, spans, proof="", proof_spans=()) -> list:
        v = RowView(row=-1, name=layer.name(c), module=layer.module_of(c),
                    source_name=layer.name(c).rpartition(".")[2], target=text, proof=proof, n_pointers=0,
                    target_refs=spans, proof_refs=proof_spans)
        return unreferenced_occurrences(v, universe, layer.declared_ambient())

    # ---- identity ----------------------------------------------------------------------------------
    def print_identical(c, form, ids, holes) -> bool:
        """The stream decodes, holes filled with the span texts, to the database's faithful print
        byte for byte, and its holes name the print's denoting spans' constants in order."""
        r = layer.render(c, form)
        if not layer.faithful(r):
            return False
        tw = _render_refs(r)
        cuts = _disjoint([(*written_span(tw.text, x), x.const_id) for x in tw.refs if x.denotes])
        if [int(h) for h in holes] != [x for _, _, x in cuts]:
            return False
        return tok.decode([int(x) for x in ids], [tw.text[a:b] for a, b, _ in cuts]) == tw.text

    def term_identical(c, ids, holes) -> bool:
        try:
            st2, r2 = parse_back(tok, ids, holes, layer, k.lparams[c])
        except Exception:
            return False
        return st2.alpha(r2) == layer.dag.alpha_of(int(k.type_root[c]))

    n = len(shard)
    fam = shard.family
    ok_t = 0
    bad_examples: list = []
    for i in range(n):
        c = int(shard.const[i])
        ids, holes = shard.ex("target", i), shard.ex("target_holes", i)
        good = print_identical(c, "stmt", ids, holes) if fam[i] == 0 else term_identical(c, ids, holes)
        ok_t += good
        if not good and len(bad_examples) < 10:
            bad_examples.append((c, layer.name(c), "print" if fam[i] == 0 else "term"))
        if (i + 1) % 50000 == 0:
            log(f"target identity {i + 1}/{n}")
    out["v5e.target_identity_frac"] = round(ok_t / n, 6) if n else None
    out["target_identity_failures"] = bad_examples
    ok_s = n_seg = slot_spelled = slot_comments = 0
    slot_spelled_examples: list = []
    bad_slots: list = []
    seg_fam: collections.Counter = collections.Counter()
    for j, c in enumerate(shard.u_ids.tolist()):
        ids = shard.u("view", c)
        holes = shard.u("view_holes", c)
        if int(ids[0]) != -1 or int(holes[0]) != c:
            bad_slots.append((c, layer.name(c), "no own handle"))
            continue
        good = True
        for a, b, h0, f, cc in shard.segments(c):
            seg_ids = ids[a:b]
            nh = sum(1 for x in seg_ids if int(x) == -1)
            seg_holes = holes[h0:h0 + nh]
            # the print is the constant's sig render (else stmt), as the builder chose it
            r = layer.render(cc)
            form = r["form"] if r is not None else "sig"
            ok = print_identical(cc, form, seg_ids, seg_holes) if f == 0 else term_identical(cc, seg_ids, seg_holes)
            seg_fam["print" if f == 0 else "term"] += 1
            n_seg += 1
            if f == 0:
                # the segment decodes byte for byte to its faithful print (print_identical above), so
                # the names check reads the print with every span the database gives it: a notation
                # (D2) or a label (D6) is syntax, never a spelled name
                tw_ = _render_refs(layer.render(cc, form)) if ok else None
                t_, sp_ = (tw_.text, tw_.refs) if tw_ is not None else decoded(seg_ids, seg_holes)
                slot_comments += bool(comment_spans(t_))
                hits = spells(cc, t_, sp_)
                if hits:
                    slot_spelled += 1
                    if len(slot_spelled_examples) < 10:
                        slot_spelled_examples.append((layer.name(cc), [(h.token, h.shape) for h in hits][:3]))
            if not ok:
                good = False
                if len(bad_slots) < 10:
                    bad_slots.append((c, layer.name(c), cc, "print" if f == 0 else "term"))
        ok_s += good
        if (j + 1) % 50000 == 0:
            log(f"slot identity {j + 1}/{len(shard.u_ids)}")
    nu = len(shard.u_ids)
    out["v5e.slot_identity_frac"] = round(ok_s / nu, 6) if nu else None
    out["slot_identity"] = {"slots": nu, "segments": n_seg, "segment_families": dict(seg_fam),
                            "failures": bad_slots}
    out["slot_print_segments_spelling_a_name"] = slot_spelled
    out["slot_print_segments_with_a_comment"] = slot_comments
    out["slot_spelled_examples"] = slot_spelled_examples
    log("identity done", out["v5e.target_identity_frac"], out["v5e.slot_identity_frac"])
    # ---- lengths, families -------------------------------------------------------------------------
    tl = np.diff(shard._ex["target"][1])
    pl = np.diff(shard._ex["proof"][1])
    ul = shard.u_len()
    out["lengths_symbols"] = {
        "target": {"q50_q90_q99_max": _q(tl), "share_over_lt": round(float((tl > spec.lt).mean()), 6),
                   "print": _q(tl[fam == 0]), "term": _q(tl[fam == 1])},
        "proof": {"q50_q90_q99_max": _q(pl), "share_over_ly": round(float((pl > spec.ly).mean()), 6)},
        "slot": {"q50_q90_q99_max": _q(ul), "share_over_lp": round(float((ul > spec.lp).mean()), 6),
                 "print": _q(ul[shard.u_family == 0]), "term": _q(ul[shard.u_family == 1])},
        "geometry": {"lt": spec.lt, "ly": spec.ly, "lp": spec.lp}}
    out["v5e.family_shares"] = {
        "targets": {"print": round(float((fam == 0).mean()), 6), "term": round(float((fam == 1).mean()), 6)},
        "slots_universe": {"print": round(float((shard.u_family == 0).mean()), 6),
                           "term": round(float((shard.u_family == 1).mean()), 6)}}
    out["v5e.V"] = V
    out["v5e.unk_rows"] = int(sum(1 for i in range(n) if (shard.ex("target", i) == unk_id).any()
                                  or (shard.ex("proof", i) == unk_id).any()))
    roles = shard.u_role
    defs = roles == RL.DEFINITION
    out["universe_definitions_with_equations_frac"] = round(float((shard.u_comp[defs] & 1).astype(bool).mean()), 6) \
        if defs.any() else None
    inds = (roles == RL.INDUCTIVE) | (roles == RL.CLASS)
    out["universe_inductives_with_ctors_frac"] = round(float(((shard.u_comp[inds] >> 1) & 1).astype(bool).mean()), 6) \
        if inds.any() else None
    # ---- splits and cores -----------------------------------------------------------------------
    doc = json.loads((Path(view) / "splits.json").read_text(encoding="utf-8"))
    out["splits"] = {"stats": doc["stats"], **doc.get("audit", {})}
    for key in ("v5e.alpha_dups_within_train", "v5e.cross_split_alpha_twins", "v5e.novel_premises_auc_deviation"):
        out[key] = doc.get("audit", {}).get(key)
    train = S.train_rows(doc, shard, list(S.splits_of(doc)))
    by_name = {v["name"]: c for c, v in shard.consts.items()}
    uid_of = {c: v["uid"] for c, v in shard.consts.items()}
    arms = {}
    for arm in spec.arms:
        core = C.load_arm(arm, cores_dir)
        ids, missing = core.resolve(by_name, uid_of)
        arms[arm] = (Arm(arm, tuple(ids)), missing)
    out["cores"] = {a: {"n": len(v[0].core), "unresolved": v[1][:20], "n_unresolved": len(v[1])}
                    for a, v in arms.items()}
    # ---- Article 14 over EVERY row, statically: each W member has a slot view, and |W \ core| fits
    #      k_max, which is what assembly needs to put every one of them in BASE (it raises otherwise)
    wf, wo = shard._ex["w"]
    has_view = np.isin(np.asarray(wf), shard.u_ids)
    per_row_missing = np.add.reduceat(~has_view, wo[:-1]) if len(wf) else np.zeros(n, dtype=int)
    per_row_missing = np.where(np.diff(wo) > 0, per_row_missing, 0)
    out["article14_static"] = {"rows": n, "rows_with_a_W_member_without_a_slot_view": int((per_row_missing > 0).sum()),
                               "rows_with_W_over_k_max": int((np.diff(wo) > spec.k_max).sum())}
    # ---- assembled measurements, per arm ---------------------------------------------------------
    rng = random.Random(seed)
    sample = sorted(rng.sample(range(n), min(n_rows, n)))
    out["assembled_sample"] = {"n_rows": len(sample), "seed": seed, "epoch": 0, "load_seed": 0}
    _lemmas: dict[int, bool] = {}

    def has_lemmas(c: int) -> bool:
        """Lean gave definition `c` at least one equation lemma (its companions' source)."""
        if c not in _lemmas:
            _lemmas[c] = bool(layer.defining_equations(int(c)))
        return _lemmas[c]

    # a definition that has lemmas but carries none: are its lemmas encodable at all? Each lemma's
    # view is re-made by the builder's own path (print if faithful, else the kernel term); a lemma
    # neither encodes is UNENCODABLE (a string literal, a payload that spells names, a word under
    # the floor), counted and reported, not failed (ruling of 2026-10-05)
    _unenc: dict[int, list | None] = {}
    _builder: list = []

    def unencodable_lemmas(c: int) -> list | None:
        """None when some lemma of `c` encodes; else each lemma with why it does not."""
        if c in _unenc:
            return _unenc[c]
        if not _builder:
            from scmd.data.view.build2 import ViewBuilder2
            _builder.append(ViewBuilder2(layer, spec, tok, log=lambda *a: None))
        b = _builder[0]
        why = []
        for e in layer.defining_equations(int(c)):
            if b.view(int(e)) is not None:
                _unenc[c] = None
                return None
            try:
                b.tok.encode(b.term_stream(b.term_symbols(int(e)).symbols))
                why.append((layer.name(int(e)), "encodes?"))
            except Exception as ex:  # noqa: BLE001 — the reason is the record
                why.append((layer.name(int(e)), str(getattr(ex, "reason", type(ex).__name__))))
        _unenc[c] = why
        return why
    out["shown_arms"] = sorted(a for a in arms if a in shown_arms)
    for arm_name, (arm, _) in arms.items():
        asm = V5eAssembler.from_spec(shard, arm, spec, vocab_size=V, self_id=tok.self_id, pool_rows=train,
                                     strict=False, core_shown=arm_name in shown_arms)
        ok_w = 0
        ks: collections.Counter = collections.Counter()
        ctx_roles: collections.Counter = collections.Counter()
        ooc, nconst, anon, ovf, fn_bad, cut = [], [], 0, 0, 0, 0
        nconst_lp: list[int] = []
        sizes: dict[str, list[int]] = {"slots": [], "gold": [], "distractors": [], "context": []}
        shown_defs = shown_defs_eq = 0
        shown_asked = shown_asked_eq = 0
        shown_lemmas = shown_lemmas_eq = 0
        no_lemmas: collections.Counter = collections.Counter()
        unenc_slots: collections.Counter = collections.Counter()
        indep_bad = 0
        for i in sample:
            a = asm.assemble(i, seed=0, epoch=0)
            ok_w += a.diag.get("write_set_missing", 0) == 0
            ks[a.k] += 1
            sizes["slots"].append(len(a.slot_consts))
            sizes["gold"].append(a.diag.get("gold", 0))
            sizes["distractors"].append(a.diag.get("distractors", 0))
            sizes["context"].append(a.diag.get("context", 0))
            anon += a.diag.get("anon_on_shown_constant", 0)
            ovf += a.diag.get("overflow_consts", 0) > 0
            ooc.append(a.diag.get("out_of_context_indices", 0))
            cut += a.diag.get("context_cut", 0)
            hs = [np.asarray(s.ex("target_holes", i)) for s in (shard,)] + \
                [np.asarray(shard.u("view_holes", c)) for c in a.slot_consts]
            allc = np.unique(np.concatenate(hs)) if hs else np.empty(0)
            nconst.append(int(len(allc)) - int(np.isin(allc, list(arm.core_set)).sum()) if arm.core_set
                          else int(len(allc)))
            # what a model with the spec's Lt / Lp reads: the holes inside the first lt target tokens and
            # the first lp tokens of each slot (the symbols stage cuts nothing; collate does)
            tt = np.asarray(shard.ex("target", i))[:spec.lt]
            cut_h = [np.asarray(shard.ex("target_holes", i))[:int((tt == -1).sum())]]
            for c in a.slot_consts:
                vv = np.asarray(shard.u("view", c))[:spec.lp]
                cut_h.append(np.asarray(shard.u("view_holes", c))[:int((vv == -1).sum())])
            allc2 = np.unique(np.concatenate(cut_h))
            nconst_lp.append(int(len(allc2)) - (int(np.isin(allc2, list(arm.core_set)).sum()) if arm.core_set else 0))
            for j, c in enumerate(a.slot_consts):
                if arm_name == "none":
                    u = np.asarray(shard.u("view", c))
                    f = np.asarray(a.premises[j])
                    m = u != -1
                    if len(u) != len(f) or not np.array_equal(u[m], f[m]):
                        fn_bad += 1
                if a.tiers[j] == "context":
                    ctx_roles[RL.NAMES[shard.role_of(c)]] += 1
                if shard.role_of(c) == RL.DEFINITION:
                    shown_defs += 1
                    has_eq = int(shard.u_comp[shard.u_pos[c]]) & 1
                    shown_defs_eq += has_eq
                    if layer.consts.asks_equations(c):
                        shown_asked += 1
                        shown_asked_eq += has_eq
                    if has_lemmas(c):
                        if not has_eq and unencodable_lemmas(c) is not None:
                            unenc_slots[c] += 1
                        else:
                            shown_lemmas += 1
                            shown_lemmas_eq += has_eq
                    else:
                        no_lemmas[c] += 1
            if arm_name == "none":
                # NC-20: the context from the target and BASE alone, proof and W withheld, BASE
                # shuffled, through the assembler's one `context()` — for every cutoff policy
                indep_bad += context_mismatch(asm, a, seed=0, epoch=0)
        m = len(sample)
        out[f"v5e.write_set_in_base_frac.{arm_name}"] = round(ok_w / m, 6) if m else None
        out[f"arm.{arm_name}"] = {"k_buckets": dict(sorted(ks.items())), "anon_on_shown_constant": anon,
                                  "per_example_q50_q90_q99_max": {k_: _q(v_) for k_, v_ in sizes.items()},
                                  "examples_with_overflow": ovf, "context_cut": cut,
                                  "slot_not_function_of_constant": fn_bad,
                                  "out_of_context_indices_q50_q90_q99_max": _q(ooc),
                                  "constants_per_example_q50_q90_q99_max": _q(nconst),
                                  "constants_per_example_within_lt_lp_q50_q90_q99_max": _q(nconst_lp),
                                  "context_rows_by_role": dict(ctx_roles.most_common()),
                                  "shown_definitions": shown_defs,
                                  "shown_definitions_with_equations": shown_defs_eq,
                                  "shown_definitions_asked": shown_asked,
                                  "shown_definitions_asked_with_equations": shown_asked_eq,
                                  "pool_fallbacks": dict(asm.pool.fallbacks)}
        if arm_name == "none":
            out["v5e.anon_on_shown_constant"] = anon
            out["v5e.index_overflow_frac"] = round(ovf / m, 6) if m else None
            out["v5e.out_of_context_indices"] = _q(ooc)
            out["v5e.context_rows_by_role"] = dict(ctx_roles.most_common())
            # D4's population (`Constants.asks_equations`): what the database's equations rule asks
            # Lean about; every slot whose role is `definition` is reported beside it
            # the signed reading (2026-10-04): over the shown definitions that HAVE lemmas (Lean gave
            # the definition at least one, `defining_equations`); the ones Lean gives none are
            # counted apart, as distinct constants, in `v5e.shown_definitions_without_lemmas`
            # over the shown definitions whose lemmas are ENCODABLE (ruled 2026-10-05); those whose
            # every lemma is unencodable are `v5e.shown_definitions_unencodable_lemmas`
            out["v5e.shown_definitions_with_equations_frac"] = round(shown_lemmas_eq / shown_lemmas, 6) \
                if shown_lemmas else None
            out["shown_definitions_with_lemmas"] = {"slots": shown_lemmas, "carrying_equations": shown_lemmas_eq,
                                                    "population": "shown definitions whose lemmas are encodable"}
            out["v5e.shown_definitions_unencodable_lemmas"] = len(unenc_slots)
            out["shown_definitions_unencodable_lemmas"] = {
                "constants": len(unenc_slots), "slots": sum(unenc_slots.values()),
                "by_reason": dict(collections.Counter(w for c in unenc_slots for _n, w in (_unenc[c] or ()))),
                "each": {layer.name(c): _unenc[c] for c in sorted(unenc_slots)}}
            out["v5e.shown_definitions_without_lemmas"] = len(no_lemmas)
            in_d4 = [c for c in no_lemmas if layer.consts.asks_equations(c)]
            out["shown_definitions_without_lemmas"] = {
                "constants": len(no_lemmas), "slots": sum(no_lemmas.values()),
                "constants_in_d4_population": len(in_d4),
                "d4_population": sorted(layer.name(c) for c in in_d4)[:40],
                "outside_d4_first": [layer.name(c) for c, _n in no_lemmas.most_common(20)
                                     if not layer.consts.asks_equations(c)]}
            # the 4A/build-5 stand-in reading, kept for continuity: D4's population as the denominator
            out["shown_d4_definitions_with_equations_frac"] = round(shown_asked_eq / shown_asked, 6) \
                if shown_asked else None
            out["shown_view_definitions_with_equations_frac"] = round(shown_defs_eq / shown_defs, 6) \
                if shown_defs else None
            out["v5e.cutoff_proof_independent"] = indep_bad == 0
            out["cutoff_proof_independent_mismatches"] = indep_bad
            arr = np.asarray(nconst)
            shares = {h: round(float((arr > h).mean()), 6) for h in (256, 384, 400, 512, 1024)}
            arr_lp = np.asarray(nconst_lp)
            out["index_overflow_share_by_H_within_lt_lp"] = {
                h: round(float((arr_lp > h).mean()), 6) for h in (128, 256, 384, 400, 512, 1024)}
            from scmd.data.view.index import power_of_two_rule
            out["index_overflow_share_by_H"] = shares
            out["v5e.H"] = power_of_two_rule({h: s for h, s in shares.items() if h & (h - 1) == 0})
        log(f"arm {arm_name} done: W in base {out[f'v5e.write_set_in_base_frac.{arm_name}']}")
    # ---- database re-derivation over a sample of modules: W, references, names, comments -----------
    pos_of = {int(c): i for i, c in enumerate(shard.const.tolist())}
    mods = sorted({shard.modules[int(m)] for m in shard.module.tolist()})
    rngm = random.Random(seed + 1)
    take = set(rngm.sample(mods, max(1, int(module_frac * len(mods)))))
    asm_by_arm = {a: V5eAssembler.from_spec(shard, arms[a][0], spec, vocab_size=V, self_id=tok.self_id,
                                            pool_rows=train, strict=False, core_shown=a in shown_arms) for a in arms}
    n_db, w_ok = 0, {a: 0 for a in arms}
    ref_bad = spelled = comments = proof_text_mismatch = 0
    ref_examples, spelled_examples = [], []
    texts = layer.db.text_rows()
    for kr in layer.db.rows():
        t = next(texts)
        if t["module"] not in take or t["status"] != "ok":
            continue
        i = pos_of.get(int(t["c"]))
        if i is None:
            continue
        recs = layer.db.proof_records_of(t, ("occ", "tactic"))
        proof, _ = ScmdbTextLayer._proof(layer, t, recs)
        c = int(t["c"])
        den = [r for r in proof.refs if r.denotes]
        w_db = {r.const_id for r in den} - {c}
        n_db += 1
        for a_name, asm in asm_by_arm.items():
            a = asm.assemble(i, seed=0, epoch=0)
            if w_db <= set(a.slot_consts) | asm.core | {c}:
                w_ok[a_name] += 1
        cuts = _disjoint([(*written_span(proof.text, r), r.const_id) for r in den])
        want = collections.Counter(x for _, _, x in cuts)
        got = collections.Counter(int(x) for x in shard.ex("proof_holes", i))
        if want != got:
            ref_bad += 1
            if len(ref_examples) < 10:
                ref_examples.append((layer.name(c), dict(want - got), dict(got - want)))
        # names: the shard's proof, each hole written as the database wrote it, must BE the database's
        # proof byte for byte (a hole the tokenizer trims, `@x` or `.mk`, writes the trimmed text);
        # then NC-11 reads that text with every span the database gives it (labels, notation and
        # options are syntax), and the print target likewise
        written = [proof.text[a:b] for a, b, _ in cuts]
        if hasattr(tok, "table"):
            written = [w.lstrip("@") for w in written]
            written = [w[1:] if w.startswith(".") else w for w in written]
        pids = [int(x) for x in shard.ex("proof", i)]
        if tok.decode(pids, written) != proof.text:
            proof_text_mismatch += 1
        ttext, tspans = "", ()
        if shard.family[i] == 0:
            tw_ = _render_refs(layer.render(c, "stmt"))
            ttext, tspans = tw_.text, tw_.refs
        ptext = proof.text
        v = RowView(row=int(t["row"]), name=layer.name(c), module=t["module"],
                    source_name=layer.name(c).rpartition(".")[2], target=ttext, proof=ptext, n_pointers=0,
                    target_refs=tspans, proof_refs=proof.refs)
        hits = unreferenced_occurrences(v, universe, layer.declared_ambient())
        if hits:
            spelled += 1
            if len(spelled_examples) < 10:
                spelled_examples.append((layer.name(c), [(h.part, h.token, h.shape) for h in hits][:5]))
        if comment_spans(ptext) or comment_spans(ttext):
            comments += 1
    out["database_sample"] = {"modules": len(take), "of_modules": len(mods), "rows": n_db, "seed": seed + 1}
    for a in arms:
        out[f"write_set_in_base_frac_db.{a}"] = round(w_ok[a] / n_db, 6) if n_db else None
    out["v5e.reference_violations"] = ref_bad + proof_text_mismatch
    out["proof_text_mismatch"] = proof_text_mismatch
    out["reference_violation_examples"] = ref_examples
    out["v5e.spelled_names"] = spelled + slot_spelled
    out["spelled_names_rows_sampled"] = spelled
    out["spelled_name_examples"] = spelled_examples
    out["v5e.view_comment_rows"] = comments + slot_comments
    out["view_comment_rows_sampled"] = comments
    out["v5e.gold_oracle_whole_view_frac"] = None
    out["gold_oracle_missing"] = (
        "not run: needs scmd/lean/v5e_verify.py (only scmd/lean/ talks to Lean) wrapping scmd-bench's "
        "kernel-mode rowcheck (ae1a1b8+, scmd-oracle built at v4.33.1), a workspace that elaborates "
        "v5e-mathlibonly's modules on node1, and a Lean slot free of B-7; and on 4A a term-family "
        "target's proof was checked against its print, not its kernel type (no row_check_kernel)")
    if opaque:
        ds = definitional_share(opaque, shard)
        out["v5e.definitional_share"] = {"all": ds["all"], "print": ds["print"], "term": ds["term"]}
        out["definitional_share"] = ds
    else:
        out["v5e.definitional_share"] = None
    log("database re-derivation done", n_db)
    return out
