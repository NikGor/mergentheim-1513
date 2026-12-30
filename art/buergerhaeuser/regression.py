"""Контрольные поломки для проверки распила, опор и коридора. Файлы не трогаем."""
from dataclasses import replace
from copy import deepcopy
from layout import Plan, read
from timber import assemble, box
from survey import packets, audit, known


def main():
    plans = read()
    assert len(set((tuple(round(x,3) for x in p.frames[1,'F']),p.pitch) for p in plans))==len(plans)
    assert packets(plans)==packets(read())
    assert all(p.row['roof']=='tile' or (p.row['age']>48 and p.row['roof']=='shingle') for p in plans)
    known([audit(p,list(assemble(p))) for p in plans])
    p = plans[3]
    assert p.name=='Store'
    row = deepcopy(p.row)
    row['seed'] += 1
    assert packets([Plan(row,p.edits)])!=packets([p])
    flax = next(p for p in plans if p.name=='Flax')
    assert flax.work==-1 and flax.edits['work_side']==-1
    row = dict(flax.row,seed=flax.row['seed']+13)
    assert Plan(row,flax.edits).work==-1
    parts = list(assemble(p))
    j = next(i for i,v in enumerate(parts) if v.group=='Lower' and v.name.startswith('King'))
    support = parts[j]
    parts[j] = replace(support,points=[(x,y,z+.012) for x,y,z in support.points])
    problems = audit(p,parts).faults
    assert any(n=='seat-gap' and abs(d)==12. for n,_,d in problems)
    assert any(n=='overlap' for n,_,d in problems)
    parts[j] = support
    x = p.gate.x
    obstruction = box('Extra','Post',x-.09,x+.09,2,2.18,0,2.5)
    assert any(n=='blocked' and 'Cart' in v for n,v,d in audit(p,parts+[obstruction]).faults)
    beam = box('Extra','Bar',-.1,.1,1.3,1.4,.28,.39)
    assert any(n=='blocked' and 'Walk' in v for n,v,d in audit(p,parts+[beam]).faults)
    row = dict(flax.row,front='eaves')
    try:
        Plan(row,flax.edits)
    except ValueError:
        pass
    else:
        raise AssertionError('Продольная кровля принята как щипцовая')
    print('Отвергнуты поднятая стойка, пост в колее, брус в проходе и чужое направление конька.')


if __name__=='__main__':
    main()
