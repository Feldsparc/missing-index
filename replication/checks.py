import csv,subprocess,json,sys,urllib.parse,time,re,hashlib,html
from pathlib import Path
def check(folder):
    seen=set()
    with (folder/'cfr.csv').open('w') as out:
        w=csv.writer(out,lineterminator='\n');w.writerow(['id','title','section','from','source','url','sha256'])
        inputs=list(csv.DictReader((folder/'ecfr.csv').open()))
        for term in ['CPI-U','CPI-W']:
            p=folder/(term+'.json')
            if not p.exists():
                url='https://www.ecfr.gov/api/search/v1/results?query='+urllib.parse.quote('"'+term+'" "october"')+'&date=2025-09-30&per_page=200'
                subprocess.run(['curl','-fsSL',url,'-o',str(p)],check=True)
                time.sleep(1)
            results=json.loads(p.read_bytes())
            assert len(results['results'])==results['meta']['total_count']
            for i,r in enumerate(results['results'],1):
                h=r['hierarchy']
                inputs.append(dict(id=term+'-'+str(i),title=h['title'],section=h['section'] or h['appendix'],**{'from':r['starts_on']}))
        for row in inputs:
            title,sec=row['title'],row['section']
            if (title,sec) in seen:continue
            seen.add((title,sec))
            key=row['id']
            kind='section' if sec[0].isdigit() else 'appendix'
            url='https://www.ecfr.gov/api/versioner/v1/full/2025-09-30/title-'+title+'.xml?'+kind+'='+urllib.parse.quote(sec)
            f=folder/(key+'.xml')
            if not f.exists():
                subprocess.run(['curl','-fsSL','--compressed','--max-time','25',url,'-o',str(f)])
                time.sleep(.8)
            sha=hashlib.sha256(f.read_bytes()).hexdigest() if f.exists() else 'unavailable'
            w.writerow([key,title,sec,row['from'],kind,url,sha]);out.flush()
if __name__=='__main__':check(Path(sys.argv[1]))
