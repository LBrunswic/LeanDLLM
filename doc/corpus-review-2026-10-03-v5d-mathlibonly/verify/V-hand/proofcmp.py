"""HA-G1 / HB-20: is every stored proof its source span (value region .. command end), comments blanked by MY
lexer, changed only by (a) an injective written->canonical renaming of identifier components and (b) moving
a line by whole leading columns?  My own comparator: per line, strip leading blanks, split into identifier
components (maximal idrest runs, dots separate) and other characters, and require equal shapes; collect the
identifier pairs that differ. Pass = same number of lines, every line equal up to renamed components, the
pair map a function and injective, every target canonical (x/h + subscript digits) or `_scmdb`.
Also maps every original `occ` record of the declaration into the stored proof by this alignment and checks
the stored text at the mapped span equals the source text under the rename (output for HB-22's hand check)."""
import json, re, sys, collections, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lexlean import strip_comments, idrest, idfirst
R = "/data/scmd/scratch/v5d/ml-review/release"
H = os.path.dirname(os.path.abspath(__file__))
S = json.load(open("/data/scmd/scratch/v5d/ml-review/sample.json"))
lane = {r: "a" for r in S["hand-a"]}
lane.update({r: "b" for r in S["hand-b"]})
CANON = re.compile(r"^[xh][₀₁₂₃₄₅₆₇₈₉]+$")


def toks(line):
    """[(kind, text, col)] kind 'id' for an identifier component, 'ch' for any other char"""
    out = []
    i = 0
    while i < len(line):
        c = line[i]
        if idfirst(c) or (c == "«"):
            j = i
            if c == "«":
                j = line.find("»", i) + 1 or len(line)
            else:
                while j < len(line) and idrest(line[j]):
                    j += 1
            out.append(("id", line[i:j], i))
            i = j
        else:
            out.append(("ch", c, i))
            i += 1
    return out


def compare(region, proof):
    sl = region.split("\n")
    pl = proof.split("\n")
    if len(sl) != len(pl):
        return False, f"line count {len(sl)} vs {len(pl)}", {}, None
    pairs = {}
    colmap = []          # per line: list of (src_col, proof_col) anchors at token starts/ends
    for k, (a, b) in enumerate(zip(sl, pl)):
        a0 = len(a) - len(a.lstrip(" "))
        b0 = len(b) - len(b.lstrip(" "))
        ta, tb = toks(a[a0:]), toks(b[b0:])
        if len(ta) != len(tb):
            return False, f"line {k}: token count {len(ta)} vs {len(tb)}: {a.strip()[:80]!r} / {b.strip()[:80]!r}", pairs, None
        anchors = []
        for (ka, xa, ca), (kb, xb, cb) in zip(ta, tb):
            if ka != kb:
                return False, f"line {k}: kind mismatch {xa!r}/{xb!r}", pairs, None
            if xa != xb:
                if ka != "id":
                    return False, f"line {k}: char mismatch {xa!r}/{xb!r} in {a.strip()[:80]!r}", pairs, None
                if pairs.get(xa, xb) != xb:
                    return False, f"line {k}: not a function: {xa}->{pairs[xa]} and {xb}", pairs, None
                pairs[xa] = xb
            anchors.append((a0 + ca, b0 + cb, len(xa), len(xb)))
        colmap.append(anchors)
    inv = collections.defaultdict(set)
    for x, y in pairs.items():
        inv[y].add(x)
    bad_inj = {y: sorted(xs) for y, xs in inv.items() if len(xs) > 1}
    if bad_inj:
        return False, f"not injective: {bad_inj}", pairs, None
    noncanon = [y for y in pairs.values() if not CANON.match(y) and "_scmdb" not in y]
    if noncanon:
        return False, f"non-canonical targets: {noncanon}", pairs, None
    return True, "", pairs, colmap


def map_pos(region, colmap, off):
    """source offset (relative to region) -> proof offset, at a token boundary"""
    line = region.count("\n", 0, off)
    col = off - (region.rfind("\n", 0, off) + 1)
    for (ca, cb, la, lb) in colmap[line]:
        if ca == col:
            return line, cb
        if ca + la == col:
            return line, cb + lb
    return line, None


def main():
    sample = set(lane)
    tr = {}
    with open(f"{R}/text/rows.jsonl") as f:
        for line in f:
            t = json.loads(line)
            if t["row"] in sample:
                tr[t["row"]] = t
    cname = {}
    with open(f"{H}/cnames.tsv") as f:
        for line in f:
            p = line.rstrip("\n").split("\t")
            cname[int(p[0])] = p[1]
    bymod = collections.defaultdict(list)
    for r, t in tr.items():
        if t.get("proof"):
            bymod[t["module"]].append(r)
    results, spans = [], []
    for mod, rs in bymod.items():
        src = open(f"{R}/text/src/{mod}.lean").read()
        recs = [json.loads(l) for l in open(f"{R}/text/modules/{mod}.jsonl")]
        for r in rs:
            t = tr[r]
            ds = [d for d in recs if d.get("t") == "decl" and t["c"] in d["consts"] and "value" in d["regions"]]
            if len(ds) != 1:
                results.append({"row": r, "ok": False, "why": f"{len(ds)} decls"})
                continue
            d = ds[0]
            vs, ve = d["regions"]["value"][0], d["e"]
            region = strip_comments(src[vs:ve])
            # my lexer blanks comments in the region; a comment straddling the region start is impossible
            ok, why, pairs, colmap = compare(region, t["proof"])
            ren = {a: b for a, b in (t.get("renamed") or [])}
            results.append({"row": r, "lane": lane[r], "status": t["status"], "ok": ok, "why": why,
                            "n_pairs": len(pairs), "pairs": pairs,
                            "renamed_field_subset": all(pairs.get(a) == b for a, b in ren.items()),
                            "renamed_field_size": len(ren)})
            if not ok:
                continue
            pl = t["proof"].split("\n")
            for o in recs:
                if o.get("t") != "occ" or "const" not in o or o["cmd"] != d["cmd"] or not (vs <= o["s"] and o["e"] <= ve):
                    continue
                if not o["original"]:
                    continue
                la, ca = map_pos(region, colmap, o["s"] - vs)
                lb, cb = map_pos(region, colmap, o["e"] - vs)
                stext = src[o["s"]:o["e"]]
                ptext = pl[la][ca:cb] if (ca is not None and cb is not None and la == lb) else None
                # expected stored text: source text under the rename of identifier components
                exp = "".join(pairs.get(x, x) if k == "id" else x for k, x, _ in toks(stext)) if stext else stext
                spans.append({"row": r, "lane": lane[r], "const": cname[o["const"]], "src_text": stext,
                              "proof_text": ptext, "match": ptext == exp, "prov": o["prov"], "kind": o["kind"],
                              "tactic": o.get("tactic"), "line": pl[la] if ptext is not None else None})
    json.dump({"results": results, "spans": spans}, open(f"{H}/proofcmp.json", "w"), ensure_ascii=False, indent=1)
    c = collections.Counter((x.get("status"), x["ok"]) for x in results)
    print("proof comparisons:", dict(c))
    for x in results:
        if not x["ok"]:
            print("  FAIL", x["row"], x.get("status"), x["why"][:300])
    print("renamed field a subset of my pairs:", collections.Counter(x.get("renamed_field_subset") for x in results if x["ok"]))
    print("rows whose pairs exceed `renamed`:", sum(1 for x in results if x["ok"] and x["n_pairs"] > x["renamed_field_size"]))
    print("original occ spans mapped:", len(spans), "text matches:", sum(1 for s in spans if s["match"]),
          "unmapped:", sum(1 for s in spans if s["proof_text"] is None))


if __name__ == "__main__":
    main()
