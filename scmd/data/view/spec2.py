"""A v5e view spec (`config/views/<name>.toml`, format `scmd-view/2`): every decision a v5e view makes,
in one committed file, folded into its `view_id` with the code and the tokenizer.

    [view]        name, database_id (64 hex; NC-14)
    [database]    needs = [features]; [database.fallbacks] feature = "<weaker source>" (source2.FALLBACKS)
    [tokenizer]   key ("standin-base" or "cst2k"), stage ("symbols" | "encode"), artifact (a cst2k
                  artifact directory relative to the repo, default `scmd/tok/artifacts/cst2k`; the v6
                  refit lives beside it as `cst2k_v6`, and the training side resolves the one the
                  view names)
    [geometry]    lt, ly, lp, k_max, k_buckets, index_pool (H), refuse (geometry refusals at build),
                  proof_eos (refuse a proof at ly - 1: the training side appends an `<eos>`)
    [target]      families: ["print", "term"] (D9's hybrid) or ["term"]
    [term]        strip_mdata, drop_autoparam (named lossy transforms; off keeps identity), budget
    [cutoff]      policy ("sym_total" | "p5" | "sym_deep"), budget (c_max); `sym_deep` only: total
                  (the context's size after phase 2, >= budget), late_target (deal the target's own
                  `late` list in phase 2; false is the pre-registered fallback 1)
    [distractors] draw ("F" | "U" | "H_match" | "H_top"), report (draws measured beside the default)
    [companions]  equations (bool), ctors_max, marker ("auto" | "term" | "newline": what separates a
                  slot's companions; `auto` is the term family's `%eqn`/`%ctor` when the tokenizer has a
                  term entry, else a width-0 layout symbol, which no faithful print and no term holds);
                  arm 3, all off by default: fields (a structure's parent projections, subobject first,
                  then its fields in declaration order, each behind the width-0 line break), fields_max,
                  fields_first (before the constructor), owner (a projection carries its structure's
                  view behind `%proj`), instance_equations (an instance carries its equation lemmas)
    [universe]    arm 3, all off by default: depth2 (every universe row's D1 rows enter), instances
                  ("none" | "referenced": the instances and projections the targets' and the universe
                  rows' own views reference enter, one round), parents (a structure's parent structures
                  enter), late (write each row's `late` list, `deep/`, which `sym_deep` deals)
    [filters]     statuses, dedup ("alpha" | "none"); the v6 ROW filters, all off by default (a v5e
                  spec reads as before): modules (database `select` globs, `A.B` exact or `A.B.**`
                  strict descendants; a row of any other module is `filter:family:<root>`),
                  exclude_private (`filter:private`), skip = {path, sha256, note} (a jsonl of `{c, module}`
                  rows, `filter:uncertified`; the file's sha256 is checked at load; `note` records the
                  certification state the list was frozen at — one skip list per generation),
                  exclude_unjudged (the `sufficiency.jsonl` rows marked `"unjudged": true`,
                  line-aligned with rows.jsonl and checked by target name; `filter:unjudged`).
                  Every one is folded into the view_id through the spec's raw table.
    [fields]      binder_links (off by default): carry each text row's `proof_locals` / `stmt_locals`
                  as token ranges, `examples/proof_links` and `examples/stmt_links`
                  (`[first, last, binder_idx, is_binder]`); needs the database feature `binder_links`.
                  A6 (X-083 phase 2, ruling R15), all off by default: view_links (V-1: every universe
                  segment's binder links, `universe/view_links`), stmt_term_links (V-2: a term target's
                  links, its spine binders keyed by the database's statement binder ids,
                  `examples/stmt_term_links`; needs binder_links), local_links = {path, sha256} (V-3/V-4:
                  scmd-bench's sidecar of anonymous-`this` and `where`/`let rec` helper links, its
                  sha256 checked at load and folded into the view_id with the table; needs binder_links)
    [dv]          A6's dynamic vocabulary (X-083), read by the A6 source, not the build: capacity (|D|, R7),
                  stubs (R13), couple_decl_uses (R14)
    [splits]      seed, file_frac, novel_frac, frozen, frozen_exclude, novel_auc_max; or, for a v6
                  view, scheme = "slices" with the five database-level slices (`splits2.assign_slices`)
    [cores]       arms
"""
from __future__ import annotations

import hashlib
import json
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Mapping, Sequence

from scmd.data.view.source2 import FALLBACKS

FORMAT = "scmd-view/2"
FEATURES = ("premise_rule_v3", "relations", "text_layer", "row_check_kernel", "eqns", "structures")
#: The v6a (scmdb/5, Phase C) features a spec may ALSO name in `needs`. They are not in `FEATURES`,
#: which is the default `needs` of a spec that names none, so a v5e spec keeps reading its release.
FEATURES_V6 = ("binder_links", "locals_dense", "proj_struct_refs")
KNOWN_FEATURES = FEATURES + FEATURES_V6
#: `[filters] modules`: the database's `select` globs (scmd-bench `scmdb/spec.py`): `A.B` is exactly
#: that module, `A.B.**` every STRICT descendant (never A.B itself), `**` every module.
ALL_MODULES = "**"


class SpecError(ValueError):
    pass


@dataclass(frozen=True)
class ViewSpec2:
    name: str
    database_id: str
    needs: tuple[str, ...]
    fallbacks: Mapping[str, str]
    tokenizer: str
    stage: str
    lt: int
    ly: int
    lp: int
    k_max: int
    k_buckets: tuple[int, ...]
    index_pool: int
    refuse_geometry: bool
    #: a proof's stream is refused at `ly - 1`, so the `<eos>` the training side appends still fits
    proof_eos: bool
    families: tuple[str, ...]
    strip_mdata: bool
    drop_autoparam: bool
    term_budget: int
    cutoff: str
    c_max: int
    draw: str
    report_draws: tuple[str, ...]
    equations: bool
    ctors_max: int
    companion_marker: str
    statuses: tuple[str, ...]
    dedup: str
    splits: Mapping[str, Any]
    arms: tuple[str, ...]
    raw: Mapping[str, Any] = field(default_factory=dict)
    # ---- arm 3 (`[S43h]` none_deep); every default is OFF, so an older spec reads as before ----
    c_total: int | None = None
    late_target: bool = True
    fields: bool = False
    fields_max: int = 16
    fields_first: bool = True
    owner: bool = False
    instance_equations: bool = False
    depth2: bool = False
    instances: str = "none"
    parents: bool = False
    late: bool = False
    # ---- v6 (corpus v6a, option C); every default is OFF, so a v5e spec reads as before ----
    #: `[tokenizer] artifact`: the cst2k artifact directory, relative to the repo; None is the default
    tokenizer_artifact: str | None = None
    #: `[filters] modules`: None keeps every module (no family filter)
    modules: tuple[str, ...] | None = None
    exclude_private: bool = False
    #: `[filters] skip`: `{"path": ..., "sha256": ...}` of a `{c, module}` jsonl, or None
    skip: Mapping[str, str] | None = None
    exclude_unjudged: bool = False
    #: `[fields] binder_links`
    binder_links: bool = False
    #: A6 (R15): `[fields] view_links` (V-1), `stmt_term_links` (V-2), `local_links` (V-3/V-4 sidecar)
    view_links: bool = False
    stmt_term_links: bool = False
    local_links: Mapping[str, str] | None = None
    #: `[dv]`: capacity, stubs, couple_decl_uses; None for a view that is not A6's
    dv: Mapping[str, Any] | None = None

    @property
    def row_filters_on(self) -> bool:
        """Any v6 row filter is set (a v5e spec: False)."""
        return (self.modules is not None or self.exclude_private or self.skip is not None
                or self.exclude_unjudged)

    @property
    def extensions(self) -> dict[str, Any]:
        """The arm-3 switches that are ON (what the manifest lists as `extensions`); {} for a view
        built before them, whose manifest then carries no such key."""
        out: dict[str, Any] = {}
        if self.fields:
            out["fields"] = {"fields_max": self.fields_max, "fields_first": self.fields_first}
        if self.owner:
            out["owner"] = True
        if self.instance_equations:
            out["instance_equations"] = True
        if self.depth2:
            out["depth2"] = True
        if self.instances != "none":
            out["instances"] = self.instances
        if self.parents:
            out["parents"] = True
        if self.late:
            out["late"] = True
        return out

    @classmethod
    def load(cls, path: str | Path) -> "ViewSpec2":
        return cls.from_dict(tomllib.loads(Path(path).read_text(encoding="utf-8")))

    @classmethod
    def from_dict(cls, raw: Mapping[str, Any]) -> "ViewSpec2":
        v = raw.get("view") or {}
        db = str(v.get("database_id", ""))
        if len(db) != 64 or any(c not in "0123456789abcdef" for c in db):
            raise SpecError(f"[view] database_id must be a 64-hex scmdb database_id, got {db!r}")
        d = raw.get("database") or {}
        needs = tuple(d.get("needs", FEATURES))
        unknown = set(needs) - set(KNOWN_FEATURES)
        if unknown:
            raise SpecError(f"[database] needs names unknown features {sorted(unknown)}")
        fb = {str(k): str(x) for k, x in (d.get("fallbacks") or {}).items()}
        for k, x in fb.items():
            if FALLBACKS.get(k) != x:
                raise SpecError(f"[database.fallbacks] {k} = {x!r}: the only weaker source for {k} is "
                                f"{FALLBACKS.get(k)!r}")
        t = raw.get("tokenizer") or {}
        g = raw.get("geometry") or {}
        stage = str(t.get("stage", "symbols"))
        if stage not in ("symbols", "encode"):
            raise SpecError(f"[tokenizer] stage must be 'symbols' or 'encode', got {stage!r}")
        k_buckets = tuple(int(k) for k in g.get("k_buckets", (16, 32, 64, 128)))
        k_max = int(g.get("k_max", 128))
        H = int(g.get("index_pool", 512))
        if max(k_buckets) != k_max or H < k_max:
            raise SpecError(f"[geometry] the largest K bucket must be k_max and index_pool >= k_max: "
                            f"{k_buckets}, k_max {k_max}, H {H}")
        tg = raw.get("target") or {}
        fams = tuple(tg.get("families", ("print", "term")))
        if not set(fams) <= {"print", "term"} or "term" not in fams:
            raise SpecError(f"[target] families must include 'term' (every statement has a kernel term): {fams}")
        tm = raw.get("term") or {}
        cu = raw.get("cutoff") or {}
        policy = str(cu.get("policy", "sym_total"))
        if policy not in ("sym_total", "p5", "sym_deep"):
            raise SpecError("[cutoff] policy must be 'sym_total', 'p5' or 'sym_deep'")
        c_max = int(cu.get("budget", 64))
        c_total = cu.get("total")
        if policy == "sym_deep":
            if c_total is None or int(c_total) < c_max:
                raise SpecError(f"[cutoff] sym_deep needs total >= budget ({c_max}), got {c_total!r}")
            c_total = int(c_total)
        elif c_total is not None or "late_target" in cu:
            raise SpecError("[cutoff] total and late_target are sym_deep's keys")
        un = raw.get("universe") or {}
        unknown_u = set(un) - {"depth2", "instances", "parents", "late"}
        if unknown_u:
            raise SpecError(f"[universe] unknown keys {sorted(unknown_u)}")
        inst = str(un.get("instances", "none"))
        if inst not in ("none", "referenced"):
            raise SpecError(f"[universe] instances must be 'none' or 'referenced', got {inst!r}")
        if policy == "sym_deep" and not bool(un.get("late", False)):
            raise SpecError("[cutoff] sym_deep deals each row's late list: it needs [universe] late = true")
        ds = raw.get("distractors") or {}
        cp = raw.get("companions") or {}
        if int(cp.get("fields_max", 16)) < 1:
            raise SpecError("[companions] fields_max must be >= 1")
        marker = str(cp.get("marker", "auto"))
        if marker not in ("auto", "term", "newline"):
            raise SpecError(f"[companions] marker must be 'auto', 'term' or 'newline', got {marker!r}")
        fl = raw.get("filters") or {}
        dedup = str(fl.get("dedup", "alpha"))
        if dedup not in ("alpha", "none"):
            raise SpecError("[filters] dedup must be 'alpha' or 'none'")
        unknown_f = set(fl) - {"statuses", "dedup", "modules", "exclude_private", "skip", "exclude_unjudged"}
        if unknown_f:
            raise SpecError(f"[filters] unknown keys {sorted(unknown_f)}")
        mods = fl.get("modules")
        if mods is not None:
            mods = tuple(str(g) for g in mods)
            if not mods:
                raise SpecError("[filters] modules = []: an empty selection keeps no row (omit the key "
                                "to keep every module)")
            for pat in mods:
                check_glob(pat)
        skip = fl.get("skip")
        if skip is not None:
            if not isinstance(skip, Mapping) or not {"path", "sha256"} <= set(skip) <= {"path", "sha256", "note"}:
                raise SpecError("[filters] skip takes exactly {path, sha256} and an optional note")
            sha = str(skip["sha256"])
            if len(sha) != 64 or any(c not in "0123456789abcdef" for c in sha):
                raise SpecError("[filters] skip.sha256 must be the file's 64-hex sha256")
            # `note`: the skip list's provenance (the certification state it was frozen at), folded
            # into the view_id with the rest of the table: a later certification is a new view
            skip = {"path": str(skip["path"]), "sha256": sha, **({"note": str(skip["note"])} if "note" in skip else {})}
        fd = raw.get("fields") or {}
        unknown_fd = set(fd) - {"binder_links", "view_links", "stmt_term_links", "local_links"}
        if unknown_fd:
            raise SpecError(f"[fields] unknown keys {sorted(unknown_fd)}")
        binder_links = bool(fd.get("binder_links", False))
        if binder_links and "binder_links" not in needs:
            raise SpecError("[fields] binder_links reads the database's binder links: name "
                            "'binder_links' in [database] needs")
        stmt_term_links = bool(fd.get("stmt_term_links", False))
        if stmt_term_links and not binder_links:
            raise SpecError("[fields] stmt_term_links maps the statement's binder links onto a term target: "
                            "it needs binder_links = true")
        ll = fd.get("local_links")
        if ll is not None:
            if not isinstance(ll, Mapping) or set(ll) != {"path", "sha256"}:
                raise SpecError("[fields] local_links takes exactly {path, sha256}")
            sha = str(ll["sha256"])
            if len(sha) != 64 or any(c not in "0123456789abcdef" for c in sha):
                raise SpecError("[fields] local_links.sha256 must be the sidecar's 64-hex sha256")
            if not binder_links:
                raise SpecError("[fields] local_links extends the proof's binder links: it needs binder_links = true")
            ll = {"path": str(ll["path"]), "sha256": sha}
        dvt = raw.get("dv")
        if dvt is not None:
            unknown_dv = set(dvt) - {"capacity", "stubs", "couple_decl_uses"}
            if unknown_dv:
                raise SpecError(f"[dv] unknown keys {sorted(unknown_dv)}")
            cap = int(dvt.get("capacity", 0))
            if cap <= 0 or cap & (cap - 1):
                raise SpecError(f"[dv] capacity must be a power of two (R7's rule), got {cap}")
            dvt = {"capacity": cap, "stubs": bool(dvt.get("stubs", True)),
                   "couple_decl_uses": bool(dvt.get("couple_decl_uses", True))}
        art = t.get("artifact")
        if art is not None:
            art = str(art)
            if not art or Path(art).is_absolute():
                raise SpecError(f"[tokenizer] artifact must be a repo-relative directory, got {art!r}")
        if str(t.get("key", "standin-base")) != "cst2k" and art is not None:
            raise SpecError("[tokenizer] artifact names a cst2k artifact: it needs key = 'cst2k'")
        return cls(name=str(v.get("name", "")), database_id=db, needs=needs, fallbacks=fb,
                   tokenizer=str(t.get("key", "standin-base")), stage=stage,
                   lt=int(g.get("lt", 256)), ly=int(g.get("ly", 384)), lp=int(g.get("lp", 80)),
                   k_max=k_max, k_buckets=k_buckets, index_pool=H, refuse_geometry=bool(g.get("refuse", True)),
                   proof_eos=bool(g.get("proof_eos", False)),
                   families=fams, strip_mdata=bool(tm.get("strip_mdata", False)),
                   drop_autoparam=bool(tm.get("drop_autoparam", False)),
                   term_budget=int(tm.get("budget", 50_000)), cutoff=policy,
                   c_max=c_max, draw=str(ds.get("draw", "F")),
                   report_draws=tuple(ds.get("report", ())), equations=bool(cp.get("equations", True)),
                   ctors_max=int(cp.get("ctors_max", 8)), companion_marker=marker,
                   statuses=tuple(fl.get("statuses", ("ok",))),
                   dedup=dedup, splits=dict(raw.get("splits") or {}),
                   arms=tuple((raw.get("cores") or {}).get("arms", ("none", "lean_core", "top100"))), raw=raw,
                   c_total=c_total, late_target=bool(cu.get("late_target", True)),
                   fields=bool(cp.get("fields", False)), fields_max=int(cp.get("fields_max", 16)),
                   fields_first=bool(cp.get("fields_first", True)), owner=bool(cp.get("owner", False)),
                   instance_equations=bool(cp.get("instance_equations", False)),
                   depth2=bool(un.get("depth2", False)), instances=inst,
                   parents=bool(un.get("parents", False)), late=bool(un.get("late", False)),
                   tokenizer_artifact=art, modules=mods, exclude_private=bool(fl.get("exclude_private", False)),
                   skip=skip, exclude_unjudged=bool(fl.get("exclude_unjudged", False)),
                   binder_links=binder_links, view_links=bool(fd.get("view_links", False)),
                   stmt_term_links=stmt_term_links, local_links=ll, dv=dvt)


def check_glob(g: str) -> None:
    """scmd-bench's `check_glob`: `A.B`, `A.B.**` or `**`; nothing else is a pattern."""
    if g == ALL_MODULES:
        return
    body = g[:-3] if g.endswith(".**") else g
    if not body or "*" in body or any(not part for part in body.split(".")):
        raise SpecError(f"[filters] modules: bad module pattern {g!r}: use `A.B` or `A.B.**`")


def glob_match(g: str, module: str) -> bool:
    """scmd-bench's `glob_match`: `A.B.**` keeps the trailing dot, so `Mathlib.**` never matches
    `Mathlib` itself (the umbrella)."""
    if g == ALL_MODULES:
        return True
    if g.endswith(".**"):
        return module.startswith(g[:-2])
    return module == g


def module_selected(globs: Sequence[str], module: str) -> bool:
    return any(glob_match(g, module) for g in globs)


def _canon(o: Any) -> bytes:
    return json.dumps(o, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def view_id2(spec: ViewSpec2, tokenizer_id: str, code: str | None = None) -> str:
    """`sha256(canonical{format, database_id, tokenizer_id, spec, code_sha})`: moving any input moves it."""
    from scmd.data.view.spec import code_sha
    obj = {"format": FORMAT, "database_id": spec.database_id, "tokenizer_id": tokenizer_id,
           "spec": spec.raw, "code_sha": code or code_sha()}
    return hashlib.sha256(_canon(obj)).hexdigest()
