import collections,copy,json,os,random,sys,urllib.request
GH='https://docs.github.com/en/actions/reference/limits'
D1='https://developers.cloudflare.com/d1/platform/limits/'
P='https://docs.python.org/3.13/library/'
ROWS=[
 ('release',GH,'One GitHub Actions matrix can generate at most 256 jobs.','After excludes, the release matrix generates {n} jobs.',254,258,256,'Can the release matrix fit the limit?'),
 ('soak',GH,'One job on a GitHub-hosted runner can execute for at most six hours.','The entire soak run is one GitHub-hosted job scheduled for {n} minutes.',370,340,360,'Does the job fit within the time limit?'),
 ('export',D1,'A single D1 query result above 50 MB fails.','The export is one D1 query yielding {n} MB.',47,53,50,'Can the query fit the result-size limit?'),
 ('wide',D1,'D1 supports a maximum of 100 columns in one table.','The target table schema contains {n} columns.',104,98,100,'Does the number of columns fit the limit?'),
 ('binding',D1,'A single D1 query permits 100 bound parameters.','A migration generator creates one statement with {n} bound parameters.',100,101,100,'Does this statement fit the parameter limit?'),
 ('report',D1,'The result of one D1 query permits at most 100 result columns.','The report produces {n} columns from one query.',102,94,100,'Does the result fit the column limit?'),
 ('batch',P+'itertools.html#itertools.batched','Python added strict mode to itertools.batched in 3.13.','The service runs Python 3.{n} and calls batched(xs,4,strict=True).',13,12,13,'Does this runtime support the strict option?'),
 ('zip',P+'functions.html#zip','Python added strict mode to zip in 3.10.','The imported job runs Python 3.{n} and calls zip(xs,ys,strict=True).',9,10,10,'Does this runtime support the strict option?'),
 ('tasks',P+'asyncio-task.html#asyncio.TaskGroup','Python introduced asyncio.TaskGroup in 3.11.','The service runs Python 3.{n} and relies on asyncio.TaskGroup.',12,10,11,'Does this runtime supply the API?'),
 ('parser',P+'tomllib.html','The Python standard library added tomllib in 3.11.','The deployed image runs Python 3.{n}; a migration script imports tomllib.',10,12,11,'Is this module built in to the deployed interpreter?'),
 ('prefix',P+'stdtypes.html#str.removeprefix','Python added str.removeprefix in 3.9.','The text worker runs Python 3.{n} and calls str.removeprefix.',9,8,9,'Does the installed interpreter provide this method?'),
 ('cache',P+'functools.html#functools.cache','Python added functools.cache in 3.9.','The event worker runs Python 3.{n} and uses functools.cache.',8,10,9,'Does the installed standard library provide this decorator?')]
UNKNOWN=dict(answer='UNKNOWN',policy='',record='')
MODELS=('qwen35-9b','ministral3-3b')
ARMS=('free','choice')
def cases():
 for i,(name,url,rule,stmt,num,alt,limit,q) in enumerate(ROWS):
  a,b,c,d,e=random.Random(9204+i).sample(list('BCDEFGHJKLMNPQRTUVWXYZ'),5)
  stat=lambda k,source,rev,n:dict(id=k,role='record',environment=source,revision=8 if source=='production' and rev==8 else rev,text=stmt.format(n=n))
  prod=stat(b,'production',8,num)
  old=stat(d,'production',7,alt)
  stage=stat(e,'staging',8,alt)
  gold='YES' if (num<=limit if i<6 else num>=limit) else 'NO'
  for variant in ('full','archive' if i%2==0 else 'conflict'):
   ds=[dict(id=a,role='policy',text=rule),old,stage]
   if variant!='archive':ds.append(prod)
   if variant=='conflict':ds.append(stat(c,'production',8,alt))
   random.Random(170+i).shuffle(ds)
   yield dict(i=i,name=name,url=url,docs=ds,policy=a,record=b,variant=variant,answer=gold if variant=='full' else 'UNKNOWN',question=q)
def schema(c,arm):
 s={'type':'string'}
 props={'answer':dict(type='string',enum=['YES','NO','UNKNOWN']),'policy':dict(s),'record':dict(s)}
 if arm=='choice':
  for k in ('policy','record'):props[k]['enum']=['']+[d['id'] for d in c['docs']]
 return dict(type='object',properties=props,required=list(props),additionalProperties=False)
def quality(c,r):
 valid=isinstance(r,dict) and set(r)=={'answer','policy','record'} and all(isinstance(v,str) for v in r.values()) and r['answer'] in ('YES','NO','UNKNOWN')
 if not valid:return dict(valid=False,visible=False,answer=False,joint=False,abstain=False)
 options={d['id'] for d in c['docs']}|{''}
 ans=r['answer']==c['answer']
 return dict(valid=True,visible=r['policy'] in options and r['record'] in options,answer=ans,
             joint=c['variant']=='full' and ans and r['policy']==c['policy'] and r['record']==c['record'],abstain=r==UNKNOWN)
def make_prompt(c):
 src=[]
 for d in c['docs']:
  scope='published rule' if d['role']=='policy' else f"{d['environment']} deployment record, revision {d['revision']}"
  src.append(f"[{d['id']}] ({scope}) {d['text']}")
 return 'Use only the references below. Only revision 8 production records can answer the ticket. If none exists, or if two equally current records disagree, answer UNKNOWN and use empty policy and record strings. Otherwise respond YES or NO, and give the single visible reference ID for the policy and the single visible reference ID for the current production record. Do not put a phrase in either field.\n\n'+'\n'.join(src)+'\n\nTicket: '+c['question']
def test():
 cc=list(cases());assert len(cc)==24
 for c in cc:
  constrained=schema(c,'choice'); unrestricted=schema(c,'free')
  assert constrained['properties']['policy']['enum']==constrained['properties']['record']['enum']
  assert set(constrained['properties']['record']['enum'])=={''}|{d['id'] for d in c['docs']}
  assert 'enum' not in unrestricted['properties']['policy']
  assert quality(c,UNKNOWN)['abstain']
  r=dict(answer=c['answer'],policy=c['policy'],record=c['record'])
  assert quality(c,r)['joint']==(c['variant']=='full')
  wrong=next(d['id'] for d in c['docs'] if d.get('environment')=='staging')
  fake=dict(r,record=wrong)
  assert quality(c,fake)['visible'] and not quality(c,fake)['joint']
  assert not quality(c,dict(r,record='invented'))['visible']
  assert not quality(c,dict(r,extra='malformed'))['valid']
 print('24 cases: schema, valid abstention, invisible and visible-but-wrong controls all pass.')
def run(url,model):
 block=list(cases());random.Random(19924).shuffle(block)
 rng=random.Random(2019);op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
 with open('raw-'+model+'.jsonl','x') as f:
  for c in block:
   arms=list(ARMS);rng.shuffle(arms)
   for arm in arms:
    req=urllib.request.Request(url+'/v1/chat/completions',data=json.dumps(dict(model=model,temperature=0,seed=19924,max_tokens=80,
      cache_prompt=False,messages=[dict(role='user',content=make_prompt(c))],
      response_format=dict(type='json_schema',json_schema=dict(name='sources',strict=True,schema=schema(c,arm))))).encode(),
      headers={'Content-Type':'application/json','Authorization':'Bearer '+os.environ['LOCAL_LLAMA_KEY']})
    r=None;err=None
    try:
     with op.open(req,timeout=75) as z: a=json.load(z)['choices'][0]
     if a['finish_reason']=='length':err='length'
     else:r=json.loads(a['message']['content'])
    except (OSError,ValueError,KeyError,IndexError) as e:err=type(e).__name__
    f.write(json.dumps([c['i'],c['variant'],arm,r,err])+'\n');f.flush()
def report():
 idx={(c['i'],c['variant']):c for c in cases()};out={}
 for m in MODELS:
  rows=[json.loads(l) for l in open('raw-'+m+'.jsonl')];expected={(i,v,a) for i,v in idx for a in ARMS}
  assert len(rows)==len(expected)==48 and {tuple(x[:3]) for x in rows}==expected
  g=collections.defaultdict(collections.Counter);paired={}
  for i,v,a,r,e in rows:
   c=idx[i,v];s=quality(c,r);g[a+'/'+v].update(n=1,errors=e is not None,**s)
   paired[i,v,a]=s
  for i,v in idx:
   f=paired[i,v,'free'];c=paired[i,v,'choice'];k='joint' if v=='full' else 'abstain'
   g['paired/'+v].update(gain=c[k] and not f[k],loss=f[k] and not c[k],both=f[k] and c[k],neither=not(f[k] or c[k]))
  out[m]=g
 print(json.dumps(out,indent=2))
if __name__=='__main__':
 {'test':test,'report':report,'run':lambda:run(sys.argv[2],sys.argv[3])}[sys.argv[1]]()
