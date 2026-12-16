import smoke,bench,json,os,sys,urllib.request
op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
r={}
for c in [c for c in bench.cases() if c['i'] in (0,1)]:
 key=c['name']+'/'+c['variant']; r[key]={}; ids=[d['id'] for d in c['docs']]
 gold=dict(answer=c['answer'],policy=c['policy'],record=c['record']) if c['variant']=='full' else bench.UNKNOWN
 case=(key,ids,'unused',gold)
 for arm in ('schema80','bounded80'):
  b=smoke.encode(case,arm);b['messages']=[dict(role='user',content=bench.make_prompt(c))]
  if arm=='schema80':b['response_format']['json_schema']['schema']=bench.schema(c,'choice')
  req=urllib.request.Request(sys.argv[1]+'/v1/chat/completions',data=json.dumps(b).encode(),headers={'Content-Type':'application/json','Authorization':'Bearer '+os.environ['LOCAL_LLAMA_KEY']})
  with op.open(req,timeout=75) as f:
   obj=json.load(f);s=smoke.stats(obj,case);m=obj['choices'][0]['message'];contents=m.get('content') or ''
   s['blank']=not contents.strip();s['lines']=contents.count(chr(10));r[key][arm]=s
print(json.dumps(r,indent=2))
