# ELIA Artifact Manifest v1

**Status:** partial manifest for the current isolated diagnosis. Missing fields
are explicit; they must be completed before a public reproducibility claim.

## Identity

| Field | Value |
|---|---|
| Project | ELIA — Expert-Layered Inference Architecture |
| Artifact root | `/srv/elia_ai/data/.elia-weight-residency-20261017` on Lightsail |
| Model | `Qwen3-30B-A3B-Q2_K.gguf` |
| Model size | 11,258,609,600 bytes |
| Model SHA-256 | Not yet recorded; required before publication |
| Source archive | `llama-src.tar.gz`, 38,205,740 bytes |
| Source archive SHA-256 | Not yet recorded |
| Build | `llama-build-cpu-paged-static/bin/llama-completion` |
| Clean source hash: `llama-moe-cache.cpp` | `0afc6fdaf5e9996a6f5694626f4df31b9b0da20ebfd9bee2c3635af9e8fa55dd` |
| Clean source hash: `ggml-cpu.c` | `384cc66d8de1e8c184a02a39301428755fe030adc2cced5c7f39694422ad8355` |
| Clean source hash: `ops.cpp` | `0cb56844ee2e315e4cd35a6bf802a9372f4c9c41725328a5b22a2d28bb254582` |
| Clean binary SHA-256 | `12a9c0fe58e7ebb1bc83eb7c27c06aab5436ed12e22983e605b39341e459d48a` |
| Clean backend source hash: `ggml-backend.cpp` | `dd5d4bfe4cedd36d9f3f90e1a34f4e1a1ca8bf10fcd8f56642f58b927f9734b6` |

## Hardware and runtime

| Field | Value |
|---|---|
| Host | AWS Lightsail, 16 GB target host |
| OS/kernel | Amazon Linux 2023; Linux 6.1.188-233.393.amzn2023.x86_64 |
| CPU | 2 vCPU Intel Xeon Platinum 8259CL @ 2.50 GHz |
| Instruction features used by build | SSE3, AVX2, F16C, FMA, BMI2 among reported features |
| Threads | 2 compute threads, 2 batch threads |
| Context/batch | context 256, batch 1, ubatch 1 |
| Seed/temperature | seed 42, temperature 0 |
| Weight loading | mmap, lazy mode off, warm-up disabled for paged controls |
| Compiler/toolchain | isolated artifact toolchain; exact versions not yet recorded |
| Git commit | Source is an isolated archive; commit identity not yet recorded |

## Datasets and prompts

The current diagnostic prompt is `The capital of France is`. It is a control probe,
not a quality dataset. D2/D3 held-out dataset identities and hashes are not yet
recorded and must be frozen before H1 quality evaluation.

## Isolated cache-bank probe artifacts

The artifact-only probe source `elia_cache_bank_probe.cpp` has SHA-256
`4ed4b48882d1d25e194ebca5830c1f12cc7ead5f14d2ed74961ae412273f0dbe`; its
binary is `621d7b553703c7ab7d71b851961bb71b91f31374762ffca6455636f8d2f91efe`.
The probe log is
`0809d1b421f58925d6160a641feb582d48471fe0f189e8c2a865ea9d9ef59bac`.
The Q2_K backend harness log is
`ecd30471f37da392a3fc45b3d6a6878f2f6f0290dfc8d25bdec2c1f3eb0aa84a`.
These artifacts are diagnostic only and do not replace a production callback
capture.

## Raw artifacts

Raw logs are retained under
`/srv/elia_ai/data/.elia-weight-residency-20261017/measurements-cpu-paged/`.
Experiment records identify the relevant filenames. Temporary diagnostic source
changes were removed and are not part of the clean binary.

## NR-010 forced-copy lifetime diagnostic

The isolated allocator-lifetime patch changed forced-copy destination protection
for one-copy scheduler runs. The patched backend source hash was
`3217fab236bc4e8d616593c18ef8360481924f832826012af3cdf7c988ede1ed`; the
patched binary hash was
`66e4274c837344b7ed1146b27311a3d92ff4ee4d474a04adda3fbc7df75920d9`. The
first exact 5500 MiB run entered a prolonged core-dump path and was terminated.
The restore build completed and restored backend source hash
`dd5d4bfe4cedd36d9f3f90e1a34f4e1a1ca8bf10fcd8f56642f58b927f9734b6` and clean
binary hash
`12a9c0fe58e7ebb1bc83eb7c27c06aab5436ed12e22983e605b39341e459d48a`.

## NR-011 GET_ROWS output lifetime diagnostic

The dispatch trace showed the slot-map copy and `ffn_moe_slots` GET_ROWS output
sharing one data address in the clean artifact. An isolated `ggml_set_output(slots)`
change separated the addresses and corrected the sampled layer-1 route IDs, but
the no-trace 5500 MiB run exceeded 90 seconds without a semantic result. The
clean restored `llama-graph.cpp` hash is
`bf88d8336a7ccecb7c169b59ccdccff96dcfd94c5774be921062f5da13c350ae`; the clean
binary hash is `12a9c0fe58e7ebb1bc83eb7c27c06aab5436ed12e22983e605b39341e459d48a`.
The alias mechanism is confirmed, while this protection strategy is rejected as
an operational fix.

## Related artifacts

The storage-only Qwen1.5 pager measurement is tracked separately from the
Qwen3 C1 inference diagnosis:

- [Qwen1.5 pager artifact manifest](Artifact_Manifest-Qwen1.5-Pager.md)
- [Reproducibility run index](Run_Index.md)

The project does not copy model weights or owner-only raw logs into this
repository. Their paths and hashes are recorded where available; missing
machine-readable result exports remain an explicit reproducibility gap.

## Reproduction checklist

- [ ] Record model SHA-256.
- [ ] Record source archive and compiler/toolchain hashes.
- [ ] Freeze D2/D3 dataset files and hashes.
- [x] Record the exact timed 4096 MiB C1 run: 5,139,928 KiB maximum RSS; capture per-repeat RSS for later runs.
- [x] Capture artifact-only bank/kernel comparison; production callback capture remains open.
- [x] Capture production callback-to-kernel route-ID mismatch; correction and equivalence rerun remain open.
- [x] Record direct global-slot diagnostic (NR-007): deterministic Paris, still divergent from C0 a.
- [x] Record the 5500 MiB unconditional-split-sync negative control in the lab notebook and NR-006.
- [ ] Re-run C0/C1 after the correctness fix.
