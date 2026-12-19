"""Evaluate frozen pre-match forecasts on the same completed matches. Never overwrite the forecast with post-match information."""
import json, pathlib, math, unicodedata, re
P=pathlib.Path(__file__).parent

def canonical(n):
 n=''.join(c for c in unicodedata.normalize('NFKD',n.lower()) if not unicodedata.combining(c));n=re.sub(r'[^a-z0-9]+',' ',n).strip()
 aliases={'fc barcelona':'barcelona','real madrid cf':'real madrid','atletico madrid':'atletico','club atletico de madrid':'atletico','atleti':'atletico','real betis':'betis','real betis balompie':'betis','sevilla fc':'sevilla','real sociedad de futbol':'real sociedad','athletic club':'athletic','athletic bilbao':'athletic','villarreal cf':'villarreal','deportivo alaves':'alaves','racing santander':'racing','real racing club de santander':'racing','racing de santander':'racing','deportivo la coruna':'deportivo','deportivo de la coruna':'deportivo','rc deportivo':'deportivo','rc deportivo de la coruna':'deportivo','ca osasuna':'osasuna','rcd espanyol':'espanyol','espanyol de barcelona':'espanyol','rayo vallecano':'rayo','valencia cf':'valencia','rc celta de vigo':'celta','celta vigo':'celta','levante ud':'levante','getafe cf':'getafe','elche cf':'elche','malaga cf':'malaga'}
 return aliases.get(n,n)
def evaluate(s,rows):
 scores={(canonical(s['names'][h]),canonical(s['names'][a])):0 if g>k else 1 if g==k else 2 for j,h,a,g,k in s['played']}
 stats={k:[] for k in ('model','market')};results=[];seen=set()
 for r in rows:
  pair=(canonical(r['home']),canonical(r['away']))
  if pair in seen:continue
  seen.add(pair)
  if pair not in scores:continue
  y=scores[pair]
  for k in stats:
   p=r[k];assert len(p)==3 and all(0<=x<=1 for x in p) and abs(sum(p)-1)<1e-7
   stats[k].append((-math.log(max(p[y],1e-12)),sum((x-(i==y))**2 for i,x in enumerate(p)),int(max(range(3),key=lambda i:p[i])==y)))
  results.append({'home':r['home'],'away':r['away'],'result':y})
 return {'n':len(results),'results':results,**{k:{m:sum(r[i] for r in v)/len(v) if v else None for i,m in enumerate(('logloss','brier','accuracy'))} for k,v in stats.items()}}
