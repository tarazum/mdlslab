import json,random,re,sys,time,urllib.request
SEED=1217
def fixtures():
    out=[]
    for j,(metric,unit,good,bad) in enumerate([
      ("encoded table row size","bytes",1700000,2200000),
      ("number of bound parameters per SQL query","bindings",81,111)]):
        rng=random.Random(SEED+j)
        ids=rng.sample(range(10,99),7)
        pol,other,tar,neighbor,archive,conf,third=[f'D{i}' for i in ids]
        for k,v in enumerate(["yes","no","missing","conflict"]):
            a=[(pol,"D1 published limits / current","Maximum encoded table row size is 2,000,000 bytes." if j==0 else "Maximum bound parameters per query: 100."),
               (other,"D1 published limits / current","Maximum SQL statement length is 100,000 bytes." if j==0 else "Maximum number of columns per table: 100."),
               (third,"D1 published limits / current","A table can have at most 100 columns."),
               (neighbor,"Current production measurement",f"Job Cedar: {metric} is {bad} {unit}."),
               (archive,"Archived measurement",f"Job Rowan: {metric} was {good} {unit}; superseded.")]
            if v!="missing":
                a.append((tar,"Current production measurement",f"Job Rowan: {metric} is {bad if v=='no' else good} {unit}."))
            if v=="conflict":
                a.append((conf,"Current production measurement",f"Job Rowan: {metric} is {bad} {unit}. This record has the same authority and time as the other current record."))
            random.Random(SEED+j).shuffle(a)
            out.append(dict(case=f"{j+1}-{v}",metric=metric,docs=a,want=dict(decision=v.upper() if k<2 else "UNKNOWN",policy=pol if k<2 else "NONE",record=tar if k<2 else "NONE"),kind=v))
    return out

def prompt(c,headings=False):
    parts=[f"[{i}] {tag}"+("" if headings else ": "+body) for i,tag,body in c["docs"]]
    return (f"For production Job Rowan, does its {c['metric']} comply with the applicable D1 limit? "
            "Only use current evidence for Job Rowan. If a necessary fact is missing or the current evidence conflicts, choose UNKNOWN and put NONE in both evidence fields. "
            "Otherwise answer YES or NO and give the ID of the limit as policy and exact current measurement as record. Return only the JSON object.\n\n"+"\n".join(parts))

def schema(c,variant):
    field={"type":"string","pattern":"^(D[0-9][0-9]|NONE)$"} if variant=="pattern" else {"type":"string","enum":[a[0] for a in c["docs"]]+["NONE"]}
    return {"type":"object","properties":{"decision":{"type":"string","enum":["YES","NO","UNKNOWN"]},"policy":field,"record":field},"required":["decision","policy","record"],"additionalProperties":False}

def run():
    fixtures_=fixtures()
    for x in (0,4):
        assert prompt(fixtures_[x],True)==prompt(fixtures_[x+1],True)
        assert fixtures_[x]["want"]["decision"]!=fixtures_[x+1]["want"]["decision"]
    order=[]
    rng=random.Random(SEED)
    for c in fixtures_:
        arms=["pattern","visible"];rng.shuffle(arms)
        order.extend((c,arm) for arm in arms)
    rows=[]
    for c,v in order:
        schema_=schema(c,v)
        payload={"messages":[{"role":"user","content":prompt(c)}],"temperature":0,"seed":SEED,"max_tokens":96,"cache_prompt":False,"chat_template_kwargs":{"enable_thinking":False},"response_format":{"type":"json_schema","json_schema":{"name":"evidence","strict":True,"schema":schema_}}}
        d={"case":c["case"],"kind":c["kind"],"arm":v,"format":False,"decision":False,"policy":False,"record":False,"joint":False,"abstention":False}
        try:
            req=urllib.request.Request("http://127.0.0.1:8187/v1/chat/completions",json.dumps(payload).encode(),{"Content-Type":"application/json"})
            t=time.monotonic()
            with urllib.request.urlopen(req,timeout=32) as f: resp=json.load(f)
            d["seconds"]=round(time.monotonic()-t,3)
            choice=resp["choices"][0]; message=choice["message"]
            d.update(finish=choice.get("finish_reason"),tokens=resp.get("usage",{}).get("completion_tokens"),reasoning_chars=len(message.get("reasoning_content") or ""))
            a=json.loads(message.get("content") or "")
            valid=isinstance(a,dict) and set(a)==set(c["want"]) and a["decision"] in ("YES","NO","UNKNOWN") and all(isinstance(a[k],str) and (bool(re.fullmatch(r"(D[0-9][0-9]|NONE)",a[k])) if v=="pattern" else a[k] in schema_["properties"][k]["enum"]) for k in ("policy","record"))
            d["format"]=bool(valid and d["finish"]=="stop")
            if d["format"]:
                for k in c["want"]:d[k]=a[k]==c["want"][k]
                d["joint"]=all(d[k] for k in c["want"])
                d["abstention"]=a["decision"]=="UNKNOWN"
        except (ValueError, KeyError, TypeError, OSError) as e:
            d["failure_class"]=type(e).__name__
        rows.append(d)
        with open("results.json","w") as f:json.dump({"heading_only_twins":2,"heading_only_max_correct_full_conclusions":2,"rows":rows},f,indent=2)
if __name__=="__main__":
    if "--dry-run" in sys.argv:
        fs=fixtures()
        assert len(fs)==8
        assert all(prompt(fs[x],True)==prompt(fs[x+1],True) for x in (0,4))
        print("8 cases / 2 same-heading opposite-answer twins")
    else:run()
