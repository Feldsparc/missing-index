"""Test of the illustrative dollar clause. Month codes are YYYYMM, observations supplied as of cutoff."""
from decimal import Decimal as D, ROUND_HALF_UP, ROUND_FLOOR
def adjust(base,prior,month,available):
    initial,x=base
    key=max(k for k in available if k<=month)
    target=(initial*available[key]/x).quantize(D('.01'),rounding=ROUND_HALF_UP)
    ceiling=(prior*D('1.03')).quantize(D('.01'),rounding=ROUND_FLOOR)
    pay=min(ceiling,max(prior,target))
    if key==month and pay==target:base=pay,available[key]
    return pay,base
def verify():
    base=(D(1000),D('315.664'))
    sep={202509:D('324.800')}
    alt={202509:D('325.604')}
    p,next_base=adjust(base,base[0],202510,sep)
    v,other_base=adjust(base,base[0],202510,alt)
    assert base==next_base==other_base
    assert p==D('1028.94') and v==D('1030.00')
    for z in ['337.511','330']:
        pair=[adjust(base,a,202610,{202610:D(z)})for a in [p,v]]
        print('Clause',z,pair)
        if z=='330':assert pair[0]==pair[1] and pair[0][1]!=base
        else:
            assert [r[0]for r in pair]==[D('1059.80'),D('1060.90')]
            assert all(r[1]==base for r in pair)
            recovery=[adjust(b,a,202710,{202710:D('340')})for a,b in pair]
            assert recovery==[(D('1077.09'),(D('1077.09'),D('340')))]*2
            print('Clause after binding ceiling',recovery)
            naive=adjust((pair[0][0],D(z)),pair[0][0],202710,{202710:D('340')})
            assert naive[0]==D('1067.62')
            print('Rebasing every timely year instead',naive)
            floor=[adjust(b,a,202710,{202710:D('310')})for a,b in pair]
            assert floor==pair
            again=[adjust(b,a,202810,{202810:D('340')})for a,b in floor]
            assert again==recovery
            print('Clause after binding floor',floor,again)
    # Synthetic late publication of October 2025 and a second gap in October 2026.
    # September 2026 uses the actual published US value.
    late={**sep,202510:D('326.200'),202609:D('336.940')}
    assert adjust(next_base,p,202610,late)==(D('1059.80'),base)
    # Two synthetic consecutive omissions with an interior fallback payment.
    # A stale month, or a late 2025 value, would change the result.
    interior={**sep,202510:D('326.200'),202608:D('328'),202609:D('330')}
    assert adjust(next_base,p,202610,interior)==(D('1045.42'),base)
    assert adjust(next_base,p,202610,{k:v for k,v in interior.items() if k<202609})[0]!=D('1045.42')
