"""Verify the additional public case records offline or download them once."""
import csv,sys,hashlib,json,subprocess
from pathlib import Path
from urllib.parse import urlsplit
ROOT=Path(__file__).resolve().parent
def fetch(folder,rows):
    folder.mkdir(exist_ok=True,parents=True)
    out=[]
    for r in rows:
        case,url=r['id'],r['url']
        if 'govinfo.gov' in url and case!='certification':continue
        ext='pdf' if ('pdf' in url.lower() or 'arkcase' in url or 'Agenda' in url or 'download' in url) else 'html'
        path=folder/(case+'.'+ext)
        if not path.exists() and '--download' in sys.argv:
            subprocess.run(['curl','-sfSL','--compressed','--max-time','70',url,'-o',str(path)])
        sha='unavailable'
        if path.exists():
            b=path.read_bytes()
            if ext=='html' or b[:4]==b'%PDF':
                sha=hashlib.sha256(b).hexdigest()
        print(case,sha,flush=True)
        out.append((case,url,sha))
    with (folder/'source_ids.csv').open('w') as stream:
        w=csv.writer(stream,lineterminator='\n')
        w.writerow(['id','url','sha256'])
        w.writerows(out)
if __name__=='__main__':
    rows=[]
    for fn in ['cases.csv','additional.csv']:
        with (ROOT/fn).open() as f:rows.extend(csv.DictReader(f))
    fetch(Path(sys.argv[1]),rows)
