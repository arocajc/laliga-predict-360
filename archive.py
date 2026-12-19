import pathlib,json,hashlib,datetime as dt
P=pathlib.Path(__file__).parent
d=json.load(open(P/'data.json'));s=json.load(open(P/'snapshot.json'));key=hashlib.sha256(json.dumps([d.get('version','2.0'),sorted((j,s['names'][h],s['names'][a],g,k) for j,h,a,g,k in s['played'])],separators=(',',':'),ensure_ascii=False).encode()).hexdigest()[:16];archive=P/'archive';archive.mkdir(exist_ok=True);target=archive/f"{s.get('season',2026)}-{key}.json"
if not target.exists():
 target.write_text(json.dumps({'asof':d['asof'],'source':s['source'],'model':d.get('version','2.0'),'n':d['n'],'played':len(s['played']),'teams':[{'name':t['name'],'pts':t['pts'],'mean':t['mean'],'title':t['rank'][0],'top4':sum(t['rank'][:4]),'relegation':sum(t['rank'][17:])} for t in d['teams']]},ensure_ascii=False))
print(target)
