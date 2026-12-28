"""Exploratory discovery using the public Federal Register API and GovInfo."""
from html import unescape
from pathlib import Path
import hashlib, json, re, time, urllib.parse, urllib.request, sys
ROOT=Path(sys.argv[1])
BASE="https://www.federalregister.gov/api/v1/documents.json?"
GOV="https://www.govinfo.gov/content/pkg/FR-{publication_date}/html/{document_number}.htm"
TERMS=['"October 2025" "'+s+'"' for s in ['CPI-U','Consumer Price Index','CPI-W']]+['"M-26-11"']
def get(url,name):
    p=ROOT / name
    if p.exists(): return p.read_bytes()
    req=urllib.request.Request(url,headers={'User-Agent':'Public-record-research/1.0'})
    for j in range(3):
        try:
            with urllib.request.urlopen(req,timeout=45) as f: raw=f.read()
            if not raw or (name.endswith('.htm') and b'Federal Register' not in raw):raise ValueError(len(raw))
            p.write_bytes(raw)
            return raw
        except Exception as exc:
            print(name,exc,flush=True)
            if j==2: return b''
            time.sleep(2+j)
def query():
    d={}
    for i,term in enumerate(TERMS):
        page=1
        while True:
            pairs=[('conditions[term]',term),('conditions[publication_date][gte]','2025-11-13'),
                   ('conditions[publication_date][lte]','2026-12-27'),('per_page','100'),('page',page)]
            pairs+=[('fields[]',s) for s in ['document_number','title','publication_date','type']]
            rs=json.loads(get(BASE+urllib.parse.urlencode(pairs),f'query{i}-{page}.json'))
            print(term,rs['count'],flush=True)
            for r in rs['results']:
                row=d.setdefault(r['document_number'],dict(r,hits=[]))
                row['hits'].append(i)
            if page>=rs['total_pages']:break
            page+=1
    return sorted(d.values(),key=lambda r:(r['publication_date'],r['document_number']))
def flatten(b):
    return re.sub(r'\s+',' ',unescape(re.sub(r'<[^>]+>', ' ',b.decode('utf8','replace'))))
if __name__=='__main__':
    ROOT.mkdir(parents=True,exist_ok=True)
    rows=query()
    print(len(rows),"distinct documents",flush=True)
    for r in rows:
        num=r["document_number"]
        url=GOV.format(**r)
        b=get(url,num+'.htm')
        r['sha256']=hashlib.sha256(b).hexdigest() if b else ''
        t=flatten(b)
        (ROOT/(num+'.txt')).write_text(t)
        print(num,len(b),r['title'][:66],flush=True)
    (ROOT/'documents.json').write_text(json.dumps(rows,indent=2)+'\n')
