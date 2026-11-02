#!/usr/bin/env bash
# Pins of scmd-lp, each checked rather than trusted:
#   1. the Core is byte-identical to the vendored LeanPrince2 copy (lean/LeanPrince2/Core), which PROVENANCE.md
#      records as byte-identical to hyperlolipop:~/LeanPrince2 at copy time;
#   2. the toolchain and the resolved revisions of mathlib and the four v6b packages;
#   3. every `@mirror` constant in Scmd/Geometry.lean still has its literal in the Python it mirrors;
#   4. a sample of identity strings outside Geometry;
#   5. the [wp-o] Python commit (`Scmd.Verify.wpoCommit`, branch v6/wp-o-s50pkg of ~/LeanDLLM-s50pkg) exists, the file
#      digests the package records are the files AT it, and every named function the [wp-o] notes cite is defined
#      at the cited line AT it.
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

# 5. the [wp-o] Python commit: present, the recorded digests, and the cited definitions at their cited lines
s50="${SCMD_S50PKG:-$HOME/LeanDLLM-s50pkg}"
leanstr() { grep -E "^def $1 : String := " "$here/Scmd/Verify.lean" | sed -E 's/.*:= "([0-9a-f]+)".*/\1/'; }
wpo=$(leanstr wpoCommit)
if [ -z "$wpo" ]; then bad "Scmd.Verify.wpoCommit not found"
elif git -C "$s50" cat-file -e "$wpo^{commit}" 2>/dev/null; then
  ok "wpoCommit ${wpo:0:12} exists in $s50 ($(git -C "$s50" log -1 --format=%s "$wpo" | cut -c1-60)…)"
  digest() {  # lean_def path
    local want have; want=$(leanstr "$1")
    have=$(git -C "$s50" show "$wpo:$2" 2>/dev/null | sha256sum | cut -d' ' -f1)
    [ -n "$want" ] && [ "$want" = "$have" ] && ok "Verify.$1 = sha256 of $2 @ ${wpo:0:7} (${want:0:16})" \
      || bad "Verify.$1 '${want:0:16}' vs sha256 of $2 @ ${wpo:0:7} '${have:0:16}'"
  }
  digest wpoVerifySha256 scmd/lean/v5e_verify.py
  digest wpoScoreSha256  scmd/eval/v5e_score.py
  digest wpoDraftSha256  doc/v6-gates-draft-2026-10-19.toml
  at() {  # path line regex — line `line` of path AT the commit matches regex
    local got; got=$(git -C "$s50" show "$wpo:$1" 2>/dev/null | sed -n "$2p")
    if printf '%s' "$got" | grep -qE "$3"; then ok "[wp-o] $1:$2 is '$3'"
    else bad "[wp-o] $1:$2 is not '$3' (got: ${got:0:60})"; fi
  }
  V=scmd/lean/v5e_verify.py; S=scmd/eval/v5e_score.py; C=scmd/eval/v5e_cli.py; D=scmd/eval/v5e_draw.py
  at $V 131  '^_IDENT = '
  at $V 165  '^SEARCH_TACTIC_TOKENS'
  at $V 174  '^def search_token\('
  at $V 186  '^def norm_parts\('
  at $V 191  '^def _num_suffix\('
  at $V 195  '^def is_internal_detail\('
  at $V 215  '^def base_digest\('
  at $V 225  '^class Base\b'
  at $V 277  '^def proof_citations\('
  at $V 335  '^def cites_outside_base\('
  at $V 349  '^def citation_verdict\('
  at $V 483  '^def text_guard\('
  at $V 502  '^def user_parts\('
  at $V 572  '^def classify\('
  at $V 697  '    def as_dict\('
  at $V 756  '^def verify\('
  at $V 1089 '^class VerdictMap\b'
  at $V 1137 '    def lookup\('
  at $V 1154 '^def verdict_key\('
  at $V 1159 '^def read_verdicts\('
  at $S 138  '^def verdict_of\('
  at $S 152  '^def join\('
  at $S 595  '^def tree_arm_labels\('
  at $S 610  '^def tree_control_rows\('
  at $S 708  '^ACCEPT_RULE_KEY = '
  at $S 709  '^CITATIONS_ON = '
  at $S 712  '^def accept_rule_row\('
  at $S 755  '^def provenance_of\('
  at $S 797  '^def load_tree_control\('
  at $S 817  '^def s43f_measurements\('
  at $S 1082 'eval.s43f_bridge_reference_rule'
  at $C 772  '^class BaseResolver\b'
  at $C 1206 '^BRIDGE_RULE_PRE_S50 = '
  at $C 1209 '^def load_bridge_reference\('
  at $C 1263 '^def load_controls\('
  at $C 1308 '^def verdict_rule\('
  at $V 147  '^V_REFUSED_CITATION = '
  at $V 156  '^SEARCH_TACTIC_KINDS'
  at $V 170  '^def _search_kind\('
  at $V 237  '^    presented: '
  at $V 240  '    def build\('
  at $V 263  '^class Citations\b'
  at $V 274  '^CITES_OUTSIDE_MAX = 8'
  at $V 1105 '    def _put\('
  at $V 1113 '    def _resolve\('
  at $S 592  '^TREE_CONTROL_SOURCE = '
  at $S 1022 'arm_unread\[arm\]'
  at $C 1289 'verdict_of\(verdicts, r\)'
  at scmd/common/sidecar.py 55 '^def parse_sha256_sidecar\('
  at tools/measure/tree_gold_control.py 23 '^THE ACCEPT RULE'
  T=doc/v6-gates-draft-2026-10-19.toml
  at $T 191 '^\[S50.thresholds\]'
  at $T 193 '^arms = '
  at $T 194 '^seeds = '
  at $T 198 'replace the key with that file'
  at $T 200 '^control_tier = '
  at $T 201 '^tree_arms = '
  at $T 202 '^epochs = '
  at $T 209 '^populations_sha = '
  at $T 225 '^draw_hosts = '
  at $T 247 '^bridge_slice = '
  at $D 483  '^def base_fields\('
  at $D 508  '^def tree_record\('
  at scmd/common/sidecar.py 72 '^def read_sha256_sidecar\('
  at tools/measure/tree_gold_control.py 486 'add_argument\("--citations"'
  at doc/v6-gates-draft-2026-10-19.toml 199 '^arms_by_tier = '
  at doc/v6-gates-draft-2026-10-19.toml 244 '^verify_citations = "on"'
else bad "wpoCommit $wpo is not a commit of $s50"; fi

exit $fail
