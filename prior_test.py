import json,numpy as np
from history import parse,P,W
from engine import *
rows=[('Real Madrid',87,26),('Barcelona',79,44),('Girona',85,46),('Atlético',70,43),('Athletic',61,37),('Real Sociedad',51,39),('Betis',48,45),('Villarreal',65,65),('Valencia',40,45),('Alavés',36,46),('Osasuna',45,56),('Getafe',42,54),('Celta',46,57),('Sevilla',48,54),('Mallorca',33,44),('Las Palmas',33,47),('Rayo',29,48),('Cádiz',26,55),('Almería',43,75),('Granada',38,79)]
lookup={n:(g,a) for n,g,a in rows};report=[]
for file in sorted((P/'history').glob('*.csv')):
 d,raw,names=parse(file);avg=np.mean([v[0] for v in lookup.values()]);prior=np.zeros(40)
 for i,n in enumerate(names):
  if n in lookup:prior[i]=.65*np.log(lookup[n][0]/avg);prior[i+20]=.65*np.log(lookup[n][1]/avg)
 p=[];o=[]
 for day in sorted(set(np.floor(d[:,0]).astype(int))):
  tr=d[d[:,0]<day];te=d[(d[:,0]>=day)&(d[:,0]<day+1)]
  if len(tr)<60:continue
  m,w=ensemble(tr,W,42+day,prior=prior)
  for _,h,a,g,k in te:
   p.append(w@np.array([probs(matrix(x,int(h),int(a))[0]) for x in m]));o.append(0 if g>k else 1 if g==k else 2)
 report.append({'season':file.stem,'matched':sum(n in lookup for n in names),'candidate':metrics(p,o)});print(report[-1],flush=True)
 lookup={n:(0,0) for n in names}
 for _,h,a,g,k,_ in raw:
  x,y=lookup[h];lookup[h]=(x+g,y+k);x,y=lookup[a];lookup[a]=(x+k,y+g)
(P/'prior_report.json').write_text(json.dumps(report,ensure_ascii=False))
