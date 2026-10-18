# NR-004 — Format-Unsafe Zero-Block Heuristic Rejected

**Claim tested:** zeroing selected compressed blocks can provide a safe cheap
expert sketch.  
**Evidence:** the proposed heuristic was not format-aware for GGUF quantized
blocks and had no correctness proof.  
**Disposition:** rejected for implementation.  A sketch must operate on an
explicitly defined representation with valid block alignment and a quality
bound.
