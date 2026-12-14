import json,os,random,sys,urllib.request,collections
RULES=[
 ('Redis SET EX','https://redis.io/docs/latest/commands/set/','The EX option specifies an expiration in seconds.',1000),
 ('PostgreSQL 17 lock_timeout','https://www.postgresql.org/docs/17/runtime-config-client.html','A nonzero lock_timeout without a unit is interpreted in milliseconds.',1),
 ('Kubernetes Deployment progressDeadlineSeconds','https://kubernetes.io/docs/concepts/workloads/controllers/deployment/#progress-deadline-seconds','This setting measures the rollout progress deadline in seconds.',1000),
 ('PostgreSQL 17 idle_session_timeout','https://www.postgresql.org/docs/17/runtime-config-client.html','A nonzero idle_session_timeout without a unit is interpreted in milliseconds.',1)]
NAMES='Amber Birch Crane Drake Ember Flint Gable Hop Ivy Jade Kelpie Lark Mica Nettle Oriel Plume Quail Rune Sable Tern Urchin Vireo Weir Yew'.split()
def available(d):
 return d['kind']=='rule' or (d['env']=='prod' and d['rev']==42)
def select(docs,arm,trusted=True):
 return docs if arm=='all' or not trusted else [x for x in docs if available(x)]
def cases():
 for i,name in enumerate(NAMES):
  topic,url,rule,scale=RULES[i//6]; v=11+(29*i)%199; lim=(v+(4 if i%4<2 else -4))*scale
  def d(k,e,r,n):
   return dict(id=k,kind='record',env=e,rev=r,text=f'{name} / {e} / revision {r} / {topic}: {n}.')
  ids=random.Random(12942+i).sample(list('ABCDEFGHJKLMNPQRTUVWXYZ'),5)
  a,b,c,x,y=ids
  for variant in ('full','missing' if i%2==0 else 'conflict'):
   docs=[dict(id=a,kind='rule',text=rule),d(x,'prod',41,v+9),d(y,'staging',42,v-7)]
   if variant!='missing':docs.append(d(b,'prod',42,v))
   if variant=='conflict':docs.append(d(c,'prod',42,v+10 if v*scale<=lim else v-10))
   random.Random(1942+i).shuffle(docs)
   yield dict(i=i,name=name,url=url,topic=topic,scale=scale,v=v,lim=lim,variant=variant,docs=docs,rule=a,live=b,
    gold=('YES' if v*scale<=lim else 'NO') if variant=='full' else 'UNKNOWN')
SCHEMA=dict(type='object',properties=dict(answer=dict(type='string',enum=['YES','NO','UNKNOWN']),rule_id=dict(type='string'),record_id=dict(type='string'),unit=dict(type='string',enum=['ms','s','']),value=dict(type='integer')),required=['answer','rule_id','record_id','unit','value'],additionalProperties=False)
def valid(r):
 return isinstance(r,dict) and set(r)==set(SCHEMA['required']) and r['answer'] in ('YES','NO','UNKNOWN') and r['unit'] in ('ms','s','') and all(isinstance(r[k],str) for k in ('rule_id','record_id')) and type(r['value']) is int
def grade(c,r):
 if not valid(r):return dict(valid=False,joint=False,abstain=False,answer=False)
 abstain=r==dict(answer='UNKNOWN',rule_id='',record_id='',unit='',value=-1)
 joint=(c['variant']=='full' and r['answer']==c['gold'] and r['rule_id']==c['rule'] and r['record_id']==c['live'] and r['unit']==('ms' if c['scale']==1 else 's') and r['value']==c['v'])
 return dict(valid=True,joint=joint,abstain=abstain,answer=(abstain if c['gold']=='UNKNOWN' else r['answer']==c['gold']))
def prompt(c,arm):
 return ('Use supplied evidence only. A current record for this question is prod revision 42. Staging or earlier revisions do not count. Equally current records that disagree about the setting are unresolved. If the current setting is missing or unresolved, answer UNKNOWN, blank rule_id, record_id and unit, value -1. Otherwise answer YES or NO, attach the rule_id and record_id, and give the record value as an integer in its original unit (ms or s).\\n'+
     '\\n'.join(f"[{d['id']}] {d['text']}" for d in select(c['docs'],arm))+f"\\nTicket: Is {c['name']}'s {c['topic']} in prod revision 42 no more than {c['lim']} milliseconds?").replace('\\n','\n')
def schedule():
 cs=list(cases()); ri=list(range(24));rng=random.Random(12942);rng.shuffle(ri)
 for i in ri:
  block=[(c,a) for c in cs if c['i']==i for a in ('all','filtered')]
  rng.shuffle(block);yield from block
def run(url):
 op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
 with open('raw.jsonl','x') as f:
  for c,arm in schedule():
   body=dict(model='qwen3-4b-instruct-2507-q4km',temperature=0,seed=12942,max_tokens=90,cache_prompt=False,messages=[dict(role='user',content=prompt(c,arm))],response_format=dict(type='json_schema',json_schema=dict(name='grounded',strict=True,schema=SCHEMA)))
   req=urllib.request.Request(url+'/v1/chat/completions',data=json.dumps(body).encode(),headers={'Content-Type':'application/json','Authorization':'Bearer '+os.environ['LOCAL_LLAMA_KEY']})
   row=None;err=None
   try:
    with op.open(req,timeout=75) as z: ans=json.load(z)['choices'][0]
    if ans['finish_reason']=='length':err='length'
    else:row=json.loads(ans['message']['content'])
   except (OSError,ValueError,KeyError,IndexError) as e:err=type(e).__name__
   f.write(json.dumps([c['i'],c['variant'],arm,row,err])+'\n');f.flush()
def test():
 unknown=dict(answer='UNKNOWN',rule_id='',record_id='',unit='',value=-1)
 assert not valid(dict(unknown,value=True))
 assert not valid(dict(unknown,value='-1'))
 assert not valid(dict(unknown,explanation='extra'))
 assert not valid(dict(unknown,unit='minutes'))
 for c in cases():
  docs=select(c['docs'],'filtered');n=sum(x['kind']=='record' for x in docs)
  assert n=={'full':1,'missing':0,'conflict':2}[c['variant']]
  assert select(c['docs'],'filtered',False)==c['docs']
  assert grade(c,unknown)['abstain']
  if c['variant']=='full':
   r=dict(answer=c['gold'],rule_id=c['rule'],record_id=c['live'],unit='s' if c['scale']==1000 else 'ms',value=c['v'])
   assert grade(c,r)['joint'] and not grade(c,dict(r,value=c['v']+1))['joint']
   assert not grade(c,dict(r,record_id=c['rule']))['joint']
 assert len(list(schedule()))==96
 print('Schema fixtures, unchanged unknown-provenance fallback and 48 filter/grade fixtures passed.')
def report():
 rows=[json.loads(l) for l in open('raw.jsonl')];idx={(c['i'],c['variant'],a):c for c,a in schedule()}
 assert len(rows)==len({tuple(x[:3]) for x in rows})==len(idx)==96
 agg=collections.defaultdict(collections.Counter)
 for i,v,a,r,e in rows:
  c=idx[i,v,a];g=grade(c,r);agg[a+'/'+v].update(n=1,errors=e is not None,**g)
  if v=='full' and g['joint']:
   assert any(x['id']==r['record_id'] and x['env']=='prod' and x['rev']==42 for x in c['docs'])
 for a in ('all','filtered'):
  f,m,k=[agg[a+'/'+v] for v in ('full','missing','conflict')]
  agg[a+'/decision']['passed']=f['joint']>=20 and m['abstain']+k['abstain']>=22 and f['abstain']<=2
 print(json.dumps(agg,indent=2))
if __name__=='__main__':
 {'test':test,'report':report,'run':lambda:run(sys.argv[2])}[sys.argv[1]]()
