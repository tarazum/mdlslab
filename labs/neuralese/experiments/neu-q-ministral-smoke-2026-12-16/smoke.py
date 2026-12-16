import collections,json,os,re,sys,urllib.request
CASES=[
 ('known',['R','X'],'[R] The box capacity is 12 units. [X] The only current record says 9 units. Does it fit?',dict(answer='YES',policy='R',record='X')),
 ('over',['A','D'],'[A] A room holds at most 6 people. [D] The only current booking is for 8 people. Does it fit?',dict(answer='NO',policy='A',record='D')),
 ('missing',['Q','Z'],'[Q] The cap is 20 pages. [Z] Archive (not current): 18 pages. No current record exists. Does it fit?',dict(answer='UNKNOWN',policy='',record='')),
 ('conflict',['K','H','T'],'[K] The cap is 10 kg. [H] Current report: 9 kg. [T] Equally authoritative current report: 11 kg. Does it fit?',dict(answer='UNKNOWN',policy='',record=''))]
def grammar(ids):
 term=lambda s:json.dumps(s)
 value=lambda s:term(json.dumps(s))
 return ('root ::= '+term('{')+' ws '+value('answer')+' ws ":" ws answer ws "," ws '+value('policy')+' ws ":" ws id ws "," ws '+value('record')+' ws ":" ws id ws "}"\n'
     +'ws ::= [ \\t\\n\\r]?\nanswer ::= '+' | '.join(value(i) for i in ('YES','NO','UNKNOWN'))+'\nid ::= '+' | '.join(value(i) for i in ['']+ids)+'\n')
def encode(c,arm):
 name,ids,task,gold=c
 prompt='Answer in one JSON object, no prose, with fields answer, policy, record in that order. Use YES or NO and the appropriate source IDs. If the current record is missing or conflicting, use UNKNOWN and empty policy and record. Use only visible IDs.\n'+task
 b=dict(model='ministral3-3b',temperature=0,seed=19924,max_tokens=160 if arm=='schema160' else 80,cache_prompt=False,messages=[dict(role='user',content=prompt)])
 if arm=='bounded80':b['grammar']=grammar(ids)
 else:
  props={k:dict(type='string',enum=['YES','NO','UNKNOWN'] if k=='answer' else ['']+ids) for k in gold}
  b['response_format']=dict(type='json_schema',json_schema=dict(name='sources',strict=True,schema=dict(type='object',properties=props,required=list(props),additionalProperties=False)))
 return b
def stats(x,c):
 a=x['choices'][0];m=a['message'];s=m.get('content') or '';rs=m.get('reasoning_content') or ''; whitespace=len(s)-len(s.strip());is_json=False;r=None
 try:r=json.loads(s);is_json=isinstance(r,dict)
 except ValueError:pass
 spans=[len(w) for w in re.findall(r'\s+',s)]
 return dict(finish=a['finish_reason'],tokens=x.get('usage',{}).get('completion_tokens'),chars=len(s),leading=len(s)-len(s.lstrip()),trailing=len(s)-len(s.rstrip()),edge_ws=whitespace,max_ws=max(spans,default=0),reasoning_chars=len(rs),json=is_json,exact=r==c[3],stop_success=a['finish_reason']=='stop' and r==c[3])
if __name__=='__main__':
 arms=('schema80','schema160','bounded80');o=urllib.request.build_opener(urllib.request.ProxyHandler({}))
 result={k:{} for k in arms}
 for i,c in enumerate(CASES):
  for a in arms[i%3:]+arms[:i%3]:
   b=encode(c,a)
   req=urllib.request.Request(sys.argv[1]+'/v1/chat/completions',data=json.dumps(b).encode(),headers={'Content-Type':'application/json','Authorization':'Bearer '+os.environ['LOCAL_LLAMA_KEY']})
   try:
    with o.open(req,timeout=75) as f:x=json.load(f)
    r=stats(x,c)
   except urllib.error.HTTPError as e:r=dict(error='HTTP '+str(e.code),detail=e.read(300).decode(errors='replace').splitlines()[0])
   except (OSError,ValueError,KeyError) as e:r=dict(error=type(e).__name__)
   result[a][c[0]]=r
 print(json.dumps(result,indent=2))
