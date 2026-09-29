"""findslow: time each row of one chunk with a per-row alarm; report rows over the budget."""
import pickle, sys, time, signal, pathlib
sys.path.insert(0, "/data/scmd/scratch/v5c-review/tmp/verify_pointers")
import vplib as L
import analyze as A

k, lo, hi = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
A.KINDS = pickle.load(open("/data/scmd/scratch/v5c-review/tmp/verify_pointers/kinds_fp0.pkl", "rb"))
A.ROWNAMES = frozenset(L.reader().decls)
rows = pickle.load(open(f"/data/scmd/scratch/v5c-review/tmp/verify_pointers/rows/chunk_{k:02d}.pkl", "rb"))


def h(*a):
    raise TimeoutError()


signal.signal(signal.SIGALRM, h)
A.OUT = pathlib.Path("/tmp/vp_prof_out")
A.OUT.mkdir(exist_ok=True)
base = rows[0]["row"]
slow = []
for idx in range(max(0, lo - base), min(len(rows), hi - base)):
    A.pickle.load = lambda f, _r=[rows[idx]]: _r
    signal.alarm(6)
    t = time.time()
    try:
        A.work(0)
        dt = time.time() - t
        if dt > 0.3:
            slow.append((rows[idx]["row"], round(dt, 2)))
    except TimeoutError:
        slow.append((rows[idx]["row"], "TIMEOUT"))
    signal.alarm(0)
print(slow[:40])
