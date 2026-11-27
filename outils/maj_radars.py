"""Met à jour radars.json à partir du fichier data.gouv « Liste des radars fixes en France » (CSV ; séparateur ;).
Usage : python maj_radars.py chemin/vers/radars.csv radars.json"""
import csv,json,sys
rows=list(csv.reader(open(sys.argv[1],encoding='cp1252'),delimiter=';'))[1:]
T={'ETF':0,'ETD':1,'ETT':2,'ETFR':3,'ETPN':4,'ETVM':5,'ETU':6}
out=[[round(float(r[4]),5),round(float(r[5]),5),int(r[3]) if r[3].strip().isdigit() else 0,T.get(r[1].strip(),0)] for r in rows if r[4].strip() and r[5].strip()]
json.dump({'v':sys.argv[3] if len(sys.argv)>3 else '','src':'Liste des radars fixes en France (data.gouv.fr)','types':list(T),'r':out},open(sys.argv[2],'w'),separators=(',',':'))
print(len(out),'points')
