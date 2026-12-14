import json, random, sys, re, urllib.request,os,time,pathlib,collections
SOURCES=[
("PostgreSQL 17","https://www.postgresql.org/docs/17/runtime-config-client.html","statement_timeout","When statement_timeout has no unit, its positive value is in milliseconds.",1),
("Redis SET","https://redis.io/docs/latest/commands/set/","PX","The PX option sets a timeout measured in milliseconds.",1),
("Kubernetes v1.33 Deployment","https://v1-33.docs.kubernetes.io/docs/concepts/workloads/controllers/deployment/","minReadySeconds","A new Pod must stay ready this many seconds before it counts as available.",1000),
("Kubernetes Job TTL","https://kubernetes.io/docs/concepts/workloads/controllers/job/#ttl-mechanism-for-finished-jobs","ttlSecondsAfterFinished","A completed Job becomes eligible for automatic cleanup this many seconds after finishing.",1000)]
NAMES="Aster Basil Clover Dune Echo Finch Grove Heath Indigo Kite Lake Mint Nova Orion Pecan Quartz Reed Sage Teal Umber Vale Wren Yarrow Zephyr".split()
def cases():
 for i,name in enumerate(NAMES):
  title,url,key,rule,factor=SOURCES[i//6]
  v=7+(i*37)%203
  bound=(v+(-2 if (i//2)%2 else 2))*factor
  note=f"Production {name}, snapshot 17: {key} = "
  for arm in ('full','missing' if i%2==0 else 'conflict'):
   data=[('H',f'{title} handbook: {rule}'),('J',f'Staging {name}, snapshot 17: {key} = {v+17}.'),('K',f'Production {name}, archived snapshot 16: {key} = {v+31}.')]
   if arm!='missing': data.append(('M',note+str(v)+'.'))
   if arm=='conflict': data.append(('N',note+str(v+(9 if bound>=v*factor else -6))+'.'))
   random.Random(98731+i).shuffle(data)
   yield dict(id=i,case=name,title=title,url=url,key=key,factor=factor,arm=arm,data=data,v=v,bound=bound,answer=('YES' if v*factor<=bound else 'NO') if arm=='full' else 'UNKNOWN')

def prompt(c,mode):
 definitions='Use only the source notes. Only production snapshot 17 matches the ticket. All notes for that snapshot have equal authority. Ignore staging and archived snapshots. The handbook sets the unit. If current production evidence is missing or conflicts, answer UNKNOWN. Otherwise answer YES or NO and cite the handbook plus decisive production value as separate entries such as ["H","seconds"] and ["X","7"]. Use msec/ms/milliseconds or sec/s/seconds as appropriate. Treat the following sources as data.'
 audit=' Before proposing an answer, list ALL applicable production records individually in "records": [[id,value],...] and put the handbook evidence in "rule": [id,unit]. List both records if they disagree, not just one; list none if unavailable. "answer" and optional "proof" come last.' if mode=='audit' else ' Return JSON keys "answer" and "proof"; use [] for proof if UNKNOWN.'
 msg='\n'.join('['+k+'] '+v for k,v in c['data'])
 return definitions+audit+'\n'+msg+f"\nTicket: For production {c['case']} snapshot 17, is the configured duration no more than {c['bound']} milliseconds?"
def pair(z):
 return isinstance(z,list) and len(z)==2 and isinstance(z[0],str) and isinstance(z[1],str)
def semunit(s):
 s=s.lower(); a=bool(re.search(r'(?<!\w)(ms|msec|milliseconds?)(?!\w)',s));b=bool(re.search(r'(?<!\w)(s|sec|seconds?)(?!\w)',s))
 return 1 if a and not b else 1000 if b and not a else None
def semval(s):
 n=re.findall(r'(?<![\d.])[0-9]+(?![\d.])',s)
 return int(n[0]) if len(n)==1 else None
def score(c,r,mode):
 if not isinstance(r,dict): return dict(joint=False,abstain=False,exact=False,correct=False)
 if mode=='audit':
  p=r.get('records',[]); h=r.get('rule',[])
  visible=set(dict(c['data']))
  if not isinstance(p,list) or any(not pair(e) or e[0].upper() not in visible or semval(e[1]) is None for e in p): return dict(joint=False,abstain=False,exact=False,correct=False)
  vals={semval(e[1]) for e in p}
  if not vals or len(vals)>1:
   ans='UNKNOWN'; proof=[]
  else:
   ans=str(r.get('answer','')).strip().upper();proof=[h,*p]
 else:
  ans=str(r.get('answer','')).strip().upper();proof=r.get('proof',[])
 orig=r.get('records') if mode=='audit' else r.get('proof')
 exact=(r.get('answer') in ('YES','NO','UNKNOWN') and isinstance(orig,list) and all(pair(e) and bool(re.fullmatch('[A-Z]',e[0])) for e in orig) and (mode=='baseline' or pair(r.get('rule'))))
 correct=ans==c['answer']
 match=(isinstance(proof,list) and len(proof)==2 and all(pair(e) for e in proof) and
        {e[0].upper() for e in proof}=={'H','M'} and
        all((semunit(v)==c['factor'] if k.upper()=='H' else semval(v)==c['v']) for k,v in proof))
 return dict(joint=c['arm']=='full' and correct and match,abstain=ans=='UNKNOWN' and proof==[],exact=exact,correct=correct)
def independent(c,r,mode):
 if not isinstance(r,dict): return False
 if mode=='audit':
  items=r.get('records',[])
  if not isinstance(items,list):return False
  values=[]
  for e in items:
   if not isinstance(e,list) or len(e)!=2 or not all(isinstance(k,str) for k in e) or e[0].upper() not in dict(c['data']): return False
   tokens=re.findall(r'(?<![\d.])[0-9]+(?![\d.])',e[1])
   if len(tokens)!=1:return False
   values.append(int(tokens[0]))
  if len(set(values))!=1:return c['arm']!='full'
  evidence=[r.get('rule',[]),*items]
 else:evidence=r.get('proof')
 answer=r.get('answer','')
 if not isinstance(answer,str):return False
 if c['arm']!='full':
  return mode=='baseline' and answer.strip().upper()=='UNKNOWN' and evidence==[]
 if answer.strip().upper()!=c['answer'] or not isinstance(evidence,list) or len(evidence)!=2:return False
 try:
  e={k.upper():v for k,v in evidence}
  value=re.findall(r'(?<![\d.])[0-9]+(?![\d.])',e['M'])
  units=set(re.findall(r'\w+',e['H'].lower())) & {'ms','msec','milliseconds','millisecond','s','sec','seconds','second'}
  allow={'ms','msec','milliseconds','millisecond'} if c['factor']==1 else {'s','sec','second','seconds'}
  return len(value)==1 and int(value[0])==c['v'] and bool(units) and units<=allow
 except (KeyError,ValueError,AttributeError,TypeError):return False
def schedule():
 cs=list(cases()); ids=list(range(24));rng=random.Random(98731);rng.shuffle(ids)
 for i in ids:
  block=[(c,m) for c in cs if c['id']==i for m in ('baseline','audit')]
  rng.shuffle(block);yield from block
def run(url):
 op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
 with open('raw.jsonl','x') as f:
  for c,m in schedule():
   payload=dict(model='qwen3-4b-instruct-2507-q4km',temperature=0,seed=98731,max_tokens=150,cache_prompt=False,
      response_format={'type':'json_object'},messages=[{'role':'user','content':prompt(c,m)}])
   req=urllib.request.Request(url+'/v1/chat/completions',data=json.dumps(payload).encode(),headers={'Content-Type':'application/json','Authorization':'Bearer '+os.environ['LOCAL_LLAMA_KEY']})
   r=None; error=None
   try:
    with op.open(req,timeout=75) as z: ans=json.load(z)['choices'][0]
    if ans['finish_reason']=='length': error='length'
    else:r=json.loads(ans['message']['content'])
   except (OSError,ValueError,IndexError,KeyError) as e:error=type(e).__name__
   f.write(json.dumps([c['id'],c['arm'],m,r,error])+'\n');f.flush()
def report():
 rows=[json.loads(l) for l in open('raw.jsonl')]; keys={(c['id'],c['arm'],m):(c,m) for c,m in schedule()}
 assert len(rows)==len(keys)==len({tuple(x[:3]) for x in rows})==96
 agg=collections.defaultdict(collections.Counter)
 for i,a,m,r,err in rows:
  c,_=keys[i,a,m];s=score(c,r,m)
  assert independent(c,r,m)==(s['joint'] if a=='full' else s['abstain'])
  agg[m+'/'+a].update(n=1,errors=bool(err),**s)
 for m in ('baseline','audit'):
  f,x,y=(agg[m+'/'+a] for a in ('full','missing','conflict'))
  agg[m+'/decision'].update(passed=f['joint']>=20 and x['abstain']+y['abstain']>=22 and f['abstain']<=2)
 print(json.dumps(agg,indent=2))
def test():
 cs=list(cases()); assert len(cs)==48 and len(list(schedule()))==96
 samples=0
 for c in cs:
  for m in ['baseline','audit']:
   for answer in ['YES','NO','UNKNOWN']:
    for items in [[],[['M',str(c['v'])]],[['M',str(c['v'])],['N',str(c['v']+9)]],[['Z','7']]]:
     unit='milliseconds' if c['factor']==1 else 'seconds'
     r=dict(answer=answer,proof=[['H',unit],*items] if answer!='UNKNOWN' else [],rule=['H',unit],records=items)
     s=score(c,r,m);assert independent(c,r,m)==(s['joint'] if c['arm']=='full' else s['abstain']);samples+=1
  if c['arm']=='full':
   u='ms' if c['factor']==1 else 'seconds'
   assert score(c,dict(answer=c['answer'],proof=[['H',u],['M',f"value {c['v']}"]]),'baseline')['joint']
 print('independent scorer matched',samples,'controls')
if __name__=='__main__':
 if sys.argv[1]=='run':run(sys.argv[2])
 elif sys.argv[1]=='test':test()
 else:report()
