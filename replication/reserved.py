"""Fixed BLS holdout collection. Ten anonymous public API queries."""
import csv, json, sys, time, urllib.request
from pathlib import Path

AREAS='S11A S12A S12B S23A S23B S24A S24B S35A S35B S35C S35D S35E S37A S37B S48A S48B S49A S49B S49C S49D S49E S49F S49G'.split()
OTHER='0100 0200 0300 0400 0110 0120 0230 0240 0350 0360 0370 0480 0490 S000 S100 S200 S300 N000 N100 N200 N300 N400'.split()
CATEGORIES=['SAF1','SAH1','SAM']
ENDPOINT='https://api.bls.gov/publicAPI/v2/timeseries/data/'

def batches():
    for family in ('CU','CW'):
        for kind in ('UR','US'):
            yield family+kind+'rest',[family+kind+a+'SA0' for a in OTHER]
    for item in CATEGORIES:
        for kind in ('CUUR','CUUS'):
            yield kind+item,[kind+a+item for a in AREAS]

def download(root):
    root.mkdir(exist_ok=True,parents=True)
    obs=[]
    for label,ids in batches():
        f=root/(label+'.json')
        if not f.exists():
            req=dict(seriesid=ids,startyear='2018',endyear='2025',annualaverage=True)
            request=urllib.request.Request(ENDPOINT,data=json.dumps(req).encode(),
                                          headers={'Content-Type':'application/json'})
            with urllib.request.urlopen(request,timeout=60) as stream:
                data=stream.read()
            answer=json.loads(data)
            if answer['status']!='REQUEST_SUCCEEDED': raise ValueError(answer['message'])
            f.write_bytes(data)
            time.sleep(2)
        answer=json.loads(f.read_text())
        print(label,answer['message'],flush=True)
        for series in answer['Results']['series']:
            assert series['seriesID'] in ids
            for row in series['data']:
                v=row['value']
                if v not in ('-',''):
                    obs.append([series['seriesID'],row['year'],row['period'],v])
    with (root/'reserved.csv').open('w') as stream:
        w=csv.writer(stream,lineterminator='\n')
        w.writerow(['series','year','period','value'])
        w.writerows(sorted(obs))

if __name__=='__main__': download(Path(sys.argv[1]))
