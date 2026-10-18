# NR-001 — Slot-Map Transfer Corruption Not Reproduced

**Claim tested:** the backend copy corrupts the slot map.  
**Evidence:** six exact-baseline layer-0 source/destination readbacks matched
byte-for-byte after synchronization.  
**Disposition:** rejected as the primary explanation.  
**Remaining uncertainty:** the map may still be consumed incorrectly by the
cache-bank view or `MUL_MAT_ID` kernel.
