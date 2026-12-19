"""Download/import complete seasons, chronological backtest, and market benchmark.
Run explicitly with --download; never substitutes synthetic results for missing data.
"""
import argparse,csv,datetime as dt,json,pathlib,urllib.request,io
import numpy as np
from engine import *
P=pathlib.Path(__file__).parent
W=np.array([.3615106249754137,.3103173128922157,.3281720621323706])
def parse(path):
    with open(path,encoding='utf-8-sig',errors='replace',newline='') as f: rows=list(csv.DictReader(f))
    out=[]
    for r in rows:
        if not r.get('HomeTeam') or not r.get('AwayTeam') or not r.get('FTHG','').strip().isdigit() or not r.get('FTAG','').strip().isdigit():continue
        date=None
        for fmt in ('%d/%m/%Y','%d/%m/%y'):
            try:date=dt.datetime.strptime(r['Date'],fmt).date();break
            except ValueError:pass
        if date is None:raise ValueError('Fecha inválida')
        market=None
        for cols in [('AvgCH','AvgCD','AvgCA'),('B365CH','B365CD','B365CA'),('AvgH','AvgD','AvgA')]:
            try:
                x=1/np.array([float(r[k]) for k in cols]);assert np.isfinite(x).all() and (x>0).all();market=x/x.sum();break
            except (KeyError,ValueError,AssertionError,ZeroDivisionError):pass
        out.append((date,r['HomeTeam'],r['AwayTeam'],int(r['FTHG']),int(r['FTAG']),market))
    out.sort(key=lambda r:r[0]);names=sorted({x for r in out for x in r[1:3]});assert len(names)==20 and len(out)==380 and len({r[1:3] for r in out})==380,f'{path}: temporada no completa';idx={v:i for i,v in enumerate(names)}
    data=np.array([[(r[0]-out[0][0]).days/7,idx[r[1]],idx[r[2]],r[3],r[4]] for r in out]);return data,out,names

def evaluate(path):
    data,raw,names=parse(path);p=[];e=[];b=[];market=[];out=[];om=[];pm=[];em=[];bm=[]
    for day in sorted(set(np.floor(data[:,0]).astype(int))):
        train=data[data[:,0]<day];ix=np.flatnonzero((data[:,0]>=day)&(data[:,0]<day+1));
        if len(train)<60:continue
        models,w=ensemble(train,W,42+day);er=elo(train);base=baseline(train)
        for i in ix:
            _,h,a,g,k=data[i];h,a=int(h),int(a);o=0 if g>k else 1 if g==k else 2
            v=w@np.array([probs(matrix(x,h,a)[0]) for x in models]);ev=elo_probs(er,h,a,base);p.append(v);e.append(ev);b.append(base);out.append(o)
            if raw[i][-1] is not None:market.append(raw[i][-1]);om.append(o);pm.append(v);em.append(ev);bm.append(base)
    result={'season':path.stem,'matches':len(raw),'ensemble':metrics(p,out),'elo':metrics(e,out),'baseline':metrics(b,out),'market_same_matches':{'market':metrics(market,om),'ensemble':metrics(pm,om),'elo':metrics(em,om)} if om else None}
    return result

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--download',action='store_true');ap.add_argument('--from-year',type=int,default=2016);ap.add_argument('--to-year',type=int,default=2025);a=ap.parse_args();d=P/'history';d.mkdir(exist_ok=True)
    for y in range(a.from_year,a.to_year+1):
        file=d/f'{y}-{y+1}.csv';code=f'{y%100:02}{(y+1)%100:02}'
        if not file.exists() and a.download:
            url=f'https://www.football-data.co.uk/mmz4281/{code}/SP1.csv';data=urllib.request.urlopen(url,timeout=40).read();tmp=file.with_suffix('.tmp');tmp.write_bytes(data);parse(tmp);tmp.replace(file)
    files=sorted(d.glob('*.csv'))
    if not files:raise SystemExit('Sin temporadas completas. Añade CSV SP1 o ejecuta --download con Internet.')
    results=[evaluate(f) for f in files];report={'source':'CSV locales validados; importador Football-Data.co.uk SP1 opcional','seasons':results,'n':sum(x['ensemble']['n'] for x in results),'note':'Evaluación cronológica sin usar resultados del bloque a predecir. Los pesos fijos V2 se eligieron con datos 2026/27; no se afirma validación prospectiva de épocas anteriores. Comparador de mercado sin margen, solo evaluación, no apuestas.'};(P/'history_report.json').write_text(json.dumps(report,ensure_ascii=False));print(json.dumps(report,indent=2))
if __name__=='__main__':main()
