# NR-002 — Asynchronous Map Copy Is Not Sufficient Explanation

**Claim tested:** replacing the asynchronous map upload with a direct CPU copy
would restore correct output.  
**Evidence:** the isolated direct-copy diagnostic still emitted `Paris` under a
configuration that otherwise showed the same divergence.  
**Disposition:** rejected as a sufficient fix.  
**Remaining uncertainty:** bank/view interpretation and execution scheduling.
