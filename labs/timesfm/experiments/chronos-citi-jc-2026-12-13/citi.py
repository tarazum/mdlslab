"""Walk-forward public Citi Bike JC forecast; restartable per-origin journal."""
import argparse
import csv
from datetime import datetime, timedelta
import hashlib
import importlib.metadata
import io
import json
import os
from pathlib import Path
import platform
import time
import zipfile

import numpy as np

CONTEXT, HORIZON, DAYS, CAL = 56*24, 24, 140, 14*24
Q = np.array([.1,.5,.9])
ARCHIVES = {
    "202503": "b26c1a82082d2d24c874b514de0e2b99c846f3c31492ee15441d5fae3aef0aff",
    "202504": "4a5f9ecf04410f8010fea27e6448e07061c0a40669424f8ce593b4737c6bf05e",
    "202505": "86ac38dbd61e35dcee351f8280836d8164257238d97f18ec14ed9915b5ed2de7",
    "202506": "a4f4fd5c3c92bffde1c950427582f635654dd29926dd53c458aa55598b1e8226",
    "202507": "84f69ef475f460d7e7f76d35f46287d8cdffba85c5c81dcdfb3fd327ee52822d",
    "202508": "908ebdebd8aec67dcf86d8afb13462070406569b1eb18ae623c596e163d21e7c",
    "202509": "df0838152df101009227cc3f7eca312c9f10a67c9b39e33edbba279d9a1f2bbb",
}
HOLIDAYS = {"2025-05-26","2025-06-19","2025-07-04","2025-09-01"}
REVISION = "5cb6b99d5bc3d8c2817dd54045e683835aba4746"
ARMS = ["weekly", "regression", "regression-holiday", "chronos", "chronos-holiday"]


def load(path):
    start, end = datetime(2025,3,10), datetime(2025,9,30)
    hours = int((end-start).total_seconds()//3600)
    t = [start+timedelta(hours=i) for i in range(hours)]
    y = np.zeros(hours,dtype=float)
    seen = set()
    for month, checksum in ARCHIVES.items():
        archive = path / (month+".zip")
        if hashlib.sha256(archive.read_bytes()).hexdigest()!=checksum:
            raise ValueError(f"unexpected bytes for {month}")
        with zipfile.ZipFile(archive) as z:
            with z.open(f"JC-{month}-citibike-tripdata.csv") as f:
                for row in csv.DictReader(io.TextIOWrapper(f,encoding="utf-8-sig")):
                    # Only use the provider's local pickup clock, with hour-level aggregation.
                    d = datetime.fromisoformat(row["started_at"][:19])
                    if start <= d < end:
                        if row["ride_id"] in seen:
                            continue
                        seen.add(row["ride_id"])
                        y[int((d-start).total_seconds()//3600)] += 1
    if (y.reshape(-1,24).sum(axis=1)==0).any():
        raise ValueError("unobserved whole day")
    return y, np.array([d.date().isoformat() in HOLIDAYS for d in t],dtype=float), t


def protocol(n):
    return list(range(n-DAYS*HORIZON,n,HORIZON))


def score(y, q):
    if q.shape!=(len(y),3) or not np.isfinite(q).all() or (np.diff(q,axis=1)<-1e-6).any():
        raise ValueError("invalid quantiles")
    delta = y[:,None]-q
    return (float(np.maximum(Q*delta,(Q-1)*delta).mean()),float(np.abs(delta[:,1]).mean()),
            float(((y>=q[:,0])&(y<=q[:,2])).mean()),float((q[:,2]-q[:,0]).mean()))


def regress(y, flags, times, event):
    if len(y)!=CONTEXT or len(times)!=CONTEXT+HORIZON or len(flags)!=len(times):
        raise ValueError("regression must receive only pre-origin target history")
    # Hour-of-day × weekday/weekend, local trend, and optional additive holiday effect.
    hour_group = [d.hour+24*(d.weekday()>=5) for d in times]
    cols = [np.eye(48)[hour_group], np.linspace(-1,1,len(times))[:,None]]
    if event:
        cols.append(flags[:,None])
    x = np.column_stack(cols)
    fit, past = x[:CONTEXT-CAL], x[CONTEXT-CAL:CONTEXT]
    beta = np.linalg.solve(fit.T@fit+np.eye(x.shape[1])*0.1,fit.T@y[:-CAL])
    err = y[-CAL:]-past@beta
    return np.maximum(0,(x[CONTEXT:]@beta)[:,None]+np.quantile(err,Q)[None,:])


def predictor(arm, snapshot):
    if arm=="weekly":
        return lambda y,h,t: np.maximum(0,y[-168:-144,None]+np.quantile(y[168:]-y[:-168],Q))
    event = arm.endswith("-holiday")
    if arm.startswith("regression"):
        return lambda y,h,t: regress(y,h,t,event)
    import pandas as pd
    import torch
    from chronos import Chronos3Pipeline
    torch.set_num_threads(int(os.environ.get("OMP_NUM_THREADS","2")))
    model = Chronos3Pipeline.from_pretrained(snapshot,device_map="cpu")
    def forecast(y,h,t):
        c = pd.DataFrame({"id":"jc","timestamp":t[:CONTEXT],"target":y})
        f = None
        if event:
            c["holiday"] = h[:CONTEXT]
            f = pd.DataFrame({"id":"jc","timestamp":t[CONTEXT:],"holiday":h[CONTEXT:]})
        p = model.predict_df(c,future_df=f,prediction_length=HORIZON,quantile_levels=Q.tolist(),id_column="id")
        return np.maximum(0,p[["0.1","0.5","0.9"]].to_numpy())
    return forecast


def metadata(arm, smoke):
    packages=("torch","numpy","pandas","chronos-forecasting","transformers")
    versions={}
    for key in packages:
        try:
            versions[key]=importlib.metadata.version(key)
        except importlib.metadata.PackageNotFoundError:
            pass
    return {"arm":arm,"smoke":smoke,"context_hours":CONTEXT,"horizon":HORIZON,"days":DAYS,"archive_sha256":ARCHIVES,
            "model_revision":REVISION if arm.startswith("chronos") else None,"python":platform.python_version(),
            "cpu_threads":os.environ.get("OMP_NUM_THREADS"),"versions":versions,
            "source_sha256":hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}


def run(args):
    y,h,t=load(args.data)
    origins=protocol(len(y))
    if args.smoke:
        origins=[next(a for a in origins if not h[a]),next(a for a in origins if h[a])]
    info=metadata(args.arm,args.smoke)
    rows=[]
    if args.output.exists():
        saved=json.loads(args.output.read_text())
        if saved["protocol"]!=info:
            raise ValueError("checkpoint does not match code/data/arm/environment")
        rows=saved["rows"]
        if [r["date"] for r in rows]!=[t[a].date().isoformat() for a in origins[:len(rows)]]:
            raise ValueError("invalid checkpoint sequence")
    if len(rows)==len(origins):
        return
    predict=predictor(args.arm,str(args.snapshot))
    for a in origins[len(rows):]:
        started=time.perf_counter()
        pred=predict(y[a-CONTEXT:a].copy(),h[a-CONTEXT:a+HORIZON].copy(),t[a-CONTEXT:a+HORIZON])
        elapsed=time.perf_counter()-started
        loss,mae,cov,width=score(y[a:a+HORIZON],pred)
        rows.append({"date":t[a].date().isoformat(),"holiday":bool(h[a]),"pinball":loss,"mae":mae,
                     "coverage":cov,"width":width,"seconds":elapsed})
        tmp=args.output.with_suffix(".tmp")
        tmp.write_text(json.dumps({"protocol":info,"rows":rows},allow_nan=False)+"\n")
        tmp.replace(args.output)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("arm",choices=ARMS)
    p.add_argument("--data",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--snapshot",type=Path,default=Path("model"))
    p.add_argument("--smoke",action="store_true")
    run(p.parse_args())
