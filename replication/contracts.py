"""Optional upstream scan of pre-shutdown archival exhibits. No network by default."""
import csv, hashlib, json, re, subprocess, sys, zipfile
from pathlib import Path

BASE='https://huggingface.co/datasets/'
FILES={
    'CUAD':('CUAD_v1.json', 'theatticusproject/cuad/resolve/a3c393f5d103fd0c516374e4fdff676c8176dcb1/CUAD_v1/', 'ed0b77d85bdf4014d7495800e8e4a70565b48ee6f8a2e5dca9cf8655dbf10eae'),
    '2023':('2023_text.zip','yonathanarbel/SEC_Exhibit_10/resolve/3b01f72e8b697d8666aeae908d20fb3b9099d013/By_Year/', '1b972d9986cc711750c52799b5f218ab8d95d8a28b8e1d71c604a522aee58ba0'),
    '2024':('2024_text.zip','yonathanarbel/SEC_Exhibit_10/resolve/3b01f72e8b697d8666aeae908d20fb3b9099d013/By_Year/', '87d8200fd55b4375b77a1edfdc1cd941595cbab257f8fd824b6a81b884b5badf')}
HIT=re.compile(rb'consumer price index(?:es)?\b|\bcpi\b')
CUES={
 'long': rb'consumer price index',
 'adjust':rb'\b(?:adjust\w*|increas\w*|escalat\w*|rais\w*|multiply|multiplying|change|changes|measur\w*)\b',
 'pay':rb'\b(?:rent\w*|salar\w*|wage\w*|base|payment\w*|payable|compensation|fee\w*|price[s]?\b(?! index)|tariff\w*|allowance\w*|costs?|pension\w*|benefits?)\b',
 'oct':rb'\boct(?:ober)?\b',
 'latest':rb'\bmost recent\w*\b|\blatest\b',
 'average':rb'\baverag\w*',
 'cap':rb'\b(?:cap|minimum|maximum|ceiling|floor|less than|more than|not exceed|no greater|not greater|at least)\b',
 'succession':rb'\b(?:discontinu\w*|successor|substitut\w*|ceased?|ceases|no longer|replac\w*|revis\w*|rebased)\b',
 'missing':rb'\b(?:not (?:be |been )?(?:publish\w*|available|availabl\w*|issu\w*|report\w*)|unavailable|fail\w* to publish|delay\w*|missing|not yet|does not publish)\b',
}
PATS={k:re.compile(p) for k,p in CUES.items()}

def members(tag,path):
    if tag=='CUAD':
        for i,entry in enumerate(json.loads(path.read_bytes())['data']):
            assert len(entry['paragraphs'])==1
            yield i,entry['paragraphs'][0]['context'].encode()
    else:
        with zipfile.ZipFile(path) as z:
            for i,m in enumerate(z.infolist()):
                yield i,z.read(m)

def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1<<20),b''):h.update(block)
    return h.hexdigest()

def scan(root,download=False,snippets=False):
    with (root/'contracts.csv').open('w') as out:
        w=csv.writer(out,lineterminator='\n')
        w.writerow(['source','ordinal','hash','mentions','offset',*CUES])
        for tag,(name,path,sha) in FILES.items():
            f=root/name
            if not f.exists() and download:
                subprocess.run(['curl','-fsSL',BASE+path+name,'-o',str(f)],check=True)
            if digest(f)!=sha:raise ValueError(f'Archive changed: {name}')
            n=0
            for i,b in members(tag,f):
                low=b.lower()
                if b'consumer' not in low and b'cpi' not in low:continue
                low=b' '.join(low.split())
                hits=list(HIT.finditer(low))
                if not hits:continue
                wins=[low[max(0,x.start()-500):x.end()+500] for x in hits]
                scores=[[bool(p.search(t)) for p in PATS.values()] for t in wins]
                selected=max(range(len(wins)),key=lambda j:(all(scores[j][:3]),scores[j][0],sum(scores[j][1:3])))
                if snippets:
                    (root/'inspect').mkdir(exist_ok=True)
                    (root/'inspect'/f'{tag}-{i}').write_bytes(b'\n'.join(wins))
                w.writerow([tag,i,hashlib.sha256(low).hexdigest(),len(hits),hits[selected].start(),*map(int,scores[selected])])
                n+=1
            print(tag, i+1,'members,',n,'mentions or long forms',flush=True)
if __name__=='__main__':
    scan(Path(sys.argv[1]),'--download' in sys.argv,'--snippets' in sys.argv)
