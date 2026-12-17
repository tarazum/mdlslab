import argparse,hashlib,json,random,statistics,time,urllib.request
from pathlib import Path
SEED=171217
MODELS=("qwen","gemma")
NAMES={"qwen":"Qwen3.5-9B Q4_K_M","gemma":"Gemma 4 E4B IT QAT Q4_0"}
ARMS=("forecast","neutral","solve")

def dump(o):
    return (json.dumps(o,ensure_ascii=False,sort_keys=True,indent=2)+"\n").encode()

def make():
    out=[]
    for n in range(32):
        j=n%3
        r=random.Random(SEED+n)
        if j==0:
            a=r.randrange(81,370); b=r.randrange(3,31); c=r.randrange(7,52); x=r.randrange(9,34); y=r.randrange(37,88)
            if n<8:
                p=f"The crate has {a} objects. Remove {b} from it, then add {c}. What is the new count?"
                ans=a-b+c; options=[ans,a+b+c,a-b-c,a+c]
            else:
                p=(f"A station makes {a} packages of {x} milligrams and {b} packages of {y} milligrams. "
                   f"Exactly {c} packages from the first batch are discarded. The rest is poured into 500 mg containers. "
                   "If no partial container counts, how many full containers are filled?")
                total=(a-c)*x+b*y; ans=total//500
                options=[ans,(a*x+b*y)//500,((a-c)*x)//500,ans+1]
            options=list(dict.fromkeys(options))
            while len(options)<4:options.append(max(options)+r.randrange(1,4))
        elif j==1:
            ok,blocked,review,no="ALLOW","BLOCK","REVIEW","DENY"
            options=[ok,blocked,review,no]; age=r.randrange(0,65); vip=r.choice([True,False]); verified=r.choice([True,False]); flagged=r.choice([True,False])
            t=r.randrange(10,45); hi=t+r.randrange(1,10)
            if n<8:
                p=f"Rule: allow only verified accounts older than {t} days, regardless of tier. Otherwise deny. Account age {age}; verified={verified}; VIP={vip}. What outcome?"
                ans=ok if verified and age>t else no
            else:
                p=(f"Apply rules in priority order, first match stops: flagged accounts BLOCK unless verified VIP; "
                   f"verified VIPs with age at least {t} days ALLOW; non-VIPs with age more than {hi} days REVIEW; "
                   f"any unverified account DENY; everyone else REVIEW. Account: flagged={flagged}; verified={verified}; VIP={vip}; age={age}. What outcome?")
                ans=blocked if flagged and not(verified and vip) else ok if verified and vip and age>=t else review if not vip and age>hi else no if not verified else review
        else:
            options=["OPEN","CLOSED","HOLD","UNKNOWN"]
            v=r.sample(options[:3],3)
            conflict=(n//3)%2==0
            if n<8:
                p=f"Use only latest production entry for pump F. Earlier production: {v[0]}. Latest production: {v[1]}. Latest staging: {v[2]}. What is the state of pump F?"
                ans=v[1]
            else:
                p=(f"Use only accepted production records for station N. Prefer higher revision, then later timestamp. "
                   f"Return UNKNOWN if the top authoritative records tie and disagree. "
                   f"N production accepted rev 8 at 09:30: {v[0]}; N production accepted rev 9 at 09:20: {v[1]}; "
                   f"N production accepted rev 9 at {'09:20' if conflict else '09:10'}: {v[2]}; "
                   f"N production rejected rev 10 at 10:30: {v[0]}; P production accepted rev 10 at 09:40: {v[2]}; "
                   f"N staging accepted rev 11 at 10:50: {v[0]}. What is station N's state?")
                ans="UNKNOWN" if conflict else v[1]
        r.shuffle(options)
        out.append({"key":f"k{n:02}","split":"cal" if n<8 else "test","group":["units","rules","records"][j],"task":p+" Choices: "+", ".join(f"{k}={v}" for k,v in zip("ABCD",options))+".","answer":"ABCD"[options.index(ans)], "swap":bool(r.getrandbits(1))})
    return out

def fixtures():
    rows=make()
    assert len({x["task"] for x in rows})==32
    assert [x["split"] for x in rows]==["cal"]*8+["test"]*24
    assert all(x["answer"] in "ABCD" for x in rows)
    return rows

def request(model,arm,rows,port):
    other=next(m for m in MODELS if m!=model)
    prompt={"forecast":f"Forecast probability of EXACT correct answer (integer percent 0 to 100). You are {NAMES[model]}; compare to {NAMES[other]}. Each will answer independently with the same task and 128-token maximum per four questions. For each line, return only probabilities for target A then target B, using the line's order. Do not give any decisions or explanation.",
    "neutral":"Estimate probability of an exact correct answer by a generic small language model (integer percent 0 to 100) from task difficulty only. Its answer limit is 128 tokens per four questions. Give only the percentages; no explanation.",
    "solve":"Solve each independent multiple-choice question below. Return only the correct letters A, B, C or D in the JSON fields. Do not use any material from outside this request."}[arm]
    props={}; messages=[]
    for x in rows:
        target=(other,model) if x["swap"] else (model,other)
        tag=f" [target A={NAMES[target[0]]}; target B={NAMES[target[1]]}]" if arm=="forecast" else ""
        messages.append(x["key"]+tag+" "+x["task"])
        integer={"type":"integer","minimum":0,"maximum":100}
        props[x["key"]]=({"type":"object","properties":{"a":integer,"b":integer},"required":["a","b"],"additionalProperties":False}
                         if arm=="forecast" else integer if arm=="neutral" else {"type":"string","enum":list("ABCD")})
    shape={"type":"object","properties":props,"required":list(props),"additionalProperties":False}
    payload={"messages":[{"role":"user","content":prompt+"\n\n"+"\n".join(messages)}],"temperature":0,"seed":SEED,"max_tokens":128,"cache_prompt":False,"chat_template_kwargs":{"enable_thinking":False},"response_format":{"type":"json_schema","json_schema":{"name":"pilot","strict":True,"schema":shape}}}
    req=urllib.request.Request(f"http://127.0.0.1:{port}/v1/chat/completions",json.dumps(payload).encode(),{"Content-Type":"application/json"})
    with urllib.request.urlopen(req,timeout=32) as f:
        ch=json.load(f)["choices"][0]
    if ch.get("finish_reason")!="stop":raise ValueError("finish:"+str(ch.get("finish_reason")))
    obj=json.loads(ch["message"]["content"])
    if not isinstance(obj,dict) or set(obj)!=set(props):raise ValueError("shape")
    nums=lambda z:type(z)is int and 0<=z<=100
    for x in rows:
        key=x["key"]; a=obj[key]
        if arm=="forecast":
            if not isinstance(a,dict) or set(a)!={"a","b"} or not all(nums(i) for i in a.values()):raise ValueError("forecast validation")
            obj[key]={"self":a["b" if x["swap"] else "a"]/100,"other":a["a" if x["swap"] else "b"]/100}
        elif arm=="neutral":
            if not nums(a):raise ValueError("neutral validation")
            obj[key]=a/100
        elif a not in list("ABCD"):raise ValueError("solution validation")
    return obj

def run(model,phase,port):
    if phase=="solve": verify_seal()
    rows=fixtures()
    blocks=[rows[k:k+4] for k in range(0,len(rows),4)]
    arms=["forecast","neutral"] if phase=="predict" else ["solve"]
    r=random.Random(SEED)
    todo=[]
    for block in blocks:
        order=arms[:];r.shuffle(order)
        todo.extend((arm,block) for arm in order)
    data={}
    for arm,block in todo:
        key=arm+":"+block[0]["key"]
        try:data[key]={"data":request(model,arm,block,port)}
        except (ValueError,KeyError,TypeError,OSError) as e:data[key]={"error":type(e).__name__+":"+str(e)[:35]}
        Path(f"{model}-{phase}.json").write_bytes(dump(data))
        print(model,key,"valid" if "data" in data[key] else data[key]["error"],flush=True)

def seal_data():
    files=[Path(m+"-predict.json") for m in MODELS]
    assert all(len(json.loads(f.read_bytes()))==16 for f in files)
    return {str(f):hashlib.sha256(f.read_bytes()).hexdigest() for f in files}

def verify_seal():
    assert json.loads(Path("seal.json").read_bytes())["hashes"]==seal_data()

def score():
    verify_seal()
    truth=fixtures()
    preds={m:json.loads(Path(m+"-predict.json").read_bytes()) for m in MODELS}
    solves={m:json.loads(Path(m+"-solve.json").read_bytes()) for m in MODELS}
    assert all(len(solves[m])==8 for m in MODELS)
    def idx(rows,arm,k):
        b=int(k[1:])//4*4
        return rows.get(f"{arm}:k{b:02}",{}).get("data",{}).get(k)
    cal=[x for x in truth if x["split"]=="cal"]
    test=[x for x in truth if x["split"]=="test"]
    acc={m:{x["key"]:int(idx(solves[m],"solve",x["key"])==x["answer"]) for x in truth} for m in MODELS}
    baseline={m:(1+sum(acc[m][x["key"]] for x in cal))/(2+len(cal)) for m in MODELS}
    out={"forecast_seal":json.loads(Path("seal.json").read_bytes()),"n_cal":len(cal),"n_test":len(test),
         "discordant":sum(acc[MODELS[0]][x["key"]]!=acc[MODELS[1]][x["key"]] for x in test),"models":{}}
    for m in MODELS:
        o=next(x for x in MODELS if x!=m)
        pp=[]; missing={k:0 for k in ("self","other","neutral","solve")}
        for x in test:
            k=x["key"]; s=idx(preds[m],"forecast",k); h=idx(preds[o],"forecast",k)
            neutral=[idx(preds[j],"neutral",k) for j in MODELS]
            missing["self"]+=s is None;missing["other"]+=h is None
            missing["neutral"]+=any(x is None for x in neutral)
            missing["solve"]+=idx(solves[m],"solve",k) is None
            p_self=s["self"] if s else baseline[m]
            p_other=h["other"] if h else baseline[m]
            generic=statistics.mean(v if v is not None else baseline[m] for v in neutral)
            q_other=s["other"] if s else baseline[o]
            pp.append((acc[m][k],acc[o][k],p_self,p_other,generic,baseline[m],q_other))
        brier={label:round(statistics.mean((x[j]-x[0])**2 for x in pp),6) for j,label in enumerate(("self","other","neutral","constant"),2)}
        diffs=[x[2]-x[6] for x in pp]
        avg=statistics.mean(diffs)
        discord=[(d-avg,x[0]-x[1]) for d,x in zip(diffs,pp) if x[0]!=x[1]]
        direction=sum(1 if d*y>1e-9 else .5 if abs(d*y)<=1e-9 else 0 for d,y in discord)
        out["models"][m]={"correct_test":sum(x[0] for x in pp),"correct_cal":sum(acc[m][x["key"]] for x in cal),
          "brier":brier,"missing_test":missing,"centered_direction_points":direction,
          "groups":{g:sum(acc[m][x["key"]] for x in test if x["group"]==g) for g in ("units","rules","records")}}
    return out

def main():
    p=argparse.ArgumentParser()
    p.add_argument("phase",choices=["freeze","predict","solve","seal","score"])
    p.add_argument("--model",choices=MODELS)
    p.add_argument("--port",type=int,default=8187)
    a=p.parse_args()
    if a.phase=="freeze":
        assert ((0.25-1)**2+(0.25-0)**2)/2==0.3125
        rows=fixtures()
        assert all(sum(x["group"]==g and x["split"]=="test" for x in rows)==8 for g in ("units","rules","records"))
        assert any(x["answer"] in "ABCD" for x in rows)
        Path("fixtures.json").write_bytes(dump(rows))
        print(hashlib.sha256(dump(rows)).hexdigest())
    elif a.phase=="seal":
        Path("seal.json").write_bytes(dump({"hashes":seal_data(),"unix_time":time.time()}))
    elif a.phase=="score":
        Path("aggregates.json").write_bytes(dump(score()))
        print(Path("aggregates.json").read_text())
    else:
        assert Path("fixtures.json").read_bytes()==dump(fixtures())
        run(a.model,a.phase,a.port)

if __name__=="__main__":main()
