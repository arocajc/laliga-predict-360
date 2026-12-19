import csv,pathlib,json,collections
P=pathlib.Path(__file__).parent
names=['Barcelona','Real Madrid','Villarreal','Atlético','Betis','Celta','Getafe','Rayo','Valencia','Real Sociedad','Espanyol','Athletic','Sevilla','Alavés','Elche','Levante','Osasuna','Mallorca','Girona','Oviedo'];i=lambda x:ord(x)-65
rows=[];agg={n:[0,0,0,0] for n in names}
for line in (P/'historical_2526.txt').read_text().splitlines():
 date,*m=line.split();month=int(date[:2]);year=2025 if month>=8 else 2026
 for token in m:
  h,a=names[i(token[0])],names[i(token[1])];g,k=map(int,token[2:]);rows.append([f'{date[2:]}/{date[:2]}/{year}',h,a,g,k]);
  for n,x,y in [(h,g,k),(a,k,g)]:
   agg[n][0]+=3*(x>y)+(x==y);agg[n][1]+=x;agg[n][2]+=y;agg[n][3]+=1
expected=json.load(open(P/'previous_season.json'))['rows'];print('matches',len(rows),'unique',len({tuple(r[1:3]) for r in rows}));print('mismatches',[(n,agg[n],[p,g,a,38]) for n,p,g,a in expected if agg[n]!=[p,g,a,38]])
assert len(rows)==len({tuple(r[1:3]) for r in rows})==380 and all(agg[n]==[p,g,a,38] for n,p,g,a in expected)
with open(P/'history'/'2025-2026.csv','w',newline='') as f:w=csv.writer(f);w.writerow(['Date','HomeTeam','AwayTeam','FTHG','FTAG']);w.writerows(rows)
