#!/bin/bash
mkdir -p "${LEAN_GROWTH_WORK:-/data/scmd/scratch/lean-growth}/clones" && cd "${LEAN_GROWTH_WORK:-/data/scmd/scratch/lean-growth}/clones"
for r in leanprover-community/mathlib4 anthropics/formal-math openai/NavierStokesAndEuler ImperialCollegeLondon/FLT AxiomMath/Stacks anthropics/fermats-last-theorem leanprover-community/riemann-hypothesis openai/math; do
  d=$(echo $r | tr / _).git
  [ -d "$d" ] && { echo "have $d"; continue; }
  echo "$(date -u +%T) cloning $r"
  ionice -c2 -n7 git clone --bare --quiet https://github.com/$r.git $d || echo "FAILED $r"
  echo "$(date -u +%T) done $r $(du -sh $d | cut -f1)"
done
