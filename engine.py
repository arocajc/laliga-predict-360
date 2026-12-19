"""Shared, regularized score model. No data downloads on import."""
import numpy as np
from scipy.optimize import minimize
from scipy.stats import poisson
CONFIGS=[(3,10,True),(9,20,True),(6,30,False)]

def fit(data,reg,decay,boot=None,dc=True,prior=None):
    day,h,a,g,k=np.asarray(data,float).T; h=h.astype(int);a=a.astype(int)
    w=2**(-(day.max()-day)/decay)
    if boot is not None:w=w*boot
    center=np.zeros(40) if prior is None else np.asarray(prior,float)
    def objective(x):
        l=np.exp(x[0]+x[1]+x[2+h]+x[22+a]);m=np.exp(x[0]+x[2+a]+x[22+h]);r=x[42]
        tau=np.ones(len(g)); dl=np.zeros(len(g));dm=dl.copy();dr=dl.copy()
        z=(g==0)&(k==0);tau[z]=1-l[z]*m[z]*r;dl[z]=dm[z]=-l[z]*m[z]*r;dr[z]=-l[z]*m[z]
        z=(g==0)&(k==1);tau[z]=1+l[z]*r;dl[z]=l[z]*r;dr[z]=l[z]
        z=(g==1)&(k==0);tau[z]=1+m[z]*r;dm[z]=m[z]*r;dr[z]=m[z]
        z=(g==1)&(k==1);tau[z]=1-r;dr[z]=-1
        # Same clipped likelihood as V2; derivative of clipped term is zero.
        valid=tau>1e-8; tau=np.maximum(tau,1e-8)
        vl=w*(l-g-np.where(valid,dl/tau,0));vm=w*(m-k-np.where(valid,dm/tau,0))
        grad=np.zeros(43);grad[0]=(vl+vm).sum();grad[1]=vl.sum()+20*(x[1]-.18)
        grad[2:22]=np.bincount(h,vl,minlength=20)+np.bincount(a,vm,minlength=20)+2*reg*(x[2:22]-center[:20])
        grad[22:42]=np.bincount(a,vl,minlength=20)+np.bincount(h,vm,minlength=20)+2*reg*(x[22:42]-center[20:])
        grad[42]=-(w*np.where(valid,dr/tau,0)).sum()+8*r
        val=np.sum(w*(l+m-g*np.log(l)-k*np.log(m)-np.log(tau)))+reg*np.sum((x[2:42]-center)**2)+4*r*r+10*(x[1]-.18)**2
        return val,grad
    x=np.zeros(43);x[:2]=[.15,.18]
    result=minimize(objective,x,jac=True,method='L-BFGS-B',bounds=[(-1,1),(-.2,.6)]+[(-1.6,1.6)]*40+[(-.12,.06) if dc else (0,0)],options={'maxiter':200,'ftol':1e-10})
    if not result.success: raise RuntimeError('Ajuste no convergente: '+result.message)
    return result.x

def matrix(x,h,a):
    l=np.exp(x[0]+x[1]+x[2+h]+x[22+a]);m=np.exp(x[0]+x[2+a]+x[22+h]);r=x[42];z=np.arange(16);p=np.outer(poisson.pmf(z,l),poisson.pmf(z,m));p[0,0]*=max(.001,1-l*m*r);p[0,1]*=max(.001,1+l*r);p[1,0]*=max(.001,1+m*r);p[1,1]*=1-r;p/=p.sum();return p,float(l),float(m)

def probs(p):return np.array([np.tril(p,-1).sum(),np.trace(p),np.triu(p,1).sum()])

def ensemble(train,w,seed=42,boots=8,prior=None):
    rng=np.random.default_rng(seed);models=[];weights=[]
    for i,(reg,decay,dc) in enumerate(CONFIGS):
        models.append(fit(train,reg,decay,dc=dc,prior=prior));weights.append(w[i]*(.35 if boots else 1))
        for _ in range(boots):
            models.append(fit(train,reg,decay,rng.exponential(1,len(train)),dc,prior));weights.append(w[i]*.65/boots)
    return models,np.array(weights)/sum(weights)

def elo(data):
    r=np.zeros(20)
    for _,h,a,g,k in data:
        h,a=int(h),int(a);e=1/(1+10**(-(r[h]-r[a]+55)/400));d=28*((1 if g>k else .5 if g==k else 0)-e);r[h]+=d;r[a]-=d
    return r

def baseline(train):
    return (np.array([(train[:,3]>train[:,4]).sum(),(train[:,3]==train[:,4]).sum(),(train[:,3]<train[:,4]).sum()])+1)/(len(train)+3)

def elo_probs(r,h,a,b):
    e=1/(1+10**(-(r[h]-r[a]+55)/400));d=b[1]*4*e*(1-e);return np.array([e*(1-d),d,(1-e)*(1-d)])

def metrics(p,o):
    p=np.asarray(p);o=np.asarray(o,int);return {'n':len(o),'logloss':float(-np.log(np.maximum(p[np.arange(len(o)),o],1e-12)).mean()),'brier':float(((p-np.eye(3)[o])**2).sum(1).mean()),'accuracy':float((p.argmax(1)==o).mean())}

def validate_snapshot(s):
    n=len(s['names']);assert n==20 and len(set(s['names']))==20
    allm=s['played']+s['fixtures'];pairs=[(m[1],m[2]) for m in allm];assert len(pairs)==380 and set(pairs)=={(h,a) for h in range(20) for a in range(20) if h!=a},'Calendario incompleto/duplicado'
    table=np.zeros((20,4),int)
    for j,h,a,g,k in s['played']:
        assert 1<=j<=38 and type(g)==type(k)==int and min(g,k)>=0
        table[h]+=[3*(g>k)+(g==k),1,g,k];table[a]+=[3*(k>g)+(g==k),1,k,g]
    assert np.array_equal(table,s['standings']),'Marcadores y tabla no coinciden (revisar sanciones/ajustes)'
    return table

def chronological(s):
    if 'chron' in s:return np.asarray(s['chron'],float)
    out=[]
    for j,h,a,g,k in s['played']:
        order=float(j)
        if j==1 and (h,a)==(15,11):order=2.5
        if j==6 and (h,a)==(5,15):order=3.5
        if j==6 and (h,a)==(16,6):order=8.5
        if j==23:order=14.5
        out.append([order,h,a,g,k])
    return np.array(sorted(out),float)
