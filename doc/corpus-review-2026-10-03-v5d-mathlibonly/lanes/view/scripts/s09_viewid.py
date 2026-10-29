"""s09_viewid: is the dev view's view_id reproducible from a commit? view_id folds code_sha() over
scmd/data/view/*.py + the vendored reader AS ON DISK (spec.py:123-138). Recompute it from node1's
checkout (9616663 + the lead's uncommitted patch in the working tree) and with the patch reversed."""
import hashlib, json, sys, tempfile, shutil, subprocess
from pathlib import Path
sys.path.insert(0, "/home/maxbrain/LeanDLLM-v5d-view")
from scmd.data.view.spec import ViewSpec, view_id, code_sha
from scmd.common.ids import tokenizer_id
from scmd.tok.artifacts import artifact_path
REPO = Path("/home/maxbrain/LeanDLLM-v5d-view")
spec = ViewSpec.load("/data/scmd/scratch/v5d/ml-review/view/view.toml")
tid = tokenizer_id(artifact_path(spec.tokenizer))
ssha = hashlib.sha256((REPO / spec.split_spec).read_bytes()).hexdigest()
want = json.loads(Path("/data/scmd/scratch/v5d/ml-review/lanes/view/shard/manifest.json").read_text())["extra"]["view"]["view_id"]
patched = view_id(spec, tid, ssha, code_sha(REPO / "scmd" / "data"))
tmp = Path(tempfile.mkdtemp())
shutil.copytree(REPO / "scmd" / "data" / "view", tmp / "view", ignore=shutil.ignore_patterns("__pycache__"))
shutil.copytree(REPO / "scmd" / "data" / "vendor", tmp / "vendor", ignore=shutil.ignore_patterns("__pycache__"))
p = subprocess.run(["patch", "-R", "-p3", "-d", str(tmp), "-i", "/data/scmd/scratch/v5d/ml-review/view-option-null.patch",
                    "--no-backup-if-mismatch", "-s", "-f"], capture_output=True, text=True)
unpatched = view_id(spec, tid, ssha, code_sha(tmp))
reverted = "o.get(\"const\") is None" not in (tmp / "view" / "source.py").read_text()
print(json.dumps({"manifest_view_id": want, "recomputed_patched_tree": patched, "equal": patched == want,
                  "recomputed_with_patch_reversed": unpatched, "equal_unpatched": unpatched == want,
                  "patch_reverse_rc": p.returncode, "source_py_reverted": reverted, "patch_msgs": (p.stdout + p.stderr)[-300:]}, indent=1))
shutil.rmtree(tmp)
