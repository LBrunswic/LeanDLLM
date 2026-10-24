import sys
check, thms, privs, claims = sys.argv[1:5]
src = open(check).read()
marker = "Private theorems cannot be named from here and are covered through the public theorems that use\nthem:\n"
i = src.index(marker) + len(marker)
head = src[:i]
out = [head]
for l in open(privs).read().splitlines():
    if l.strip():
        m, n = l.split("\t"); out.append(f"  `{m}` {n}\n")
out.append("-/\n\n")
cur = None
for l in open(thms).read().splitlines():
    if not l.strip(): continue
    m, n = l.split("\t")
    if m != cur:
        out.append(f"\n-- {m.replace('.', '/')}.lean\n"); cur = m
    out.append(f"#print axioms {n}\n")
out.append("\n")
out.append(open(claims).read())
sys.stdout.write("".join(out))
