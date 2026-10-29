"""verify_slots — CLAIM 3: binders of the elaborated type that the SOURCE statement does not write.

My own parsers, one for each side:
  pp side     the leading telescope of `pp_type`, in BOTH printed forms — `∀ {α : T} [inst : C α] (a : α), …`
              and `{α : T} → [inst : C α] → (a : α) → …` — as (kind, names, type) groups, where kind is
              explicit `(…)`, implicit `{…}`, strict `⦃…⦄` or instance `[…]`.
  source side the binder groups the declaration writes before its top-level `:` (after the head —
              doc comment, attributes, comments — the modifiers, the keyword, the written name, and
              an instance's `(priority := n)`), PLUS every binder the type part re-opens: leading
              `∀ … ,` groups (bracketed, bare `a b : T`, and binder predicates `x ∈ s`, `ε > 0`) and
              Pi arrows `(x : T) →`.
A pp binder is OMITTED if its name is bound nowhere on the source side. Instance binders are compared
by COUNT (pp prints `[inst : C]` for the source's anonymous `[C]`). Records filed under an auxiliary's
name (claim 2) are excluded: their pp_type is the auxiliary's, not the declaration's.

Definitions tabulated, so the reviewers' figures can be reconciled rather than argued:
  EXPL      an explicit `(x : T)` binder omitted                       (the lead's binder_gap.py scope)
  NAMED     any named binder omitted: explicit, implicit, strict, or an instance binder with a
            user name (not `inst…`)                                    (reviewer 06's scope)
  NAMED_FA  NAMED, but only when pp_type starts with `∀`              (reviewer 06's parser reaches no further)
  INST      more instance binders in pp than the source writes        (reviewer 06's missing_inst)
  ANY       NAMED or INST
"""
import json, pickle, random, re, sys, time
from collections import Counter
from pathlib import Path
import numpy as np

T0 = time.time()
OUT = Path("/data/scmd/scratch/v5c-review/tmp/verify_slots")
rx = pickle.load(open(OUT / "records_extract.pkl", "rb"))
prem, rowrec = rx["prem"], rx["rowrec"]
del rx
names = pickle.load(open(OUT / "names.pkl", "rb"))["names"]
idx = np.load(OUT / "idx.npz"); occ = idx["occ"]; name_id = idx["name_id"]; row_of_slot = idx["row_of_slot"]
srcs = np.load(OUT / "render.npz")["srcs"]
N = len(names); R = len(rowrec)

OPEN, CLOSE = "([{⦃⟨", ")]}⦄⟩"
PAIR = {"(": ")", "[": "]", "{": "}", "⦃": "⦄"}
IDENT = re.compile(r"[^\W\d][\w'₀-₉ᵢ-ᵪ!?.]*|«[^»]*»")
TYPEKW = {"structure", "class", "inductive"}
UNIV = re.compile(r"\.\{[^}]*\}$")


def match_close(s, i):
    """Index just past the bracket group opening at s[i] (nesting over all bracket kinds)."""
    depth, j, n = 0, i, len(s)
    while j < n:
        c = s[j]
        if c in OPEN:
            depth += 1
        elif c in CLOSE:
            depth -= 1
            if depth == 0:
                return j + 1
        j += 1
    return n


def split_top(s, ch):
    """Index of the first `ch` at bracket depth 0 (a `:` that is not `:=`), or -1."""
    depth = 0
    for k, c in enumerate(s):
        if c in OPEN:
            depth += 1
        elif c in CLOSE:
            depth -= 1
        elif depth == 0 and c == ch:
            if ch == ":" and s[k:k + 2] == ":=":
                continue
            return k
    return -1


def group(g):
    """(kind, names, type_text) for a bracketed binder group g = '(a b : T)'."""
    kind = {"(": "e", "{": "i", "⦃": "s", "[": "c"}.get(g[0], "?")
    inner = g[1:-1]
    k = split_top(inner, ":")
    if k >= 0:
        head, typ = inner[:k], inner[k + 1:]
    else:
        head, typ = ("", inner) if kind == "c" else (inner, "")
    # a NAMED binder's head is a list of binder names and nothing else; `(∀ x, P x) →` or `(a = b) →`
    # is an anonymous hypothesis whose "head" is a term, and contributes no name
    toks = head.split()
    if not all(IDENT.fullmatch(t) or t == "_" for t in toks):
        return kind, [], typ.strip()
    nm = [t for t in toks if t != "_"]
    return kind, nm, typ.strip()


def pp_telescope(pp):
    s = " ".join(pp.split())
    out, i, n = [], 0, len(s)
    while i < n:
        while i < n and s[i] == " ":
            i += 1
        if s.startswith("∀", i):
            i += 1
            while True:
                while i < n and s[i] == " ":
                    i += 1
                if i < n and s[i] in PAIR:
                    j = match_close(s, i); out.append(group(s[i:j])); i = j
                    continue
                break
            if i < n and s[i] == ",":
                i += 1
                continue
            break                              # `∀ x ∈ s,` or a bare binder: stop the telescope
        if i < n and s[i] in PAIR:
            j = match_close(s, i)
            rest = s[j:].lstrip()
            if rest.startswith("→"):
                out.append(group(s[i:j])); i = n - len(rest) + 1
                continue
        break
    return out


def head_skip(s):
    """Skip doc comments, attributes, line/block comments at the head; return the index of code."""
    i, n = 0, len(s)
    while True:
        while i < n and s[i].isspace():
            i += 1
        if s.startswith("/-", i):
            depth, j = 1, i + 2
            while j < n and depth:
                if s.startswith("/-", j): depth += 1; j += 2
                elif s.startswith("-/", j): depth -= 1; j += 2
                else: j += 1
            i = j
        elif s.startswith("--", i):
            j = s.find("\n", i); i = n if j < 0 else j
        elif s.startswith("@[", i):
            i = match_close(s, i + 1)
        else:
            return i


MODS = {"private", "protected", "noncomputable", "nonrec", "partial", "unsafe", "scoped", "local", "public"}
KWS = {"theorem", "lemma", "def", "abbrev", "instance", "structure", "class", "inductive", "opaque", "axiom",
       "irreducible_def", "example"}


def src_binders(stmt, keyword):
    """(names bound anywhere on the source side, n_instance_binders, ok)."""
    s = stmt[head_skip(stmt):]
    s = " ".join(s.split())
    toks = s.split(" ", 1)
    # modifiers and keyword(s)
    while toks and toks[0] in MODS:
        s = toks[1] if len(toks) > 1 else ""; toks = s.split(" ", 1)
    if toks and toks[0] == "class" and len(toks) > 1 and toks[1].startswith("inductive "):
        s = toks[1]; toks = s.split(" ", 1)
    if not toks or toks[0] not in KWS:
        return set(), 0, False
    s = toks[1] if len(toks) > 1 else ""
    s = s.lstrip()
    if keyword == "instance" and s.startswith("(priority"):
        s = s[match_close(s, 0):].lstrip()
    # the written name, unless the declaration is anonymous (an instance)
    if s and s[0] not in "([{⦃:":
        m = re.match(r"\S+?(?=[\s(\[{⦃:]|$)", s)
        s = s[m.end():].lstrip() if m else s
    names, n_inst = set(), 0
    i, n = 0, len(s)
    while i < n:
        while i < n and s[i] == " ":
            i += 1
        if i < n and s[i] in PAIR:
            j = match_close(s, i); k, nm, _t = group(s[i:j]); names.update(nm); n_inst += (k == "c"); i = j
            continue
        if i < n and IDENT.match(s, i) and not s.startswith(":", i):
            # an untyped bare binder (`def f x y : …`) — take identifiers up to the colon
            m = IDENT.match(s, i)
            if m.group(0) in ("where", "extends", "deriving", "with"):
                break
            names.add(m.group(0)); i = m.end(); continue
        break
    # the type part: leading ∀ groups and Pi arrows re-open binders
    t = s[i:]
    if t.startswith(":") and not t.startswith(":="):
        t = t[1:].lstrip()
        for _ in range(64):
            if t.startswith("∀") and (len(t) == 1 or t[1] in " ({[⦃"):   # not `∀ᶠ`/`∀ᵐ` filter notation
                seg = t[1:]
                c = split_top(seg, ",")
                body = seg if c < 0 else seg[:c]
                j = 0
                while j < len(body):
                    while j < len(body) and body[j] == " ":
                        j += 1
                    if j < len(body) and body[j] in PAIR:
                        e = match_close(body, j); k, nm, _t = group(body[j:e]); names.update(nm)
                        n_inst += (k == "c"); j = e
                    else:
                        # bare binders: `a b c : T`, `x ∈ s`, `ε > 0`
                        bare = body[j:]
                        cut = re.split(r"\s*(?::|∈|∉|>|<|≥|≤|≠|⊆|⊂)\s", bare, maxsplit=1)[0]
                        names.update(IDENT.findall(cut)); break
                if c < 0:
                    break
                t = seg[c + 1:].lstrip()
                continue
            if t and t[0] in PAIR:
                j = match_close(t, 0)
                rest = t[j:].lstrip()
                if rest.startswith("→"):
                    k, nm, _t = group(t[:j]); names.update(nm); n_inst += (k == "c")
                    t = rest[1:].lstrip(); continue
            break
    return names, n_inst, True


def misfiled(rec):
    if rec.get("keyword") not in TYPEKW:
        return False
    w = UNIV.sub("", (rec.get("source_name") or "").strip())
    f = rec.get("full_name") or ""
    return not (f == w or f.endswith("." + w))


def analyse(rec):
    """dict of flags + the missing names, or None if unparseable / excluded."""
    if misfiled(rec):
        return {"excluded": "misfiled"}
    pp = rec.get("pp_type") or ""
    tele = pp_telescope(pp)
    src_names, src_inst, ok = src_binders(rec.get("stmt_source") or "", rec.get("keyword") or "")
    if not ok:
        return {"excluded": "source_unparsed"}
    miss_e, miss_n = [], []
    pp_inst = 0
    for kind, nm, _t in tele:
        if kind == "c":
            pp_inst += 1
            for x in nm:
                if not x.startswith("inst") and "✝" not in x and x not in src_names:
                    miss_n.append(x)
            continue
        for x in nm:
            if "✝" in x or x.startswith("_") or x in src_names:
                continue
            miss_n.append(x)
            if kind == "e":
                miss_e.append(x)
    return {"EXPL": bool(miss_e), "NAMED": bool(miss_n), "NAMED_FA": bool(miss_n) and pp.lstrip().startswith("∀"),
            "INST": pp_inst > src_inst, "miss_e": miss_e, "miss_n": miss_n, "pp_inst": pp_inst, "src_inst": src_inst}


DEFS = ("EXPL", "NAMED", "NAMED_FA", "INST", "ANY")
# ── targets ──────────────────────────────────────────────────────────────────────────────────────
tflag = {d: np.zeros(R, dtype=bool) for d in DEFS}
texcl = Counter(); tmiss = {}
for r in range(R):
    a = analyse(rowrec[r])
    if "excluded" in a:
        texcl[a["excluded"]] += 1; continue
    for d in DEFS[:-1]:
        tflag[d][r] = a[d]
    tflag["ANY"][r] = a["NAMED"] or a["INST"]
    if a["NAMED"] or a["INST"]:
        tmiss[r] = (a["miss_n"], a["pp_inst"], a["src_inst"])
print("targets done", f"{time.time()-T0:.0f}s", flush=True)
# ── slots (per distinct premise, weighted by occurrence) ─────────────────────────────────────────
pflag = {d: np.zeros(N, dtype=bool) for d in DEFS}
pexcl = Counter(); pmiss = {}
for nid in range(N):
    if srcs[nid] != 0:
        continue
    a = analyse(prem[names[nid]])
    if "excluded" in a:
        pexcl[a["excluded"]] += 1; continue
    for d in DEFS[:-1]:
        pflag[d][nid] = a[d]
    pflag["ANY"][nid] = a["NAMED"] or a["INST"]
    if a["NAMED"] or a["INST"]:
        pmiss[nid] = (a["miss_n"], a["pp_inst"], a["src_inst"])
print("slots done", f"{time.time()-T0:.0f}s", flush=True)
rec_occ = int(occ[srcs == 0].sum()); all_occ = int(occ.sum())
res = {"targets": {"rows": R, "excluded": dict(texcl)}, "slots": {"all_occ": all_occ, "record_rendered_occ": rec_occ,
                                                                   "excluded_premises": dict(pexcl)}}
for d in DEFS:
    f = tflag[d]
    res["targets"][d] = {"rows": int(f.sum()), "frac": round(float(f.mean()), 4)}
    g = pflag[d]
    o = int(occ[g].sum())
    rows = int(len(np.unique(row_of_slot[g[name_id]])))
    res["slots"][d] = {"premises": int(g.sum()), "occ": o, "frac_of_all_occ": round(o / all_occ, 4),
                       "frac_of_record_occ": round(o / rec_occ, 4), "rows": rows, "rows_frac": round(rows / R, 4)}
print(json.dumps(res, indent=1), flush=True)
np.savez(OUT / "claim3_flags.npz", **{f"t_{d}": tflag[d] for d in DEFS}, **{f"p_{d}": pflag[d] for d in DEFS})
pickle.dump({"tmiss": tmiss, "pmiss": pmiss}, open(OUT / "claim3_miss.pkl", "wb"))
json.dump(res, open(OUT / "claim3.json", "w"), indent=1)
print("done", f"{time.time()-T0:.0f}s")
