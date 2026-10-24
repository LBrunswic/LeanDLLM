# Provenance of this copy

Copied 2026-10-24T00:55Z by rsync, read-only on the source, from
`hyperlolipop:~/LeanPrince2` (no git commits there; every file untracked) and two files from
`hyperlolipop:~/lp-core-spike` (not a git repo): `Core/Instances.lean` and `print/doc.md` (here `doc/doc.md`).

Excluded as generated: `plans/` (1.4 GB), `logs/`, `calib/`, `.lake/`, `model-real/.lake/`, `tools/target/`.

**Reference only — not built in this worktree.** `LP2/`, `Main.lean`, `model-real/` and `tools/lp2-run`
require LeanPTX at `LEANPTX_REV` = `7701cbebc467c55d65fb1ab35a9d1c6c4d2f9ab0` as a sibling `../LeanPTX`, which node1 does not have.
The built copy of the Core is `lean/scmd-lp/Core/`, byte-identical to `Core/` here (checked by
`lean/scmd-lp/tools/check-pins.sh`).

Each sha256 below was compared against the laptop's file at copy time and matched.

```
958e220ce061f66b37f1f956985c76638484d213868095c8aa6a313fc3bd0dce  ./Check.lean
93df1f3e6ad058a6e058fe15c2f3b221efab9854a5eb0dd9970a8c9cffbe1b66  ./Core/Core.lean
2e22b9f365141af6c0627ade7bc61b37a180ce26436df1f9785bfe21303595de  ./Core/Instances.lean
29f515bff0b7caf08d8ce280011d9b0e3869b3320577027b543989e384619df3  ./Core.lean
e825f33ca2fe651efb9a25cd2865dfb217b0fe9b8170b7f57ea599a53861935c  ./doc/doc.md
477538a77c4e7fa034e1ad44a400559d5fe3cbcbcd432d97151a27421594f7a2  ./.gitignore
207b30c969e4f9cbbe0c1fa3e5f82e3b48a30584d4b027ca9e9df405f76d2e4f  ./lakefile.toml
f261a21eb5e9fb5bc4b66b0f757d8beee1e7fc5a08fa1c2a1c79d6fff4a09c55  ./lake-manifest.json
acb0fe816cfe4260b55d6e6c6df26054041a2a1031e70d0d73e315533dfe5a5e  ./LEANPTX_REV
d5edba4e4b8faad9c1baeadb265716d20d03be4d1a2647dc5e35b0c0325bea7b  ./lean-toolchain
bb50f43929cb45a6709f5a2f70c9b472bc0acc758273b3dfb03561f464e28e1d  ./LP2/Calib.lean
01ac90b95dac2c014a0c49653e435c65b280456283c2ca03d90c1e37dd316a17  ./LP2.lean
f1b23e68ffaf44125887e89c547225e3ab68382c14f453154d2fd2a0774197e4  ./LP2/Log.lean
21a1e78fb1960489f30a3549d79b340650e2d6e2fefc26a3605571ea58a7d252  ./LP2/Model/Bit.lean
5871ff7c26adb9c9ff1b4ac9168a3f179252c28a17e1002ef03e29e1e83b93d0  ./LP2/Model/Memory.lean
3b1f4421337ace9fff818592898e254ae9fe2fcdd82d767ef73d17c1ee61470e  ./LP2/Model/Time.lean
df3117ae14cf424f0d2f958854316ea5b9d14c0cab9323750e385384687eb95d  ./LP2/Pressure/Attention.lean
fa834df22a13f6d27a1fa524314631013dce5c95e57e29e10a2f863b72d0a782  ./LP2/Pressure/Budget.lean
2c1323690d92c91483aa64c45e861322b0700a7e428e2365c2c3c6f87d91b042  ./LP2/Pressure/Geometry.lean
293fa31b39448ec382e66ac49379edec2c02ccc96398e353f274645a484b5ce0  ./LP2/Ptx/Actuator.lean
d44ac35de43ce7ac8e82abf967ec56f5090416461f4273e9de192e7d61806f47  ./LP2/Ptx/Hashes.lean
2bab47af1f517b67b961a9f6bda819aa1af3ed3da0d5b89ea13d4c8966090d27  ./LP2/Ptx/Instr.lean
7bc69981235f07142a946b6421105efaaccda3aed2e9eff1da15dd2f7c21c254  ./LP2/Ptx/Observable.lean
2286530a803d6106cd7ff247d06e420ef7e8c60b4f2159ef553c0f4dbd676ebf  ./LP2/Ptx/Surface.lean
15aef3666af5fb1b4f7d2d4724ad32b5d8eb3e7ae34b0fc82fad69506aed83a1  ./LP2/Solutions/Flash.lean
2025eef4eb605a47b9094df48c580d2819dbfe918d91bcf9fd73056a3f42e3e1  ./LP2/Solutions/Pipeline.lean
3442d0515fe194bc57254d1c09a1216af002187c66c3412af774f34a7411e1af  ./Main.lean
43c3b38da323f0cb74f7cf7a9e39a7b422bae2a584516d6656e41e81e441e98c  ./model-real/Check.lean
ae77c0e872126251c6d5684522c93d91671c167f4693613f06f7db3970d9cbf8  ./model-real/lakefile.toml
7d5565cb5dbcbba1dd56f75be040b611535b26c34a0de85ccd03eb6b17fbff72  ./model-real/lake-manifest.json
d5edba4e4b8faad9c1baeadb265716d20d03be4d1a2647dc5e35b0c0325bea7b  ./model-real/lean-toolchain
77a750d970dd97a74f5528715b35234bc732e07b1d44be5672b23bf641ff398e  ./model-real/ModelReal/Attention.lean
8d59f3d5be001890db2cd280e4127527b8eb07a9ef3964d776569f07ebc02065  ./model-real/ModelReal/Flash.lean
cebc4c1cafaa6af52bd5248d7add52acc57ea70a19312116d20483019521cd25  ./model-real/ModelReal.lean
f63da6c95ee3f7c24ce7c1e41dde02d57b29968ee2a1f2fb84433fc3f3dab638  ./model-real/ModelReal/Pressure.lean
c6db678c45df04460e005c9af02fd33a11c7acf1da418ed6a100d149be59c90e  ./model-real/ModelReal/StdModel.lean
6618c767f2ac7c3174119773d247cf67e3288671802dc9e1884b153c2ed9a37c  ./README.md
1108d2f0abf1fe9bedf5ea7e8a9c12a51c9d1d4e275b069deb9d4d8d78597948  ./tools/Cargo.lock
d2fce8aa1b12f211f6f0e5737cc08b89b5afe957fef656c280c2aeb750541dc3  ./tools/Cargo.toml
ab2c6485d8c48a186b570f1c67bdb85e089159d5519b639bfbc7fa41fa2041df  ./tools/check-pins.sh
d01d634af7969cc352342683dea3672cc8e86b873b3facb49abc9f919cc91c1a  ./tools/gen-hashes.sh
a844586bc3e5f215b3b5cb751eeff512f4e6a33a19a1f934d45a6fd2fc21a30a  ./tools/lp2-run/Cargo.toml
518cba178465de29a125c707292f255f32b90a47a42bf7dbf6af5913dc75b726  ./tools/lp2-run/src/cuda.rs
14412037ea7caa14d509561171dae3dc5e1c57b4c8e410e87f334ae870898311  ./tools/lp2-run/src/log.rs
19fd84f5119c6bfd26de10edf7645eaccb712c1af297df4c50ebbad089a064b5  ./tools/lp2-run/src/main.rs
23fdb2924d703367b3821922c6e4adfa55b3b4f680cc98c7f52c7a72e22bb94b  ./tools/lp2-run/src/nvml.rs
3944bd29ca48da5c62f556e9c73c074d976bf0ff54bf5cd15eddc9098890942d  ./tools/lp2-run/src/plan.rs
a6438ab33a201248e2dc93be318b2e37c5d9ce17d7dd4e67e63d2cd9cb904708  ./tools/lp2-run/src/timing.rs
8619796fd8b8af4f4d49ba6468dcf381f6cd4ae12c9fbd31cd90aba4a046610c  ./tools/VENDORED
```
