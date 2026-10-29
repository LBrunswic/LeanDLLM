"""s02a — corpus_v5c: each slot premise's type-record keyword and module, under BUILD semantics (the
FIRST record carrying the name and a pp_type; verify_slots s2_records.py `prem`), from the verifier's
records_extract.pkl. A premise absent from `prem` is bank-rendered (no record carries a pp_type).
Writes out/v5c_prem_kw.pkl {name: (keyword, module)}."""
import pickle, time
from pathlib import Path
T0 = time.time()
rx = pickle.load(open("/data/scmd/scratch/v5c-review/tmp/verify_slots/records_extract.pkl", "rb"))
prem = rx["prem"]
out = {n: ((d.get("keyword") or "?"), d.get("module")) for n, d in prem.items()}
del rx, prem
pickle.dump(out, open(Path("/data/scmd/scratch/v5d/ml-review/lanes/before-after/out/v5c_prem_kw.pkl"), "wb"))
print(len(out), round(time.time() - T0, 1), "s")
