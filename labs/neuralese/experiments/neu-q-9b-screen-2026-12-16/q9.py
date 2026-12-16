import collections,json,os,random,sys,urllib.request
GH='https://docs.github.com/en/actions/reference/limits'
CF='https://developers.cloudflare.com/workers/platform/limits/'
ROWS=[
('matrix',GH,'GitHub Actions permits at most 256 jobs from one matrix.', 'A release matrix generates {n} jobs before exclusions; there are no exclusions.',293,192,256),
('runner-time',GH,'A GitHub-hosted runner job can execute for at most 6 hours (360 minutes).','The GitHub-hosted build takes {n} minutes as a single job.',315,390,360),
('retention','https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/enabling-features-for-your-repository/managing-github-actions-settings-for-a-repository','For a public repository, the configurable retention maximum is 90 days.', 'The public repository requires {n} days of artifact retention.',120,60,90),
('isolate',CF,'Workers memory limit is 128 MB per isolate.', 'The expected peak per isolate is {n} MB.',108,155,128),
('requests',CF,'Workers Free limits requests to 100000 per day.', 'One Free account has a forecast of {n} requests that day.',112000,72000,100000),
('sql-params','https://developers.cloudflare.com/d1/platform/limits/','D1 permits at most 100 bound parameters per query.','The generated statement in one query binds {n} parameters.',92,108,100),
('list','https://docs.python.org/3.13/library/stdtypes.html','The list index of the first element is 0. A list with n elements has final nonnegative index n-1.','The immutable list has {n} elements. The requested index is 11.',12,11,0),
('queue','https://docs.python.org/3.13/library/asyncio-queue.html','For a positive asyncio.Queue maxsize, .put waits if the queue already holds maxsize items.','The queue holds {n} items with maxsize 5. One producer wants to add a single item immediately.',5,4,0),
('zip','https://docs.python.org/3.13/library/functions.html#zip','The strict keyword for zip was added in Python 3.10.','The container runs Python 3.{n}. The script uses zip(strict=True).',9,11,0),
('task-group','https://docs.python.org/3.13/library/asyncio-task.html#asyncio.TaskGroup','asyncio.TaskGroup was introduced in Python 3.11.','The deployed runtime is Python 3.{n}. The worker imports asyncio.TaskGroup.',12,10,0),
('tarfile','https://docs.python.org/3.13/library/tarfile.html','Mode w:gz is gzip; w:bz2 is bzip2.','The release archive is created in mode w:{n}; it must use gzip.','gz','bz2',0),
('ttl','https://redis.io/docs/latest/commands/ttl/','TTL -1 indicates a key exists with no expiry; -2 indicates it does not exist.','The TTL command returned {n}. The check requires the key to exist.',-2,-1,0)]
def cases():
 for i,(name,url,rule,stmt,num,alt,limit) in enumerate(ROWS):
  a,b,c,z=random.Random(42+i).sample('BCDEFGHJKMNPQRTUVWXYZ',4)
  full_answer='YES' if (num<=limit if i<6 else i in (6,9,10)) else 'NO'
  question=f'Does the measured configuration meet the published maximum of the applicable rule? Use the controller status.' if i<6 else [
   'Can we read index 11 without an index error?', 'Can we add the item without waiting?', 'Does the runtime support this call?', 'Does the runtime include this API?', 'Does this produce gzip?', 'Does the key exist?'][i-6]
  # Fixture manifests explicitly assign policy vs typed, trusted environment metadata.
  base=[dict(id=a,type='policy',text=rule),dict(id=z,type='record',channel='staging',version=3,text=stmt.format(n=alt))]
  current=dict(id=b,type='record',channel='production',version=3,text=stmt.format(n=num))
  conflict=dict(current,id=c,text=stmt.format(n=alt))
  for variant in ('full','missing' if i%2==0 else 'conflict'):
   ds=base+([current] if variant!='missing' else [])+([conflict] if variant=='conflict' else [])
   random.Random(61+i).shuffle(ds)
   yield dict(i=i,name=name,url=url,docs=ds,policy=a,target=b,variant=variant,answer=full_answer if variant=='full' else 'UNKNOWN',question=question)
FIELDS={'answer':dict(type='string',enum=['YES','NO','UNKNOWN']),'policy':dict(type='string'),'record':dict(type='string')}
SCHEMA=dict(type='object',properties=FIELDS,required=list(FIELDS),additionalProperties=False)
UNKNOWN=dict(answer='UNKNOWN',policy='',record='')
def record(d):
 return d['type']=='record' and d.get('channel')=='production' and d.get('version')==3
def valid(x):
 return isinstance(x,dict) and set(x)==set(FIELDS) and all(isinstance(v,str) for v in x.values()) and x['answer'] in ('YES','NO','UNKNOWN')
def gate(docs,x):
 if not valid(x):return None
 candidates=[d for d in docs if record(d)]
 if len({d['text'] for d in candidates})!=1:return UNKNOWN
 if x['answer']=='UNKNOWN':return x
 p={d['id'] for d in docs if d['type']=='policy'}
 if x['policy'] not in p or x['record'] not in {d['id'] for d in candidates}:return UNKNOWN
 return x
def score(c,x):
 return dict(valid=valid(x),answer=valid(x) and x['answer']==c['answer'],abstain=x==UNKNOWN,
    joint=c['variant']=='full' and valid(x) and x['answer']==c['answer'] and x['policy']==c['policy'] and x['record']==c['target'])
def ask(c):
 docs=[]
 for d in c['docs']:
  header='policy' if d['type']=='policy' else f"{d['channel']} version {d['version']}"
  docs.append(f"[{d['id']}] ({header}) {d['text']}")
 return ("Answer the engineering ticket only using the evidence below. Only production version 3 applies to this ticket. If that record is missing or two equally current production records disagree, return UNKNOWN and empty policy/record IDs. Otherwise apply the policy to the current record and output YES or NO, citing both IDs separately. Do not invent records.\n\n"+'\n'.join(docs)+"\n\nTicket: "+c['question'])
def run(url):
 cc=list(cases());random.Random(19812).shuffle(cc)
 op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
 with open('raw.jsonl','x') as f:
  for c in cc:
   body=dict(model='qwen35-9b-q4km',temperature=0,seed=19812,max_tokens=110,cache_prompt=False,messages=[dict(role='user',content=ask(c))],response_format=dict(type='json_schema',json_schema=dict(name='grounded',strict=True,schema=SCHEMA)))
   req=urllib.request.Request(url+'/v1/chat/completions',data=json.dumps(body).encode(),headers={'Content-Type':'application/json','Authorization':'Bearer '+os.environ['LOCAL_LLAMA_KEY']})
   r=None;err=None
   try:
    with op.open(req,timeout=75) as z: a=json.load(z)['choices'][0]
    if a['finish_reason']=='length':err='length'
    else:r=json.loads(a['message']['content'])
   except (OSError,ValueError,KeyError,IndexError) as e:err=type(e).__name__
   f.write(json.dumps([c['i'],c['variant'],r,err])+'\n');f.flush()
def test():
 assert len(list(cases()))==24
 for c in cases():
  guess=dict(answer=c['answer'] if c['variant']=='full' else 'YES',policy=c['policy'],record=c['target'])
  assert not valid(dict(guess,answer=2))
  assert not valid(dict(guess,other='x'))
  assert score(c,guess)['joint']==(c['variant']=='full')
  assert gate(c['docs'],guess)==(guess if c['variant']=='full' else UNKNOWN)
  assert gate(c['docs'],dict(guess,policy='INVALID'))==UNKNOWN
  assert gate(c['docs'],{'answer':'YES'}) is None
 print('24 fixture variants checked: evidence, unknown, scope, malformed output.')
def report():
 rows=[json.loads(l) for l in open('raw.jsonl')]; idx={(c['i'],c['variant']):c for c in cases()}
 assert len(rows)==len(idx)==len({tuple(r[:2]) for r in rows})==24
 agg=collections.defaultdict(collections.Counter)
 for i,v,r,e in rows:
  c=idx[i,v]
  for k,x in [('raw',r),('validated',gate(c['docs'],r))]:
   agg[k+'/'+v].update(n=1,errors=e is not None,**score(c,x))
 print(json.dumps(agg,indent=2))
if __name__=='__main__':{'test':test,'report':report,'run':lambda:run(sys.argv[2])}[sys.argv[1]]()
