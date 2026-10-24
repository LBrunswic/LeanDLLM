# Check.lean generator

`Check.lean` is generated, not written. From the package root, after a full `lake build`:

```
lake env lean tools/checkgen/gen.lean          # writes /tmp/lp2gen/{theorems,private}.tsv
python3 tools/checkgen/assemble.py Check.lean /tmp/lp2gen/theorems.tsv /tmp/lp2gen/private.tsv \
  tools/checkgen/registers.lean > Check.new.lean && mv Check.new.lean Check.lean
lake env lean Check.lean                        # every #print axioms, then the register check
```

`assemble.py` keeps `Check.lean`'s header, rewrites the private-theorem list and the `#print axioms` lines from the
two TSVs, and appends `registers.lean` (the register and premise check; it throws, so a mismatch is a non-zero exit).
`gen.lean` writes under `/tmp/lp2gen/` (create it first). None of these files is in a library.
