"""Every `.lean` blob that ever appeared on the main branch of the libraries other repositories
vendor (mathlib4, lean4, batteries; and Lean 3 mathlib) and of the cloned 2026 landmarks, with
the commit time it first appeared and the repository that published it.

Used by measure.py's history-aware deduplication: a blob in some repository's tree at date d
that mathlib/lean4/batteries had ALREADY published before d (an older version of a library file,
i.e. a stale vendored copy) is not new public source. Needs only commits and trees, so lean4 and
batteries are blobless clones. Output: WORK/history.json {sha: [first_commit_unix_time, owning_repo]}.
"""
from __future__ import annotations

import json
import subprocess

from snapshot import CLONES, WORK, keep

LIBS = [  # (clone dir, branch, owning repo)
    ("leanprover-community_mathlib4.git", "master", "leanprover-community/mathlib4"),
    ("leanprover_lean4.blobless.git", "master", "leanprover/lean4"),
    ("leanprover-community_batteries.blobless.git", "main", "leanprover-community/batteries"),
    # Lean 3 mathlib: vendored Lean 3 copies inside otherwise-Lean-4 repos are not Lean 4 source
    ("leanprover-community_mathlib3.blobless.git", "master", "leanprover-community/mathlib"),
    # the cloned landmarks: copies of an OLDER version of a landmark are not new source either
    ("openai_math.git", "main", "openai/math"),
    ("anthropics_fermats-last-theorem.git", "main", "anthropics/fermats-last-theorem"),
    ("AxiomMath_Stacks.git", "main", "AxiomMath/Stacks"),
    ("leanprover-community_riemann-hypothesis.git", "original", "leanprover-community/riemann-hypothesis"),
    ("leanprover-community_riemann-hypothesis.git", "main", "leanprover-community/riemann-hypothesis"),
    ("anthropics_formal-math.git", "main", "anthropics/formal-math"),
    ("openai_NavierStokesAndEuler.git", "main", "openai/NavierStokesAndEuler"),
    ("ImperialCollegeLondon_FLT.git", "main", "ImperialCollegeLondon/FLT"),
]


def main():
    first: dict[str, list] = {}
    for d, br, owner in LIBS:
        p = subprocess.Popen(["git", "-C", str(CLONES / d), "log", "--raw", "--no-renames",
                              "--no-abbrev", "-m", "--format=C%ct", br],
                             stdout=subprocess.PIPE, text=True, errors="replace")
        t, n = 0, 0
        for line in p.stdout:
            if line.startswith("C"):
                t = int(line[1:])
            elif line.startswith(":"):
                meta, path = line.rstrip("\n").split("\t", 1)
                f = meta.split()
                sha, status = f[3], f[4]
                if status[0] in "AMT" and keep(path):
                    if sha not in first or t < first[sha][0]:
                        first[sha] = [t, owner]
                    n += 1
        p.wait()
        print(d, br, n, len(first), flush=True)
    (WORK / "history.json").write_text(json.dumps(first))


if __name__ == "__main__":
    main()
