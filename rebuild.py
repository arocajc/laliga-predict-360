import json,os,pathlib,numpy as np
from engine import *
from audit import audit as full_audit
P=pathlib.Path(__file__).parent
snapshot=json.load(open(P/'snapshot.json'));off=validate_snapshot(snapshot);names=snapshot['names'];played=snapshot['played'];fixtures=snapshot['fixtures'];chron=chronological(snapshot);configs=CONFIGS
old=json.load(open(P/'data.json'));audit=old['audit'];w=np.array([.3615106249754137,.3103173128922157,.3281720621323706]);audit['full']=full_audit(snapshot)
prev=json.load(open(P/'previous_season.json')); lookup={r[0]:r for r in prev['rows']};avg=np.mean([r[2] for r in prev['rows']]);prior=np.zeros(40);matched=0
for i,name in enumerate(names):
 if name in lookup and snapshot.get('season',2026)==2026:
  r=lookup[name];prior[i]=.65*np.log(r[2]/avg);prior[i+20]=.65*np.log(r[3]/avg);matched+=1
assert len(chron)>=60,'Modelo requiere al menos 60 partidos para este procedimiento; se conserva última publicación'
bootrng=np.random.default_rng(42);models=[];weights=[]
for i,(reg,decay,dc) in enumerate(configs):
 models.append(fit(chron,reg,decay,dc=dc,prior=prior));weights.append(w[i]*.35)
 for _ in range(8):
  models.append(fit(chron,reg,decay,bootrng.exponential(1,len(chron)),dc,prior));weights.append(w[i]*.65/8)
weights=np.array(weights);weights/=weights.sum();models=np.array(models);K=len(models);fixtures.sort();fm=[];cdfs=np.zeros((K,len(fixtures),256));rates=np.zeros((K,len(fixtures),2))
for i,(j,h,a) in enumerate(fixtures):
 mats=[]
 for b,x in enumerate(models):
  p,l,m=matrix(x,h,a);mats.append(p);rates[b,i]=[l,m];cdfs[b,i]=np.cumsum(p.ravel());cdfs[b,i,-1]=1
 p=np.tensordot(weights,np.array(mats),axes=1);cdf=np.cumsum(p.ravel());cdf[-1]=1;fm.append({'j':j,'h':h,'a':a,'l':float(weights@rates[:,i,0]),'m':float(weights@rates[:,i,1]),'p':probs(p).tolist(),'cdf':cdf.tolist(),'score':list(map(int,np.unravel_index(p.argmax(),p.shape))),'spread':np.quantile([probs(p) for p in mats],[.1,.9],axis=0).tolist()})
print('FITS',K,flush=True)
N=int(os.environ.get('SIMULATIONS','250000'));rng=np.random.default_rng(20261219);rankhist=np.zeros((20,20),int);safecurve=np.zeros((20,39),int);ptsall=[];cutall=[];by_model=np.zeros((K,20,3),int);by_n=np.zeros(K,int);safepts=np.zeros((20,115),int);allpts=np.zeros_like(safepts)
for start in range(0,N,5000):
 n=min(5000,N-start);which=rng.choice(K,n,p=weights);pts=np.broadcast_to(off[:,0],(n,20)).copy();gf=np.broadcast_to(off[:,2],(n,20)).copy();ga=np.broadcast_to(off[:,3],(n,20)).copy();hp=np.zeros((n,20,20),np.int8);hd=np.zeros_like(hp);rem=38-off[:,1].copy();first=np.full((n,20),39,dtype=np.int8); current_j=max(0,min(38,min([f[0] for f in fixtures],default=39)-1)); nowmax=pts+3*rem; first[pts>np.partition(nowmax,2,axis=1)[:,2,None]]=current_j
 for j,h,a,g,k in played:
  hp[:,h,a]+=3 if g>k else int(g==k);hp[:,a,h]+=3 if k>g else int(g==k);hd[:,h,a]+=g-k;hd[:,a,h]+=k-g
 for i,f in enumerate(fm):
  h,a,j=f['h'],f['a'],f['j'];u=rng.random(n);z=np.empty(n,int)
  for b in np.unique(which):
   mask=which==b;z[mask]=np.searchsorted(cdfs[b,i],u[mask])
  g=z//16;k=z%16;ph=3*(g>k)+(g==k);pa=3*(g<k)+(g==k);pts[:,h]+=ph;pts[:,a]+=pa;gf[:,h]+=g;gf[:,a]+=k;ga[:,h]+=k;ga[:,a]+=g;hp[:,h,a]+=ph;hp[:,a,h]+=pa;hd[:,h,a]+=g-k;hd[:,a,h]+=k-g;rem[h]-=1;rem[a]-=1
  if i==len(fm)-1 or fm[i+1]['j']!=j:
   maxp=pts+3*rem;threshold=np.partition(maxp,2,axis=1)[:,2];safe=pts>threshold[:,None];first[(first==39)&safe]=j
 equal=pts[:,:,None]==pts[:,None,:];mini=(hp*equal).sum(2);diff=(hd*equal).sum(2);order=np.lexsort((rng.random((n,20)),gf,gf-ga,diff,mini,pts),axis=1);ranks=np.argsort(order[:,::-1],axis=1);first[(first==39)&(ranks<17)]=38
 for t in range(20):
  rankhist[t]+=np.bincount(ranks[:,t],minlength=20);allpts[t]+=np.bincount(pts[:,t],minlength=115);safepts[t]+=np.bincount(pts[ranks[:,t]<17,t],minlength=115);safecurve[t]+=np.bincount(first[:,t],minlength=40)[:39]
 for b in np.unique(which):
  mask=which==b;by_n[b]+=mask.sum();rr=ranks[mask];by_model[b,:,0]+=(rr==0).sum(0);by_model[b,:,1]+=(rr<4).sum(0);by_model[b,:,2]+=(rr>=17).sum(0)
 ptsall.append(pts);cutall.append(np.take_along_axis(pts,order[:,2:3],axis=1)[:,0]+1)
 if start%50000==0:print('sim',start,flush=True)
ptsall=np.concatenate(ptsall);cutall=np.concatenate(cutall);prob=rankhist/N;curves=np.cumsum(safecurve,axis=1)/N
teams=[]
for i,name in enumerate(names):
 p=prob[i];q=np.quantile(ptsall[:,i],[.1,.5,.9]);first=np.flatnonzero(curves[i]>=.5);cond=np.flatnonzero(curves[i]>=.5*(1-p[17:].sum()));home=[m for m in played if m[1]==i];away=[m for m in played if m[2]==i]
 def venue(ms,k):
  g=sum(m[3+k] for m in ms);a=sum(m[4-k] for m in ms);return [len(ms),sum(3 if m[3+k]>m[4-k] else int(m[3+k]==m[4-k]) for m in ms),g,a]
 teams.append({'name':name,'sensitivity':np.quantile(by_model[:,i,:]/by_n[:,None],[.1,.9],axis=0).tolist(),'pts':int(off[i,0]),'pj':int(off[i,1]),'gf':int(off[i,2]),'ga':int(off[i,3]),'mean':float(ptsall[:,i].mean()),'q':q.tolist(),'rank':p.tolist(),'curve':curves[i].tolist(),'safeJ':int(first[0]) if len(first) else None,'safeJconditional':int(cond[0]) if len(cond) and p[17:].sum()<1 else None,'home':venue(home,0),'away':venue(away,1),'conditional':[[k,float(safepts[i,k]/allpts[i,k]),int(allpts[i,k])] for k in range(25,65) if allpts[i,k]>=100]})
previous={t['name']:t for t in old.get('teams',[])}
for t in teams:
 oldt=previous.get(t['name'],t);t['previousRisk']=sum(oldt['rank'][17:]);t['previousTitle']=oldt['rank'][0]
print([(t['name'],round(t['mean'],1),round(t['rank'][0]*100,1),round(sum(t['rank'][17:])*100,1),t['safeJ']) for t in teams]);print('cut',np.quantile(cutall,[.1,.5,.9]))
obj={'asof':snapshot['asof'],'n':N,'teams':teams,'fixtures':fm,'played':played,'audit':audit,'modelWeights':weights.tolist(),'modelRates':rates.round(7).tolist(),'modelRho':models[:,42].tolist(),'cut':np.quantile(cutall,[.1,.5,.9]).tolist(),'version':'3.0','priorMatched':matched,'modelCount':K,'season':snapshot.get('season',2026),'source':snapshot['source'],'sources':[snapshot['source']]}
assert np.allclose(prob.sum(0),1) and np.allclose(prob.sum(1),1) and np.allclose(curves[:,-1],1-prob[:,17:].sum(1))
(P/'data.json').write_text(json.dumps(obj,separators=(',',':'),ensure_ascii=False))
