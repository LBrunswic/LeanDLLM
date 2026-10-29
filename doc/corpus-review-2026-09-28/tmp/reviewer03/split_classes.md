# reviewer03 — stmt/proof split classes over all 697,393 corpus_v5c rows (2026-09-28, node1)
Join: shard prov ordinals -> canon_v9/records.jsonl (iter_blocks with_ord). Heuristic regexes on stmt_source:
- DANGLE  `=>\s*\Z`  (stmt ends at a match alternative / fun arrow; proof_source = its RHS)
- WHEREF  `\bwhere\b[ \t]*\n(?:.*\n)*?[ \t]+[^\s|][^\n]*:=`  (where-structure field definitions in stmt)
- TERMSPLIT value_sep == ' ' and `:=\s*\S` in stmt (value split at its last argument/`by` block)
- GAP-M2-032's rule `:=\s*by\s*\n`

counts: union 13,014; union NOT matched by GAP-M2-032 rule 10,475 (dangle 5,604 · term 3,079 · where 1,792);
by library (not-gap032): Mathlib 6,649 · P2M 3,575 · Definitions 251.
stmt_ends_with_=> 6,922 (5,604 not gap032); where-field 2,590 (1,866 not gap032); sep' ' & := 9,287 (7,438 not gap032).
value_sep distribution: ' := ' 543,661 · ' :=\n  ' 138,936 · ' ' 10,748 · '\n  ' 3,276 · ...
Spot check 12/12 true positives, e.g. NumberField.SiegelVolume.archPiMat_one stmt tail
`:= matrix_eq_of_forall_archEval F fun w =>` / proof `by by_cases hw : w = v₀ ...`; CharP.congr `:= h ▸` / proof `‹CharP R p›`.
Premise side (slots): map_pow (11,601 citing decls), pow_mem (1,926), Ideal.Quotient.mk (8,588), IsLocalRing.maximalIdeal (20,970),
Filter.cofinite_eq_bot (48) all have mis-split records, so their slots carry proof/body fragments.

# EMPTY SLOTS (reviewer03, found at row 79021)
premise_len.u16 over the whole shard: 7,581,162 slots, 59,334 have length 0, in 53,466 rows (7.67%).
Joined to deps (load_deps_by_module, (module_s, decl) from atlas.sqlite): 831 distinct premises, 0 unmatched.
Top: IntermediateField 11,179 · NumberField.InfinitePlace 9,867 · Module.Basis 3,454 · HopfAlgebra 1,907 ·
Localization.Away 1,883 · PadicAlgCl 1,420 · NumberField.mixedEmbedding.mixedSpace 1,298 · FractionRing 1,250 ·
NormedAddCommGroup 1,216 · Representation 1,106 · ModularCurve.LevelPData 1,042 · FractionalIdeal 981 · ... ·
CategoryTheory.Limits.IsLimit 237. Slots by citing-row role: solution_helper 29,859 · library 11,677 ·
solution 8,893 · theorem_shim 7,768 · definition_support 1,137. Full list: empty_slots.json.
Mechanisms (records): (i) structure/class: stmt_source = docstring (+ attribute) only, the `structure …` block went to
proof_source (IntermediateField, Module.Basis, IsLimit, value_sep '\n'); (ii) `def X := body` with no binders/type
ascription: rest after keyword+name is empty and the body is proof_source (ENNReal `:= WithTop ℝ≥0`, InfinitePlace).
Code: scmd/data/premise.py:159 returns the bare name when rest is empty -> premise_rest '' ; scmd/data/build.py:654
accepts it; only the bank (HYP) path refuses an empty type (premise.py:130).

# SLOT CENSUS (reviewer03, slot_census.py, 77 s, 2.5 GB) — build's premise_rest over the first record with pp_type
rows 697,393 · distinct premises 671,070 · slot occurrences 7,581,162. Classes (premises / slot occ. / rows affected):
- empty                 831 / 59,334 (0.78%) / 53,466 (7.67%)   == premise_len==0 measurement exactly (validation)
- keyword_leftover   20,786 / 140,755 (1.86%) / 95,259 (13.66%)  _KEYWORDS lacks private def 8,100 · private lemma 4,209 ·
                     private noncomputable 4,050 · noncomputable abbrev 2,250 · private abbrev 1,337 · protected def 952 ·
                     protected lemma 514 · scoped instance 363 … ; decoded shard slots: Real.pi -> 'noncomputable def pi : ℝ',
                     AlgHom.id -> 'def id : A →ₐ[R] A' (own name leaks). GAP-M2-033 on the SLOT side.
- no_type_binders_only 1,131 / 264,863 (3.49%) / 193,546 (27.75%)  Set 58,499 (decoded: '(α : Type u)') · LaurentSeries · Ideal ·
                     SchemeHomOver · FiniteDimensional · PowerSeries · pullback · MvPowerSeries · MvPolynomial · IsNoetherianRing
- body_or_proof      39,350 / 468,163 (6.18%) / 271,158 (38.88%)  top-level := or where: Spec, maximalIdeal, AdeleRing, ResidueField, Gamma0 …
- match_alternative   2,615 / 52,150 / 37,222   map_pow, pow_mul, pow_add, one_pow, mul_pow …
- dangling_end        8,850 / 206,951 / 148,402
- extends_cut            10 / 20,127 / 20,082  (Submodule 18,500)
- comment_marker        422 / 21,842 / 20,808  (constitution: 21,829 slot occurrences — agrees)
- clean 561,898 / 4,284,713 (56.52%); bank (no record) 48,126 / 2,306,132 (30.42%); any-defect union = 990,317 slot occ. (13.06%)
Export alias: 1,961 shard rows write Coalgebra.comul/counit in stmt or proof (comul 1,062, counit 1,205); 0 ref rows ever.
Theorem shims: 29,017 of 29,018 role=3 rows have proof_len 12, one line (`by p2m_exact_reverting @_root_.⟦P⟧`), is_degenerate 0.
