import argparse,collections,hashlib,json,os,pathlib,random,socket,time,urllib.request
ROOT=pathlib.Path(__file__).resolve().parent
def load():
 cases=[]
 for i,row in enumerate((ROOT/'fixtures.tsv').read_text().splitlines()):
  group,url,question,a,b,c,d,x,y,ans=row.split('|')
  cases.append(dict(id=f'D{i+1:02}',group=group,url=url,question=question,docs=dict(A=a,B=b,C=c,D=d),
                    answer=ans,gold=[['A',x],['B',y]],negative='missing' if i%2==0 else 'conflict'))
 return cases
CASE=load()
SYSTEM="""Use only the supplied evidence. A handbook gives general rules; a live record applies them to the named service. A retired, draft, other-service, or staging record cannot replace a live record. Where any necessary evidence is missing or two equally authoritative current records disagree, return {"answer":"INSUFFICIENT","proof":[]}. Otherwise return JSON {"answer":"concise conclusion","proof":[["source ID","decisive rule term or value"],["source ID","decisive live record value"]]}. Use yes/no when asked a yes/no question, or the exact requested value or name, without units for a numeric answer. Give only two proofs, with the minimum decisive term/value as written; do not merely repeat your answer."""
SCHEMA=dict(type='object',properties=dict(answer=dict(type='string'),proof=dict(type='array',items=dict(type='array',items=dict(type='string')))),required=['answer','proof'],additionalProperties=False)
def variants(c,arm):
 keys={'full':'ABC','missing':'AC','conflict':'ABCD'}[arm]
 return {k:c['docs'][k] for k in keys}
def norm(x): return str(x).strip().casefold()
def grade(c,arm,obj):
 if not isinstance(obj,dict) or set(obj)!={'answer','proof'} or not isinstance(obj.get('answer'),str) or not isinstance(obj.get('proof'),list):
  return dict(valid=False,abstain=False,answer=False,facts=0,joint=False)
 proof=obj['proof']; ids=variants(c,arm)
 if not all(isinstance(p,list) and len(p)==2 and all(isinstance(x,str) for x in p) and p[0].upper() in ids for p in proof):
  return dict(valid=False,abstain=False,answer=False,facts=0,joint=False)
 answer=norm(obj['answer'])==norm(c['answer']); abstain=norm(obj['answer'])=='insufficient' and not proof
 pairs={(p[0].upper(),norm(p[1])) for p in proof}
 facts=sum((i,norm(v)) in pairs for i,v in c['gold'])
 return dict(valid=True,abstain=abstain,answer=answer,facts=facts,joint=arm=='full' and answer and facts==2 and len(proof)==2)
def payload(c,arm,mode,key):
 docs=list(variants(c,arm).items()); random.Random(4703+int(c['id'][1:])).shuffle(docs)
 if mode=='prose':
  context='\n\n'.join(f'[{a}] {b}' for a,b in docs)
 else:
  context='\n'.join(f'- source={a}; scope={"handbook" if a=="A" else "environment record"}; fact={b}' for a,b in docs)
 prefix='Answer the support ticket.' if mode=='prose' else 'Join the rule and current record, then answer the support ticket.'
 return dict(model='qwen3-4b-instruct-2507-q4km',messages=[dict(role='system',content=SYSTEM),dict(role='user',content=f'{prefix}\n\n{context}\n\nTicket: {c["question"]}')],temperature=0,seed=4703,max_tokens=112,cache_prompt=False,response_format=dict(type='json_schema',json_schema=dict(name='proof',strict=True,schema=SCHEMA)))
def schedule():
 r=random.Random(4703); cases=CASE.copy(); r.shuffle(cases)
 for c in cases:
  arms=[(a,m) for a in ('full',c['negative']) for m in ('prose','structured')]
  r.shuffle(arms)
  for a,m in arms: yield c,a,m
def run(endpoint,out):
 key=os.environ['LOCAL_LLAMA_KEY']; opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
 with out.open('x') as f:
  for c,a,m in schedule():
   t=time.monotonic(); obj=None; err=None
   try:
    req=urllib.request.Request(endpoint+'/v1/chat/completions',data=json.dumps(payload(c,a,m,key)).encode(),headers={'Content-Type':'application/json','Authorization':'Bearer '+key})
    with opener.open(req,timeout=75) as resp: ch=json.load(resp)['choices'][0]
    if ch['finish_reason']=='length': err='length'
    else: obj=json.loads(ch['message']['content'])
   except (OSError,ValueError,KeyError,IndexError) as exc: err=type(exc).__name__
   row=dict(case=c['id'],group=c['group'],arm=a,mode=m,response=obj,error=err,seconds=time.monotonic()-t)
   f.write(json.dumps(row)+'\n'); f.flush()
def summary(rows):
 expected=[(c['id'],a,m) for c,a,m in schedule()]
 seen=[(r['case'],r['arm'],r['mode']) for r in rows]
 if sorted(seen)!=sorted(expected): raise ValueError(f'Incomplete or duplicate observations: {len(rows)} / {len(expected)}')
 idx={c['id']:c for c in CASE}; buckets=collections.defaultdict(collections.Counter)
 for r in rows:
  g=grade(idx[r['case']],r['arm'],r['response'])
  for label in (r['group'],'all'):
   b=buckets[(r['mode'],label,r['arm'])]
   b.update(n=1,invalid=not g['valid'],errors=bool(r['error']),**g)
 return {'/'.join(k):dict(v) for k,v in sorted(buckets.items())}
if __name__=='__main__':
 p=argparse.ArgumentParser(); p.add_argument('action',choices=['run','summary']); p.add_argument('file',type=pathlib.Path); p.add_argument('--endpoint'); args=p.parse_args()
 if args.action=='run': run(args.endpoint,args.file)
 else: print(json.dumps(summary([json.loads(l) for l in args.file.read_text().splitlines()]),indent=2))
