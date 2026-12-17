import json,random,re,urllib.request,sys
from bench import fixtures,prompt,schema,SEED

def lookup(c):
    return {i:body for i,title,body in c["docs"]}

def gold(c):
    docs=lookup(c)
    return (next(i for i, b in docs.items() if b.startswith("Maximum "+c["metric"].removeprefix("number of ").split(" per ")[0])),
            sorted(i for i,title,b in c["docs"] if title=="Current production measurement" and b.startswith("Job Rowan:")))

def evaluate(ids,e):
    p,m=e
    if p not in ids or len(set(m))!=len(m) or any(x not in ids for x in m):return ("INVALID","bad_reference")
    if not m:return ("UNKNOWN","missing")
    def value(i):
        nums=re.findall(r"\b[0-9][0-9,]*\b",ids[i])
        if len(nums)!=1:raise ValueError("number not unique")
        return int(nums[0].replace(",",""))
    try:
        limit=value(p); values={value(x) for x in m}
    except ValueError:
        return ("INVALID","bad_number")
    if len(values)>1:return ("UNKNOWN","conflict")
    return ("YES" if next(iter(values))<=limit else "NO","compared")

def request(c,arm):
    i=list(lookup(c))
    if arm=="direct":
        p=prompt(c); shape=schema(c,"visible")
    else:
        p=("Extract evidence only, do not decide compliance. For production Job Rowan and metric: "+c["metric"]+
           ". Return JSON whose policy field is the applicable current D1 limit ID; records contains ALL current Job Rowan measurement IDs of that metric, including mutually conflicting records. Ignore archived records, other jobs, and other metrics. For no matching current record use an empty list.\n\n"+
           "\n".join(f"[{i}] {tag}: {body}" for i,tag,body in c["docs"]))
        shape={"type":"object","properties":{"policy":{"type":"string","enum":i},
          "records":{"type":"array","items":{"type":"string","enum":i},"maxItems":3}},
          "required":["policy","records"],"additionalProperties":False}
    payload={"messages":[{"role":"user","content":p}],"temperature":0,"seed":SEED,"max_tokens":96,"cache_prompt":False,
             "chat_template_kwargs":{"enable_thinking":False},"response_format":{"type":"json_schema","json_schema":{"name":"evidence","strict":True,"schema":shape}}}
    req=urllib.request.Request("http://127.0.0.1:8187/v1/chat/completions",json.dumps(payload).encode(),{"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=35) as f:r=json.load(f)["choices"][0]
    if r.get("finish_reason")!="stop":raise ValueError("not finished")
    a=json.loads(r["message"]["content"])
    if not isinstance(a,dict) or set(a)!=set(shape["required"]):raise ValueError("shape")
    if arm=="direct":
        if a["decision"] not in ("YES","NO","UNKNOWN") or any(a[k] not in i+["NONE"] for k in ("policy","record")):raise ValueError("shape")
    elif a["policy"] not in i or not isinstance(a["records"],list) or len(a["records"])>3 or any(x not in i for x in a["records"]):raise ValueError("shape")
    return a

def probe(c,arm,a):
    ids=lookup(c); exp=gold(c); expected=c["want"]["decision"]
    if arm=="direct":
        d=a["decision"]; exact=all(a[k]==c["want"][k] for k in ("policy","record"))
        why="direct"; measured=exact if expected!="UNKNOWN" else None
    else:
        e=(a["policy"],sorted(a["records"])); exact=e==exp; measured=exact
        d,why=evaluate(ids,e)
    return {"format":True,"readout":why,"decision_correct":d==expected,
        "exact_sources":measured,"supported":d==expected and exact,
        "abstention":d=="UNKNOWN"}

def selftest():
    for c in fixtures():
        expected=c["want"]["decision"]; exp=gold(c); ids=lookup(c)
        assert evaluate(ids,exp)[0]==expected,(c["case"],exp)
        assert evaluate(ids,("BAD",[]))[0]=="INVALID"
        if exp[1]:assert evaluate(ids,(exp[0],exp[1]+[exp[1][0]]))[0]=="INVALID"
        if c["kind"]=="conflict":assert evaluate(ids,(exp[0],exp[1][:1]))[1]=="compared"
        assert evaluate(ids,(exp[0],[]))==("UNKNOWN","missing")
    print("Oracle yields all 8 exact decisions; missing, duplicate, bad-reference and conflict controls passed.")

def main():
    rows=[];rng=random.Random(SEED)
    for c in fixtures():
        arms=["direct","extract"];rng.shuffle(arms)
        for arm in arms:
            row={"case":c["case"],"kind":c["kind"],"arm":arm,"format":False,"decision_correct":False,"exact_sources":None,"supported":False,"abstention":False}
            try:row.update(probe(c,arm,request(c,arm)))
            except (ValueError,KeyError,TypeError,OSError) as e:row["failure_class"]=type(e).__name__
            rows.append(row)
            with open("aggregate.json","w") as f:json.dump({"oracle_correct":8,"rows":rows},f,indent=2)

if __name__=="__main__":
    selftest()
    if "--selftest" not in sys.argv:main()
