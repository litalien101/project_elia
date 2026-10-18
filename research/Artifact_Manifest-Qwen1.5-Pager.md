# ELIA Artifact Manifest — Qwen1.5 Pager

Status: observed storage-only pager artifact. This manifest must not be read
as an inference-quality or output-equivalence result.

## Identity

| Field | Value |
|---|---|
| Project | ELIA — Expert-Layered Inference Architecture |
| Artifact root | /srv/elia_ai/data/.elia-weight-residency-20261017 on Lightsail |
| Model | Qwen1.5-MoE-A2.7B-Q2_K.gguf |
| Model size | 5,890,164,000 bytes |
| Model SHA-256 | b24874870bc13c79b6656fd3b921d5480d9c019ff137eb36d5801a75f006bcf4 |
| Inventory | gguf_inventory.json (58,602 bytes) |
| Inventory SHA-256 | 14ea8ecfbbe9405f6e10bf5be1f456edefd918b15cf87ec9fb6537201f9db9b8 |
| Inventory metadata | qwen2moe; 24 layers; 60 routed experts; top-k 4 |
| Python pager source | elia/weight_pager.py |
| Python pager SHA-256 | bfc615f7d501ff8a1d93cd04935b3f6ced9f3d34b107bb193c4e39598133b3e1 |
| Benchmark source | benchmark/weight_pager.py |
| Benchmark SHA-256 | 4b5d2775d78c79b56555855e9fbe9d5e8880c7465fc671d04d44ca6c0ee227a9 |

## Command and observation

    cd /srv/elia_ai/app
    PYTHONDONTWRITEBYTECODE=1 python3 -m benchmark.weight_pager \
      --model /srv/elia_ai/data/.elia-weight-residency-20261017/Qwen1.5-MoE-A2.7B-Q2_K.gguf \
      --inventory /srv/elia_ai/data/.elia-weight-residency-20261017/gguf_inventory.json \
      --capacity 8 --grouped

Observed result: 90% hit rate, 192 evictions, 674,758,656 resident bytes,
1,349,517,312 bytes read, 24 layers, 60 experts, and top-k 4. This exercises
synchronous pread loads and LRU residency only; it does not dequantize weights,
execute a model, or measure output quality.

## Runtime

- Host: AWS Lightsail 16 GB target host
- OS/kernel: Amazon Linux 2023; Linux 6.1.188-233.393.amzn2023.x86_64
- CPU: 2 vCPU Intel Xeon Platinum 8259CL @ 2.50 GHz
- Raw inventory/model files: retained under the artifact root; not copied into
  this repository
- Machine-readable result export: not yet retained; benchmark stdout and
  source hashes must be archived for a public reproduction package
