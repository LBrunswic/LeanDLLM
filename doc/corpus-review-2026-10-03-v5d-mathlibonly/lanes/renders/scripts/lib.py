"""Shared helpers for the `renders` lane. Read-only over the release; stdlib only.

Everything here streams. Nothing calls Database.row_text / render / constants (whole-table indexes).
"""
from __future__ import annotations

import json
import os
import pickle
import re
from array import array
from pathlib import Path

REL = Path("/data/scmd/scratch/v5d/ml-review/release")
LANE = Path("/data/scmd/scratch/v5d/ml-review/lanes/renders")
OUT = LANE / "out"
ACCEPTED = ("exact", "alpha", "alpha_norm", "alpha_univ", "alpha_aux", "defeq_inst")


def jsonl(p):
    with open(p, encoding="utf-8") as fh:
        for line in fh:
            yield json.loads(line)


def renders():
    return jsonl(REL / "text" / "renders.jsonl")


def text_rows():
    return jsonl(REL / "text" / "rows.jsonl")


# ---- names, compactly: parent (int64), kind ('s'/'n'), part -----------------------------------
class Names:
    """names.jsonl as three parallel columns. Name id = line number + 1 (0 = anonymous)."""

    def __init__(self):
        cache = OUT / "names.pkl"
        if cache.exists():
            with open(cache, "rb") as fh:
                self.parent, self.kind, self.part = pickle.load(fh)
            return
        parent = array("q", [0])
        kind = bytearray(b"\0")
        part = [None]
        with open(REL / "names.jsonl", encoding="utf-8") as fh:
            for line in fh:
                p, k, s = json.loads(line)[:3]
                parent.append(p)
                kind.append(ord(k))
                part.append(s if k == "s" else int(s))
        self.parent, self.kind, self.part = parent, kind, part
        with open(cache, "wb") as fh:
            pickle.dump((parent, kind, part), fh, protocol=pickle.HIGHEST_PROTOCOL)

    def parts(self, i):
        out = []
        while i:
            out.append((chr(self.kind[i]), self.part[i]))
            i = self.parent[i]
        return tuple(reversed(out))

    def joined(self, i):
        """Plain dotted join (no escaping) — an INDEPENDENT display used to check head spans."""
        return ".".join(str(p) for _, p in self.parts(i))

    def user_joined(self, i):
        """As joined(), with a private prefix `_private.<mod>.<n>.` stripped (what `pp.privateNames
        false` prints)."""
        ps = self.parts(i)
        if ps and ps[0] == ("s", "_private"):
            k = next((j for j, (kk, _) in enumerate(ps) if kk == "n"), None)
            if k is not None:
                ps = ps[k + 1:]
        return ".".join(str(p) for _, p in ps)


# ---- constants, projected ------------------------------------------------------------------------
CFIELDS = ("name", "kind", "is_class", "is_instance", "is_projection", "is_prop_type", "is_internal",
           "is_reserved", "zone", "module", "role", "lparams", "private", "type", "value", "type_refs",
           "is_matcher", "is_aux_recursor", "is_no_confusion", "has_value")


def constproj():
    """{field: column} for every constant, cached as a pickle (lists indexed by const id)."""
    cache = OUT / "constproj.pkl"
    if cache.exists():
        with open(cache, "rb") as fh:
            return pickle.load(fh)
    cols = {k: [] for k in CFIELDS}
    mods = {}
    for i, c in enumerate(jsonl(REL / "constants.jsonl")):
        assert c["id"] == i
        for k in CFIELDS:
            v = c[k]
            if k == "module":
                v = mods.setdefault(v, v)
            elif k == "lparams":
                v = len(v)
            elif k == "type_refs":
                v = array("i", v)
            cols[k].append(v)
    with open(cache, "wb") as fh:
        pickle.dump(cols, fh, protocol=pickle.HIGHEST_PROTOCOL)
    return cols


def structures(C, N):
    """Const ids of inductive types that have projections (structures; classes included)."""
    by_name = {n: i for i, n in enumerate(C["name"])}
    out = set()
    for i, isp in enumerate(C["is_projection"]):
        if isp:
            p = N.parent[C["name"][i]]
            j = by_name.get(p)
            if j is not None and C["kind"][j] == "induct":
                out.add(j)
    return out


def ckind(C, i, structs):
    """A finer kind for reporting: class / structure / inductive / instance / projection / theorem /
    def / ctor / rec / axiom / opaque / quot."""
    k = C["kind"][i]
    if C["is_instance"][i]:
        return "instance"
    if k == "induct":
        if C["is_class"][i]:
            return "class"
        return "structure" if i in structs else "inductive"
    if C["is_projection"][i]:
        return "projection"
    return {"thm": "theorem", "def": "def", "ctor": "ctor", "rec": "rec", "axiom": "axiom",
            "opaque": "opaque", "quot": "quot"}.get(k, k)


def pct(xs, ps=(50, 90, 99)):
    if not xs:
        return {}
    xs = sorted(xs)
    out = {f"p{p}": xs[min(len(xs) - 1, int(p / 100 * len(xs)))] for p in ps}
    out["max"] = xs[-1]
    out["mean"] = round(sum(xs) / len(xs), 1)
    out["n"] = len(xs)
    return out


def rss_mb():
    with open(f"/proc/{os.getpid()}/status") as fh:
        for line in fh:
            if line.startswith("VmHWM"):
                return int(line.split()[1]) // 1024
    return -1


# ---- text metrics --------------------------------------------------------------------------------
RE_NAMED = re.compile(r"\(([^\s()\[\]{}:,]+) := ")
RE_SCMDB = re.compile(r"[^\s()\[\]{}:,]*_scmdb\d+")
RE_ARROWS = re.compile(r"[↑⇑↥]+")
RE_SORTMAX = re.compile(r"(?:Sort|Type) \((?:max|imax)")
RE_UNIV = re.compile(r"\.\{")
COE_FUNS = ("DFunLike.coe", "FunLike.coe", "Nat.cast", "Int.cast", "Rat.cast", "NNRat.cast",
            "Subtype.val", "SetLike.coe", "Set.Elem", "CoeTC.coe", "CoeSort.coe", "Lean.Internal.coeM",
            "Real.toEReal", "ENNReal.ofReal", "NNReal.toReal", "ENNReal.toReal", "Complex.ofReal",
            "EquivLike.toFunLike", "Function.Embedding.toFun", "ZMod.cast", "Finset.toSet")
RE_COEFUN = re.compile(r"(?<![\w.'])(" + "|".join(re.escape(x) for x in COE_FUNS) + r")(?![\w'])")
NOTATION_HEADS = ("HAdd.hAdd", "HMul.hMul", "HSub.hSub", "HDiv.hDiv", "HPow.hPow", "HSMul.hSMul",
                  "HMod.hMod", "Neg.neg", "Inv.inv", "LE.le", "LT.lt", "GE.ge", "GT.gt", "Membership.mem",
                  "HasSubset.Subset", "Eq", "Ne", "Iff", "And", "Or", "Not", "Exists", "Finset.sum",
                  "Finset.prod", "OfNat.ofNat", "Function.comp", "Prod.mk", "Set.image", "Set.preimage",
                  "Inter.inter", "Union.union", "HAppend.hAppend", "Dvd.dvd", "Abs.abs", "Norm.norm")
RE_NOTHEAD = re.compile(r"(?<![\w.'])(" + "|".join(re.escape(x) for x in NOTATION_HEADS) + r")(?![\w'])")


def metrics(text):
    m = {}
    m["univ"] = len(RE_UNIV.findall(text))
    m["sortmax"] = len(RE_SORTMAX.findall(text))
    m["named"] = len(RE_NAMED.findall(text))
    m["at"] = text.count("@")
    m["scmdb"] = len(RE_SCMDB.findall(text))
    runs = RE_ARROWS.findall(text)
    m["arrows"] = sum(len(r) for r in runs)
    m["maxrun"] = max((len(r) for r in runs), default=0)
    m["coefun"] = len(RE_COEFUN.findall(text))
    m["nothead"] = len(RE_NOTHEAD.findall(text))
    m["funtyped"] = text.count("fun (")
    m["ellipsis"] = text.count("⋯")
    m["inacc"] = text.count("✝")
    m["sorry"] = len(re.findall(r"(?<![\w.])sorry(?![\w'])", text))
    m["lines"] = text.count("\n") + 1
    return m
