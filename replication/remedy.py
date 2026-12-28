"""Exact two-date payment comparison, including half-up rounding and clipping."""
from fractions import Fraction as F

def round_to(x,step):
    """Nearest multiple with ties toward positive infinity."""
    return step*((x/step+F(1,2))//1) if step else x

def clamp(x,l,h):
    return max(l,min(h,x))

def pay(p,r,a,l,h,q,d=0):
    """Round the rate in gross units, then the obligation. Bounds align on the rate lattice."""
    return round_to(p*round_to(clamp(1+a*(r-1),l,h),d),q)

def inverse(k,p,b,a,l,h,q):
    """Exact range of z>0 yielding final payment k*q with NO rate rounding.
    Inclusive lower end clipped at zero, exclusive upper, None for infinity."""
    assert min(p,b,a,l,q)>0 and h>=l
    lo=(k-F(1,2))*q/p
    hi=(k+F(1,2))*q/p
    if lo>h or hi<=l:return None
    lower=0 if lo<=l else max(F(0),b*(1+(lo-1)/a))
    upper=None if hi>h else b*(1+(hi-1)/a)
    return (lower,upper) if upper is None or upper>lower else None

def shared(u,v):
    if not u or not v:return None
    low=max(u[0],v[0])
    upper=[r[1] for r in (u,v) if r[1] is not None]
    high=min(upper) if upper else None
    return (low,high) if high is None or low<high else None

def cancellation(p,x,b,c,a,l,h,q):
    histories=[(pay(p,m/x,a,l,h,q),m) for m in (b,c)]
    ks=[round_to(v*l,q)//q for v,m in histories]
    ke=[round_to(v*h,q)//q for v,m in histories]
    return {k:s for k in range(max(ks),min(ke)+1)
            if (s:=shared(*(inverse(k,v,m,a,l,h,q) for v,m in histories)))}

def audit():
    hits=0
    for p in (F(14),F(199)):
        for b,c in [(F(100),F(102)),(F(93),F(111)),(F(103),F(104))]:
            for a in [F(1),F(3,5),F(4,5)]:
                for l,h in [(F(1),F(107,100)),(F(97,100),F(112,100))]:
                    x=F(100)
                    q=F(1)
                    ranges=cancellation(p,x,b,c,a,l,h,q)
                    endpoints={j for s in ranges.values() for j in s if j is not None and j>0}
                    probes={F(i,4) for i in range(280,560)}
                    probes.update(j+t for j in endpoints for t in [0,F(1,100000),-F(1,100000)] if j+t>0)
                    for z in probes:
                        final=[pay(pay(p,m/x,a,l,h,q),z/m,a,l,h,q) for m in (b,c)]
                        expected=[final[0]] if final[0]==final[1] else []
                        actual=[k*q for k,(left,right) in ranges.items()
                                if left<=z and (right is None or z<right)]
                        assert actual==expected
                        hits+=1
    return hits

def first_code(t,step):
    """Smallest multiple of step at least t."""
    return -((-t)//step)*step

def inverse_all(k,p,b,a,l,h,q,d=0,r=0):
    """Invert amount rounding q, post-scale factor lattice d, clipping,
    linear factor a, and pre-scale CPI growth lattice r, in that order."""
    assert min(p,b,a,l,h,q)>0 and h>=l and min(d,r)>=0
    low=(k-F(1,2))*q/p
    high=(k+F(1,2))*q/p
    if d:
        low,high=(first_code(t,d)-d/2 for t in (low,high))
    if low>=high or low>h or high<=l:return None
    def transform(t):
        ratio=1+(t-1)/a
        if r:ratio=first_code(ratio-1,r)+1-r/2
        return b*ratio
    left=0 if low<=l else max(F(0),transform(low))
    right=None if high>h else transform(high)
    return (left,right) if right is None or right>left else None

def step_amount(p,m,b,a,l,h,q,d=0,r=0):
    """Literal forward payment with input growth quantization r."""
    growth=round_to(m/b-1,r)
    rate=round_to(clamp(1+a*growth,l,h),d)
    return round_to(p*rate,q)

def all_ranges(p,x,b,c,a,l,h,q,d=0,r=0):
    histories=[(step_amount(p,m,x,a,l,h,q,d,r),m) for m in (b,c)]
    ks=[round_to(v*round_to(l,d),q)//q for v,m in histories]
    ke=[round_to(v*round_to(h,d),q)//q for v,m in histories]
    return {k:s for k in range(max(ks),min(ke)+1)
            if (s:=shared(*(inverse_all(k,v,m,a,l,h,q,d,r) for v,m in histories)))}

def audit_all():
    count=0
    for a in [F(1),F(3,5)]:
        for q in [F(1),F(1,2)]:
            for d in [0,F(1,100)]:
                for r in [0,F(1,100),F(1,10)]:
                    p,x,b,c,l,h=map(F,(99,100,102,103,1,'1.08'))
                    args=(a,l,h,q,d,r)
                    ranges=all_ranges(p,x,b,c,*args)
                    if not d and not r:assert ranges==cancellation(p,x,b,c,a,l,h,q)
                    endpoints={t for interval in ranges.values() for t in interval if t is not None and t>0}
                    test={F(j,10) for j in range(900,1201)}
                    test.update(t+h for t in endpoints for h in [0,-F(1,10**6),F(1,10**6)] if t+h>0)
                    for z in test:
                        final=[step_amount(step_amount(p,m,x,*args),z,m,*args) for m in [b,c]]
                        expected=[final[0]] if final[0]==final[1] else []
                        actual=[k*q for k,(left,right) in ranges.items()
                                if left<=z and (right is None or z<right)]
                        assert actual==expected
                        count+=1
    return count
