"""Offline deterministic verification of the case register, prices and equality sets."""
import csv, hashlib, json, sys
from collections import Counter
from pathlib import Path
from decimal import Decimal as D
from fractions import Fraction as F

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import chart, clause, examples, history, law, panel, precision, remedy, resets, sets

def table(name):
    with (ROOT/(name+'.csv')).open()as stream:return list(csv.DictReader(stream))

def gap_ranges(cases):
    # Conditional readings of the original formula, not classification of its successor.
    ids = {r["id"] for r in cases}
    rows = table("baseline_status")
    codes = ("lending", "missing", "computable", "unresolved")
    assert len(rows) == len(cases) and [r["id"] for r in rows] == [c["id"] for c in cases]
    assert all(r["baseline_status"] in codes and r["reason"].strip() for r in rows)
    medicare = next(r for r in rows if r["id"] == "rebates")
    assert "final rule" in medicare["reason"] and "§428.20" in medicare["reason"]
    groups = [{r["id"] for r in rows if r["baseline_status"] == k} for k in codes]
    lending, gaps, computable, unresolved = groups
    assert set.union(*groups) == ids and sum(map(len, groups)) == len(ids) == len(cases)
    def limits(missing, known):
        assert missing.isdisjoint(known)
        low, high = len(missing), len(ids - known)
        assert high-low == len(unresolved)
        return low, high
    strict = limits(gaps | lending, computable)
    available = limits(gaps, computable | lending)
    envelope = min(strict[0], available[0]), max(strict[1], available[1])
    assert (strict, available, envelope) == ((5, 15), (2, 12), (2, 15))
    print("Calendar gaps", strict, "available-month lending", available, "envelope", envelope)

def evidence():
    for line in (ROOT/'inputs.sha256').read_text().splitlines():
        sha,name=line.split('  ')
        assert sha==hashlib.sha256((ROOT/name).read_bytes()).hexdigest(),name
    fr=table('register')
    assert [x['document']for x in fr]==[x['document_number'] for x in json.loads((ROOT/'documents.json').read_bytes())]
    assert (len(fr),sum(int(r['pilot_match'])for r in fr))==(54,33)
    screened = [x for x in fr if x["pilot_match"]=="1" or x["disposition"]=="memo"]
    types_screened = Counter(x["type"] for x in screened)
    assert len(screened)==36 and types_screened == {"Rule":18, "Notice":17, "Proposed Rule":1}
    assert Counter(x["group"] for x in screened) == {
        "OMB":22, "CRB":7, "CRA":1, "Regulation Z":1, "Regulation C":1,
        "rail":1, "CMS":2, "STB":1,
    }
    assert all(x["type"]=="Rule" for x in screened if x["group"]=="CRB")
    print("Federal documents", Counter(x["disposition"] for x in fr))
    print("Screened federal document types", types_screened)
    published={r['claim']:D(r['value']) for r in table('posted')}
    ids={r['document'] for r in fr}|{r['id'] for r in table('source_ids')}
    assert all(r['source'] in ids for r in table('posted'))
    assert [published[k]for k in ['SF 2026','SF 2027','CRB initial','CRB 2026','CRB 2027','Washington','House one district']]==[D('1.6'),D('2.3'),199,205,213,D('2.55'),130600]
    cf=table('cfr')
    assert len(cf)==82 and [r['id']for r in cf]==[r['id']for r in table('classifications')]
    assert all(t['section']==r['section']and t['title']==r['title']for t,r in zip(cf,table('ecfr')))
    assert [t['case']for t in table('decisions')]==[t['case']for t in table('predictions')]
    print('eCFR',Counter(r['disposition'] for r in table('classifications')[:61]))
    print('Statute screen',len(table('statutes')),'matches')
    cases=table('cases')
    assert len(cases)==17 and all(r['admit']=='yes'for r in cases)
    assert len(set(r['actor'] for r in cases))==15
    print('Documents',Counter(r['grade'] for r in cases),'actors',len(set(r['actor'] for r in cases)))
    status = {"Rule":"final rule", "Notice":"notice"}
    types = {x["document"]:x["type"] for x in fr}
    federal = {x["id"]:x for x in cases if "govinfo.gov" in x["url"]}
    assert set(federal) == {"cra", "z", "c", "rail", "rebates"}
    for row in federal.values():
        doc = row["locator"].split()[0]
        assert doc + ".htm" == row["url"].split("/")[-1]
        assert row["source_status"] == status[types[doc]]
    gap_ranges(cases)
    cs=table('contracts')
    a={r['hash']:r for r in reversed(cs) if r['adjust']==r['long']==r['pay']=='1'}
    selected=[a[k]for k in sorted(a)]
    assert (len(cs),len(set(r['hash']for r in cs)),len(a))==(611,521,292)
    assert [(i,r['source'],r['ordinal'])for i,r in enumerate(selected,1) if i<=20 or r['missing']=='1']==[(int(r['rank']),r['source'],r['ordinal']) for r in table('audit')]
    print('Contracts',Counter(r['source'] for r in cs),'candidates',len(a),
          {k:sum(int(r[k]) for r in selected)for k in list(cs[0])[8:]})

    return published

def weight_test(d):
    rows=panel.summarize(d)
    for fam in ('discovery','replication','components'):
        for event in [False,True]:
            cells=[r for r in rows if r['family']==fam and (r['year']==2025)==event]
            known=[r for r in cells if 'low'in r]
            print(fam,'event' if event else 'prior',len(known),'observed of',len(cells))
            print({key:sum(r[key]for r in known)for key in ['fit65','fit11','fit32','fit65wide','fit11wide']})
            print('Common weight bounds',float(max(r['low']for r in known)),float(min(r['high']for r in known)))
            print('Visible month count, fits annual and H2',Counter((r['cal'],r['year_n'],r['year_fits'],r['half_fits'])for r in known))
            if event:
                print('Delta (tenths of point)',Counter(r.get('delta')for r in cells))
                print('Tests',Counter((r['item'],r['result'])for r in cells))
    t=[r for r in rows if r['year']==2025 and r['family']=='components' and r['result'] in ('sixfive','schedule','neither')]
    print('Informative',len(t),'areas',len(set(r['area']for r in t)),Counter(r['cal']for r in t))
    print('Weight bounds',float(max(r['low']for r in t)),float(min(r['high']for r in t)))
    assert len(t)==34 and len(set(r['area']for r in t))==19 and all(r['result']=='sixfive'for r in t)
    assert Counter(r['item'] for r in t)==dict(SAF1=19,SAM=15)
    return rows

def paths(d,folder):
    rows,bands=law.paths(d)
    for row in rows:print(*row)
    v={(r[0],r[1],r[3]):tuple(r[-2:])for r in rows}
    assert v['SF','actual',1]==(1016,D('1039.368')) and v['SF','actual',0][0]==1015
    for e in [0,1]:assert v['CRB','actual',e]==(205,213)
    print('Log sensitivity and witnesses',*bands,sep='\n')
    print('Probes',remedy.audit(),remedy.audit_all())
    out=[]
    for label,tag,early,floor,changed,equal,u in sets.compare(rows):
        print(label,tag,'early',early,'floor',floor,'first changed',changed,'second equal',equal,'intervals',len(u))
        out.extend([[label,tag,early,floor,i,a,b]for i,(a,b)in enumerate(u,1)])
        if label=='SF' and tag=='left'and early:
            print('Erasure',[(float(x),float(y))for x,y in u])
    if folder:
        with (folder/'intervals.csv').open('w')as f:
            w=csv.writer(f,lineterminator='\n')
            w.writerow(['rule','other','early','floor','component','lower','upper'])
            w.writerows(out)

def main():
    if not __debug__: raise RuntimeError("Verification requires enabled assertions.")
    folder=Path(sys.argv[1]) if len(sys.argv)>1 else None
    if folder:folder.mkdir(exist_ok=True,parents=True)
    targets=evidence()
    d=panel.series(ROOT)
    rows=weight_test(d)
    if folder:
        with (folder/'panel.csv').open('w')as f:
            w=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for row in rows for k in row)),lineterminator='\n')
            w.writeheader()
            w.writerows(rows)
    paths(d,folder)
    examples.changes(d,targets)
    clause.verify()
    revised = table('sources_v2')
    original = {r['url']: r['sha256'] for r in table('source_ids')}
    assert len(set(r['id'] for r in revised)) == len(revised) == 20
    for record in revised:
        if record['sha256'] != 'web':
            assert len(bytes.fromhex(record['sha256'])) == 32
            if record['url'] in original:
                assert original[record['url']] == record['sha256']
        if record['id'].startswith('CPI '):
            _, year, month = record['id'].split()
            assert 1000*F(record['observation']) == d['U','S49B','SA0',int(year)][month]
    plot = precision.audit(d, targets, folder)
    geometry = resets.verify(d)
    for name, content in [('bands.tex', chart.bands(*plot)), ('limits.tex', chart.reset(*geometry))]:
        assert content == (ROOT/name).read_text(), name
        if folder:
            (folder/name).write_text(content)
    history.verify(d, next(r for r in revised if r['id']=='posted'), folder)
    print('PASS')

if __name__=='__main__':main()
