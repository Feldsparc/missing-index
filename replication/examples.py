"""Observed rules and mechanical transfer exercises. Decimal growth rates are percentage points."""
from decimal import Decimal as D, ROUND_CEILING
from law import annual,price,quant,policy,sensitivity

def changes(data,targets):
    def level(y,m,p='U',a='0000'):
        return price(data,a,p,y,'M%02d'%m)
    def avg(y,p='U',a='0000',last=12,omit=0):
        v=[level(yy,m,p,a) for yy in (y-1,y) for m in range(1,13)
           if (yy,m)!=(2025,10) and m!=omit and (yy==y)==(m<=last)]
        return sum(v)/len(v)
    def growth(x,y):return (y/x-1)*100
    print("SF prior history, effective year, posted, CPI growth, A, B and ceiling")
    for y,observed in zip(range(2019,2025),('1.8','.7','2.3','3.6','1.7','1.4')):
        s=lambda y:level(y,10,'U','S49B')
        r=growth(s(y-1),s(y))
        print(y+1,observed,r,*(policy('SF',100,r,e)[0] for e in (False,True)),
              (r*D('.6')).quantize(D('.1'),rounding=ROUND_CEILING))
    print("Washington baseline and hypothetical")
    prior,t,u=annual(data,'S49D','W')
    assert (prior,t,u)==(D('347.018'),D('355.854'),D('356.1585'))
    for v,expected in zip((t,u),('2.55','2.63')):
        r=min(D(3),max(0,growth(prior,v)))
        print(v,r,quant(r,'.01'),"first divergence levels",v+prior*D('.03'),v*D('1.03'))
        assert quant(r,'.01')==D(expected)
    half=price(data,'S49D','W',2026,'S01')
    print('Seattle 2026 H1 and equal-weight H2 thresholds',half,
          2*(t+prior*D('.03'))-half,2*t*D('1.03')-half)
    print("FEC approximated 1967 basis, multiplier, amount, schedule")
    prev,t,u=annual(data,'0000','U')
    for v,expected in zip((t,u),(130600,130700)):
        old=quant(v*D('939.672')/prev,'.001')
        mult=quant(old/D('147.7'),'.00001')
        result=100*quant(mult*200,'1')
        print(v,old,mult,20000*mult,result)
        assert result==expected
        alt=quant(D('964.398')*v/t,'.001')
        assert 100*quant(200*quant(alt/D('147.7'),'.00001'),'1')==expected
    for pop,area in [('U','S48B'),('W','S400')]:
        x,b,c=annual(data,area,pop)
        print("area",area,x,b,c,growth(x,b),growth(x,c))
    print("Multnomah H2",growth(*(price(data,'S400','W',y,'S02')for y in [2024,2025])))
    assert quant(D('.8')*growth(avg(2024,omit=10),avg(2025)),'.001')==targets['Missouri']
    print("MO",avg(2024,omit=10),avg(2025),D('.8')*growth(avg(2024,omit=10),avg(2025)),
          D('.8')*growth(prev,t))
    L,R=[level(2025,i) for i in [9,11]]
    fixed=(L+R)/2
    assert quant(growth(prev,(avg(2025)*11+fixed)/12),'.001')==targets['Maryland']
    assert quant(200*R/D('161.300'))*1000000==targets['Rail']
    assert quant(D('73.38')*(1+quant(growth(level(2024,11),R))/100),'.01')==targets['Transit']
    print("MD",fixed,(avg(2025)*11+fixed)/12,growth(prev,(avg(2025)*11+fixed)/12))
    print("DOT, in millions")
    for a in (L,R,D('325.604')):print(a,200*a/D('161.300'))
    print("Transit November",growth(level(2024,11),R),D('73.38')*D('1.027'))
    print("Postal November, December and January")
    for y,m in [(2025,11),(2025,12),(2026,1)]:
        now=avg(y,last=m)
        fixed=(now*11+quant((L*R).sqrt(),'.001'))/12
        for k in [2]:
            old=avg(2025,last=k)
            for tag,updated in [('initial',now),('final',fixed)]:
                assert quant(growth(old,updated),'.001')==targets[f'Postal {m} {tag}']
            print(m,k,old,now,growth(old,now),growth(old,fixed))
    total=sum(level(y,m) for y in (2025,2026)for m in range(1,13)
              if (m>=10)==(y==2025) and (y,m)!=(2025,10))
    print("Market test",total,12*D("330.235")-total)
    for bridge in [quant((L*R).sqrt(),'.001'),total/11,D('325.604'),L,R]:
        posted=[quant(D(base)*((total+bridge)/12)/D('214.463'),'1')for base in [10000000,50000000]]
        print(bridge,*posted)
        if bridge==D('324.461'):assert posted==[15398227,76991136]
    assert quant((L*R).sqrt(),'.001')==targets['Postal bridge']
    assert quant(L*(L/level(2024,9))**(D(1)/12),'.001')==targets['TIPS']
    assert quant(targets['STB reversal']*D('1.02735'),'1')==targets['STB initial']
    print("STB" ,D('199408')*D('1.02735'))
    print("TIPS",L*(L/level(2024,9))**(D(1)/12))
    ratio=level(2026,8,'W')/level(2025,8,'W')
    assert quant(D('17.13')*ratio,'.01')==targets['Washington wage']
    print("WA wage" ,ratio,D("17.13")*ratio)
    print("Lending comparisons in millions")
    last=avg(2024,'W',last=11)
    now=avg(2025,'W',last=11)
    earlier=avg(2024,'W',last=11,omit=10)
    for k,v,w in [('11 / 12',last,now),('11 / 11',earlier,now),
                  ('12 observations',last,(now*11+level(2024,11,'W'))/12),
                  ('adjacent mean',last,(now*11+(level(2025,9,'W')+level(2025,11,'W'))/2)/12)]:
        if k=='11 / 12':
            for base,key in zip([402,1609,2717,12179,58],['CRA lower','CRA upper','Reg Z smaller','Reg Z larger','Reg C']):
                assert quant(D(base)*w/v,'1')==targets[key]
        print(k,v,w,growth(v,w),*(quant(D(p)*w/v,'1')for p in [402,1609,2717,12179,58]))
    print("Additional SF precision and floor checks, left, actual, right")
    x=level(2024,10,'U','S49B');z=level(2026,10,'U','S49B')
    l,r=[level(2025,m,'U','S49B') for m in [8,12]]
    b=(l*r).sqrt()
    for m in [l,b,r,b-D('.001'),quant(b,'.001')]:
        rates=[growth(i,j) for i,j in [(x,m),(m,z)]]
        up=[(t*D('.6')).quantize(D('.1'),rounding=ROUND_CEILING)for t in rates]
        print(m,'ceiling',*up,'rates B',*[policy('SF',100,t,True)[0]for t in rates])
    low=growth(x+D('.0005'),((l-D('.0005'))*(r-D('.0005'))).sqrt())
    high=growth(x-D('.0005'),((l+D('.0005'))*(r+D('.0005'))).sqrt())
    print("SF rounding uncertainty",low,high)
    from math import log
    a=D('.0005')
    print("no decreases log share",D(str(sensitivity('SF',D(1016),b,r,True,b,z)['log_share']))-D(str(log((r*(1-a))/b)/log(1.07))))
