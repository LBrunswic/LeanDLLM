"""M9c — GCP compute offload. Creates instances, sets them up, and launches jobs.

Imported by nothing else in the project, deliberately: `scmd.cloud` may read the repo's host
configs but nothing in `scmd.data`, `scmd.model`, `scmd.train` or `scmd.eval` may import it, so a
cloud outage can never be on the critical path of a node1 run.
"""
