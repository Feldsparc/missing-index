"""Weight feasibility at reported precision, with disjoint-band and schedule checks."""
from collections import Counter,defaultdict
from fractions import Fraction as F
import csv

AREAS='S11A S12A S12B S23A S23B S24A S24B S35A S35B S35C S35D S35E S37A S37B S48A S48B S49A S49B S49C S49D S49E S49F S49G'.split()
OTHER='0100 0200 0300 0400 0110 0120 0230 0240 0350 0360 0370 0480 0490 S000 S100 S200 S300 N000 N100 N200 N300 N400'.split()
CATEGORIES=['SAF1','SAH1','SAM']

def series(root):
    data=defaultdict(dict)
    for path in ('prices.csv','reserved.csv'):
        with (root/path).open() as stream:
            for row in csv.DictReader(stream):
                s,y,p,v=[row[k] for k in ('series','year','period','value')]
                assert s[2]=='U' and s[3]=={'M':'R','S':'S'}[p[0]]
                obs=data[s[1],s[4:8],s[8:],int(y)]
                assert p not in obs
                m=1000*F(v)
                assert m.denominator==1 and m>0
                obs[p]=int(m)
    return data

def schedule(v):
    months={int(p[1:]) for p in v if p[0]=='M' and p!='M13'}
    for k,start,step in [('monthly',1,1),('odd',1,2),('even',2,2)]:
        if months==set(range(start,13,step)):return k
    return 'unknown'

def fits(a,b,t,w,margin=1):
    return abs(w*a+(1-w)*b-t)<=margin

def region(a,b,t,margin=1):
    if a==b:return (F(0),F(1)) if abs(a-t)<=margin else (F(1),F(0))
    lo,hi=sorted([F(t-b+m,a-b) for m in (-margin,margin)])
    return max(lo,F(0)),min(hi,F(1))

def round_positive(n):
    return int(n+F(1,2))

def summarize(data):
    rows=[]
    families=[('discovery','UW',AREAS,['SA0']),('replication','UW',OTHER,['SA0']),
              ('components','U',AREAS,CATEGORIES)]
    for family,pops,areas,items in families:
        for pop in pops:
            for a in areas:
                for item in items:
                    cal=schedule(data[pop,a,item,2024])
                    for y in range(2018,2026):
                        x=data[pop,a,item,y]
                        row=dict(family=family,pop=pop,area=a,item=item,year=y,cal=cal)
                        rows.append(row)
                        if 'S03' in x and 'M13' in x:assert x['S03']==x['M13']
                        if not set(('S01','S02','M13'))<=set(x):
                            row['result']='missing'
                            continue
                        u,v,t=x['S01'],x['S02'],x['M13']
                        public=[j for j in range(1,13) if 'M%02d'%j in x]
                        for key,values,total in [('year',public,t),('half',[j for j in public if j>6],v)]:
                            if values:
                                avg=F(sum(x['M%02d'%j] for j in values),len(values))
                                row[key+'_n']=len(values)
                                row[key+'_fits']=int(abs(avg-total)<=1)
                                row[key+'_mean']=avg
                        lo,hi=region(u,v,t)
                        h65,h11,h32=[fits(u,v,t,w) for w in (F(6,11),F(1,2),F(3,5))]
                        assert all(fits(u,v,t,w)==(lo<=w<=hi) for w in (F(6,11),F(1,2),F(3,5)))
                        row.update(h1=u,h2=v,annual=t,low=lo,high=hi,fit65=int(h65),
                                   fit11=int(h11),fit32=int(h32),fit65wide=int(fits(u,v,t,F(6,11),10)),
                                   fit11wide=int(fits(u,v,t,F(1,2),10)))
                        if y!=2025:
                            row['result']='historical'
                            continue
                        prior=data[pop,a,item,2024].get('M13')
                        if prior:
                            posted=round_positive(1000*F(t-prior,prior))
                            balanced=round_positive(1000*F(u+v-2*prior,2*prior))
                            row.update(posted=posted,balanced=balanced,delta=balanced-posted)
                        if cal not in ('odd','even'):
                            row['result']=cal
                            continue
                        w=F(1,2) if cal=='odd' else F(3,5)
                        hc=fits(u,v,t,w)
                        row['calendar_fit']=int(hc)
                        if abs((u-v)*(w-F(6,11)))<=2:
                            row['result']='ambiguous'
                        else:
                            assert not(h65 and hc)
                            row['result']='sixfive' if h65 else ('schedule' if hc else 'neither')
    return rows
