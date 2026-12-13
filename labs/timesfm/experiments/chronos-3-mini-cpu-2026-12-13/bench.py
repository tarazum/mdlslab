"""Bounded CPU experiment; all observations and future schedules are synthetic."""
import argparse
import importlib.metadata
import json
import os
import platform
import resource
import time

import numpy as np

SEED, CONTEXT, HORIZON = 6743, 336, 24
Q = np.array([.1, .5, .9])
MODELS = {"chronos": "amazon/chronos-3-mini",
          "timesfm": "google/timesfm-2.5-200m-pytorch"}


def fixture():
    rng = np.random.default_rng(SEED)
    t = np.arange(70 * 24)
    flags = ((t // 24 % 3 == 0) & (t % 24 >= 10) & (t % 24 < 15)).astype(float)
    noise = rng.normal(0, 1.65, len(t))
    for i in range(1, len(noise)):
        noise[i] += .45 * noise[i-1]
    y = 40 + 7 * np.cos(2*np.pi*(t-14)/24) + 2*np.sin(2*np.pi*t/168)
    y += 11 * flags + noise
    return y, flags, list(range(45*24, 69*24, 24))


def score(y, q):
    if q.shape != (len(y), len(Q)) or not np.isfinite(q).all() or (np.diff(q, axis=1)<-1e-6).any():
        raise ValueError("invalid or crossing quantiles")
    diff = y[:, None] - q
    return {"pinball": float(np.maximum(Q*diff, (Q-1)*diff).mean()),
            "coverage": float(((y >= q[:,0]) & (y <= q[:,2])).mean()),
            "width": float((q[:,2]-q[:,0]).mean())}


def predictors(arm, snapshot=None):
    tag, _, mode = arm.partition("-")
    event = mode == "event"
    if tag == "naive":
        def pred(hist, flags, a):
            res = hist[24:] - hist[:-24]
            return hist[-24:, None] + np.quantile(res, Q)[None,:]
        return pred
    if tag == "regression":
        def pred(hist, flags, a):
            x = np.eye(24)[np.arange(a-len(hist), a+HORIZON)%24]
            if event:
                x = np.column_stack([x, flags])
            # Estimate residual quantiles on the last week, excluded from coefficient fit.
            split = len(hist)-7*24
            beta = np.linalg.lstsq(x[:split], hist[:split], rcond=None)[0]
            res = hist[split:] - x[split:len(hist)] @ beta
            return (x[len(hist):] @ beta)[:,None] + np.quantile(res, Q)[None,:]
        return pred
    import torch
    torch.set_num_threads(int(os.environ.get("OMP_NUM_THREADS", "2")))
    if tag == "chronos":
        import pandas as pd
        from chronos import Chronos3Pipeline
        mod = Chronos3Pipeline.from_pretrained(snapshot or MODELS[tag], device_map="cpu")
        def pred(hist, flags, a):
            times = pd.date_range("2020-01-01", periods=len(hist)+HORIZON, freq="h")
            ctx = pd.DataFrame({"id": "synthetic", "timestamp": times[:len(hist)], "target": hist})
            fut = None
            if event:
                ctx["event"] = flags[:len(hist)]
                fut = pd.DataFrame({"id":"synthetic", "timestamp":times[len(hist):], "event":flags[len(hist):]})
            got = mod.predict_df(ctx, future_df=fut, prediction_length=HORIZON, quantile_levels=Q.tolist(), id_column="id")
            return got[["0.1","0.5","0.9"]].to_numpy()
        return pred
    if tag == "timesfm":
        import timesfm
        mod = timesfm.TimesFM_2p5_200M_torch.from_pretrained(snapshot or MODELS[tag], torch_compile=False)
        mod.compile(timesfm.ForecastConfig(max_context=CONTEXT, max_horizon=HORIZON,
                    normalize_inputs=True, use_continuous_quantile_head=True,
                    fix_quantile_crossing=True, return_backcast=event))
        def pred(hist, flags, a):
            if event:
                _, q = mod.forecast_with_covariates(
                        inputs=[hist], dynamic_numerical_covariates={"event":[flags]},
                        xreg_mode="xreg + timesfm", normalize_xreg_target_per_input=True, force_on_cpu=True)
            else:
                _, q = mod.forecast(horizon=HORIZON, inputs=[hist])
            return np.asarray(q)[0][:,[1,5,9]]
        return pred
    raise ValueError(arm)


def run(arm, smoke, snapshot):
    t0 = time.perf_counter()
    predict = predictors(arm, snapshot)
    load_s = time.perf_counter()-t0
    y, event, windows = fixture()
    if smoke:
        windows = windows[:2]
    rows = []
    for a in windows:
        hist, flags = y[a-CONTEXT:a].copy(), event[a-CONTEXT:a+HORIZON].copy()
        t = time.perf_counter()
        quant = predict(hist, flags, a)
        infer_s = time.perf_counter()-t
        rows.append({"origin":a, "event":bool(event[a:a+HORIZON].any()),
                     **score(y[a:a+HORIZON], quant), "infer_s":infer_s})
    versions = {}
    for package in ("numpy","pandas","torch","chronos-forecasting","timesfm","jax","scikit-learn"):
        try:
            versions[package] = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            pass
    return {"arm":arm, "smoke":smoke, "load_s":load_s, "peak_rss_mib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
            "model_revision":os.environ.get("MODEL_REVISION"),"python":platform.python_version(),
            "machine":platform.machine(),"threads":os.environ.get("OMP_NUM_THREADS","2"),
            "versions":versions,"windows":rows}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("arm", choices=["naive","regression","regression-event","chronos","chronos-event","timesfm","timesfm-event"])
    p.add_argument("--smoke", action="store_true")
    p.add_argument("--snapshot", help="Local model directory pinned to a revision")
    args = p.parse_args()
    print(json.dumps(run(args.arm, args.smoke, args.snapshot), indent=2, allow_nan=False))
