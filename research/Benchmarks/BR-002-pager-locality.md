# BR-002 — Expert Pager and Locality Simulator

**Status:** completed synthetic/mechanism benchmark; not an inference-quality
result.

The bounded pager simulator and locality scheduler were measured on synthetic
route traces. Capacity-2 grouped locality raised hit rate from 50% to 90% and
reduced evictions from 38 to 6 in the recorded trace. A real GGUF pager measured
capacity-8 grouped traces at 90% hit rate with 192 evictions; capacity-2 thrashed
at 0% hit rate; capacity-32 held the measured routed bytes with no evictions.

These results establish cache-mechanism behavior only. They do not establish
model quality, output equivalence, or useful end-to-end latency.


## Real GGUF pager artifact

The real pager arm used the pinned Qwen1.5-MoE-Q2_K GGUF and the recorded
inventory. It is a storage and residency measurement, not model execution.

- Artifact manifest: [Artifact_Manifest-Qwen1.5-Pager.md](../Artifact_Manifest-Qwen1.5-Pager.md)
- Command:
  PYTHONDONTWRITEBYTECODE=1 python3 -m benchmark.weight_pager --model /srv/elia_ai/data/.elia-weight-residency-20261017/Qwen1.5-MoE-A2.7B-Q2_K.gguf --inventory /srv/elia_ai/data/.elia-weight-residency-20261017/gguf_inventory.json --capacity 8 --grouped
- Observed: 24 layers, 60 routed experts, top-4 routing metadata, 674,758,656
  resident bytes, 1,349,517,312 bytes read, 90% hit rate, and 192 evictions.
