"""Fetch validated live snapshot. API credentials are server-side only."""
import json,os,datetime as dt,pathlib,urllib.request,unicodedata
from engine import validate_snapshot
P=pathlib.Path(__file__).parent

def get(path,token):
    req=urllib.request.Request('https://api.football-data.org/v4/'+path,headers={'X-Auth-Token':token});return json.load(urllib.request.urlopen(req,timeout=30))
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
    validate_snapshot(s);return s
if __name__=='__main__':
 token=os.environ.get('FOOTBALL_DATA_TOKEN');
 if not token:raise SystemExit('Falta FOOTBALL_DATA_TOKEN (secreto de servidor). No se modifica la instantánea.')
 old=json.load(open(P/'snapshot.json'));s=fetch(token,int(os.environ.get('LALIGA_SEASON','2026')));assert len(s['played'])>=len(old['played']) or s['season']!=old.get('season',2026),'Retroceso en partidos: publicación bloqueada';tmp=P/'snapshot.next.json';tmp.write_text(json.dumps(s,ensure_ascii=False));tmp.replace(P/'snapshot.json');print('Validado:',len(s['played']),len(s['fixtures']))
