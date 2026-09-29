"""pass_e over EVERY records line carrying an emitted corpus_v5c row, in parallel (12 workers)."""
import json, pickle, sys, time
import multiprocessing as mp
from collections import Counter, defaultdict
from pathlib import Path
sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c"); sys.path.insert(0, str(Path(__file__).parent))
from scmd.data.shard import ShardReader
from scmd.lean import ilean
import pass_e as E
G = {}
def work(chunk):
    emitted = G["emitted"]
    c = Counter(); bcc = defaultdict(Counter); bcw = defaultdict(Counter); ex = defaultdict(list)
    rows_with = Counter()
    with open(E.REC, "rb") as f:
        for off, first, mod in chunk:
            f.seek(off); rec = json.loads(f.readline())
            want = [(first + k, d) for k, d in enumerate(rec.get("decls") or ()) if (first + k) in emitted and d.get("proof_source")]
            if not want: continue
            try: text = Path(want[0][1].get("file") or "").read_text(encoding="utf-8")
            except OSError: c["file_missing"] += 1; continue
            ip = ilean.ilean_path(rec["module"], E.lib_root(rec.get("library", "")))
            if not ip.is_file(): c["ilean_missing"] += 1; continue
            _d, usages = ilean.read_ilean(ip); offs = ilean.usages_as_offsets(usages, text)
            c["modules"] += 1
            for o, d in want:
                proof = d["proof_source"]; po = int(d["char_end"]) - len(proof)
                if text[po:int(d["char_end"])] != proof: c["proof_mislocated"] += 1; continue
                c["rows"] += 1
                regions = [("proof", po, int(d["char_end"]))]
                stmt = d.get("stmt_source") or ""; so = text.rfind(stmt, 0, po + 1) if stmt else -1
                if so >= 0: regions.append(("statement", so, so + len(stmt)))
                row_cls = set()
                for where, lo, hi in regions:
                    kept_starts = set()
                    refs = [(s, e, ilean.demangle(cst)) for s, e, cst in ilean.refs_in(offs, lo, hi, 0)]
                    kept_list = []
                    for s, e, cst in refs:
                        if ilean.written_matches(text[s:e], cst):
                            kept_starts.add((s, cst)); kept_list.append((s, e, cst))
                    for s, e, cst in refs:
                        w = text[s:e]
                        if ilean.written_matches(w, cst): c[f"{where}.kept"] += 1; continue
                        if where == "statement" and cst == d["full_name"]: continue
                        k = E.classify(w, cst)
                        # a dropped `@X` / `X.{u}` whose bare form is ALSO recorded is a duplicate, not a loss
                        if k in ("universe_instantiation",) and (s, cst) in kept_starts:
                            k = "duplicate_of_kept"
                        elif k in ("notation", "identifier_same_last_component", "leading_dot_identifier"):
                            if any(cst == c2 and s2 < e and e2 > s for (s2, e2, c2) in kept_list):
                                k = k + "_DUP"
                        c[f"{where}.dropped"] += 1; c[f"{where}.dropped.{k}"] += 1
                        bcc[k][cst] += 1; bcw[k][w] += 1; row_cls.add(k)
                        if len(ex[k]) < 8:
                            ex[k].append({"module": rec["module"], "decl": d["full_name"], "where": where, "written": w, "const": cst,
                                          "ctx": text[max(0, s - 50):e + 30]})
                for k in row_cls: rows_with[k] += 1
    return c, bcc, bcw, ex, rows_with
def main():
    t0 = time.time()
    A = pickle.loads((E.TMP / "pass_a.pkl").read_bytes())
    reader = ShardReader("/data/scmd/shards/corpus_v5c", check_geometry=False)
    emitted = set(int(x) for x in reader.decl_ords()); G["emitted"] = emitted
    lines, first = [], 0
    for off, n, mod in A["lines"]:
        if any(o in emitted for o in range(first, first + n)): lines.append((off, first, mod))
        first += n
    n = len(lines) // 240 + 1
    chunks = [lines[i:i + n] for i in range(0, len(lines), n)]
    C = Counter(); BCC = defaultdict(Counter); BCW = defaultdict(Counter); EX = defaultdict(list); RW = Counter()
    with mp.get_context("fork").Pool(12) as pool:
        for c, bcc, bcw, ex, rw in pool.imap_unordered(work, chunks):
            C.update(c); RW.update(rw)
            for k, v in bcc.items(): BCC[k].update(v)
            for k, v in bcw.items(): BCW[k].update(v)
            for k, v in ex.items():
                if len(EX[k]) < 8: EX[k].extend(v[:8 - len(EX[k])])
    out = {"corpus_id": reader.manifest.corpus_id, "n_modules": len(lines), "counts": dict(sorted(C.items())), "rows_with_class": dict(RW),
           "by_class_const_top": {k: v.most_common(30) for k, v in BCC.items()},
           "by_class_distinct_consts": {k: len(v) for k, v in BCC.items()},
           "by_class_written_top": {k: v.most_common(30) for k, v in BCW.items()}, "examples": EX, "elapsed_s": round(time.time() - t0, 1)}
    (E.TMP / "pass_e_full2.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print(json.dumps({"counts": out["counts"], "rows_with_class": out["rows_with_class"], "distinct": out["by_class_distinct_consts"], "elapsed": out["elapsed_s"]}, indent=1))
if __name__ == "__main__":
    main()
