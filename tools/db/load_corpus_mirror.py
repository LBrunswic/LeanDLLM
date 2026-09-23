"""Load an atlas-bearing shard into the denoising database's corpus mirror. One transaction.

    python tools/db/load_corpus_mirror.py --shard /data/scmd/shards/corpus_v5b
    python tools/db/load_corpus_mirror.py --self-test      # scratch DB, synthetic shard, refusals

NOT A GATED MEASUREMENT. It copies `atlas.sqlite`'s `rows` into `corpus_row`, the atlas's own
dictionaries into `corpus_lookup`, and one provenance row into `corpus`. Every check in
`scmd.db.mirror` runs BEFORE the server sees a byte — the COPY files are written only after the
corpus_id, decls hash, row counts, column set and every row's declaration name have agreed with the
shard — and the load is one `psql -1` script that ends by asserting the mirror holds exactly
`manifest.n_examples` rows, so a partial mirror cannot exist.

A corpus already in `corpus` is REFUSED rather than replaced: a mirror some `denoise_run` already
points at is not something to overwrite in place.

`--self-test` is the live-server half of the tests. The refusals themselves are unit-tested with no
Postgres (`tests/unit/test_db_mirror.py`); what only a server can say is that the generated DDL
accepts the generated COPY text, including a declaration name with a tab in it.
"""

from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from scmd.common.paths import load_host_config  # noqa: E402
from scmd.db import ddl  # noqa: E402
from scmd.db.mirror import (MirrorRefused, load_mirror, open_source,  # noqa: E402
                            write_synthetic_shard)
from scmd.db.psql import PsqlError, scratch_db, sql_text  # noqa: E402


def self_test(port: int, owner: str) -> None:
    """Synthetic shard → scratch DB: a load succeeds, a second load and every tamper are refused."""
    with tempfile.TemporaryDirectory() as td, \
            scratch_db(port, "scmd_mirror_selftest", owner=owner, ddl=ddl()) as db:
        shard = write_synthetic_shard(Path(td) / "syn_shard", 7)
        work = Path(td) / "work"
        work.mkdir()
        got = load_mirror(open_source(shard), port=port, dbname=db, workdir=work)
        assert got["rows"] == got["rows_in_db"] == 7, got
        back = sql_text(port, db, "SELECT decl FROM corpus_row WHERE \"row\" = 1;", tuples=True)
        assert back.rstrip("\n") == "Syn.has\ttab", repr(back)
        back = sql_text(port, db, "SELECT decl FROM corpus_row WHERE \"row\" = 2;", tuples=True)
        assert back.rstrip("\n") == "Syn.has\\backslash", repr(back)
        try:
            load_mirror(open_source(shard), port=port, dbname=db, workdir=work)
        except MirrorRefused:
            pass
        else:
            raise AssertionError("a second load of the same corpus was not refused")
        # A denoise_run naming an unmirrored corpus is refused by the foreign key itself.
        try:
            sql_text(port, db,
                     "INSERT INTO checkpoint (run_id, step, config_path, arm, objective_json, "
                     "vocab_size) VALUES ('r', 1, 'c', 'scmd', '{}', 1);"
                     "INSERT INTO denoise_run (run_uuid, checkpoint_id, corpus_id, geometry_json, "
                     "sampler_json, host, git_head, git_dirty) VALUES "
                     "(gen_random_uuid(), 1, 'never-mirrored', '{}', '{}', 'h', 'g', false);",
                     single_transaction=True)
        except PsqlError as exc:
            assert "foreign key" in str(exc), exc
        else:
            raise AssertionError("a run over an unmirrored corpus was accepted")
    print("self-test: load, tab/backslash round trip, double-load refusal and the "
          "unmirrored-corpus foreign key all behave.")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--shard", type=Path, help="an atlas-bearing shard directory")
    g.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)

    cfg = load_host_config()
    if not cfg.db.enabled:
        raise SystemExit(f"{cfg.name} declares no [db] block.")
    if a.self_test:
        self_test(cfg.db.port, cfg.db.user)
        return 0
    try:
        src = open_source(a.shard)
        tmp_root = Path(cfg.data_root) / "tmp"
        tmp_root.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=tmp_root) as td:
            got = load_mirror(src, port=cfg.db.port, dbname=cfg.db.dbname, workdir=Path(td))
    except MirrorRefused as exc:
        raise SystemExit(f"REFUSED: {exc}") from None
    print(json.dumps(got, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
