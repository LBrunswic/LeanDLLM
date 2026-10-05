# S43e · M2 (dataset) — corpus v5e — the Phase B database, its view, and the cst2k tokenizer

**Status: RED** · evidence_id `7d8b8ab48985b307` · git `a9be8b34dd7d` (parent of the commit carrying this report)

Plan item: corpus v5e — the Phase B database, its view, and the cst2k tokenizer

## Why not green

- 30 test(s) failed
- 65 collection/setup error(s)
- measurement v5e.db_after_colon_frac failed: 0.999946 vs >= 1.0 (every text row's colon split recorded) (tol exact)
- measurement v5e.shown_definitions_with_equations_frac failed: 0.999839 vs >= 1.0 (tol exact)
- measurement v5e.surface_probe_auc_folded_max failed: 0.5609 vs <= 0.55 (tol exact)
- measurement v5e.gold_oracle_whole_view_frac failed: 0.999482 vs >= 1.0 (decoded gold proofs accepted, exact or alpha, with the axiom audit) (tol exact)
- 1 required measurement(s) not reported: ['v5e.definitional_share']. gates.toml declares them for this stage, so the stage is INCOMPLETE until they are measured.

## Tests

| tier | passed | failed | xfailed | xpassed | seconds |
|---|---|---|---|---|---|
| unit | 4735 | 2 | 5 | 0 | 145.7 |
| cpu | 435 | 0 | 0 | 0 | 232.1 |
| lean | 69 | 0 | 1 | 0 | 1301.3 |
| measure | 59 | 28 | 1 | 0 | 474.2 |
| **total** | **5298** | **30** | 7 | 0 | |

Required tiers (gates.toml): `['unit', 'cpu', 'lean', 'measure']`

### Attested on `node1`

- tiers executed: `['unit', 'cpu', 'lean', 'measure']` (declared `['unit', 'cpu', 'lean', 'measure']`)
- python 3.13.14 · Linux-7.0.0-34-generic-x86_64-with-glibc2.43
- pytest -q -p no:cacheprovider --ignore=tests/integration/test_int_lean_verify.py · 4141.4s
- lean: repl `0cc6026` · mathlib `fabf563a7c95` · `import Mathlib` 41.72s · canary goal `x : ℝ
⊢ 0 ≤ |x|`
- cpu: 15 fixture(s) hashed
- measure: 5 $data_root artifact(s) hashed on node1

### Failures

- `tests/compliance/test_article3_terms.py::test_the_terms_report_is_for_the_frozen_subset_and_constitutional` [measure]

  ```
  def test_the_terms_report_is_for_the_frozen_subset_and_constitutional():
          subset = json.loads(SUBSET.read_text(encoding="utf-8"))
  >       meta = terms()["meta"]
                 ^^^^^^^
  
  tests/compliance/test_article3_terms.py:87: 
  _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
  tests/compliance/test_article3_terms.py:56: in terms
      return json.loads(_env("SCMD_COMPLIANCE_TERMS").read_text(encoding="utf-8"))
                        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
  
  ```

- `tests/compliance/test_article3_terms.py::test_article3_named_vocabulary_is_in_base` [measure]

  ```
  record_property = <function record_property.<locals>.append_property at 0x7fc6895d3e20>
  
      def test_article3_named_vocabulary_is_in_base(record_property):
          """Amendment row 3: the vocabulary a row's text names is depth 1 — in BASE or declared ambient."""
          per_role: Counter = Counter()
          bad = []
  >       for row, rec in _joined():
                          ^^^^^^^^^
  
  tests/compliance/test_article3_terms.py:120: 
  _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
  tests/compliance/test_article3_terms.py:80: in _joined
  ```

- `tests/compliance/test_article3_terms.py::test_article3_every_named_premise_is_in_base` [measure]

  ```
  def test_article3_every_named_premise_is_in_base():
          """Source half, exact: every theorem the elaborator saw the row name is in BASE."""
          bad = []
  >       for row, rec in _joined():
                          ^^^^^^^^^
  
  tests/compliance/test_article3_terms.py:136: 
  _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
  tests/compliance/test_article3_terms.py:80: in _joined
      rec = records()
            ^^^^^^^^^
  tests/compliance/test_article3_terms.py:67: in records
  ```

- `tests/compliance/test_article3_terms.py::test_article3_term_boundary_coverage_is_reported` [measure]

  ```
  record_property = <function record_property.<locals>.append_property at 0x7fc6895d3920>
  
      def test_article3_term_boundary_coverage_is_reported(record_property):
          """Term half, REPORTED: the share of term references BASE carries, by role. Never a gate: the
          surplus is recorded, not mandatory (amendment row 4)."""
          have_by_role, all_by_role = Counter(), Counter()
  >       for row, rec in _joined():
                          ^^^^^^^^^
  
  tests/compliance/test_article3_terms.py:148: 
  _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
  tests/complianc
  ```

- `tests/compliance/test_article3_terms.py::test_article3_source_only_references_are_labels_or_boundary` [measure]

  ```
  def test_article3_source_only_references_are_labels_or_boundary():
          """Article 3(a)2 as amended (row 2): a source reference absent from the term is either a LABEL
          (projection or constructor role) or a boundary constant in its own right — never silently
          dropped. Here: every source-only THEOREM must be in BASE (other roles: see ASSERTED_ROLES)."""
          bad = []
  >       for row, rec in _joined():
                          ^^^^^^^^^
  
  tests/compliance/test_article3_terms.py:165: 
  _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
  tests/complianc
  ```

- `tests/compliance/test_constitution.py::test_the_bundle_is_a_shard_or_view_bundle` [measure]

  ```
  def test_the_bundle_is_a_shard_or_view_bundle():
          """Amendment row 7: this suite reads a SHARD (or view) bundle, which names its tokenizer. A
          database bundle goes to `test_database.py`. A bundle with no `kind` predates the row and is a
          shard bundle; every verdict below reads it exactly as before."""
          import sys
          sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
          from tools.corpus.compliance_bundle import refuse_kind
  >       assert bundle().get("kind", "shard") in ("shard", "view"), bundle().get("kind")
                 ^^^^^^^^
  
  tests/compli
  ```

- `tests/compliance/test_constitution.py::test_the_bundle_is_built_from_the_frozen_subset` [measure]

  ```
  def test_the_bundle_is_built_from_the_frozen_subset():
          subset = json.loads(SUBSET.read_text(encoding="utf-8"))
  >       assert bundle()["subset_sha256"] == subset["sha256"], "bundle was built from another subset"
                 ^^^^^^^^
  
  tests/compliance/test_constitution.py:102: 
  _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
  tests/compliance/test_constitution.py:56: in bundle
      return json.loads(_env("SCMD_COMPLIANCE_BUNDLE").read_text(encoding="utf-8"))
                        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _
  ```

- `tests/compliance/test_constitution.py::test_article1_no_constant_is_spelled_in_a_proof` [measure]

  ```
  def test_article1_no_constant_is_spelled_in_a_proof():
  >       bad = [(v.name, spelled_constants(v, universe(), declared_ambient()).proof[:3]) for v in views()]
                                                                                                   ^^^^^^^
  
  tests/compliance/test_constitution.py:107: 
  _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
  tests/compliance/test_constitution.py:82: in views
      for r in bundle()["rows"])
               ^^^^^^^^
  tests/compliance/test_constitution.py:56: in bundle
      return json.loads(_env("SCMD_COMPLIANCE_BUNDLE")
  ```

- `tests/compliance/test_constitution.py::test_article1_no_constant_is_spelled_in_a_target` [measure]

  ```
  def test_article1_no_constant_is_spelled_in_a_target():
  >       bad = [(v.name, spelled_constants(v, universe(), declared_ambient()).target[:3]) for v in views()]
                                                                                                    ^^^^^^^
  
  tests/compliance/test_constitution.py:114: 
  _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
  tests/compliance/test_constitution.py:82: in views
      for r in bundle()["rows"])
               ^^^^^^^^
  tests/compliance/test_constitution.py:56: in bundle
      return json.loads(_env("SCMD_COMPLIANCE_BUNDL
  ```

- `tests/compliance/test_constitution.py::test_article2_no_core_constant_is_spelled` [measure]

  ```
  def test_article2_no_core_constant_is_spelled():
          """An Init/Std/Lean constant is not free unless the corpus DECLARES it ambient (row 3)."""
          from scmd.data.compliance import CORE_MODULES
  >       u = universe()
              ^^^^^^^^^^
  
  tests/compliance/test_constitution.py:123: 
  _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
  tests/compliance/test_constitution.py:70: in universe
      return NameUniverse.load(_env("SCMD_COMPLIANCE_NAMES"))
                               ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _
  ```

- `tests/compliance/test_constitution.py::test_article2_the_subject_declares_its_ambient_constants` [measure]

  ```
  def test_article2_the_subject_declares_its_ambient_constants():
          """Amendment row 3: a corpus's ambient constants are a DECLARED, exact-name list — an empty list
          is a declaration; a missing one is a refusal."""
  >       d = declared_ambient()
              ^^^^^^^^^^^^^^^^^^
  
  tests/compliance/test_constitution.py:138: 
  _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
  tests/compliance/test_constitution.py:63: in declared_ambient
      if "declared_ambient" not in bundle():
                                   ^^^^^^^^
  tests/compliance/test_constitution.py:5
  ```

- `tests/compliance/test_constitution.py::test_article3_base_carries_every_written_constant` [measure]

  ```
  def test_article3_base_carries_every_written_constant():
  >       bad = [(v.name, base_misses(v, universe(), declared_ambient())[:3]) for v in views()]
                                                                                       ^^^^^^^
  
  tests/compliance/test_constitution.py:145: 
  _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
  tests/compliance/test_constitution.py:82: in views
      for r in bundle()["rows"])
               ^^^^^^^^
  tests/compliance/test_constitution.py:56: in bundle
      return json.loads(_env("SCMD_COMPLIANCE_BUNDLE").read_text(encoding="u
  ```

- `tests/compliance/test_constitution.py::test_article4_locals_are_canonical` [measure]

  ```
  def test_article4_locals_are_canonical():
  >       bad = [(v.name, noncanonical_locals(v)[:4]) for v in views()]
                                                               ^^^^^^^
  
  tests/compliance/test_constitution.py:152: 
  _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
  tests/compliance/test_constitution.py:82: in views
      for r in bundle()["rows"])
               ^^^^^^^^
  tests/compliance/test_constitution.py:56: in bundle
      return json.loads(_env("SCMD_COMPLIANCE_BUNDLE").read_text(encoding="utf-8"))
                        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  ```

- `tests/compliance/test_constitution.py::test_article5_deps_carry_their_boundary_digest` [measure]

  ```
  def test_article5_deps_carry_their_boundary_digest():
  >       bad = [(v.name, "no digest") for v in views()
                                                ^^^^^^^
                 if v.deps is not None and v.deps_boundary_digest is None]
  
  tests/compliance/test_constitution.py:159: 
  _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
  tests/compliance/test_constitution.py:82: in views
      for r in bundle()["rows"])
               ^^^^^^^^
  tests/compliance/test_constitution.py:56: in bundle
      return json.loads(_env("SCMD_COMPLIANCE_BUNDLE").read_text(encoding="utf-8"))
  ```

- `tests/compliance/test_constitution.py::test_article6_no_row_without_a_deps_record` [measure]

  ```
  def test_article6_no_row_without_a_deps_record():
  >       bad = [(v.name, "emitted without a deps record") for v in views() if missing_deps_record(v)]
                                                                    ^^^^^^^
  
  tests/compliance/test_constitution.py:166: 
  _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
  tests/compliance/test_constitution.py:82: in views
      for r in bundle()["rows"])
               ^^^^^^^^
  tests/compliance/test_constitution.py:56: in bundle
      return json.loads(_env("SCMD_COMPLIANCE_BUNDLE").read_text(encoding="utf-8"))
             
  ```

- `tests/compliance/test_constitution.py::test_article9_duplicate_names_keep_positional_identity` [measure]

  ```
  def test_article9_duplicate_names_keep_positional_identity():
          rows_by_name: dict[str, list[int]] = {}
  >       for v in views():
                   ^^^^^^^
  
  tests/compliance/test_constitution.py:172: 
  _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
  tests/compliance/test_constitution.py:82: in views
      for r in bundle()["rows"])
               ^^^^^^^^
  tests/compliance/test_constitution.py:56: in bundle
      return json.loads(_env("SCMD_COMPLIANCE_BUNDLE").read_text(encoding="utf-8"))
  ```

- `tests/compliance/test_constitution.py::test_article13_no_comment_in_a_target` [measure]

  ```
  def test_article13_no_comment_in_a_target():
  >       bad = _commented("target")
                ^^^^^^^^^^^^^^^^^^^^
  
  tests/compliance/test_constitution.py:189: 
  _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
  tests/compliance/test_constitution.py:184: in _commented
      found = [(v.name, getattr(comment_text(v), stream)[:2]) for v in views()]
                                                                       ^^^^^^^
  tests/compliance/test_constitution.py:82: in views
      for r in bundle()["rows"])
               ^^^^^^^^
  ```

- `tests/compliance/test_constitution.py::test_article13_no_comment_in_a_proof` [measure]

  ```
  def test_article13_no_comment_in_a_proof():
  >       bad = _commented("proof")
                ^^^^^^^^^^^^^^^^^^^
  
  tests/compliance/test_constitution.py:195: 
  _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
  tests/compliance/test_constitution.py:184: in _commented
      found = [(v.name, getattr(comment_text(v), stream)[:2]) for v in views()]
                                                                       ^^^^^^^
  tests/compliance/test_constitution.py:82: in views
      for r in bundle()["rows"])
               ^^^^^^^^
  ```

- `tests/compliance/test_constitution.py::test_article13_no_comment_in_a_slot` [measure]

  ```
  def test_article13_no_comment_in_a_slot():
  >       unread = [v.name for v in views() if v.slots is None]
                                    ^^^^^^^
  
  tests/compliance/test_constitution.py:201: 
  _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
  tests/compliance/test_constitution.py:82: in views
      for r in bundle()["rows"])
               ^^^^^^^^
  tests/compliance/test_constitution.py:56: in bundle
      return json.loads(_env("SCMD_COMPLIANCE_BUNDLE").read_text(encoding="utf-8"))
                        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  ```

- `tests/compliance/test_constitution.py::test_article13_the_tokenizer_is_fit_to_comment_free_text` [measure]

  ```
  def test_article13_the_tokenizer_is_fit_to_comment_free_text():
          """Article 13(a)2: the text that chose the vocabulary passes the row check too, and the
          tokenizer's card certifies it."""
          from scmd.tok.artifacts import artifact
  >       key = bundle().get("tokenizer_key")
                ^^^^^^^^
  
  tests/compliance/test_constitution.py:215: 
  _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
  tests/compliance/test_constitution.py:56: in bundle
      return json.loads(_env("SCMD_COMPLIANCE_BUNDLE").read_text(encoding="utf-8"))
                        ^
  ```

- `tests/compliance/test_constitution.py::test_every_subset_class_is_represented_or_refused` [measure]

  ```
  def test_every_subset_class_is_represented_or_refused():
          """A member is either a row of the subject or listed absent — refused by the build is data."""
          subset = json.loads(SUBSET.read_text(encoding="utf-8"))
  >       present = {r["name"] for r in bundle()["rows"]}
                                        ^^^^^^^^
  
  tests/compliance/test_constitution.py:226: 
  _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
  tests/compliance/test_constitution.py:56: in bundle
      return json.loads(_env("SCMD_COMPLIANCE_BUNDLE").read_text(encoding="utf-8"))
               
  ```

- `tests/compliance/test_database.py::test_database_names_its_database` [measure]

  ```
  def test_database_names_its_database():
  >       assert not names_its_database(bundle()), names_its_database(bundle())
                                        ^^^^^^^^
  
  tests/compliance/test_database.py:95: 
  _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
  
      @cache
      def bundle() -> dict[str, Any]:
          v = os.environ.get("SCMD_COMPLIANCE_DATABASE_BUNDLE")
          if not v:
  >           pytest.fail("SCMD_COMPLIANCE_DATABASE_BUNDLE is not set: the database suite has no subject "
  ```

- `tests/compliance/test_database.py::test_database_reference_spans_are_well_formed` [measure]

  ```
  def test_database_reference_spans_are_well_formed():
  >       bad = span_violations(bundle())
                                ^^^^^^^^
  
  tests/compliance/test_database.py:99: 
  _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
  
      @cache
      def bundle() -> dict[str, Any]:
          v = os.environ.get("SCMD_COMPLIANCE_DATABASE_BUNDLE")
          if not v:
  >           pytest.fail("SCMD_COMPLIANCE_DATABASE_BUNDLE is not set: the database suite has no subject "
  ```

- `tests/compliance/test_database.py::test_database_every_constant_spelled_outside_a_reference_is_a_recorded_gap` [measure]

  ```
  def test_database_every_constant_spelled_outside_a_reference_is_a_recorded_gap():
  >       bad = unrecorded(bundle())
                           ^^^^^^^^
  
  tests/compliance/test_database.py:104: 
  _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
  
      @cache
      def bundle() -> dict[str, Any]:
          v = os.environ.get("SCMD_COMPLIANCE_DATABASE_BUNDLE")
          if not v:
  >           pytest.fail("SCMD_COMPLIANCE_DATABASE_BUNDLE is not set: the database suite has no subject "
  ```

- `tests/compliance/test_database.py::test_database_text_has_no_comment` [measure]

  ```
  def test_database_text_has_no_comment():
  >       bad = comment_rows(bundle())
                             ^^^^^^^^
  
  tests/compliance/test_database.py:122: 
  _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
  
      @cache
      def bundle() -> dict[str, Any]:
          v = os.environ.get("SCMD_COMPLIANCE_DATABASE_BUNDLE")
          if not v:
  >           pytest.fail("SCMD_COMPLIANCE_DATABASE_BUNDLE is not set: the database suite has no subject "
  ```

- `tests/compliance/test_database.py::test_database_declares_its_ambient_constants` [measure]

  ```
  def test_database_declares_its_ambient_constants():
  >       assert "declared_ambient" in bundle(), "the bundle records no declared ambient list (Article 6)"
                                       ^^^^^^^^
  
  tests/compliance/test_database.py:127: 
  _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
  
      @cache
      def bundle() -> dict[str, Any]:
          v = os.environ.get("SCMD_COMPLIANCE_DATABASE_BUNDLE")
          if not v:
  >           pytest.fail("SCMD_COMPLIANCE_DATABASE_BUNDLE is not set: the database suite has no subject "
  ```

- `tests/compliance/test_database.py::test_database_locals_are_canonical` [measure]

  ```
  def test_database_locals_are_canonical():
  >       bad = noncanonical(bundle())
                             ^^^^^^^^
  
  tests/compliance/test_database.py:131: 
  _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ _ 
  
      @cache
      def bundle() -> dict[str, Any]:
          v = os.environ.get("SCMD_COMPLIANCE_DATABASE_BUNDLE")
          if not v:
  >           pytest.fail("SCMD_COMPLIANCE_DATABASE_BUNDLE is not set: the database suite has no subject "
  ```

- `tests/integration/test_int_eval_oracle.py::test_the_corruption_name_is_absent_from_the_pinned_environment` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[E-constantinfo-variants]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[E-constantinfo-census]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[E-generated-recursor-has-no-source]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[E-equation-lemmas-are-lazy]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[E-private-name-mangling]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[E-to-additive-pair]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[E-discr-tree-key-is-conclusion-only]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[E-discr-tree-key-is-mostly-wildcard]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[E-discr-tree-key-drops-universes-but-the-rendering-shows-them]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[E-protected-open]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[E-resolution-is-relative-to-the-import-closure]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[E-import-mathlib-offers-a-nearer-namespace-match]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[E-open-ambiguity-is-resolved-by-elaboration]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[E-dotted-decl-opens-namespace]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[T-infotree-original-drops-roots]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[T-infotree-full-keeps-roots]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[T-first-commits-on-progress]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[T-simp-alone-cannot-close-it]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[T-first-with-done-backtracks]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[T-unknown-tactic-is-a-parse-error]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[T-tactic-spans-are-nested]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[K-native-decide-axioms]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[K-sorry-axioms]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[K-print-axioms-is-not-a-constant-closure]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[K-default-simp-set-size]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[K-decide-constant-use]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[K-theorem-values-are-opaque-by-default]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[K-elaborator-introduces-unwritten-constants]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[T-pp-is-namespace-relative]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[T-pp-proofs-elides-to-an-unparseable-marker]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[T-pp-omits-binder-types-it-thinks-are-inferable]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[K-hypothesis-universes-are-rigid]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[K-a-global-premise-is-polymorphic]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[K-mathlib-is-in-scope-so-admissibility-is-not-structural]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[T-pp-sanitizes-shadowed-names-with-a-dagger]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[T-a-dotted-name-is-not-a-binder]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[T-a-keyword-is-not-a-binder]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[T-a-binder-shadows-the-global-lemma]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[T-shadowing-under-open-is-not-ambiguous]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[K-an-explicit-class-binder-is-a-local-instance]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[K-sixty-four-unused-binders-are-warnings-only]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[K-a-minted-private-theorem-is-polymorphic]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[K-a-minted-def-premise-is-polymorphic]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[K-a-section-variable-is-a-binder-and-as-rigid]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[K-a-minted-def-is-the-def-not-an-opaque-variable]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[K-the-minted-name-does-not-reach-the-real-name-in-a-goal]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[K-a-paraphrase-minted-theorem-carries-the-paraphrase-form]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[K-minted-universes-must-be-declared-under-autoimplicit-false]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[K-a-minted-slot-may-always-be-a-def-and-not-always-a-theorem]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[K-a-minted-def-of-class-type-is-not-an-instance]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[K-a-let-slot-in-the-statement-is-simp-unfoldable]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_probes.py::test_lean_still_answers_what_the_knowledge_base_records[K-a-sixty-four-declaration-minted-prelude-is-warning-free]` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_repl.py::test_a_true_theorem_is_clean` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_repl.py::test_a_false_goal_is_never_reported_clean` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_repl.py::test_a_nonsense_proof_is_not_clean` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_repl.py::test_a_sorry_is_visible_as_a_hole` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_repl.py::test_a_sorry_nested_inside_a_have_is_also_visible` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_repl.py::test_an_unknown_identifier_is_an_error_with_a_position` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_repl.py::test_all_tactics_returns_spans_and_used_constants` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_spec_contracts.py::test_the_spec_elaborates_with_no_message_at_all` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_spec_contracts.py::test_every_theorem_rests_only_on_the_standard_axioms` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_spec_contracts.py::test_every_clause_names_a_declaration_lean_knows` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_spec_contracts.py::test_the_file_was_elaborated_by_the_pinned_toolchain` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/integration/test_int_lean_spec_contracts.py::test_a_planted_sorry_is_caught` [lean]

  ```
  host_cfg = HostConfig(name='node1', role='train', source=PosixPath('/home/maxbrain/LeanDLLM-v5e-view/config/hosts/node1.toml'), d...ser='maxbrain'), cpu_p_cores='0-15', cpu_e_cores='16-31', ram_gb=94.0, dashboard_bind='127.0.0.1', dashboard_port=8787)
  
      @pytest.fixture(scope="session")
      def lean_session(host_cfg):
          """ONE REPL session for the whole `lean` tier.
      
          `import Mathlib` costs ~13.8 s. Paying it per test would put the tier an order of magnitude over
          its 12-minute budget, so the session is shared and tests must not leave declarations behind —
          `sc
  ```

- `tests/unit/test_gap_ledgers.py::test_a_ledger_whose_stage_has_no_report_is_allowed_but_named` [unit]

  ```
  def test_a_ledger_whose_stage_has_no_report_is_allowed_but_named() -> None:
          """The orphan case, which is what made this whole file necessary.
      
          A ledger with no report is legitimate — the stage is mid-flight — but it is exactly the state in
          which every other check stops reaching it, so the set is pinned rather than tolerated silently.
          """
          reported = {p.name.split("-")[0] for p in REPORTS.glob("S*.json")}
          orphans = set(_ledgers()) - reported
  >       assert orphans == ORPHAN_LEDGERS, (
              f"orphan ledgers moved: {sorted(orphans)} vs {so
  ```

- `tests/unit/test_tok_artifacts.py::test_the_legacy_artifact_is_read_only_on_disk` [unit]

  ```
  def test_the_legacy_artifact_is_read_only_on_disk():
          """`chmod 444`. Not a security control — a tripwire against `train --which legacy`."""
          import os
          mode = artifact_path("legacy").stat().st_mode
  >       assert not (mode & 0o222), "the exhibit must not be writable; §4's 4.809 is its only copy"
  E       AssertionError: the exhibit must not be writable; §4's 4.809 is its only copy
  E       assert not (33204 & 146)
  
  tests/unit/test_tok_artifacts.py:98: AssertionError
  ```

- `tests/unit/test_view_oracle.py::test_the_oracle_on_scmd_bench_s_mini_release` [measure]

  ```
  tmp_path = PosixPath('/tmp/pytest-of-maxbrain/pytest-306/test_the_oracle_on_scmd_bench_0')
  
      @pytest.mark.measure
      def test_the_oracle_on_scmd_bench_s_mini_release(tmp_path):
          """The real round trip: a view of scmd-bench's mini release, decoded and checked by Lean
          through `scmdb rowcheck`. The subject is named by SCMD_V5D_ORACLE_MINI=<release>:<checkout>:<spec>.
          With no subject the test FAILS rather than skips (Article 10)."""
          subj = os.environ.get("SCMD_V5D_ORACLE_MINI")
  >       assert subj, "SCMD_V5D_ORACLE_MINI=<mini release>:<scmd-bench checkout>:<mini 
  ```

### Known gaps (xfail-strict)

- `tests/compliance/test_database.py::test_database_no_constant_is_spelled_outside_a_reference` → GAP-M2-036
- `tests/integration/test_int_eval_oracle.py::test_a_localising_verifier_reports_a_position_inside_the_candidate` → GAP-M7-003
- `tests/unit/test_data_splits.py::test_a_duplicate_names_twin_in_a_held_out_file_must_not_train` → GAP-M2-013
- `tests/unit/test_lean_corpus.py::test_a_record_whose_stmt_source_does_not_match_the_local_bytes_is_refused` → GAP-M1-005
- `tests/unit/test_model_sample_temperature.py::test_no_drawn_pad_is_committed_where_the_diffusion_models_own_argmax_is_content` → GAP-M3-005
- `tests/unit/test_model_sample_temperature.py::test_no_drawn_pad_is_committed_where_the_ar_models_own_argmax_is_content` → GAP-M3-005
- `tests/unit/test_train_optional_schema.py::test_the_finished_arms_hash_exactly_as_their_pre_registration_records` → GAP-RUNS-020

### Not run

Deselected by tier, not skipped. A not-run test is never a pass.

- gpu/tier-not-selected: 11
- gpu24/tier-not-selected: 6

## Measurements

| key | measured | target | tol | source | verdict |
|---|---|---|---|---|---|
| `v5e.database_id` | 0b031c70b0ae2a672cf2dfcaa2d08dba827eb858b5475e24741334b4cddaed0a | == 0b031c70b0ae2a672cf2dfcaa2d08dba827eb858b5475e24741334b4cddaed0a (the Phase B release this block pins) | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode2/audit.json | pass |
| `v5e.db_verify_ok` | True | == true | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode2/audit.json; the release's VALIDATE.json | pass |
| `v5e.db_row_check_kernel` | True | == true | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode2/audit.json; the release's features | pass |
| `v5e.db_after_colon_frac` | 0.999946 | >= 1.0 (every text row's colon split recorded) | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode2/audit.json; over every ok and refused text row | fail |
| `v5e.db_referenced_definitions_with_equations_frac` | 0.999039 | >= 0.99 | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode2/audit.json; the reader's population, 30 missing of 31205 | pass |
| `v5e.db_structures_rederived` | True | == true | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode2/audit.json; the release's verify | pass |
| `v5e.target_identity_frac` | 1.0 | >= 1.0 | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode2/audit.json; print: decodes byte for byte to its faithful print; term: parses back to dag/alpha.b16 | pass |
| `v5e.slot_identity_frac` | 1.0 | >= 1.0 | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode2/audit.json; 150627 slots, 180129 segments {'print': 124415, 'term': 55714}, companions included | pass |
| `v5e.write_set_in_base_frac.none` | 1.0 | >= 1.0 | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode2/audit.json; 20000 assembled rows of arm none; with W re-derived from the database 1.0 | pass |
| `v5e.write_set_in_base_frac.lean_core` | 1.0 | >= 1.0 | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode2/audit.json; 20000 assembled rows of arm lean_core; with W re-derived from the database 1.0 | pass |
| `v5e.write_set_in_base_frac.top100` | 1.0 | >= 1.0 | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode2/audit.json; 20000 assembled rows of arm top100; with W re-derived from the database 1.0 | pass |
| `v5e.cutoff_proof_independent` | True | == true | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode2/audit.json; 0 of 20000 differ with the proof and W withheld | pass |
| `v5e.spelled_names` | 0 | <= 0 | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode2/audit.json | pass |
| `v5e.reference_violations` | 0 | <= 0 | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode2/audit.json | pass |
| `v5e.anon_on_shown_constant` | 0 | <= 0 | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode2/audit.json | pass |
| `v5e.view_comment_rows` | 0 | <= 0 | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode2/audit.json | pass |
| `v5e.unk_rows` | 0 | <= 0 | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode2/audit.json | pass |
| `v5e.shown_definitions_with_equations_frac` | 0.999839 | >= 1.0 | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode2/audit.json; over the shown definitions that HAVE lemmas (the signed reading): 372330 of 372390 shown slots, arm none | fail |
| `v5e.index_overflow_frac` | 0.0 | <= 0.001 (D1's rule, which sets H) | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode2/audit.json; examples with an overflowed constant at the spec's H; by H {'256': 0.50925, '384': 0.2025, '400': 0.17425, '512': 0.04475, '1024': 0.0}, within Lt/Lp {'128': 0.8469, '256': 0.47205, '384': 0.1438, '400': 0.11525, '512': 0.01185, '1024': 0.0} | pass |
| `v5e.alpha_dups_within_train` | 0 | <= 0 | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode2/audit.json; the view's splits.json audit | pass |
| `v5e.cross_split_alpha_twins` | 0 | <= 0 | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode2/audit.json; the view's splits.json audit | pass |
| `v5e.novel_premises_auc_deviation` | 0.009282 | <= 0.05 | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode2/audit.json; the view's splits.json audit | pass |
| `v5e.family_shares` | {'slots_universe': {'print': 0.796205, 'term': 0.203795}, 'targets': {'print': 0.806023, 'term': 0.193977}} | report-only: targets and universe slots by family | — | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode2/audit.json | pass |
| `v5e.out_of_context_indices` | [208, 374, 531, 792] | report-only: per example q50/q90/q99/max: distinct constants no row shows | — | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode2/audit.json | pass |
| `v5e.context_rows_by_role` | {'axiom_or_opaque': 11, 'class': 239962, 'constructor': 8228, 'definition': 328122, 'other': 376, 'structure_or_inductive': 214924, 'theorem': 4962} | report-only: context rows by role, arm none | — | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode2/audit.json | pass |
| `v5e.shown_definitions_without_lemmas` | 901 | report-only: distinct shown definitions Lean gives no lemma: 6501 shown slots; in D4's population 18 ['Fin.isValue', 'Fin.reduceFinMk', 'Int.reduceAdd', 'Int.reduceNeg', 'Int.reducePow', 'Nat.reduceAdd', 'Nat.reduceDiv', 'Nat.reduceEqDiff', 'Nat.reduceLeDiff', 'Nat.reduceMul', 'Nat.reduceSub', 'Nat.reduceSubDiff', 'PEmpty.elim', 'Rat.div', 'Vector3.nil', 'reduceCtorEq', 'reduceDIte', 'reduceIte'] | — | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode2/audit.json | pass |
| `v5e.H` | 1024 | report-only: D1's rule over what assembly injects | — | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode2/audit.json | pass |
| `v5e.surface_probe_auc_folded_max` | 0.5609 | <= 0.55 | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode2/probes.json; the largest folded within-example AUC of a single probe, default draw, epoch 99, seed 0, 20000 rows; combined logistic 0.5896; by probe bank_regex 0.5034, carries_equations 0.5572, combined 0.5896, family 0.5042, n_companions 0.5567, n_reference_tokens 0.5609, n_shown_relations 0.5417, rest_begins_colon 0.5465, role 0.5004, slot_len 0.5557 | fail |
| `v5e.retrieval_hard_tier_tell` | 0.6633 | report-only: the retrieval-hard tier's largest folded tell | — | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode2/probes.json | pass |
| `v5e.gold_oracle_whole_view_frac` | 0.999482 | >= 1.0 (decoded gold proofs accepted, exact or alpha, with the axiom audit) | exact | s43e-gate [m] node1-v5; /data/scmd/scratch/v5e/view/v5e-ml-b5-cst2k-encode2/oracle.json; kernel mode, scmd-bench 9491050a752c, toolchain leanprover/lean4:v4.33.1; 1929 of 1930 pinned view rows accepted; pinned 2000 (seed 20261005): accepted 1929, not_in_view 70, rejected 1 | fail |
| `v5e.cst2k_round_trip_frac` | 1.0 | >= 1.0 | exact | s43e-gate [m] node1-v5; /data/scmd/tok/cst2k_v2/measure/measurements.json; artifact e0e67e4c7047112c, stage fitted; 620672 texts {'proof': {'n': 181642, 'round_trip': 181642}, 'render': {'n': 345290, 'round_trip': 345290}, 'term': {'n': 93740, 'round_trip': 93740}} | pass |
| `v5e.cst2k_unk` | 0 | <= 0 | exact | s43e-gate [m] node1-v5; /data/scmd/tok/cst2k_v2/measure/measurements.json; artifact e0e67e4c7047112c, stage fitted | pass |
| `v5e.cst2k_spelled_constants` | 0 | <= 0 | exact | s43e-gate [m] node1-v5; /data/scmd/tok/cst2k_v2/measure/measurements.json; artifact e0e67e4c7047112c, stage fitted; hits by class {'token': 1297, 'notation_token': 390, 'label': 488, 'tactic': 6, 'local': 9} | pass |
| `v5e.cst2k_span_alignment_frac` | 0.9979880847739037 | >= 0.995 | exact | s43e-gate [m] node1-v5; /data/scmd/tok/cst2k_v2/measure/measurements.json; artifact e0e67e4c7047112c, stage fitted; 255975 outermost tactic spans | pass |
| `v5e.cst2k_pure_parity` | True | == true | exact | s43e-gate [m] node1-v5; /data/scmd/tok/cst2k_v2/measure/measurements.json; artifact e0e67e4c7047112c, stage fitted | pass |
| `v5e.cst2k_fit_text_certified` | True | == true | exact | s43e-gate [m] node1-v5; /data/scmd/tok/cst2k_v2/measure/measurements.json; artifact e0e67e4c7047112c, stage fitted; {'violation': None, 'sha256_rederived': True, 'comment_free_checked': 15879042, 'n_texts': 15879042} | pass |
| `v5e.V` | 2560 | report-only: cst2k's rule: 2,048, or 2,560 if the base exceeds 1,536 (base 1908, 652 merges) | — | s43e-gate [m] node1-v5; /data/scmd/tok/cst2k_v2/measure/measurements.json; artifact e0e67e4c7047112c, stage fitted | pass |

## Open gaps

- **GAP-M2-039** (minor) blocks [] — db_after_colon_frac reads 0.999946 against 1.0: the 10 text rows the database REFUSED with check `no_split` have no colon split, by the definition of that refusal. The emitter counts `ok` and `refused` rows ("every text row"); over the `ok` rows, the only ones a view can serve, it is 1.0. A reading question, not a defect of any served row.
- **GAP-M2-040** (major) blocks [] — gold_oracle_whole_view_frac reads 0.999482 (1,929 of the 1,930 pinned view rows; 0.999449, 1,815 of 1,816, on the Lt-256 view) against 1.0. The one rejection is NumberField.Embeddings.pow_eq_one_of_norm_eq_one, whose proof writes `intro rfl`: the database records `rfl` there as a denoting reference (a binder resolving to a [match_pattern] constant is a pattern), and decode2 writes a pointer outside field position as `_root_.rfl`, which Lean elaborates differently (`simp` made no progress further on). A first run lost 35 more rows to the verifier's own axiom audit (a bare `some` pattern, fixed in 7b64239).
- **GAP-M2-041** (major) blocks [] — shown_definitions_with_equations_frac reads 0.999839 (372,330 of 372,390 shown slots of definitions that have lemmas) against 1.0 (0.999862 on the Lt-256 view). 24 definitions carry no equation because their only lemma does not encode in cst2k: 16 term statements bind more than 64 `x`s (Q11's local cap; the term family numbers every binder of the statement), 5 hold a string literal, 2 a `_patWithRef` mdata payload that spells syntax idents, 1 an annotation under the word floor.
- **GAP-M2-042** (major) blocks [] — surface_probe_auc_folded_max reads 0.5609 (n_reference_tokens) against 0.55 on the default draw (F, role x length), combined logistic 0.5896 (0.5587 and 0.5871 on the Lt-256 view). The tells near 0.55: gold slots are less dense in constants than distractors of their role and length; rfl and other Prop-typed defs are shown as definitions without lemmas and are the gold proofs write most (carries_equations 0.556); slot_len 0.554 in fitted tokens. The density strata that passed on the stand-in view (0.5254) give 0.5613 here (19,768 nearest-bucket fallbacks).
- **GAP-M2-043** (minor) blocks [] — definitional_share (report-only) is not emitted: D5's bucket needs the database's per-row opaque needs (4C, OPAQUE.jsonl), which build 5 does not carry. The emitter drops an unmeasured key rather than reporting a default, so [S43e] is INCOMPLETE on it as well as RED on the four rows above.

## Do not proceed if

> Any of the following says the view does not serve what the database states:
> - The database does not verify (`db_verify_ok`), or is not the Phase B release this block pins.
> - Any identity row misses 1.0 (`target_identity_frac`, `slot_identity_frac`).
> - The proof's write set is not within BASE, core and A for every row of every arm
>   (`write_set_in_base_frac`).
> - The context depends on the proof (`cutoff_proof_independent`).
> - A name is spelled anywhere (`spelled_names_max`), or the overflow index stands for a shown constant
>   (`anon_on_shown_constant_max`).
> - The kernel-mode gold oracle on the whole decoded view misses 1.0 (`gold_oracle_whole_view_frac`).

## Tier budget violations

- unit: 146.0s > 90s budget
- lean: 2201.5s > 720s budget

---

Generated by `tools/scoreboard.py`, which runs the suite itself. `scoreboard.py verify` re-derives this file from its `.json` sibling and recomputes the evidence_id, so a hand edit fails.
