"""M8 — project management: the operations and governance view over what the other modules produce.

Reads M5's metric store, M6's manifest, `config/gates.toml`, `reports/gaps/*.json`, `plan/` and
`WORK_REVIEW.md`. Owns no measurement of its own and writes nothing any gate reads.
"""
