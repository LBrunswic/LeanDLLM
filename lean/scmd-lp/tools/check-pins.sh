#!/usr/bin/env bash
# Pins of scmd-lp, each checked rather than trusted:
#   1. the Core is byte-identical to the vendored LeanPrince2 copy (lean/LeanPrince2/Core), which PROVENANCE.md
#      records as byte-identical to hyperlolipop:~/LeanPrince2 at copy time;
#   2. the toolchain and the resolved revisions of mathlib and the four v6b packages;
#   3. every `@mirror` constant in Scmd/Geometry.lean still has its literal in the Python it mirrors.
# Exit 0 only when all hold. Run from anywhere.
set -u
here="$(cd "$(dirname "$0")/.." && pwd)"
wt="$(cd "$here/../.." && pwd)"
fail=0
ok()  { printf 'ok    %s\n' "$1"; }
bad() { printf 'FAIL  %s\n' "$1"; fail=1; }

# 1. Core byte identity
for f in Core.lean Instances.lean; do
  if cmp -s "$here/Core/$f" "$wt/lean/LeanPrince2/Core/$f"; then ok "Core/$f == lean/LeanPrince2/Core/$f"
  else bad "Core/$f differs from lean/LeanPrince2/Core/$f"; fi
done
want=$(grep -E '  \./Core/Core\.lean$' "$wt/lean/LeanPrince2/PROVENANCE.md" | cut -d' ' -f1)
have=$(sha256sum "$here/Core/Core.lean" | cut -d' ' -f1)
[ "$want" = "$have" ] && ok "Core/Core.lean sha256 matches PROVENANCE ($have)" || bad "Core sha256 $have != PROVENANCE $want"

# 2. toolchain and dependency revisions
[ "$(cat "$here/lean-toolchain")" = "leanprover/lean4:v4.34.0" ] && ok "toolchain v4.34.0" || bad "toolchain moved"
rev() { python3 -c "import json,sys;m=json.load(open('$here/lake-manifest.json'));print(next(p['rev'] for p in m['packages'] if p['name']==sys.argv[1]))" "$1"; }
[ "$(rev mathlib)" = "5ed2965256430c3649e86755f9576b54eca72435" ] && ok "mathlib 5ed2965 (v4.34.0)" || bad "mathlib rev $(rev mathlib)"
for p in «scmd-spec» «scmd-core» «scmd-db» «scmd-check»; do
  [ "$(rev "$p")" = "ed45d7fa2b8762c085b4f0687b930e6ce2f4e986" ] && ok "$p ed45d7f" || bad "$p rev $(rev "$p")"
done

# 3. @mirror constants: the Lean literal must appear as `NAME ... = <literal>` in the Python
mirror() {  # lean_def python_file python_regex
  local lit; lit=$(grep -E "^def $1 : Nat := " "$here/Scmd/Geometry.lean" | sed -E 's/.*:= ([0-9]+).*/\1/')
  if [ -z "$lit" ]; then bad "Geometry.$1 not found"; return; fi
  if grep -qE "$3[^=]*= *$lit\b" "$wt/$2"; then ok "Geometry.$1 = $lit mirrors $2"
  else bad "Geometry.$1 = $lit not found as '$3 … = $lit' in $2"; fi
}
mirror vTok      scmd/model/scmd.py     '^V5E_V_TOK'
mirror indexPool scmd/model/scmd.py     '^V6_INDEX_POOL'
mirror nCore     scmd/model/scmd.py     '^V6_N_CORE'
mirror nRoles    scmd/model/scmd.py     '^V5E_N_ROLES'
mirror padId     scmd/common/schemas.py '^PAD_ID'
mirror maskId    scmd/common/schemas.py '^MASK_ID'
mirror eosId     scmd/common/schemas.py '^EOS_ID'
mirror unkId     scmd/common/schemas.py '^UNK_ID'
mirror premiseId scmd/common/schemas.py '^PREMISE_ID'

# 4. string/number pins outside Geometry: the Lean literal must equal the value in the file it mirrors
pin() {  # label lean_file lean_def_regex source_file source_regex
  local lv sv
  lv=$(grep -E "$3" "$here/$2" | head -1 | sed -E 's/.*:= *"?([0-9a-f]+)"?.*/\1/')
  sv=$(grep -E "$5" "$wt/$4" | head -1 | sed -E 's/.*[=:] *"?([0-9a-f]+)"?,?.*/\1/')
  if [ -n "$lv" ] && [ "$lv" = "$sv" ]; then ok "$1 = ${lv:0:16} mirrors $4"
  else bad "$1: Lean '${lv}' vs $4 '${sv}'"; fi
}
pin "Tok.cst2kV6Id"            Scmd/Tok.lean  '^def cst2kV6Id'          scmd/tok/artifacts/cst2k_v6/CARD.json '^ *"tokenizer_id"'
pin "View.v6aEncodeViewId"     Scmd/View.lean '^def v6aEncodeViewId'    configs/pilot40m-v6.toml              '^view_id'
pin "View.nTrainable"          Scmd/View.lean '^def nTrainable'         configs/pilot40m-v6.toml              '^n_examples'

exit $fail
