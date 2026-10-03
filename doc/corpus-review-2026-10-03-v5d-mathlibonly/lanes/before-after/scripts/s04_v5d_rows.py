"""s04 — v5d-ml (database 258bae4d...): every row matched to a corpus_v5c Mathlib row (out/pairs.tsv).

Streams the release; never calls Database.row_text / render / constants / names (whole-table indexes).
Uses only the reader's per-module helpers (`proof_records_of`, `proof_alignment`: one module's records
at a time, rows processed module by module) and its stdlib lexer `has_comment`.

Per row it records, like for like with s03 (corpus_v5c):
  * the statement's references (render spans with a const id) and the proof's (`proof_records_of`),
    each classified by LeanDLLM's view classifier verbatim (reuse.view_classifier: `occurrence_kind`,
    `case_label_spans`, `span_kind`) -> denoting (term / field_notation / leading_dot / alias) or
    non-denoting (label / notation / option / auxlocal);
  * the depth-1 set = the view's `DbRow.depth1()`: every denoting reference, the target excepted;
  * every denoting PROOF reference also run through the corpus_v5c review's own pointer classifier
    (reuse.v5c_classifier: reclass2.py `classify`, tgtlabels.py `where_field`), the instrument that
    found v5c's pattern-`rfl`, local, case-label, notation and keyword pointers;
  * comments: the reader's `has_comment` and Article 13's `comment_spans` (audit_lexer.py, verbatim
    from 463377e) on the statement and the proof; and, independently of Lean's comment spans, every
    comment the audit lexer finds in the SOURCE region the proof was made from, mapped into the proof
    through `proof_alignment`, must be blank there;
  * the kernel row's `references` / `premises` (rows.jsonl) for the BASE-size comparison.
A second pass over text/renders.jsonl fetches every depth-1 constant's slot text the way the view does
(`signature`: `sig`, else `stmt`, accepted statuses only), and the same facts for every rendered
constant (the population a view's distractor universe is drawn from).
Writes out/v5d_rows.jsonl, out/v5d_ref_samples.json, out/sample30_v5d.json, out/v5d_sigs.pkl.
Memory: names/constants as arrays, per-row results spilled to out/_v5d_rows_tmp.jsonl between passes.
"""
import array
import collections
import json
import os
import pickle
import random
import re
import sys
import time
from pathlib import Path

T0 = time.time()
LIMIT = int(os.environ.get("LIMIT", "0"))
SFX = "" if not LIMIT else "_test"
REL = Path("/data/scmd/scratch/v5d/ml-review/release")
HERE = Path("/data/scmd/scratch/v5d/ml-review/lanes/before-after")
OUT = HERE / "out"
sys.path.insert(0, "/home/maxbrain/scmd-bench-v5d-reader/reader")
import scmdb_reader as R  # noqa: E402
sys.path.insert(0, str(HERE / "scripts"))
import reuse  # noqa: E402
VIEW = reuse.view_classifier()
C5 = reuse.v5c_classifier()
sys.path.insert(0, "/data/scmd/scratch/v5c-review/tmp/verify_slots")
from audit_lexer import comment_spans  # noqa: E402

HYP = re.compile(r'^ : (?:∀ |[({\[⦃][^)}\]⦄]*[)}\]⦄] → )|Type u_\d|Sort u_\d|nat_lit|\binst : |\bself : ')  # extras.py:17
SUSPECT = ("A_pattern_rfl", "B_local_section", "B_local_stmt", "B_local_proof", "C_case_label",
           "D_notation_token", "D_notation_other", "E_keyword", "E_tactic_word", "F_local_notation_alias",
           "H_field_label")
RFL = re.compile(r"(?<![\w.'])rfl(?![\w'])")
ROLES = list(R.ROLES)
CONCEPT_ROLES = {"class", "inductive", "definition"}


def log(*a):
    print(f"[{time.time() - T0:7.0f}s]", *a, flush=True)


# ---- pairs -----------------------------------------------------------------------------------------
pairs = {}
for l in list(open(OUT / "pairs.tsv"))[1:]:
    a, b, mod, nm, st, chk = l.rstrip("\n").split("\t")
    pairs[int(b)] = int(a)
sample30 = {r["v5d_row"]: r for r in json.load(open(OUT / "sample30.json"))["rows"]}
log("matched v5d rows", len(pairs))

# ---- names and constants as compact arrays -----------------------------------------------------------
n_parent = array.array("i", [0])
n_isnum = bytearray(b"\0")
n_part = [""]
intern = sys.intern
for l in open(REL / "names.jsonl", encoding="utf-8"):
    p, k, x = json.loads(l)[:3]
    n_parent.append(p)
    n_isnum.append(1 if k == "n" else 0)
    n_part.append(intern(x) if isinstance(x, str) else x)
log("names", len(n_parent))


def parts(i):
    out = []
    while i:
        out.append(("n" if n_isnum[i] else "s", n_part[i]))
        i = n_parent[i]
    return tuple(reversed(out))


c_name = array.array("i")
c_role = bytearray()
c_kind = []
c_mod = []
for l in open(REL / "constants.jsonl", encoding="utf-8"):
    c = json.loads(l)
    assert c["id"] == len(c_name)
    c_name.append(c["name"])
    c_role.append(ROLES.index(R.Database.role(c)))
    c_kind.append(intern(c["kind"]))
    c_mod.append(intern(c["module"] or ""))
log("constants", len(c_name))
_disp = {}


def cdisplay(c):
    """The view's `ScmdbTextLayer.name`: display_parts(user_parts(parts(name)))."""
    s = _disp.get(c)
    if s is None:
        s = _disp[c] = R.display_parts(R.user_parts(parts(c_name[c])))
    return s


def role(c):
    return ROLES[c_role[c]]


# ---- kernel rows (reduced while streaming) and text rows --------------------------------------------------
kstat, kref = {}, {}
for k, r in enumerate(json.loads(l) for l in open(REL / "rows.jsonl", encoding="utf-8")):
    if k in pairs:
        refs = r["references"]
        kstat[k] = (len(refs), len(r["premises"]), bool(r["flags"]["instance"]),
                    dict(collections.Counter(rl for _, rl, _ in refs)))
        kref[k] = (array.array("i", (c for c, _, _ in refs)), bytes(sd for _, _, sd in refs))
        if k in sample30:
            sample30[k]["_kernel"] = {"premises": list(r["premises"]), "references": refs}
KEEP_T = ("row", "c", "module", "status", "check", "stmt", "proof", "row_refs", "renamed")
trow = {}
for t in (json.loads(l) for l in open(REL / "text" / "rows.jsonl", encoding="utf-8")):
    if t["row"] in pairs:
        trow[t["row"]] = {x: t.get(x) for x in KEEP_T if t.get(x) is not None or x in ("stmt", "proof")}
log("kernel/text rows kept", len(kstat), len(trow))

# ---- renders pass 1: each matched row's statement render, reduced to what is needed --------------------------
want_stmt = {(t["c"], t["stmt"]): k for k, t in trow.items() if t.get("stmt")}
stmt = {}           # k -> (text|None, form, status, level, kinds Counter dict, denoting cids array, comment flags)
for r in (json.loads(l) for l in open(REL / "text" / "renders.jsonl", encoding="utf-8")):
    k = want_stmt.get((r["c"], r["form"]))
    if k is None:
        continue
    text = r.get("text")
    kinds, den = collections.Counter(), array.array("i")
    if text is not None:
        for s, e, kind, cid, pos in r["spans"]:
            if cid is None:
                continue
            vk = VIEW.span_kind(kind)
            kinds[vk or "none"] += 1
            if vk in VIEW.DENOTING:
                den.append(cid)
    cflags = (R.has_comment(text), bool(comment_spans(text))) if text is not None else (None, None)
    stmt[k] = (text, r["form"], r["status"], r["level"], dict(kinds), den, cflags)
    if k in sample30:
        sample30[k]["_stmt_spans"] = [[s, e, kind, cid] for s, e, kind, cid, pos in r["spans"] if cid is not None]
        sample30[k]["_stmt_render"] = {x: r.get(x) for x in ("form", "level", "status", "tries", "err")}
del want_stmt
log("statement renders", len(stmt))

# ---- per module: proof references -------------------------------------------------------------------------------
db = R.Database(REL)
by_mod = collections.defaultdict(list)
for k, t in trow.items():
    by_mod[t["module"]].append(k)
reservoir = collections.defaultdict(list)
seen = collections.Counter()
rng = random.Random(20261003)


def keep(cls, item, n=60):
    seen[cls] += 1
    if len(reservoir[cls]) < n:
        reservoir[cls].append(item)
    else:
        m = rng.randrange(seen[cls])
        if m < n:
            reservoir[cls][m] = item


def ctx(text, s, e):
    return text[max(0, s - 50):s] + "⟦" + text[s:e] + "⟧" + text[e:e + 40]


depth1_of = {}
s30 = {}
errors = collections.Counter()
n_done = 0
tmp = open(OUT / f"_v5d_rows_tmp{SFX}.jsonl", "w", encoding="utf-8")
for mod in sorted(by_mod):
    src_path = str(REL / "text" / "src" / f"{mod}.lean")
    for k in sorted(by_mod[mod]):
        t = trow.pop(k)
        st = t["status"]
        nref, nprem, inst, kroles = kstat[k]
        o = {"row": k, "v5c_row": pairs[k], "status": st, "check": t.get("check"), "const": t["c"],
             "instance": inst, "n_kernel_refs": nref, "n_kernel_premises": nprem, "kernel_roles": kroles}
        sx = stmt.get(k)
        stmt_text = sx[0] if sx else None
        if sx:
            o.update(stmt_form=sx[1], stmt_status=sx[2], stmt_level=sx[3], stmt_ref_kinds=sx[4],
                     c_stmt_has_comment=sx[6][0], c_stmt_audit=sx[6][1],
                     stmt_chars=len(stmt_text) if stmt_text is not None else None)
        proof = t.get("proof")
        p_den = []                                          # (cid, view kind)
        if proof:
            o["proof_chars"] = len(proof)
            o["c_prf_has_comment"] = R.has_comment(proof)
            o["c_prf_audit"] = bool(comment_spans(proof))
            try:
                recs = db.proof_records_of(t, ("occ", "tactic"))
            except Exception as ex:                                  # counted, never hidden
                errors[f"proof_records:{type(ex).__name__}:{st}"] += 1
                recs = None
            if recs is not None:
                tactics = [(x["s"], x["e"], str(x.get("kind", ""))) for x in recs if x["t"] == "tactic"]
                alts = VIEW.case_label_spans(proof, tactics)
                provs, vkinds, cls_den = collections.Counter(), collections.Counter(), collections.Counter()
                n_lsf = 0
                p_refs_sample = []
                for x in recs:
                    if x["t"] == "tactic" or x.get("const") is None:
                        continue
                    s, e = x["s"], x["e"]
                    cn = cdisplay(x["const"])
                    vk = VIEW.occurrence_kind(x, cn, proof[s:e], before=proof[max(0, s - 2):s],
                                              after=proof[e:e + 4], case_label=any(a <= s and e <= b for a, b in alts))
                    provs[f"{x.get('prov')}|{bool(x.get('original'))}"] += 1
                    if vk is None:
                        continue
                    vkinds[vk] += 1
                    if k in sample30:
                        p_refs_sample.append([s, e, cn, vk, x.get("prov")])
                    if vk in VIEW.DENOTING:
                        p_den.append((x["const"], vk))
                        u = {"s": s, "e": e, "w": proof[s:e], "dep": cn}
                        rr = {"proof_source": proof, "stmt_source": stmt_text or "", "pp_type": "", "file": src_path}
                        try:
                            cls = C5.classify(u, rr)
                        except Exception as ex:
                            cls = f"classify_error:{type(ex).__name__}"
                        cls_den[cls] += 1
                        if cls in SUSPECT:
                            keep("v5d|denoting:" + cls, [k, cn, vk, x.get("prov"), x.get("kind"), ctx(proof, s, e)])
                        if C5.where_field(proof, s, e):
                            n_lsf += 1
                            keep("v5d|denoting_on_linestart_field_label", [k, cn, vk, x.get("prov"), ctx(proof, s, e)])
                    else:
                        keep("v5d|nondenoting:" + vk, [k, cn, x.get("prov"), x.get("kind"), ctx(proof, s, e)])
                o.update(proof_occ_prov=dict(provs), proof_ref_kinds=dict(vkinds), cls_denoting=dict(cls_den),
                         denoting_on_linestart_field_label=n_lsf, n_case_alt_spans=len(alts))
                n_pat, n_pat_ref = 0, 0
                spans_any = [(x["s"], x["e"]) for x in recs if x["t"] == "occ" and x.get("const") is not None]
                for m_ in RFL.finditer(proof):
                    if C5.pattern_ctx(proof, m_.start()) == "rcases":
                        n_pat += 1
                        hit = [x for x in recs if x["t"] == "occ" and x.get("const") is not None
                               and x["s"] <= m_.start() and m_.end() <= x["e"]]
                        if hit:
                            n_pat_ref += 1
                            keep("v5d|pattern_rfl_with_ref", [k, [cdisplay(x["const"]) for x in hit],
                                 [x.get("prov") for x in hit], ctx(proof, m_.start(), m_.end())])
                o["n_pattern_rfl_tokens"], o["n_pattern_rfl_with_ref"] = n_pat, n_pat_ref
                if k in sample30:
                    s30.setdefault(k, {})["proof_refs"] = p_refs_sample
            if st == "ok":
                try:
                    al, s0, e0, m, d = db.proof_alignment(t)
                    region = m["src"][s0:e0]
                    leak, n_c = 0, 0
                    for cs in comment_spans(region):
                        n_c += 1
                        for x_ in range(cs.start, cs.end):
                            if region[x_] in " \n\t":
                                continue
                            p_ = al.pos(x_)
                            if p_ is not None and p_ < len(proof) and proof[p_] not in " \n":
                                leak += 1
                                keep("v5d|comment_char_survives", [k, region[cs.start:cs.end][:120]])
                                break
                    o["src_comments"], o["src_comments_leaked"] = n_c, leak
                except Exception as ex:
                    errors[f"blank_check:{type(ex).__name__}"] += 1
        # depth-1 (the view's DbRow.depth1) and how each constant is reached
        via = collections.defaultdict(set)
        if sx:
            for c in sx[5]:
                via[c].add("S:term")
        for c, vk in p_den:
            via[c].add("P:" + vk)
        via.pop(t["c"], None)
        depth1_of[k] = array.array("i", sorted(via))
        o["depth1"] = {cdisplay(c): sorted(v) for c, v in via.items()}
        tmp.write(json.dumps(o, ensure_ascii=False) + "\n")
        if k in sample30:
            d = s30.setdefault(k, {})
            d.update({"row": k, "status": st, "check": t.get("check"), "name": cdisplay(t["c"]), "module": mod,
                      "stmt": stmt_text, "stmt_render": sample30[k].get("_stmt_render"),
                      "stmt_refs": [[s, e, cdisplay(cid), kind, VIEW.span_kind(kind)]
                                    for s, e, kind, cid in sample30[k].get("_stmt_spans", [])],
                      "proof": proof, "renamed": t.get("renamed"),
                      "kernel_premises": [cdisplay(c) for c in sample30[k]["_kernel"]["premises"]],
                      "kernel_refs": [[cdisplay(c), rl, sd] for c, rl, sd in sample30[k]["_kernel"]["references"]],
                      "_depth1": [(int(c), sorted(v)) for c, v in via.items()]})
            try:
                dd = db._module(mod)["decls"].get(t["c"], [])
                d0 = next((x for x in dd if "value" in x.get("regions", {})), dd[0] if dd else None)
                src = db._module(mod)["src"]
                d["source_decl"] = src[d0["s"]:d0["e"]] if d0 else None
                d["source_line"] = src.count("\n", 0, d0["s"]) + 1 if d0 else None
            except Exception as ex:
                d["source_decl"] = f"error {ex}"
        n_done += 1
        if n_done % 20000 == 0:
            log("rows", n_done, "module", mod)
        if LIMIT and n_done >= LIMIT:
            break
    if LIMIT and n_done >= LIMIT:
        break
tmp.close()
del db, trow, stmt, kstat
log("per-row pass done", n_done, dict(errors))

# ---- renders pass 2: slot text of every rendered constant (the view's `signature`) --------------------------
ACC = VIEW.ACCEPTED
need = set()
for a_ in depth1_of.values():
    need.update(a_)
sig, pop = {}, {}
cur, best = None, None


def flush(c, rec):
    if c is None or rec is None:
        return
    form, status, level, text = rec
    acc = text is not None and status in ACC
    t_ = " " + text if acc else ""
    pop[c] = (form, acc, bool(acc and HYP.search(t_)), bool(acc and t_.startswith(" : ")), len(text) if acc else 0,
              level, bool(acc and R.has_comment(text)), status)
    if c in need:
        sig[c] = (form, status, level, acc, text if acc else None)


for r in (json.loads(l) for l in open(REL / "text" / "renders.jsonl", encoding="utf-8")):
    c = r["c"]
    if c != cur:
        flush(cur, best)
        cur, best = c, None
    if best is None or (r["form"] == "sig" and best[0] != "sig"):    # the view: `sig`, else `stmt`
        best = (r["form"], r["status"], r["level"], r.get("text"))
flush(cur, best)
log("signatures", len(sig), "of", len(need), "; population", len(pop))

# ---- pass 3: per-row signature facts -----------------------------------------------------------------------------
with open(OUT / f"v5d_rows{SFX}.jsonl", "w", encoding="utf-8") as fo:
    for line in open(OUT / f"_v5d_rows_tmp{SFX}.jsonl", encoding="utf-8"):
        o = json.loads(line)
        k = o["row"]
        sg = {"n": 0, "missing": 0, "comment": 0, "hyp": 0, "colon": 0, "concept": 0, "chars": 0,
              "collapsed_pairs": 0, "roles": collections.Counter(), "forms": collections.Counter()}
        texts = collections.Counter()
        for c in depth1_of[k]:
            sg["n"] += 1
            rl = role(c)
            sg["roles"][rl] += 1
            sg["concept"] += rl in CONCEPT_ROLES
            x = sig.get(c)
            if x is None or not x[3]:
                sg["missing"] += 1
                continue
            form, status, level, acc, text = x
            sg["forms"][f"{form}|L{level}"] += 1
            sg["comment"] += R.has_comment(text)
            sg["hyp"] += bool(HYP.search(" " + text))
            sg["colon"] += (" " + text).startswith(" : ")
            sg["chars"] += len(text)
            texts[text] += 1
        sg["collapsed_pairs"] = sum(v * (v - 1) // 2 for v in texts.values() if v > 1)
        sg["roles"], sg["forms"] = dict(sg["roles"]), dict(sg["forms"])
        o["sig"] = sg
        o["kernel_ref_ids"] = list(kref[k][0])
        o["kernel_ref_sides"] = list(kref[k][1])
        fo.write(json.dumps(o, ensure_ascii=False) + "\n")
os.remove(OUT / f"_v5d_rows_tmp{SFX}.jsonl")
for k, v in s30.items():
    v["depth1"] = [{"name": cdisplay(c), "via": via, "role": role(c), "kind": c_kind[c], "module": c_mod[c],
                    "sig": sig.get(c)} for c, via in v.pop("_depth1")]
json.dump(s30, open(OUT / f"sample30_v5d{SFX}.json", "w"), indent=1, ensure_ascii=False)
json.dump({"seed": 20261003, "seen": dict(seen), "samples": reservoir, "errors": dict(errors)},
          open(OUT / f"v5d_ref_samples{SFX}.json", "w"), indent=1, ensure_ascii=False)
pickle.dump({"pop": pop, "sig": sig, "need": sorted(need), "names": {c: cdisplay(c) for c in need},
             "roles": {c: role(c) for c in pop}},
            open(OUT / f"v5d_sigs{SFX}.pkl", "wb"))
log("done")
