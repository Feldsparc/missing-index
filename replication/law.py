"""Reproduce administrative arithmetic and quantify bridge dependence without price estimates."""
from decimal import Decimal as D, ROUND_HALF_UP, ROUND_HALF_DOWN, getcontext
from math import log
getcontext().prec=44

def quant(x,s='0.1'):return x.quantize(D(s),rounding=ROUND_HALF_UP if x>=0 else ROUND_HALF_DOWN)
def price(data,a,pop,y,m):
    return D(data[pop,a,'SA0',y][m])/1000
def annual(data,a,pop):
    get=lambda y,m:price(data,a,pop,y,m)
    return get(2024,'M13'),get(2025,'M13'),(get(2025,'S01')+get(2025,'S02'))/2

def policy(label,p,r,early):
    g=quant(r) if early else r
    if label=='SF':
        rate=min(D(7),quant(D('.6')*g))
        return rate,p*(1+rate/100)
    rate=max(D('1.5'),g)
    return rate,quant(p*(1+rate/100),'1')

def jumps(label,p,early):
    # Cover second ratios from 0.80 through 1.20 inclusive.
    if early:
        edges=[1+(D(i)+D('.5'))/1000 for i in range(-201,201)]
    elif label=='CRB':
        edges=[(D(i)+D('.5'))/p for i in range(155,260)]
    else:
        raise ValueError('Only matching specifications enter the sensitivity exercise')
    return [edge for edge in edges if policy(label,p,(edge-1)*100-D('1e-12'),early)[1]
            !=policy(label,p,(edge-1)*100+D('1e-12'),early)[1]]

def sensitivity(label,p,b,c,early,actual,endpoint,draw=False):
    # For equal carry use both an interval union and a separate neighboring-cell sweep.
    low,high=actual,D('1.07')*actual
    assert D('.81')<low/c<=high/b<D('1.19')
    jumps_h=jumps(label,p,early)
    union=[]
    for t in jumps_h:
        x,y=max(low,t*b),min(high,t*c)
        if x>=y:continue
        if union and union[-1][1]>=x:union[-1][1]=y
        else:union.append([x,y])
    if draw:return union
    points=sorted({low,high}|{m*t for m in [b,c] for t in jumps_h if low<m*t<high})
    cells=[]
    for x,y in zip(points,points[1:]):
        z=(x+y)/2
        amounts=[policy(label,p,(z/m-1)*100,early)[1] for m in (b,c)]
        if amounts[0]!=amounts[1]:cells.append((x,y))
    measure=sum(log(y/x) for x,y in union)
    assert abs(measure-sum(log(y/x) for x,y in cells))<1e-12
    z=sum(cells[len(cells)//2])/2
    vals=[policy(label,p,(z/m-1)*100,early) for m in (b,c)]
    diff=abs(vals[0][0]-vals[1][0]) if label=='SF' else abs(vals[0][1]-vals[1][1])
    assert diff>=(D('.1') if label=='SF' else D(1))
    k=sum(x<=endpoint<y for x,y in union)
    assert k==int(policy(label,p,(endpoint/b-1)*100,early)[1]!=policy(label,p,(endpoint/c-1)*100,early)[1])
    return dict(bands=len(union),log_share=round(measure/log(1.07),8),witness=[z,vals],at_actual=k)

def paths(data):
    rows=[];bands=[]
    for label,pop,a in [('SF','U','S49B'),('CRB','U','0000')]:
        get=lambda y,m:price(data,a,pop,y,'M%02d'%m)
        x,z=get(2024,10),get(2026,10)
        if label=='SF':
            L,R=get(2025,8),get(2025,12)
            B=(L*R).sqrt()
            bridges={'actual':B,'left':L,'right':R,'rounded':quant(B,'.001')}
        else:
            bridges={'actual':get(2025,9),'treasury':D('325.604'),'later':get(2025,11),
                     'one_aug':get(2025,8),'all_aug':get(2025,8)}
        for tag,b in bridges.items():
            xx,zz=(get(2024,8),get(2026,8)) if tag=='all_aug' else (x,z)
            for early in (False,True):
                g=[100*(j/i-1) for i,j in [(xx,b),(b,zz)]]
                start=D('1000') if label=='SF' else D('199')
                r,p=policy(label,start,g[0],early)
                s,q=policy(label,p,g[1],early)
                rows.append([label,tag,b,int(early),*g,r,s,p,q])
                if tag in ('right','treasury') and (early or label=='CRB'):
                    first=policy(label,start,100*(bridges['actual']/xx-1),early)[1]
                    assert p==first
                    bands.append([label,int(early),sensitivity(label,p,bridges['actual'],b,early,bridges['actual'],zz)])
                    if label=='SF':
                        m=bridges['rounded']
                        assert policy(label,start,100*(m/xx-1),early)[1]==p
                        bands.append(['SF rounded bridge',int(early),sensitivity(label,p,m,b,early,bridges['actual'],zz)])
    return rows,bands
