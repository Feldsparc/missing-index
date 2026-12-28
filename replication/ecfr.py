"""Fetch historical federal candidate IDs and short search excerpts."""
import csv,json,re,sys,urllib.parse,urllib.request
from pathlib import Path
URL='https://www.ecfr.gov/api/search/v1/results?query=%22consumer%20price%20index%22%20%22october%22&date=2025-09-30&per_page=100'
def extract(data,out):
    rs=json.loads(data)
    assert len(rs['results'])==rs['meta']['total_count']
    with out.open('w') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['id','title','section','from','search_excerpt'])
        for i,r in enumerate(rs['results'],1):
            h=r['hierarchy']
            w.writerow([i,h['title'],h['section'] or h['appendix'],r['starts_on'],re.sub('<[^>]*>','',r['full_text_excerpt'])])
if __name__=='__main__':
    raw=Path(sys.argv[2]).read_bytes() if len(sys.argv)>2 else urllib.request.urlopen(URL).read()
    extract(raw,Path(sys.argv[1]))
