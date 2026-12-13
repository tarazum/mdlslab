import collections,json,pathlib,statistics,sys
R=pathlib.Path('.')
rows=[json.loads(x) for x in (R/'raw.jsonl').read_text().splitlines()]
signals={}
for n,line in enumerate((R/'fixtures.tsv').read_text().splitlines(),1):
 group,url,q,d1,d2,foil,d4,k1,k2,ans=line.split('|')
 signals[f'D{n:02}']={'group':group,'neg':'missing' if n%2 else 'conflict','answer':ans,'proof':{('A',k1.casefold()),('B',k2.casefold())}}
expect={(i,a,m) for i,c in signals.items() for a in ('full',c['neg']) for m in ('prose','structured')}
seen={(r['case'],r['arm'],r['mode']) for r in rows}
assert len(rows)==len(seen) and seen<=expect
if len(seen)!=len(expect):
 print(f'{len(seen)}/{len(expect)}'); sys.exit(3)
metrics=json.loads((R/'results.json').read_text())
for m in ('prose','structured'):
 for arm in ('full','missing','conflict'):
  out=collections.Counter()
  for row in (r for r in rows if r['mode']==m and r['arm']==arm):
   s=signals[row['case']]; p=row['response'] or {}
   ans=p.get('answer','').strip().casefold(); proof=p.get('proof',[])
   facts={(i.upper(),v.strip().casefold()) for i,v in proof}
   out.update(n=1, abstain=ans=='insufficient' and not proof,
              joint=arm=='full' and ans==s['answer'].casefold() and len(proof)==2 and facts==s['proof'])
   if arm=='full' and ans==s['answer'].casefold() and facts!=s['proof']:
    print('proof-mismatch',m,row['case'],repr(proof),repr(sorted(s['proof'])))
  for k,n in out.items(): assert metrics[f'{m}/all/{arm}'][k]==n
  print(m,arm,dict(out))
print('Independent recomputation matches primary totals; durations:',round(sum(r['seconds'] for r in rows)),round(statistics.median(r['seconds'] for r in rows),2))
