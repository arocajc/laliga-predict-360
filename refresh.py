"""Fetch validated live snapshot. API credentials are server-side only."""
import json,os,datetime as dt,pathlib,urllib.request,unicodedata,time,urllib.error
from engine import validate_snapshot

def fetch_with_retry(token, season):
    for attempt, delay in enumerate((0, 300, 900, 1800), 1):
        if delay: time.sleep(delay)
        try:
            return fetch(token, season)
        except (AssertionError, ValueError, urllib.error.URLError, TimeoutError) as exc:
            print(f'Intento {attempt}/4: {exc}', flush=True)
            if attempt == 4: raise

P=pathlib.Path(__file__).parent

def get(path,token):
    req=urllib.request.Request('https://api.football-data.org/v4/'+path,headers={'X-Auth-Token':token});return json.load(urllib.request.urlopen(req,timeout=30))
def secondary_check(matches, season):
    # Diagnostic only: incomplete community data must never override official validation.
    url=f'https://raw.githubusercontent.com/openfootball/football.json/master/{season}-{str(season+1)[-2:]}/es.1.json'
    def norm(name):
        return ''.join(c for c in unicodedata.normalize('NFKD',name.casefold()) if c.isalnum() and not unicodedata.combining(c))
    aliases={}
    for m in matches:
        for t in (m['homeTeam'],m['awayTeam']):
            for key in ('name','shortName'):
                if t.get(key): aliases[norm(t[key])]=t['id']
    extra={'Real Racing Club de Santander':'Racing','RC Deportivo La Coruña':'Deportivo','RCD Espanyol de Barcelona':'Espanyol','Real Sociedad de Fútbol':'Real Sociedad','Real Betis Balompié':'Betis','Club Atlético de Madrid':'Atlético','RC Celta de Vigo':'Celta','Rayo Vallecano de Madrid':'Rayo'}
    for full, short in extra.items():
        if norm(short) in aliases: aliases.setdefault(norm(full),aliases[norm(short)])
    primary={(m['homeTeam']['id'],m['awayTeam']['id']):(m['score']['fullTime']['home'],m['score']['fullTime']['away']) for m in matches if m['status']=='FINISHED'}
    try:
        with urllib.request.urlopen(url,timeout=20) as response: rows=json.load(response)['matches']
        seen=set(); differences=[]; unknown=set()
        for row in rows:
            score=row.get('score')
            ft=score.get('ft') if isinstance(score,dict) else score
            if not isinstance(ft,list) or len(ft)!=2 or any(type(g) is not int or g<0 for g in ft): continue
            h,a=(aliases.get(norm(row[k])) for k in ('team1','team2'))
            if h is None or a is None:
                unknown.update(row[k] for k in ('team1','team2') if norm(row[k]) not in aliases);continue
            pair=(h,a)
            if pair in seen: raise ValueError('Partido secundario duplicado')
            seen.add(pair)
            if primary.get(pair)!=tuple(ft): differences.append((row['team1'],row['team2'],primary.get(pair),ft))
        print(f'OpenFootball: {len(seen & primary.keys())}/{len(primary)} finales comparables; {len(differences)} discrepancias; nombres sin resolver: {sorted(unknown)}',flush=True)
        for diff in differences: print('Contraste secundario:',diff,flush=True)
        return {'source':url,'compared':len(seen & primary.keys()),'primaryFinals':len(primary),'differences':len(differences),'unmapped':sorted(unknown)}
    except (OSError,ValueError,KeyError,TypeError,AttributeError) as exc:
        print(f'Fuente secundaria no disponible: {exc}',flush=True)
        return {'source':url,'status':'unavailable'}

def fetch(token,season=2026):
    root=f'competitions/PD/';m=get(root+f'matches?season={season}',token)['matches'];stand=get(root+f'standings?season={season}',token)['standings'];table=next(s['table'] for s in stand if s['type']=='TOTAL');ids=[r['team']['id'] for r in table];idx={v:i for i,v in enumerate(ids)};names=[r['team']['shortName'] or r['team']['name'] for r in table];played=[];fixtures=[];chron=[];start=dt.date(season,8,1)
    for x in m:
        j=x['matchday'];h=idx[x['homeTeam']['id']];a=idx[x['awayTeam']['id']];g=x['score']['fullTime']['home'];k=x['score']['fullTime']['away'];date=dt.date.fromisoformat(x['utcDate'][:10]);
        if x['status']=='FINISHED':
            if g is None or k is None:raise ValueError('Resultado final ausente')
            played.append([j,h,a,g,k]);chron.append([(date-start).days/7,h,a,g,k])
        elif x['status'] in {'SCHEDULED','TIMED','POSTPONED','IN_PLAY','PAUSED','SUSPENDED'}:fixtures.append([j,h,a])
        else:raise ValueError('Estado no contemplado: '+x['status'])
    s={'asof':dt.datetime.now(dt.timezone.utc).isoformat(timespec='minutes'),'names':names,'played':played,'fixtures':fixtures,'chron':sorted(chron),'standings':[[r['points'],r['playedGames'],r['goalsFor'],r['goalsAgainst']] for r in table],'source':'Football-data.org v4 · tabla TOTAL contrastada con marcadores','season':season,'teamIds':ids,'matchDates':{f"{idx[x['homeTeam']['id']]}-{idx[x['awayTeam']['id']]}":x['utcDate'] for x in m}}
    try:
        validate_snapshot(s)
    except AssertionError:
        computed=[[0,0,0,0] for _ in names]
        for _,h,a,g,k in played:
            for i, gf, ga in ((h,g,k),(a,k,g)):
                for col, value in enumerate((3 if gf>ga else int(gf==ga),1,gf,ga)):
                    computed[i][col]+=value
        for name, actual, expected in zip(names, computed, s['standings']):
            if actual != expected:
                print(f'{name}: marcadores={actual}, tabla={expected} (PTS,PJ,GF,GC)', flush=True)
        secondary_check(m,season)
        raise
    s['secondaryCheck']=secondary_check(m,season)
    return s
if __name__=='__main__':
 token=os.environ.get('FOOTBALL_DATA_TOKEN');
 if not token:raise SystemExit('Falta FOOTBALL_DATA_TOKEN (secreto de servidor). No se modifica la instantánea.')
 old=json.load(open(P/'snapshot.json'));s=fetch_with_retry(token,int(os.environ.get('LALIGA_SEASON','2026')));assert len(s['played'])>=len(old['played']) or s['season']!=old.get('season',2026),'Retroceso en partidos: publicación bloqueada';tmp=P/'snapshot.next.json';tmp.write_text(json.dumps(s,ensure_ascii=False));tmp.replace(P/'snapshot.json');print('Validado:',len(s['played']),len(s['fixtures']))
