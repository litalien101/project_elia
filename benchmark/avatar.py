from elia.avatar_intent import compile_intent
common=dict(intent='walk_to_door',animation='walk',preconditions=['door_visible(x)'],allowed_transitions=['idle','walk'])
r=compile_intent(reasoning_status='verified',known_facts=['door_visible(x)'],current_state='idle',**common)
assert r['action']=='animate' and r['execute']
r=compile_intent(reasoning_status='verified',known_facts=[],current_state='idle',**common)
assert r['action']=='request_observation' and not r['execute']
r=compile_intent(reasoning_status='undecided',known_facts=['door_visible(x)'],current_state='idle',**common)
assert r['action']=='safe_stop'
r=compile_intent(reasoning_status='verified',known_facts=['door_visible(x)'],current_state='sit',**common)
assert r['action']=='safe_stop'
r=compile_intent(reasoning_status='guarded_handoff',known_facts=['door_visible(x)'],current_state='idle',**common)
assert r['action']=='animate'
print('benchmark.avatar: 5/5 passed')
