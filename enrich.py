"""Optional API-Football enrichment: data coverage, not an unvalidated forecast adjustment.
Fetch per-match xG, official lineups and listed injuries. No secrets in HTML.
"""
import json,os,pathlib,urllib.request,urllib.parse,datetime as dt,time
P=pathlib.Path(__file__).parent

def get(endpoint,params,key):
 req=urllib.request.Request('https://v3.football.api-sports.io/'+endpoint+'?'+urllib.parse.urlencode(params),headers={'x-apisports-key':key});x=json.load(urllib.request.urlopen(req,timeout=30));
 if x.get('errors'):raise RuntimeError(str(x['errors']))
 return x['response']
def fetch(key,season=2026,limit=20):
 games=get('fixtures',{'league':140,'season':season},key);now=dt.datetime.now(dt.timezone.utc);finished=[g for g in games if g['fixture']['status']['short']=='FT'];finished.sort(key=lambda x:x['fixture']['date'],reverse=True)
 upcoming=[g for g in games if g['fixture']['status']['short'] in ('NS','TBD')];upcoming.sort(key=lambda x:x['fixture']['date']);out=[];lastXI={};ratings={}
 for g in finished[:limit]:
  fid=g['fixture']['id'];stats=get('fixtures/statistics',{'fixture':fid},key);values={}
  for t in stats:
   for s in t['statistics']:
    if s['type'].lower().replace('_',' ')=='expected goals' and s['value'] is not None:
     try:values[t['team']['name']]=float(s['value'])
     except (ValueError,TypeError):pass
  # Confirmed historical starting elevens and provider player ratings.
  for t in get('fixtures/lineups',{'fixture':fid},key):
   name=t['team']['name'];players=[p['player']['name'] for p in t.get('startXI',[])]
   if len(players)==11 and name not in lastXI:lastXI[name]=players
  for t in get('fixtures/players',{'fixture':fid},key):
   for p in t.get('players',[]):
    for stat in p.get('statistics',[]):
     try:rate=float(stat['games']['rating']);minutes=int(stat['games']['minutes']);assert 0<=rate<=10 and minutes>0
     except (TypeError,ValueError,KeyError,AssertionError):continue
     k=(t['team']['name'],p['player']['name']);ratings.setdefault(k,[]).append((rate,minutes))
  out.append({'id':fid,'date':g['fixture']['date'],'home':g['teams']['home']['name'],'away':g['teams']['away']['name'],'xg':values})
 nextgames=[]
 for g in upcoming[:10]:
  fid=g['fixture']['id'];inj=get('injuries',{'fixture':fid},key);line=get('fixtures/lineups',{'fixture':fid},key);nextgames.append({'id':fid,'date':g['fixture']['date'],'home':g['teams']['home']['name'],'away':g['teams']['away']['name'],'injuries':[{'team':i['team']['name'],'name':i['player']['name'],'type':i['player'].get('type'),'reason':i['player'].get('reason')} for i in inj],'lineups':[{'team':t['team']['name'],'players':[p['player']['name'] for p in t.get('startXI',[])]} for t in line]})
 for g in nextgames:
  g['lastXI']=[{'team':t,'players':lastXI[t]} for t in (g['home'],g['away']) if t in lastXI]
 return {'ratings':[{'team':k[0],'player':k[1],'rating':sum(r*m for r,m in v)/sum(m for r,m in v),'matches':len(v),'minutes':sum(m for r,m in v)} for k,v in ratings.items()],'asof':now.isoformat(),'source':'API-Football','xg':out,'upcoming':nextgames,'note':'Datos informativos; sin ajuste de probabilidades hasta validar su valor predictivo. Ausencia de registros no acredita ausencia de lesiones.'}
if __name__=='__main__':
 key=os.environ.get('API_FOOTBALL_KEY');
 if not key:raise SystemExit('Falta API_FOOTBALL_KEY')
 report=fetch(key,int(os.environ.get('LALIGA_SEASON','2026')));(P/'enrichment.json').write_text(json.dumps(report,ensure_ascii=False));print('xG disponibles:',sum(len(x['xg'])==2 for x in report['xg']))
