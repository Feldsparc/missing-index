"""Download reference CPI series using the public BLS JSON API (four queries)."""
import csv, json, urllib.request, time, sys
from pathlib import Path

AREAS = ('0000 S400 S11A S12A S12B S23A S23B S24A S24B S35A S35B S35C S35D '
         'S35E S37A S37B S48A S48B S49A S49B S49C S49D S49E S49F S49G').split()
ENDPOINT = 'https://api.bls.gov/publicAPI/v2/timeseries/data/'

def download(root):
    root.mkdir(exist_ok=True,parents=True)
    obs=[]
    for kind in ['CUUR','CUUS','CWUR','CWUS']:
        f=root/(kind+'.json')
        ids=[kind+a+'SA0' for a in AREAS]
        if not f.exists():
            req=dict(seriesid=ids,startyear='2018',endyear='2026',annualaverage=True)
            request=urllib.request.Request(ENDPOINT,data=json.dumps(req).encode(),
                                            headers={'Content-Type':'application/json'})
            with urllib.request.urlopen(request,timeout=60) as stream:
                data=stream.read()
            answer=json.loads(data)
            if answer['status']!='REQUEST_SUCCEEDED': raise ValueError(answer['message'])
            f.write_bytes(data)
            time.sleep(2)
        answer=json.loads(f.read_text())
        print(kind,answer['message'])
        for series in answer['Results']['series']:
            assert series['seriesID'] in ids
            for row in series['data']:
                v=row['value']
                if v not in ('-',''):
                    obs.append([series['seriesID'],row['year'],row['period'],v])
    with (root/'prices.csv').open('w') as stream:
        w=csv.writer(stream,lineterminator='\n')
        w.writerow(['series','year','period','value'])
        w.writerows(sorted(obs))
if __name__=='__main__': download(Path(sys.argv[1]))
