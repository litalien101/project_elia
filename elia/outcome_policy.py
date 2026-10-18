"""Bounded, validator-gated outcome policy for ELIA strategy selection."""
from dataclasses import dataclass
from time import monotonic
MAX_ENTRIES=10000
MAX_CONTEXT_LENGTH=120
MIN_SAMPLES=3
class OutcomePolicyError(ValueError): pass
@dataclass
class _Entry:
    success: float=1.0
    failure: float=1.0
    touched: float=0.0
    @property
    def samples(self): return self.success+self.failure-2.0
    @property
    def estimate(self): return self.success/(self.success+self.failure)
class OutcomePolicy:
    """Bounded policy table; advisory only and never a source of truth."""
    def __init__(self,max_entries=MAX_ENTRIES,min_samples=MIN_SAMPLES,clock=None):
        if not isinstance(max_entries,int) or not 1<=max_entries<=MAX_ENTRIES: raise OutcomePolicyError("max_entries out of range")
        if not isinstance(min_samples,int) or not 0<=min_samples<=100: raise OutcomePolicyError("min_samples out of range")
        self.max_entries,self.min_samples=max_entries,min_samples
        self._clock,self._entries,self._seen_decisions=clock or monotonic,{},set()
    @staticmethod
    def _key(policy,context,action):
        values=(policy,context,action)
        if any(not isinstance(v,str) or not v for v in values): raise OutcomePolicyError("names must be non-empty strings")
        if any(len(v)>MAX_CONTEXT_LENGTH for v in values): raise OutcomePolicyError("names are too long")
        return values
    def _evict(self):
        if len(self._entries)>=self.max_entries: del self._entries[min(self._entries,key=lambda k:self._entries[k].touched)]
    def record(self,*,decision_id,policy,context,action,label,validator_ok=False,evidence_digest=None):
        if not isinstance(decision_id,str) or not decision_id or len(decision_id)>160: raise OutcomePolicyError("decision_id invalid")
        if decision_id in self._seen_decisions or label not in ("success","failure") or validator_ok is not True: return False
        if evidence_digest is not None and (not isinstance(evidence_digest,str) or len(evidence_digest)>160): raise OutcomePolicyError("evidence digest invalid")
        key=self._key(policy,context,action)
        if key not in self._entries: self._evict(); self._entries[key]=_Entry()
        entry=self._entries[key]
        entry.success += label=="success"; entry.failure += label=="failure"; entry.touched=self._clock()
        self._seen_decisions.add(decision_id)
        if len(self._seen_decisions)>self.max_entries*2: self._seen_decisions=set(sorted(self._seen_decisions)[-self.max_entries:])
        return True
    def rank(self,*,policy,context,candidates,baseline=None):
        if not isinstance(candidates,(list,tuple)) or not candidates: raise OutcomePolicyError("candidates must be non-empty")
        clean=[]
        for action in candidates:
            if not isinstance(action,str) or not action or len(action)>MAX_CONTEXT_LENGTH: raise OutcomePolicyError("candidate invalid")
            if action not in clean: clean.append(action)
        baseline=baseline or clean[0]
        if baseline not in clean: raise OutcomePolicyError("baseline must be a candidate")
        prefix=(policy,context); scored=[]
        for index,action in enumerate(clean):
            entry=self._entries.get(prefix+(action,)); eligible=entry is not None and entry.samples>=self.min_samples
            scored.append((1 if eligible else 0,entry.estimate if eligible else 0.0,index,action))
        scored.sort(key=lambda x:(-x[0],-x[1],x[2])); ordered=[x[3] for x in scored]
        if not any(x[0] for x in scored): ordered=[baseline]+[x for x in ordered if x!=baseline]
        evidence=[]
        for _,_,_,action in scored:
            entry=self._entries.get(prefix+(action,)); evidence.append({"action":action,"samples":entry.samples if entry else 0,"estimate":entry.estimate if entry else None})
        return {"policy":policy,"context":context,"selected":ordered[0],"candidates":ordered,"evidence":evidence}
    def snapshot(self): return {"entries":len(self._entries),"decisions":len(self._seen_decisions)}
