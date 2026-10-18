# NR-003 — MADV Behavior Is Not the Root Cause

**Claim tested:** source-page `MADV_DONTNEED` behavior causes the output mismatch.
  
**Evidence:** a no-madvise control remained nondeterministic, while the cache
path otherwise retained the same semantic mismatch.  
**Disposition:** rejected as the primary cause.  
**Caveat:** page advice still affects memory and latency and must remain a measured
independent variable.
