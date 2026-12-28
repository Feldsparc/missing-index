"""Enumerate all equality intervals, rational except for the stated SF geometric approximation."""
from decimal import Decimal as D
from fractions import Fraction as F
from remedy import inverse_all, shared, step_amount

def merge(rows):
    out=[]
    for a,b in sorted(rows):
        if out and out[-1][1]==a:out[-1][1]=b
        else:
            assert not out or out[-1][1]<a
            out.append([a,b])
    return out

def sf(p,b,v,c,early,floor):
    r=F(early,1000)
    # Integer codes for the final gross rate on a 0.001 lattice, payment left unrounded.
    args=(F(3,5),floor,F(107,100),F(1,1000),0,r)
    out=[]
    for j in range(int(1000*floor),1071):
        k=j*p/v
        if k.denominator!=1:continue
        u=shared(inverse_all(j,F(1),b,*args),inverse_all(k,F(1),c,*args))
        if u:out.append(u)
    return merge(out),args

def crb(p,b,v,c,early):
    r=F(early,1000)
    # Above tail both floors are slack and the unrounded liability spread
    # exceeds the two rounding errors combined. The guard cap cannot bind below tail.
    tail=max(2*max(b,c),(1+(p+v)*r/2)/abs(p/b-v/c)+1)
    args=(F(1),F(203,200),tail/min(b,c)+1,F(1),0,r)
    out=[]
    for k in range(1,int(max(p,v)*args[2])+2):
        u=shared(shared(inverse_all(k,p,b,*args),inverse_all(k,v,c,*args)),(0,tail))
        if u:out.append(u)
    return merge(out),args

def compare(rows):
    indexed={(row[0],row[1],row[3]):row for row in rows}
    for (label,tag,early),row in indexed.items():
        if tag=='actual' or tag=='all_aug':continue
        base=indexed[label,'actual',early]
        is_sf=label=='SF'
        z=F('371.820' if is_sf else '337.511')
        p,b,v,c=map(F,[base[-2],base[2],row[-2],row[2]])
        for floor in ([F(2,5),F(1)] if is_sf else [F(203,200)]):
            intervals,args=sf(p,b,v,c,early,floor) if is_sf else crb(p,b,v,c,early)
            def same(t):
                if is_sf:return p*step_amount(F(1),t,b,*args)==v*step_amount(F(1),t,c,*args)
                return step_amount(p,t,b,*args)==step_amount(v,t,c,*args)
            assert same(z)==(base[-1]==row[-1])==any(a<=z and (h is None or z<h) for a,h in intervals)
            for a,h in intervals:
                if a:assert same(a) and not same(a-F(1,10**10))
                if h:assert not same(h) and same(h-F(1,10**10))
            yield (label,tag,early,floor,p!=v,same(z),intervals)
