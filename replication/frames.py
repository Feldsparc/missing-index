import re,json,csv
from pathlib import Path
docs=json.load(open('raw/documents.json'))
anchor={
'00042':('F','CRA','11 months of available CPI-W data','Current year uses available observations'),
'00085':('F','Regulation Z','Bureau excluded October 2025','Current year uses available observations'),
'00087':('F','Regulation C','Bureau excluded October 2025','Current year uses available observations'),
'00535':('prior','STB','CPI-U for November 2025','Initially substitutes both Novembers before government guidance'),
'15847':('F','rail','November 2025 data were used for this adjustment','Choose November against fixed base'),
'14327':('proposal','CMS','CMS would use November 2025','Proposes following month for gap'),
'22743':('F','CMS','CMS would use November 2025','First available month in prescribed direction'),
}
skip={'19865':'small business lending proposal','20907':'hospital rates and comments','21767':'Medicare payment update','23853':'worker selection','02769':'insurance filing proposal','02965':'deflation to 2024','05959':'capital threshold proposal','08494':'small business lending rule','10050':'insurance filing rule','10082':'immigration fee','11854':'trading indices','15562':'medical care comment','15833':'hospital prices and comments','16313':'deflation to 2024','19860':'index versions','20016':'immigration fees','20247':'economic variables','21420':'September index'}
gap=re.compile(r'(did not|not|unable to|could not|un)\s?[^.]{0,60}(publish|release|report|produc|calculat|availab|collect)|lapse in|shutdown|lack of',re.I)
with open('register.csv','w')as f:
 w=csv.writer(f,lineterminator='\n')
 w.writerow(['document','date','actor','type','pilot_match','disposition','group','anchor','reason'])
 for d in docs:
    num=d['document_number'];k=num[-5:]
    t=Path('raw/'+num+'.txt').read_text()
    s=[x for x in re.split(r'(?<=[.;])\s+(?=[A-Z\\`])',t) if 'October 2025' in x and re.search(r'CPI|Index|BLS|Labor Statistics|survey data|October 2025 data',x) and gap.search(x)]
    a=re.search('AGENC(?:Y|IES): (.+?)(?: ACTION:| SUMMARY:| ----)',t)
    actor={'05959':'OCC and others','10456':'DOL agencies','15833':'CMS and ONC'}.get(k,a[1] if a else '')
    if 3 in d['hits'] or k=='10869':
        cat='memo'
        m='April 17, 2026'
        g='OMB'
        r='No adjustment after central cancellation' if k!='08747' else 'Reverses prior November substitution after cancellation'
    elif k in ['21579','21694','21695','06055','24051','24125','24792']:
        cat='selector'
        m='324.800'
        g='CRB'
        r=('September 2025 latest then carried as comparator' if k in ['24051','24125','24792'] else 'September 2025 latest at cutoff')
    elif k in anchor:cat,g,m,r=anchor[k]
    else:
        cat='outside';g=skip[k];r='No documented October remedy identified'
        m=re.search(r'consumer price index|CPI-\s*[UW]',t,re.I)[0]
    assert m in t,(k,m)
    if (cat!='outside')!=bool(s) or len(actor)>118 or not actor:print(k,cat,bool(s),actor[:140])
    w.writerow([num,d['publication_date'],actor,d['type'],int(bool(s)),cat,g,m,r])
