# NR-005 — Mutex Is Not a Correctness Fix

**Claim tested:** serializing the cache callback restores full-residency output.
  
**Evidence:** under the exact cache invocation, the mutex diagnostic emitted
`Paris` twice while C0 emitted `a`. It reduced nondeterminism but did not restore
equivalence.  
**Disposition:** rejected as a final fix. The result still motivates isolating
shared state and scheduler reentrancy.
