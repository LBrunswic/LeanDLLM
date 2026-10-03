"""V-refs: SECOND run of vr_module_pass.py with four extra measurements (surplus roles and per-row
surplus sizes; constant occurrences at an ORIGINAL ident local span; constant text equal to a local
name, ident kind only; notation-token occurrences whose text is an identifier). Outputs *_2.

V-refs: one pass over every elaborated module's records, in SOURCE coordinates.

Independent of the lane: it never calls the reader's proof_records_of / ProofAlignment. A row's
proof records are the declaration's records (same `cmd`) inside [value region start, command end)
of the one `decl` with a value that carries the row's constant (FORMAT "References in a statement
and in a proof"); their text is read from text/src/<M>.lean at the record's own span.

Measures, over every `ok` row:
  REFS-10  depth-1 (statement head spans [vr_render_scan] + proof occurrences the view would call
           DENOTING, classified here in source coordinates with the view's rules re-implemented)
           against the kernel `references` of rows.jsonl.
  REFS-01/02  ok rows whose depth-1 holds a constant whose slot text has a dup / a front
           (out/slot_sets.json).
  REFS-08  the textual shape of every original constant occurrence (prov term/syntax, not a binder).
  REFS-11  rfl in an rcases/obtain/rintro/intro pattern recorded as a constant; a constant occurrence
           at a local's span; term occurrences shaped like a structure-instance label; case labels.
  REFS-03  local occurrences (prov fvar, original, kind ident) whose source text is a plain
           non-canonical name that is not `this` and not among the row's `renamed` written names.
"""
import collections, json, os, pickle, re, sys, time

sys.path.insert(0, "/home/maxbrain/scmd-bench-v5d-reader/reader")
from scmdb_reader import _idfirst, _idrest  # character classes only

REL = "/data/scmd/scratch/v5d/ml-review/release"
OUT = "/data/scmd/scratch/v5d/ml-review/verify/V-refs/out"
CANON = re.compile(r"^[xh][₀₁₂₃₄₅₆₇₈₉]+$")
FIELD_PIECE = "Lean.Parser.Term.identProj"
LEADING_DOT = "Lean.Parser.Term.dotIdent"
PAT_TACTICS = {"Lean.Parser.Tactic.rcases", "Lean.Parser.Tactic.obtain", "Lean.Parser.Tactic.rintro",
               "Lean.Parser.Tactic.intro", "Lean.Parser.Tactic.introMatch"}
t0 = time.time()

T = pickle.load(open(f"{OUT}/ctab.pkl", "rb"))
NAME = {c: v["disp"] for c, v in T.items()}
FULL = {c: v["full"] for c, v in T.items()}
ROLE = {c: v["role"] for c, v in T.items()}
del T
stmt_heads = pickle.load(open(f"{OUT}/stmt_heads.pkl", "rb"))
ss = json.load(open(f"{OUT}/slot_sets.json"))
S_dup, S_front = set(ss["S_dup"]), set(ss["S_front"])
print("loaded", round(time.time() - t0, 1), flush=True)

# ---- ok rows: kernel references, text row facts --------------------------------------------------
by_mod = collections.defaultdict(list)
kref = {}
info = {}
with open(f"{REL}/rows.jsonl", encoding="utf-8") as fk, open(f"{REL}/text/rows.jsonl", encoding="utf-8") as ft:
    for i, (lk, lt) in enumerate(zip(fk, ft)):
        t = json.loads(lt)
        if t["status"] != "ok":
            continue
        k = json.loads(lk)
        assert t["row"] == i and t["c"] == k["const"]
        kref[i] = {x[0]: x[1] for x in (k.get("references") or ())}
        info[i] = (t["c"], {w for w, _ in (t.get("renamed") or ())}, t["proof"], bool(t.get("row_refs")))
        by_mod[t["module"]].append(i)
print("ok rows", len(info), "modules", len(by_mod), round(time.time() - t0, 1), flush=True)


def tokens(text):
    """Whole dotted identifiers: (start, end, string)."""
    out = []
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if ch == '"':
            j = i + 1
            while j < n and text[j] != '"':
                j += 2 if text[j] == "\\" else 1
            i = j + 1
            continue
        if ch == "«" or (_idfirst(ch) and (i == 0 or not _idrest(text[i - 1]))):
            s = i
            while True:
                if i < n and text[i] == "«":
                    j = text.find("»", i)
                    i = n if j < 0 else j + 1
                else:
                    i += 1
                    while i < n and _idrest(text[i]):
                        i += 1
                if i + 1 < n and text[i] == "." and (text[i + 1] == "«" or _idfirst(text[i + 1])):
                    i += 1
                    continue
                break
            out.append((s, i, text[s:i]))
            continue
        i += 1
    return out


def is_config_option(text, const_name, before, after):     # scmd/data/view/source.py:169-176, re-typed
    if not text or "." in text or not const_name.endswith("." + text):
        return False
    if before[-1:] in ("+", "-") and (len(before) < 2 or before[-2] in " \n([⟨"):
        return True
    return before.rstrip().endswith("(") and after.lstrip().startswith(":=")


def strip_univ(t):
    out, esc = [], False
    for i, ch in enumerate(t):
        if ch == "«":
            esc = True
        elif ch == "»":
            esc = False
        elif not esc and ch == "." and t[i + 1:i + 2] == "{":
            return t[:i]
    return t


def unescape(t):
    return t.replace("«", "").replace("»", "")


def shape(text, kind, c):
    name, full = NAME[c], FULL[c]
    t = text[1:] if text.startswith("@") else text
    t = strip_univ(t)
    if kind == FIELD_PIECE:
        if t.isdigit():
            return "numeric_field_piece"
        return "field_piece" if (name.endswith("." + t) or name == t) else "OUTSIDE_field"
    if kind == LEADING_DOT:
        return "leading_dot" if (t.startswith(".") and name.endswith(t)) else "OUTSIDE_dot"
    if kind != "ident":
        return "notation_token"
    if t == name:
        return "exact"
    if name.endswith("." + t):
        return "dotted_suffix"
    if t.startswith("_root_.") and t[7:] == name:
        return "root"
    if t == full:
        return "exact_full"
    u = unescape(t)
    if u != t and (u == unescape(name) or unescape(name).endswith("." + u)):
        return "escaped"
    return "ALIAS_OR_OUTSIDE"


C = collections.Counter()
shapes = collections.Counter()
shape_by_prov = collections.Counter()
viewkind = collections.Counter()
role_text_not_kernel = collections.Counter()
const_text_not_kernel = collections.Counter()
kept_names = collections.Counter()
surplus_role = collections.Counter()
surplus_sizes = []
kept_rows = set()
kept_rows_b = set()
LIMIT = int(os.environ.get("LIMIT", "0"))
if LIMIT:
    OUT = OUT + "/test"
    os.makedirs(OUT, exist_ok=True)
f_alias = open(f"{OUT}/mp_alias_or_outside_2.jsonl", "w")
f_rows = open(f"{OUT}/mp_rows_2.jsonl", "w")
f_kept = open(f"{OUT}/mp_kept_names_2.jsonl", "w")
f_rfl = open(f"{OUT}/mp_rfl_2.jsonl", "w")
f_misc = open(f"{OUT}/mp_misc_2.jsonl", "w")
mods = sorted(by_mod)
if LIMIT:
    import random
    mods = sorted(random.Random(1).sample(mods, LIMIT))
for mi, M in enumerate(mods):
    src = open(f"{REL}/text/src/{M}.lean", encoding="utf-8").read()
    decls = collections.defaultdict(list)
    by_cmd = collections.defaultdict(list)
    comments = []
    with open(f"{REL}/text/modules/{M}.jsonl", encoding="utf-8") as fh:
        for line in fh:
            o = json.loads(line)
            t = o["t"]
            if t == "comment":
                comments.append((o["s"], o["e"]))
            if t == "decl":
                for c in o["consts"]:
                    decls[c].append(o)
            elif t in ("occ", "tactic", "local") and "cmd" in o:
                by_cmd[(t, o["cmd"])].append(o)
    for r in by_mod[M]:
        c, written, proof, has_row_refs = info[r]
        ds = [d for d in decls.get(c, ()) if "value" in d["regions"]]
        if len(ds) != 1:
            C["rows_without_one_value_decl"] += 1
            continue
        d = ds[0]
        s0, e0 = d["regions"]["value"][0], d["e"]
        occs = [o for o in by_cmd.get(("occ", d["cmd"]), ()) if s0 <= o["s"] and o["e"] <= e0]
        tacs = [o for o in by_cmd.get(("tactic", d["cmd"]), ()) if s0 <= o["s"] and o["e"] <= e0]
        locs = [o for o in by_cmd.get(("local", d["cmd"]), ()) if s0 <= o["s"] and o["e"] <= e0]
        alts = [(o["s"], o["e"]) for o in tacs if o.get("kind") == "null"
                and src[o["s"]:o["e"]].strip().startswith("|") and src[o["s"]:o["e"]].strip().endswith("=>")]
        fvar_spans = {(o["s"], o["e"]) for o in occs if o.get("prov") == "fvar"} | {(o["s"], o["e"]) for o in locs}
        orig_fvar_spans = {(o["s"], o["e"]) for o in occs if o.get("prov") == "fvar" and o.get("original") and o.get("kind") == "ident"}
        local_names = set()
        for o in locs:
            nm = o.get("name")
            if nm and len(nm) == 1 and nm[0][0] == "s":
                local_names.add(nm[0][1])
        region = list(src[s0:e0])
        for a_, b_ in comments:
            if b_ > s0 and a_ < e0:
                for q in range(max(a_, s0), min(b_, e0)):
                    if region[q - s0] != "\n":
                        region[q - s0] = " "
        region = "".join(region)
        rlines, plines = region.split("\n"), proof.split("\n")
        aligned = len(rlines) == len(plines)
        if not aligned:
            C["rows_lines_unaligned"] += 1
        tokcache = {}

        def toks_of(k):
            if k not in tokcache:
                tokcache[k] = (tokens(rlines[k]), tokens(plines[k]))
            return tokcache[k]
        den = set()
        for o in occs:
            prov = o.get("prov")
            C[f"occ|{prov}"] += 1
            text = src[o["s"]:o["e"]]
            # ---------------- REFS-03: locals keeping the author's name ----------------
            if prov == "fvar" and o.get("original") and o.get("kind") == "ident":
                if (text and _idfirst(text[0]) and all(_idrest(ch) for ch in text[1:])
                        and not CANON.match(text) and text != "this"):
                    tag = "binder" if o.get("binder") else "use"
                    verdict = "unaligned_row"
                    ptxt = None
                    if aligned:
                        rel = o["s"] - s0
                        li = region.count("\n", 0, rel)
                        col = rel - (region.rfind("\n", 0, rel) + 1)
                        st, pt = toks_of(li)
                        idx = next((j for j, x in enumerate(st) if x[0] == col), None)
                        if idx is None:
                            verdict = "no_source_token"
                        elif len(st) != len(pt):
                            verdict = "unaligned_line"
                        else:
                            ptxt = pt[idx][2].split(".")[0]
                            stxt = st[idx][2].split(".")[0]
                            if stxt != text:
                                verdict = "source_token_mismatch"
                            elif ptxt == text:
                                verdict = "KEPT"
                            elif CANON.match(ptxt):
                                verdict = "renamed"
                            else:
                                verdict = "other:" + ("machine" if "_scmdb" in ptxt else "x")
                    C[f"local_noncanon_written|{tag}|{verdict.split(':')[0]}"] += 1
                    if verdict == "KEPT":
                        kept_names[text] += 1
                        (kept_rows_b if o.get("binder") else kept_rows).add(r)
                    if verdict != "renamed":
                        f_kept.write(json.dumps({"row": r, "module": M, "s": o["s"], "text": text, "binder": o.get("binder"),
                                                 "verdict": verdict, "proof_token": ptxt, "in_written": text in written,
                                                 "ctx": src[max(0, o["s"] - 50):o["e"] + 30]}, ensure_ascii=False) + "\n")
            if "const" not in o or o.get("const") is None:
                continue
            cid = o["const"]
            if o.get("binder"):
                continue
            # ---------------- view kind (source.py occurrence_kind, re-typed) ----------------
            if prov == "field":
                vk = "label"
            elif prov == "option":
                vk = "option"
            elif prov == "auxlocal":
                vk = "auxlocal"
            elif prov not in ("term", "syntax"):
                vk = None
            elif not o.get("original"):
                vk = "notation"
            elif any(a <= o["s"] and o["e"] <= b for a, b in alts):
                vk = "label"
                C["case_label_term"] += 1
            elif is_config_option(text, NAME[cid], src[max(0, o["s"] - 2):o["s"]], src[o["e"]:o["e"] + 4]):
                vk = "option"
            elif o.get("kind") == FIELD_PIECE:
                vk = "field_notation"
            elif o.get("kind") == LEADING_DOT:
                vk = "leading_dot"
            elif o.get("kind") != "ident":
                vk = "notation"
            else:
                t = text[1:] if text.startswith("@") else text
                t = t.split(".{")[0]
                nm = NAME[cid]
                vk = "term" if (t == nm or nm.endswith("." + t) or t.startswith("_root_.")) else "alias"
            viewkind[vk] += 1
            if vk in ("term", "field_notation", "leading_dot", "alias"):
                den.add(cid)
            # ---------------- REFS-08: shape of every original constant occurrence ----------------
            if prov in ("term", "syntax") and o.get("original"):
                sh = shape(text, o.get("kind"), cid)
                shapes[sh] += 1
                shape_by_prov[(prov, sh)] += 1
                if sh.startswith("ALIAS") or sh.startswith("OUTSIDE"):
                    f_alias.write(json.dumps({"row": r, "module": M, "s": o["s"], "text": text, "const": cid,
                                              "name": NAME[cid], "kind": o.get("kind"), "prov": prov, "shape": sh,
                                              "ctx": src[max(0, o["s"] - 60):o["e"] + 30]}, ensure_ascii=False) + "\n")
                # REFS-11(b): a constant occurrence at a local's span, or spelled like a local of the decl
                if (o["s"], o["e"]) in fvar_spans:
                    C["const_at_local_span"] += 1
                    f_misc.write(json.dumps({"what": "const_at_local_span", "row": r, "text": text, "name": NAME[cid],
                                             "ctx": src[max(0, o["s"] - 60):o["e"] + 30]}, ensure_ascii=False) + "\n")
                if (o["s"], o["e"]) in orig_fvar_spans:
                    C["const_at_ORIGINAL_ident_local_span"] += 1
                    f_misc.write(json.dumps({"what": "const_at_original_local", "row": r, "text": text, "name": NAME[cid],
                                             "ctx": src[max(0, o["s"] - 60):o["e"] + 30]}, ensure_ascii=False) + "\n")
                if text in local_names and o.get("kind") == "ident":
                    C[f"const_ident_text_is_local_name|view={vk}"] += 1
                    f_misc.write(json.dumps({"what": "const_ident_text_is_local_name", "row": r, "text": text, "name": NAME[cid],
                                             "vk": vk, "ctx": src[max(0, o["s"] - 60):o["e"] + 30]}, ensure_ascii=False) + "\n")
                if sh == "notation_token" and text and _idfirst(text[0]) and all(_idrest(ch) or ch == "." for ch in text):
                    nm = NAME[cid]
                    ok_ = (text == nm or nm.endswith("." + text))
                    C[f"notation_token_identlike|matches_name={ok_}"] += 1
                    if not ok_:
                        f_misc.write(json.dumps({"what": "notation_token_identlike_other", "row": r, "text": text, "name": nm,
                                                 "kind": o.get("kind"), "ctx": src[max(0, o["s"] - 60):o["e"] + 30]}, ensure_ascii=False) + "\n")
                if text in local_names:
                    C["const_text_is_local_name"] += 1
                    f_misc.write(json.dumps({"what": "const_text_is_local_name", "row": r, "text": text, "name": NAME[cid],
                                             "prov": prov, "ctx": src[max(0, o["s"] - 60):o["e"] + 30]}, ensure_ascii=False) + "\n")
                # REFS-11(c): a term occurrence shaped like a structure-instance label `{ foo := …`
                if prov == "term" and o.get("kind") == "ident" and src[o["e"]:o["e"] + 4].lstrip(" ").startswith(":="):
                    prev = src[:o["s"]].rstrip()[-1:]
                    C[f"term_before_assign|prev={prev!r}|view={vk}"] += 1
                    if vk in ("term", "alias"):
                        f_misc.write(json.dumps({"what": "term_before_assign_denoting", "row": r, "text": text,
                                                 "name": NAME[cid], "prev": prev,
                                                 "ctx": src[max(0, o["s"] - 60):o["e"] + 30]}, ensure_ascii=False) + "\n")
                # REFS-11(a): rfl in a pattern
                if text == "rfl":
                    inner = [x for x in tacs if x["s"] <= o["s"] and o["e"] <= x["e"] and x.get("kind") in PAT_TACTICS]
                    k = min(inner, key=lambda x: x["e"] - x["s"]) if inner else None
                    where = "no_pattern_tactic"
                    if k is not None:
                        tt = src[k["s"]:o["s"]]
                        kk = k["kind"].rsplit(".", 1)[-1]
                        if kk == "obtain":
                            where = "obtain_rhs" if ":=" in tt else "obtain_PATTERN"
                        elif kk == "rcases":
                            where = "rcases_PATTERN" if re.search(r"\bwith\b", tt) else "rcases_target"
                        else:
                            where = f"{kk}_PATTERN"
                    C[f"rfl_const|{prov}|{where}"] += 1
                    f_rfl.write(json.dumps({"row": r, "prov": prov, "where": where, "name": NAME[cid],
                                            "ctx": src[max(0, o["s"] - 60):o["e"] + 30]}, ensure_ascii=False) + "\n")
        # pattern rfl tokens with no constant occurrence (counted per pattern tactic, outermost)
        const_spans = {(o["s"], o["e"]) for o in occs if "const" in o}
        for k in tacs:
            kk = (k.get("kind") or "").rsplit(".", 1)[-1]
            if kk not in ("obtain", "rcases", "rintro"):
                continue
            tt = src[k["s"]:k["e"]]
            if kk == "obtain":
                cut = tt.find(":=")
                part, off = (tt if cut < 0 else tt[:cut]), 0
            elif kk == "rcases":
                m = re.search(r"\bwith\b", tt)
                part, off = (tt[m.end():], m.end()) if m else ("", 0)
            else:
                part, off = tt, 0
            for m in re.finditer(r"(?<![\w.'])rfl(?![\w'])", part):
                a = k["s"] + off + m.start()
                C["pattern_rfl_token"] += 1
                if (a, a + 3) in const_spans:
                    C["pattern_rfl_token_with_const"] += 1
        # ---------------- depth-1, kernel references, slots ----------------
        d1 = (set(stmt_heads.get(r, ())) | den) - {c}
        kr = kref[r]
        not_kernel = d1 - set(kr)
        surplus = set(kr) - d1
        for x in surplus:
            surplus_role[kr[x]] += 1
        surplus_sizes.append(len(surplus))
        C["rows"] += 1
        C["kernel_refs"] += len(kr)
        C["depth1"] += len(d1)
        C["denoted_kernel"] += len(d1 & set(kr))
        C["text_not_kernel"] += len(not_kernel)
        if not_kernel:
            C["rows_text_not_kernel"] += 1
            for x in not_kernel:
                role_text_not_kernel[ROLE.get(x)] += 1
                const_text_not_kernel[NAME[x]] += 1
        if not d1:
            C["rows_empty_depth1"] += 1
        if has_row_refs:
            C["rows_with_row_refs_ignored"] += 1
        gd = sorted(d1 & S_dup)
        gf = sorted(d1 & S_front)
        kd = sorted(set(kr) & S_dup)
        kf = sorted(set(kr) & S_front)
        f_rows.write(json.dumps({"row": r, "c": c, "nk": len(kr), "nd1": len(d1), "not_kernel": sorted(not_kernel),
                                 "gold_dup": gd, "gold_front": gf, "kref_dup": kd, "kref_front": kf}) + "\n")
    if mi % 500 == 0:
        print(mi, M, round(time.time() - t0, 1), flush=True)
for f in (f_alias, f_rows, f_kept, f_rfl, f_misc):
    f.close()
json.dump({"counts": dict(sorted(C.items())), "shapes": dict(shapes.most_common()),
           "shape_by_prov": {f"{a}|{b}": v for (a, b), v in sorted(shape_by_prov.items())},
           "viewkind": dict(viewkind.most_common()),
           "role_text_not_kernel": dict(role_text_not_kernel.most_common()),
           "const_text_not_kernel_top": const_text_not_kernel.most_common(40),
           "kept_names_top": kept_names.most_common(40), "kept_distinct": len(kept_names),
           "kept_rows_uses": len(kept_rows), "kept_rows_binders": len(kept_rows_b),
           "kept_rows_any": len(kept_rows | kept_rows_b),
           "surplus_role": dict(surplus_role.most_common()),
           "surplus_total": sum(surplus_sizes), "surplus_rows_zero": sum(1 for x in surplus_sizes if x == 0),
           "surplus_mean": (sum(surplus_sizes) / len(surplus_sizes)) if surplus_sizes else 0,
           "surplus_quantiles": (lambda v: {"median": v[len(v) // 2], "p90": v[int(len(v) * 0.9)],
                                            "p99": v[int(len(v) * 0.99)], "max": v[-1]})(sorted(surplus_sizes)) if surplus_sizes else {},
           "wall_s": round(time.time() - t0, 1)}, open(f"{OUT}/module_pass_2.json", "w"), indent=1, ensure_ascii=False)
print("done", round(time.time() - t0, 1))
