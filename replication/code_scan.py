"""Supplementary USC proximity screen, including notes and obsolete language."""
import zipfile,xml.etree.ElementTree as ET,re,csv,sys,hashlib
from pathlib import Path
URL='https://uscode.house.gov/download/releasepoints/us/pl/119/102not101/xml_uscAll@' '119-102not101.zip'
SHA='e03a4a5ed875a259e5fe759afa0b3c7be0ac9c447a3f93f84bed4fa0b0f502c4'
def scan(folder):
    f=folder/'usc.zip'
    assert hashlib.sha256(f.read_bytes()).hexdigest()==SHA
    with zipfile.ZipFile(f) as z, (folder/'statutes.csv').open('w') as out:
        w=csv.writer(out,lineterminator='\n')
        w.writerow(['source','identifier','offset','hit','gap','excerpt'])
        sections=0
        for a in z.namelist():
            if not re.fullmatch(r'usc\d\dA?\.xml',a): continue
            with z.open(a) as xml:
                for ev,elem in ET.iterparse(xml):
                    if not elem.tag.endswith('}section'): continue
                    t=' '.join(''.join(elem.itertext()).split())
                    sections+=1
                    for h in re.finditer(r'consumer price index(?:es)?\b|\bcpi(?:-[uw])?\b',t,flags=re.I):
                        x,y=h.span()
                        choices=[q.start()+max(0,x-306) for q in re.finditer(r'\boctober\b',t[max(0,x-306):y+307],flags=re.I)]
                        if not choices:continue
                        k=min(choices,key=lambda i:min(abs(x-i-7),abs(y-i)))
                        gap=min(abs(x-k-7),abs(y-k))
                        if gap>300:continue
                        left,right=min(x,k),max(y,k+7)
                        w.writerow([a,elem.attrib.get('identifier','?'),x,h[0],gap,t[max(0,left-35):right+35].rstrip()])
                    elem.clear()
    print(sections)
if __name__=='__main__':scan(Path(sys.argv[1]))
