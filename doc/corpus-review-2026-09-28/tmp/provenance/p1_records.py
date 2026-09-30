"""Pass 1 (provenance lane): stream canon_v9/records.jsonl once, keep a compact per-declaration
table and a per-line provenance table. Read-only; writes only under this scratch directory.

Ordinal rule copied from scmd/tok/corpus.py:iter_blocks(with_ord=True): the counter advances over
EVERY declaration of every line, in file order.
"""
import hashlib, json, pickle, sys, time
from collections import Counter

REC = "/data/scmd/corpus/v5_p2m_gcp/canon_v9/records.jsonl"
OUT = "/data/scmd/scratch/v5c-review/tmp/provenance/p1_records.pkl"

t0 = time.time()
intern = sys.intern
lines = []          # per line: dict(library, module, file, ok, pin, prov_bin, prov_skel, prov_code, prov_opts, n_decls, first_ord)
names, modules, libs_idx = [], [], []
is_thm, has_proof, has_pp, kw, is_priv = [], [], [], [], []
pp_h, stmt_h, files = [], [], []
LIB = {}
ordinal = 0
with open(REC, encoding="utf-8") as fh:
    for li, line in enumerate(fh):
        r = json.loads(line)
        prov = r.get("provenance") or {}
        lib = r.get("library") or ""
        if lib not in LIB:
            LIB[lib] = len(LIB)
        decls = r.get("decls") or ()
        lines.append({"library": lib, "module": r.get("module"), "file": r.get("file"),
                      "ok": r.get("ok"), "pin": r.get("pin"),
                      "prov_bin": prov.get("repl_binary_sha256"), "prov_skel": prov.get("repl_skeleton"),
                      "prov_code": prov.get("code_sha"),
                      "prov_opts": tuple(prov.get("lean_options") or ()) if prov else None,
                      "has_prov": bool(prov), "n_decls": len(decls), "first_ord": ordinal,
                      "source_sha256": r.get("source_sha256")})
        for d in decls:
            names.append(intern(d.get("full_name") or ""))
            modules.append(intern(d.get("module") or ""))
            libs_idx.append(LIB[lib])
            is_thm.append(bool(d.get("is_thm")))
            has_proof.append(bool(d.get("proof_source")))
            pp = d.get("pp_type")
            has_pp.append(bool(pp))
            pp_h.append(hashlib.blake2b(pp.encode(), digest_size=8).hexdigest() if pp else "")
            st = d.get("stmt_source") or ""
            stmt_h.append(hashlib.blake2b(" ".join(st.split()).encode(), digest_size=8).hexdigest() if st else "")
            kw.append(intern(d.get("keyword") or ""))
            is_priv.append(bool(d.get("is_private")))
            files.append(intern(d.get("file") or ""))
            ordinal += 1
        if li % 5000 == 0:
            print(f"{li} lines {ordinal} decls {time.time()-t0:.0f}s", file=sys.stderr, flush=True)

LIBS = [None] * len(LIB)
for k, v in LIB.items():
    LIBS[v] = k
with open(OUT, "wb") as f:
    pickle.dump({"lines": lines, "names": names, "modules": modules, "lib_idx": libs_idx, "libs": LIBS,
                 "is_thm": is_thm, "has_proof": has_proof, "has_pp": has_pp, "pp_h": pp_h,
                 "stmt_h": stmt_h, "kw": kw, "is_priv": is_priv, "files": files}, f, protocol=5)
print(json.dumps({"lines": len(lines), "decls": ordinal, "libs": LIBS, "elapsed_s": round(time.time()-t0, 1)}))
