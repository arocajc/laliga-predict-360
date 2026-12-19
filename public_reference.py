"""Dated, independent public reference snapshots. No adjustment of production forecasts."""
import json,pathlib,math,datetime as dt
P=pathlib.Path(__file__).parent
s=json.load(open(P/'snapshot.json')); d=json.load(open(P/'data.json'))
# Data explicitly observed before kick-off; source gives the date but not hour of the quoted odds.
rows=[('Sevilla','Racing',[1.55,4.50,5.25],[1.50,4.40,5.00],'2026-12-19T14:00:00+01:00'),('Valencia','Espanyol',[2.20,3.30,3.40],[2.15,3.25,3.30],'2026-12-19T16:15:00+01:00'),('Osasuna','Villarreal',[3.20,3.50,2.20],[3.00,3.40,2.25],'2026-12-19T18:30:00+01:00'),('Barcelona','Real Sociedad',[1.12,11,13],[1.12,9,15],'2026-12-19T21:00:00+01:00'),('Rayo','Málaga',[1.57,4.10,5.75],[1.60,4,5],'2026-12-20T14:00:00+01:00'),('Celta','Atlético',[4.10,3.60,1.85],[3.90,3.40,1.91],'2026-12-20T16:15:00+01:00'),('Alavés','Elche',[1.80,3.70,4.50],[1.75,3.60,4.40],'2026-12-20T18:30:00+01:00'),('Getafe','Levante',[2.40,3.20,3.20],[2.30,3.10,3.00],'2026-12-20T18:30:00+01:00'),('Deportivo','Real Madrid',[11,7,1.22],[10,6,1.25],'2026-12-20T21:00:00+01:00'),('Athletic','Betis',[1.91,3.80,3.70],[1.95,3.50,3.50],'2026-12-21T21:00:00+01:00')]
def norm(q):
 assert len(q)==3 and all(math.isfinite(x) and x>1 for x in q)
 p=[1/x for x in q];return [x/sum(p) for x in p]
market=[]
for home,away,q1,q2,kickoff in rows:
 h,a=map(s['names'].index,(home,away));f=next(f for f in d['fixtures'] if f['h']==h and f['a']==a)
 p1,p2=norm(q1),norm(q2);p=[(x+y)/2 for x,y in zip(p1,p2)];assert abs(sum(p)-1)<1e-10
 market.append(dict(home=home,away=away,round=f['j'],kickoff=kickoff,marketDate='2026-12-18',captured=s['timestamp'],modelVersion=d['version'],model=f['p'],market=p,providers=['Bet365','William Hill'],source='https://casasdeapuestaslaliga.com/',note='Fuente secundaria. Hora exacta de cotización no publicada. Comparación exploratoria; no cuotas de cierre.'))
# Team, games, points, expected points, goals for, against, xG, xGA
xg=[('Barcelona',17,48,40.9,68,18,56.2,17.9),('Real Madrid',17,40,37.2,44,14,41.8,16.2),('Athletic',16,24,29.2,26,17,27,17.5),('Atlético',17,35,28.7,37,22,30.3,20.5),('Villarreal',16,24,27.9,26,20,29.4,19.1),('Alavés',16,21,23,25,24,23.9,22.2),('Sevilla',16,26,22.5,28,23,19.1,19.1),('Real Sociedad',17,25,21.9,28,34,25.2,29.1),('Betis',16,31,21.1,28,23,26.2,28.9),('Rayo',16,18,20.9,18,30,22.3,24.9),('Osasuna',16,19,20.6,16,29,21.4,25.1),('Espanyol',16,18,20.3,17,17,17.8,21),('Celta',16,14,19.3,14,19,18.6,24.3),('Racing',16,21,19.1,25,36,25.4,35.7),('Elche',16,12,18.9,17,26,17.7,25.5),('Valencia',16,17,18.7,15,23,16,22.1),('Deportivo',16,19,18.2,20,24,17.4,23.2),('Levante',16,13,16.8,22,30,19.8,31.4),('Getafe',16,13,13,8,26,11.5,26.8),('Málaga',16,5,12.9,13,40,15.7,32.1)]
for name,pj,pts,xpts,gf,ga,xgf,xga in xg:
 assert s['standings'][s['names'].index(name)]==[pts,pj,gf,ga],name
assert sum(r[1] for r in xg)==324
(P/'public_reference.json').write_text(json.dumps({'market':market,'xg':{'asof':'2026-12-19T04:05:00Z','source':'https://predictstats.com/en/stats/la-liga/xg','coverage':162,'rows':xg}},ensure_ascii=False,indent=2))
print('10 comparisons; 20 xG rows verified against score aggregates')
