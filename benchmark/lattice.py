"""Synthetic checks for deterministic bounded CognitiveBatch scheduling."""
import tempfile
from pathlib import Path
from elia.cognitive_loop import CognitiveLoop, CognitiveLoopError
from elia.reasoning import ReasoningStore


def main():
    store=ReasoningStore(Path(tempfile.mkdtemp(prefix='elia-lattice-')))
    ep=store.add_source('lattice-synthetic')
    store.add_fact('edge(a,b)', 'fact', ep)
    store.add_rule('edge(X,Y) -> reach(X,Y)', 'rule', ep)
    loop=CognitiveLoop(store=store)
    batch=loop.process_batch([
        {'id':'root','kind':'query','query':'reach(a,Z)'},
        {'id':'follow','kind':'query','query':'reach(a,Z)','depends_on':['root']},
    ])
    assert batch['order']==['root','follow']
    assert batch['topology']['components']==1 and batch['topology']['cycle_excess']==0 and not batch['topology']['explosion_risk']
    assert batch['shared_subgoals']==1
    assert batch['results']['root']['result']['status']=='proved'
    assert batch['results']['follow']['dependency_ids']==['root']
    assert batch['results']['follow'].get('lattice_route')=='shared_certificate'
    gated=loop.process_batch([
        {'id':'missing','kind':'query','query':'unknown(a)'},
        {'id':'blocked','kind':'query','query':'reach(a,Z)','depends_on':['missing'],'requires_success':True},
    ])
    assert gated['results']['blocked']['status']=='blocked'
    assert gated['results']['blocked']['anti_certificate']['kind']=='dependency_failure'
    transitive=loop.process_batch([
        {'id':'root2','kind':'query','query':'unknown(b)'},
        {'id':'mid2','kind':'query','query':'reach(a,Z)','depends_on':['root2'],'requires_success':True},
        {'id':'leaf2','kind':'query','query':'reach(a,Z)','depends_on':['mid2'],'requires_success':True},
    ])
    assert transitive['results']['leaf2']['status']=='blocked' and transitive['results']['leaf2']['anti_certificate']['blocked_by']==['mid2']
    try:
        loop.process_batch([{'id':'a','kind':'query','query':'reach(a,Z)','depends_on':['b']},{'id':'b','kind':'query','query':'reach(a,Z)','depends_on':['a']}])
    except CognitiveLoopError:
        pass
    else:
        raise AssertionError('cycle accepted')
    print('lattice: 8/8 passed')

if __name__=='__main__':
    main()
