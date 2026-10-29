"""verify_lanes_B S1: cross-boundary exact copies, per ROW (prov -> my records index), two keys.

K_src   : body = target_text minus the row's resolved name and a GAP-M2-033 keyword (whitespace already
          collapsed by the renderer) + the EXACT proof_source (no whitespace normalisation).
K_model : my own decode of the SHARD's target (minus the name prefix) and proof, each pointer replaced
          by the content hash of the slot it points at (the premise's rendered tokens in THAT row) --
          what the model sees, modulo randomised slot names and distractors.
Membership: the atlas's per-row split columns; trainable = train on all three.
Also: exact-body cross-library pairs (name-free), against the build's 11 mathlib statement pairs.
"""
import sys, os, re, json, pickle, time, hashlib, sqlite3
import numpy as np
import multiprocessing as mp
from collections import Counter, defaultdict

sys.path.insert(0, "/home/maxbrain/LeanDLLM/.claude/worktrees/v5c")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mydec
OUT = os.path.dirname(os.path.abspath(__file__))
SH = "/data/scmd/shards/corpus_v5c"
KW = re.compile(r"^\s*(?:(?:private|protected|scoped|local|nonrec|noncomputable|partial|unsafe)\s+)*"
                r"(?:theorem|lemma|def|abbrev|instance|structure|class|inductive|opaque|axiom)\b")
H = lambda s: hashlib.blake2b(s.encode("utf-8", "surrogatepass"), digest_size=12).digest()
PIECES = None


def init():
    global PIECES
    PIECES = mydec.load_pieces()


def work(chunk):
    from scmd.data.premise import _from_source
    out = []
    for (r, name, stmt, proof, tids, pids, slots) in chunk:
        tt = _from_source(name, stmt)
        body = tt[len(name):].lstrip() if tt.startswith(name) else tt
        m = KW.match(body)
        body_nokw = body[m.end():].lstrip() if m else body
        ksrc = H(body_nokw + "\x00" + proof)
        kbody = H(body_nokw)
        sh = [hashlib.blake2b(s.tobytes(), digest_size=8).hexdigest() for s in slots]
        dt, _, _ = mydec.decode_ids(tids, PIECES)
        dp, _, _ = mydec.decode_ids(pids, PIECES)
        ok = dt.startswith(name + " ") or dt == name
        rest = dt[len(name):] if ok else dt

        def sub(t):
            return "".join(("⟪" + sh[ord(c) - mydec.PTR0] + "⟫") if ord(c) >= mydec.PTR0 else c for c in t)
        kmod = H(sub(rest) + "\x00" + sub(dp))
        out.append((r, ksrc, kbody, kmod, ok))
    return out


def main():
    t0 = time.time()
    blocks = pickle.load(open(f"{OUT}/idx_blocks.pkl", "rb"))
    pa = np.fromfile(f"{SH}/prov.u16", dtype=np.uint16)
    ords = (pa[0::2].astype(np.int64) << 16) | pa[1::2].astype(np.int64)
    n = len(ords)
    ta, to = np.fromfile(f"{SH}/target.u16", dtype=np.uint16), np.fromfile(f"{SH}/target.off", dtype=np.int64)
    pra, pro = np.fromfile(f"{SH}/proof.u16", dtype=np.uint16), np.fromfile(f"{SH}/proof.off", dtype=np.int64)
    pma, pmo = np.fromfile(f"{SH}/premise.u16", dtype=np.uint16), np.fromfile(f"{SH}/premise.off", dtype=np.int64)
    pla, plo = np.fromfile(f"{SH}/premise_len.u16", dtype=np.uint16), np.fromfile(f"{SH}/premise_len.off", dtype=np.int64)
    con = sqlite3.connect(f"file:{SH}/atlas.sqlite?mode=ro", uri=True)
    cols = con.execute("select row, split_file, split_temporal, split_novel_premises, role, library from rows order by row").fetchall()
    assert len(cols) == n and all(cols[i][0] == i for i in range(n))
    roles = {c: l for c, l in con.execute("select code,label from _codes where column_name='role'")}

    def chunks(size=4000):
        for a in range(0, n, size):
            ch = []
            for r in range(a, min(n, a + size)):
                b = blocks[int(ords[r])]
                lens = pla[plo[r]:plo[r + 1]].astype(np.int64)
                base = pmo[r]
                sl, at = [], 0
                for L in lens:
                    sl.append(pma[base + at: base + at + L].copy())
                    at += L
                ch.append((r, b[1], b[4], b[5], ta[to[r]:to[r + 1]].copy(), pra[pro[r]:pro[r + 1]].copy(), sl))
            yield ch

    res = [None] * n
    with mp.get_context("fork").Pool(12, initializer=init) as pool:
        for out in pool.imap(work, chunks()):
            for (r, ks, kb, km, ok) in out:
                res[r] = (ks, kb, km, ok)
    print("keys", round(time.time() - t0, 1), "name-prefix ok", sum(1 for x in res if x[3]), flush=True)
    trainable = [i for i in range(n) if cols[i][1] == 0 and cols[i][2] == 0 and cols[i][3] == 0]
    T = {k: set(res[i][k] for i in trainable) for k in (0, 1, 2)}
    pops = {"file": [i for i in range(n) if cols[i][1] == 1],
            "temporal": [i for i in range(n) if cols[i][2] == 1],
            "novel_premises": [i for i in range(n) if cols[i][3] == 1]}
    pops["union"] = sorted(set().union(*map(set, pops.values())))
    rep = {"n_rows": n, "trainable_rows": len(trainable)}
    for p, rows in pops.items():
        d = {"rows": len(rows)}
        for k, nm in ((0, "src_body_proof"), (1, "src_body"), (2, "model_view")):
            hit = [i for i in rows if res[i][k] in T[k]]
            d[nm] = len(hit)
            d[nm + "_frac"] = round(len(hit) / max(1, len(rows)), 4)
            byrole = Counter(roles[cols[i][4]].split(" ")[0] for i in hit)
            d[nm + "_by_role"] = dict(byrole)
        d["rows_by_role"] = dict(Counter(roles[cols[i][4]].split(" ")[0] for i in rows))
        rep[p] = d
        print(p, json.dumps(d), flush=True)
    # src-identical but model-different (held-out file rows)
    f = pops["file"]
    rep["file_src_hit_model_miss"] = sum(1 for i in f if res[i][0] in T[0] and res[i][2] not in T[2])
    rep["file_model_hit_src_miss"] = sum(1 for i in f if res[i][2] in T[2] and res[i][0] not in T[0])
    # cross-library exact-body groups (name-free): does any mathlib row share a body with an FLT row?
    libs = [cols[i][5] for i in range(n)]
    lib_lab = {c: l for c, l in con.execute("select code,label from _lookup where column_name='library'")} if False else None
    by_body = defaultdict(set)
    for i in range(n):
        by_body[res[i][1]].add(i)
    ml_code = con.execute("select library from rows where library_s='mathlib' limit 1").fetchone()[0]
    ml_rows_with_flt_twin = [i for i in range(n) if libs[i] == ml_code and any(libs[j] != ml_code for j in by_body[res[i][1]])]
    ml_rows_with_flt_twin_bp = 0
    by_bp = defaultdict(set)
    for i in range(n):
        by_bp[res[i][0]].add(i)
    ml_rows_with_flt_twin_bp = sum(1 for i in range(n) if libs[i] == ml_code and any(libs[j] != ml_code for j in by_bp[res[i][0]]))
    rep["mathlib_rows_with_exact_body_flt_twin"] = len(ml_rows_with_flt_twin)
    rep["mathlib_rows_with_exact_body_and_proof_flt_twin"] = ml_rows_with_flt_twin_bp
    rep["examples_mathlib_flt_body_twins"] = []
    decls = open(f"{SH}/decls.txt", encoding="utf-8").read().split("\n")
    for i in ml_rows_with_flt_twin[:25]:
        tw = [decls[j] for j in by_body[res[i][1]] if libs[j] != ml_code][:3]
        rep["examples_mathlib_flt_body_twins"].append((decls[i], tw))
    print(json.dumps({k: rep[k] for k in rep if k.startswith(("file_src", "file_model", "mathlib_rows"))}), flush=True)
    json.dump(rep, open(f"{OUT}/s1_twins.json", "w"), indent=1, ensure_ascii=False)
    pickle.dump({"res": res, "cols": cols}, open(f"{OUT}/s1_keys.pkl", "wb"))
    print("done", round(time.time() - t0, 1))


if __name__ == "__main__":
    main()
