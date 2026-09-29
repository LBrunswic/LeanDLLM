"""Step 12 (splits lane): the build's `shingles` on hand-made statements — what it cannot see.
(1) numerals are dropped (`_TOKEN`, splits.py:577 has no digit class); (2) single-letter binders are
dropped, so argument order vanishes (splits.py:585-594); (3) a leading NAME costs one shingle per side,
so identical bodies under two names reach J >= 0.9 only at >= 19 shingles (J = (m-1)/(m+1))."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd()))
from scmd.data.splits import _TOKEN, jaccard, shingles
a, b = "foo (x : ℕ) : x ^ 2 + 0 = x ^ 2", "bar (y : ℕ) : y ^ 3 + 1 = y ^ 3"
print("tokens a:", _TOKEN.findall(a)); print("tokens b:", _TOKEN.findall(b))
print("J with names:", round(jaccard(shingles(a), shingles(b)), 4), "| J bodies:", jaccard(shingles(a[4:]), shingles(b[4:])))
c, d = "(a b : α) : a ≤ b ↔ b ≥ a", "(a b : α) : b ≤ a ↔ a ≥ b"
print("argument-swapped bodies J:", jaccard(shingles(c), shingles(d)))
for m in (10, 17, 18, 19, 20, 30):
    body = " ".join(f"t{i}" for i in range(m + 1))          # m + 1 body tokens + 1 name = m shingles
    sa, sb = shingles("nameA " + body), shingles("nameB " + body)
    print(f"{len(sa)} shingles: identical bodies, different names -> J = {jaccard(sa, sb):.4f}")
