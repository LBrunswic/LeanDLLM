import sys, json
sys.path.insert(0, "/home/maxbrain/LeanDLLM-v5d-view")
from scmd.data.view.build import ViewBuilder, gold_of, ANON
from scmd.data.view.spec import ViewSpec
from scmd.tok.pure import PureTokenizer
from scmd.common.ids import tokenizer_id
from scmd.tok.artifacts import artifact_path
tok = PureTokenizer.from_artifact("ms16k")
print("vocab", tok.vocab_size, "anon id", tok.token_to_id(ANON), "unk", tok.token_to_id("<unk>"))
print("tokenizer_id", tokenizer_id(artifact_path("ms16k")))
spec = ViewSpec.load("/data/scmd/scratch/v5d/ml-review/view/view.toml")
print(spec.references, spec.depth2, spec.statuses, spec.dedup, spec.geometry)
from scmd.common.schemas import NAME_LP
print("NAME_LP", NAME_LP)
