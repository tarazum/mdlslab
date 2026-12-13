# TF-CHRONOS-CPU: Scheduled events in a synthetic forecast

**2026-12-13 · Completed exploratory CPU run.** Can the models use a known upcoming event to improve probabilistic forecasts, and does either beat a simple model given the same information?

## Method

One seeded hourly synthetic series contains daily and weekly cycles, autocorrelated noise, and a five-hour load increase every third day. From each of 24 consecutive daily origins, the models read the preceding 336 hours and estimate quantiles 0.1/0.5/0.9 for the next 24 hours. The 24 outcome windows do not overlap; eight contain events. Their historical contexts do overlap. No future target was supplied. Both event-aware model arms get exactly the same past and known-future flag: Chronos uses a structured covariate; TimesFM fits XReg before forecasting the residuals. Neither uses a text encoder or hosted inference.

The controls are a previous-day seasonal forecast and hour-of-day regression, with and without the same flag. Seasonal quantiles use past one-day errors. Regression uses the first week of each context for coefficients and the final week for empirical residual quantiles. No hyperparameter selection used the evaluation windows.

Mean pinball loss averages errors over all three quantiles and horizons (lower is better). Coverage is the fraction inside the nominal 80% interval; the width is in synthetic load units. Error statistics below give equal weight to each day; timing is the median after the first forecast in each fresh process. Peak RSS includes model, Python and supporting libraries, not just weights.

## Measured results

| Arm | Loss, all | Loss, event days | Loss, ordinary days | 80% coverage | Interval width | Warm ms | Peak RSS MiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Previous day | 1.236 | 1.373 | 1.167 | 78.1% | 9.85 | 0.04 | 31 |
| Hour-of-day regression | 0.870 | 1.103 | 0.753 | 76.6% | 7.63 | 0.12 | 33 |
| Hour-of-day regression + event | 0.620 | 0.633 | 0.614 | 77.8% | 6.06 | 0.13 | 33 |
| Chronos-3 Mini | 0.619 | 0.722 | 0.567 | 84.0% | 7.20 | 96.63 | 643 |
| Chronos-3 Mini + event | 0.530 | 0.521 | 0.535 | 85.4% | 6.24 | 184.41 | 644 |
| TimesFM 2.5 | 0.859 | 1.149 | 0.714 | 73.1% | 6.83 | 333.90 | 1984 |
| TimesFM 2.5 + event (XReg) | 0.619 | 0.748 | 0.554 | 77.8% | 5.84 | 374.23 | 1984 |

## What this run supports

- On event days, giving **Chronos-3 Mini** the planned event changed loss from 0.722 to 0.521 (27.9% lower).
- On event days, giving **TimesFM 2.5** the planned event changed loss from 1.149 to 0.748 (34.9% lower).
- On event days, giving **Hour-of-day regression** the planned event changed loss from 1.103 to 0.633 (42.6% lower).
- With the same flag, **Chronos-3 Mini + event** had the lowest overall loss in this run. Its loss was 14.4% lower than TimesFM + XReg and 14.5% lower than event-aware regression. The simple regression was nevertheless thousands of times faster on this small input; do not treat the cloud timing ratio as a deployment benchmark.

This is one synthetic generator, one seed and one cloud machine. The additive event was intentionally easy to describe and sometimes infer from past schedules. Coverage is descriptive, not a calibrated guarantee; adjacent windows share history. The test does not establish a production winner or predict performance on another CPU. Next useful check: repeat on a public non-financial series with independently known events, or a predeclared multi-seed fixture with irregular events and false alarms. Do not promote a model on this run alone.

## Reproduce

From this directory on Linux x86-64 with Python 3.12, Bash and curl: `bash run.sh`. It creates an isolated CPU-only environment, downloads exact upstream checkpoint revisions, runs both tests and all seven arms in separate processes, then prints JSON. Local scratch defaults to ignored `.run/`; the first run needs network access and several GB of disk, not an API key. The inference run used Debian 13, Python 3.12.16, AMD EPYC 9V74 cloud CPU, two compute threads, 9.7 GiB visible RAM and no GPU. Exact dependency versions are in [requirements.txt](requirements.txt) plus PyTorch 2.9.1+cpu in the runner. Weight transfers and package installs are excluded from inference times. Initial setup hit an extra that pulled CUDA libraries; the final runner uses CPU JAX directly for XReg.

- [Measurements for each scored window](../../results/chronos-3-mini-cpu-2026-12-13.json), including first prediction, load time and model revisions.
- [Amazon Chronos‑3 Mini](https://huggingface.co/amazon/chronos-3-mini) and [Google TimesFM 2.5 PyTorch](https://huggingface.co/google/timesfm-2.5-200m-pytorch), Apache-2.0 checkpoint sources. [Google's XReg documentation](https://github.com/google-research/timesfm/blob/master/timesfm-forecasting/references/data_preparation.md#covariates-xreg) describes the separate regression step.

The generator, code and metrics here contain no private inputs. No model weights are checked into Git.
