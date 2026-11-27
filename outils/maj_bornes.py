"""Met à jour bornes.json à partir du fichier consolidé IRVE (data.gouv.fr).
Usage : python maj_bornes.py consolidation-etalab-schema-irve-statique-....csv bornes.json"""
import csv,re,json,collections,sys
csv.field_size_limit(10**9)
SRC=sys.argv[1]; OUT=sys.argv[2]
BR=[('ionity',r'ionity'),('electra',r'electra'),('tesla',r'tesla|supercharger'),('fastned',r'fastned'),('total',r'totalenergies|total energies|\btotal\b'),('allego',r'allego'),('vianeo',r'vianeo|engie'),('izivia',r'izivia|sodetrel|corri.?door'),('powerdot',r'power ?dot'),('zunder',r'zunder'),('atlante',r'atlante'),('leclerc',r'leclerc'),('lidl',r'lidl'),('freshmile',r'freshmile')]
BRK=[b for b,_ in BR]+['other']
def brand(t):
    for k,rx in BR:
        if re.search(rx,t,re.I): return BRK.index(k)
    return len(BRK)-1
def num(x):
    try: return float(str(x).replace(',','.'))
    except: return 0.0
def pw(x):
    v=num(x)
    if v>=1000: v/=1000   # valeurs saisies en W
    if v>400: v=0         # valeur aberrante
    return v
PRICE=re.compile(r'(\d+(?:[.,]\d+)?)\s*(?:€|eur|euros?)\s*(?:ttc\s*)?(?:/|par)\s*kwh',re.I)
PRICE2=re.compile(r'kwh\s*[:=]?\s*(\d+(?:[.,]\d+)?)\s*(?:€|eur)',re.I)
st={};ops=[];opi={};stats=collections.Counter()
def opidx(s):
    s=(s or '').strip()[:40]
    if s not in opi: opi[s]=len(ops);ops.append(s)
    return opi[s]
for r in csv.DictReader(open(SRC,encoding='utf-8',newline='')):
    stats['pdc']+=1
    try: lat=float(r['consolidated_latitude']);lon=float(r['consolidated_longitude'])
    except: stats['nocoord']+=1;continue
    if not (-30<lat<60 and -70<lon<60): stats['badcoord']+=1;continue
    acc=(r['condition_acces'] or '').lower()
    key=(r['id_station_itinerance'] or '').strip() or f"{lat:.4f},{lon:.4f},{r['nom_enseigne']}"
    s=st.get(key)
    if not s:
        b=brand(r['nom_enseigne'] or '')
        if b==len(BRK)-1: b=brand(r['nom_operateur'] or '')
        s=st[key]={'lat':round(lat,5),'lon':round(lon,5),'pw':0,'b':b,'op':opidx(r['nom_enseigne'] or r['nom_operateur']),'ids':set(),'f':0,'price':None,
          'name':(r['nom_station'] or '').strip()[:60],'addr':((r['adresse_station'] or '').strip()[:80]),'res':'réserv' in acc,'h':(r['horaires'] or '').strip()}
    pid=r['id_pdc_itinerance'] or r['id_pdc_local'] or str(stats['pdc'])
    s['ids'].add(pid)
    s['pw']=max(s['pw'],pw(r['puissance_nominale']))
    if r['prise_type_combo_ccs'].upper()=='TRUE': s['f']|=1
    if r['prise_type_chademo'].upper()=='TRUE': s['f']|=2
    if r['prise_type_2'].upper()=='TRUE': s['f']|=4
    if r['gratuit'].upper()=='TRUE': s['f']|=8
    if s['price'] is None:
        t=r['tarification'] or ''
        m=PRICE.search(t) or PRICE2.search(t)
        if m:
            v=num(m.group(1))
            if 0.05<=v<=1.5: s['price']=round(v,3)
out=[]
for s in st.values():
    if s['res']: stats['reserve']+=1;continue
    f=s['f']|(32 if re.fullmatch(r'24/7|24h/24.*|Mo-Su 00:00-24:00',s['h'] or '',re.I) else 0)
    out.append([s['lat'],s['lon'],round(s['pw'],1),s['b'],s['op'],len(s['ids']),f,s['price'],s['name'],s['addr']])
stats['stations']=len(out);stats['avec_prix']=sum(1 for o in out if o[7]);stats['rapides50']=sum(1 for o in out if o[2]>=50)
bc=collections.Counter(BRK[o[3]] for o in out)
import os,re as _re;_d=_re.search(r'(\d{4})(\d{2})(\d{2})',os.path.basename(SRC));json.dump({'v':(f'{_d[1]}-{_d[2]}-{_d[3]}' if _d else ''),'src':'Base nationale IRVE (data.gouv.fr)','brands':BRK,'ops':ops,'fields':['lat','lon','kw','brand','op','pdc','flags','prix','nom','adresse'],'s':out},open(OUT,'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
print(dict(stats));print(bc.most_common())
