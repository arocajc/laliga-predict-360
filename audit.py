import json,pathlib,numpy as np
from engine import *
P=pathlib.Path(__file__).parent

def audit(s):
    data=chronological(s);rows=[]
    previous=json.load(open(P/'previous_season.json')); lookup={r[0]:r for r in previous['rows']};avg=np.mean([r[2] for r in previous['rows']]);prior=np.zeros(40)
    for i,name in enumerate(s['names']):
        if name in lookup:
            r=lookup[name];prior[i]=.65*np.log(r[2]/avg);prior[20+i]=.65*np.log(r[3]/avg)
    coverage=sum(name in lookup for name in s['names']) if s.get('season',2026)==2026 else 0
    # Weights frozen from V2, no selection on evaluation rows. Same holdout has already been seen in V2.
    w=np.array([.3615106249754137,.3103173128922157,.3281720621323706]); blocks=sorted(set(np.floor(data[:,0]).astype(int)))
    for j in blocks:
        if j<13:continue
        train=data[data[:,0]<j];test=data[(data[:,0]>=j)&(data[:,0]<j+1)]
        if len(train)<60:continue
        models,weights=ensemble(train,w,42+j);b=baseline(train);r=elo(train); alt,aw=ensemble(train,w,42+j,prior=prior) if coverage>=10 else (None,None)
        for _,h,a,g,k in test:
            h,a=int(h),int(a);o=0 if g>k else 1 if g==k else 2
            p=weights@np.array([probs(matrix(x,h,a)[0]) for x in models]);rows.append((j,o,p,b,elo_probs(r,h,a,b),aw@np.array([probs(matrix(x,h,a)[0]) for x in alt]) if alt else None))
    if not rows:return None
    o=np.array([r[1] for r in rows]);p=np.array([r[2] for r in rows]);b=np.array([r[3] for r in rows]);e=np.array([r[4] for r in rows]);j=np.array([r[0] for r in rows]);
    diff=-np.log(p[np.arange(len(o)),o])+np.log(e[np.arange(len(o)),o]);rng=np.random.default_rng(2026);groups=[diff[j==k] for k in np.unique(j)]
    boot=[np.concatenate([groups[k] for k in rng.integers(len(groups),size=len(groups))]).mean() for _ in range(10000)]
    out={'ensemble':metrics(p,o),'baseline':metrics(b,o),'elo':metrics(e,o),'blocks':len(groups),'deltaLogLoss':float(diff.mean()),'deltaCI':np.quantile(boot,[.025,.975]).tolist(),'note':'Reevaluación de la misma ventana V2, no una prueba nueva independiente. Bootstrap por bloque; muy pocos bloques.'}
    if coverage>=10:out['historicalPriorCandidate']={'matchedTeams':coverage,'metrics':metrics([r[5] for r in rows],o),'note':'Candidato con prior de goles a favor/en contra de 2025/26; evaluado para selección de V3. Evaluación retrospectiva sobre la misma ventana, no independiente.'}
    return out
if __name__=='__main__':
 s=json.load(open(P/'snapshot.json'));validate_snapshot(s);a=audit(s);print(json.dumps(a,indent=2));(P/'audit_full.json').write_text(json.dumps(a,ensure_ascii=False))
