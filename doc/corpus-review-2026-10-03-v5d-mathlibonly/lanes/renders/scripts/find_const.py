import sys
sys.path.insert(0, "/data/scmd/scratch/v5d/ml-review/lanes/renders/scripts")
from lib import Names, constproj
N = Names(); C = constproj()
want = set(sys.argv[1:])
for i, nm in enumerate(C["name"]):
    j = N.user_joined(nm)
    if j in want:
        print(i, j, C["kind"][i], C["role"][i], C["module"][i], "internal" if C["is_internal"][i] else "")
