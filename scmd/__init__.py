"""SCMD — Set-Conditioned Masked Diffusion for Lean.

NOTHING IS IMPORTED HERE ON PURPOSE
───────────────────────────────────
`import scmd` must work on a bare interpreter with no third-party packages. node1's training
interpreter has torch but no `tokenizers`; its `/usr/bin/python3` has no `transformers`; a CI box
may have neither. A package-scope `import torch` would make `python -m scmd.lean.cli` — which never
touches a tensor — fail on a machine that only needs to talk to Lean.

So: this file declares a version and nothing else, and every subpackage imports its heavy
dependencies inside the module that actually needs them. `tests/unit/test_common_imports.py`
asserts this mechanically, because the natural drift is for someone to add one convenience
re-export here and not notice which host it broke.
"""

__version__ = "0.1.0"
