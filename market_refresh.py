"""Optional credentialed source, frozen pre-match model and market comparisons."""
import os,json,pathlib,datetime as dt,urllib.request,urllib.parse,math
from market_audit import canonical
P=pathlib.Path(__file__).parent

def parse(v):return dt.datetime.fromisoformat(v.replace('Z','+00:00'))
def capture(events,s,d,now,rows):
 if s.get('season',2026)!=2026:raise ValueError('Review new season before recording market')
 seen={(canonical(r['home']),canonical(r['away'])) for r in rows}
 fx={(canonical(s['names'][f['h']]),canonical(s['names'][f['a']])):f for f in d['fixtures']}
 for e in events:
  pair=(canonical(e['home_team']),canonical(e['away_team']));f=fx.get(pair)
  if f is None or pair in seen:continue
  kickoff=parse(e['commence_time']); official=s.get('matchDates',{}).get(f"{f['h']}-{f['a']}")
  if not official or abs((parse(official)-kickoff).total_seconds())>3600 or now>=min(kickoff,parse(official)):continue
  probs=[]; providers=[]
  for b in e.get('bookmakers',[]):
   for m in b.get('markets',[]):
    if m.get('key')!='h2h' or not m.get('last_update'):continue
    stamp=parse(m['last_update']);
    if not stamp<=now<min(kickoff,parse(official)) or (now-stamp).total_seconds()>3600:continue
    q={canonical(o['name']):o['price'] for o in m.get('outcomes',[])}
    if set(q)!={pair[0],pair[1],'draw'}:continue
    odds=[q[pair[0]],q['draw'],q[pair[1]]]
    if not all(math.isfinite(x) and x>1 for x in odds):continue
    w=[1/x for x in odds];probs.append([x/sum(w) for x in w]);providers.append(b.get('key','unknown'));break
  if len(set(providers))<2:continue
  rows.append(dict(home=s['names'][f['h']],away=s['names'][f['a']],round=f['j'],kickoff=official,marketDate=now.date().isoformat(),captured=now.isoformat(),modelVersion=d['version'],model=f['p'],market=[sum(p[i] for p in probs)/len(probs) for i in range(3)],providers=providers,source='https://the-odds-api.com/',note='Primera captura válida del encuentro; al menos dos operadores.'));seen.add(pair)
 return rows
if __name__=='__main__':
 key=os.environ.get('ODDS_API_KEY')
 if not key:raise SystemExit('Falta ODDS_API_KEY')
 params=urllib.parse.urlencode(dict(apiKey=key,regions='eu',markets='h2h',oddsFormat='decimal'))
 try:
  with urllib.request.urlopen('https://api.the-odds-api.com/v4/sports/soccer_spain_la_liga/odds/?'+params,timeout=30) as f:events=json.load(f)
 except Exception:raise SystemExit('Proveedor de mercado no disponible; no se modifica archivo.') from None
 p=P/'public_reference.json';r=json.loads(p.read_text());before=len(r['market']);r['market']=capture(events,json.load(open(P/'snapshot.json')),json.load(open(P/'data.json')),dt.datetime.now(dt.timezone.utc),r['market']);tmp=P/'market.tmp';tmp.write_text(json.dumps(r,ensure_ascii=False));tmp.replace(p);print('Nuevas capturas:',len(r['market'])-before)
