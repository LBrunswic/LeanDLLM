"""Vendored third-party code, byte-for-byte, each pinned by a sidecar JSON. Never edited here.

`scmdb_reader.py` is scmd-bench's one-file database reader (`reader/scmdb_reader.py`), pinned in
`SCMDB_READER.json` to the scmd-bench commit it was copied from, with its sha256. A consumer reads a
corpus_v5d database through it and nothing else (amendment row 7's draft, (vi): the database is
scmd-bench's, LeanDLLM builds views). `tests/unit/test_vendor_scmdb_reader.py` checks the pin, and
that the file imports only the standard library.
"""
