# TF-CHRONOS-JC: Calendar signals on post-training bike demand

**2026-12-13 · Public, non-commercial, exploratory CPU run.** Follow-up to the [synthetic comparison](../chronos-3-mini-cpu-2026-12-13/). Does Chronos-3 Mini improve on a cheap regression for an actual series, and does the holiday flag help either one?

## Data and protocol

- [Citi Bike System Data](https://citibikenyc.com/system-data), the operator’s seven Jersey City monthly trip archives for March through September 2025, used in accordance with its [data sharing policy](https://citibikenyc.com/data-sharing-policy). Counts are pickups per provider-local hour. Ride identifiers are used locally only to remove duplicate rows and discarded; no records, identifiers, station data, target counts or aggregate target series are included in this report or repository.
- The evaluated data are later than the **2025-01-15** training cutoff stated in the [pinned Amazon checkpoint’s training description](https://huggingface.co/amazon/chronos-3-mini/blob/5cb6b99d5bc3d8c2817dd54045e683835aba4746/TRAINING_DATA.md). This reduces direct target contamination given the publisher’s description, not an independent audit of the training corpus. Seoul’s older data were considered but dropped **before scoring** because the publisher lists a Seoul data source.
- Fixed last 140 complete days, 2025-05-13–2025-09-29 inclusive. Forecasts are made at local midnight, 24 hours at a time, with the same past 56 days per arm. March 9's clock change is outside the retained data, and September 30 is omitted to avoid a potentially incomplete end boundary: adjacent monthly files can contain prior-month starts. Every evaluation day contains published rides. No weather, disruptions, forecasts of weather, or future outcomes are used.
- The event-aware variants both get one binary flag from the [US OPM calendar](https://www.opm.gov/policy-data-oversight/pay-leave/federal-holidays/#url=2025). The flag identifies four federal holidays in this period; it does not mean all local employers or riders observed them. The no-holiday arms do not receive it. Last-week forecasts use the same hour seven days prior, with past week-over-week residuals for quantiles. Ridge uses a weekday/weekend × hour profile and local trend; coefficients are fit on the oldest 42 days and residual quantiles on the most recent 14 days; the holiday arm adds the binary flag. Chronos uses the pinned checkpoint without fine-tuning and passes the flag as a structured covariate.
- The 0.1, 0.5 and 0.9 forecast quantiles are clipped at zero for all methods. Mean pinball loss (three quantiles) and median-forecast MAE are in rides per hour; lower is better. Coverage refers to the nominal 80% interval. Within-run median time excludes each process's first inference and package/model acquisition, not a guarantee on another computer.

## Results

| Arm | Pinball all | Holiday (4 days) | Other (136 days) | MAE all | 80% coverage | Interval width | Median ms |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Last week | 11.31 | 21.30 | 11.01 | 31.17 | 81.5% | 95.7 | 0.14 |
| Ridge calendar regression | 10.00 | 22.05 | 9.64 | 29.10 | 77.7% | 85.3 | 0.56 |
| Ridge + holiday | 10.00 | 22.09 | 9.65 | 29.12 | 77.8% | 85.4 | 0.52 |
| Chronos-3 Mini | 7.72 | 18.27 | 7.41 | 22.87 | 85.3% | 82.4 | 57.92 |
| Chronos-3 Mini + holiday | 7.87 | 20.63 | 7.49 | 23.14 | 86.5% | 90.6 | 96.05 |

### Holiday dates (pinball loss, lower is better)

| Date | Ridge | Ridge + holiday | Chronos | Chronos + holiday |
| --- | ---: | ---: | ---: | ---: |
| 2025-05-26 | 21.64 | 21.64 | 19.07 | 26.43 |
| 2025-06-19 | 16.53 | 16.51 | 18.73 | 14.38 |
| 2025-07-04 | 25.00 | 25.21 | 15.05 | 12.99 |
| 2025-09-01 | 25.02 | 25.02 | 20.22 | 28.72 |

## Interpretation

- **Ridge calendar regression:** the holiday flag changed loss from 22.05 to 22.09 on holiday days (0.2% higher).
- **Ridge calendar regression:** the holiday flag changed loss from 10.00 to 10.00 on all days (0.0% higher).
- **Chronos-3 Mini:** the holiday flag changed loss from 18.27 to 20.63 on holiday days (12.9% higher).
- **Chronos-3 Mini:** the holiday flag changed loss from 7.72 to 7.87 on all days (1.9% higher).
- Overall, **Chronos-3 Mini** had the lowest observed loss (7.72).
- On the four holidays, **Chronos-3 Mini** had the lowest observed loss (18.27).

This is a one-city result. Only four holiday tests are available and a 56-day context sometimes contains no earlier holiday; weather and unannounced service changes are absent from all predictors. Adjacent windows share history. Do not read any holiday ranking as a general conclusion. Next test, if warranted: predeclare more event dates across several independent post-cutoff systems, with holiday type and calendar availability fixed before scoring.

## Reproduce and resume

Run `bash run.sh` with Linux x86-64, Python 3.12, curl and Bash. It obtains publisher-hosted archives and the pinned Apache-2.0 [Chronos checkpoint](https://huggingface.co/amazon/chronos-3-mini); the dataset terms are separate. The code checks archive SHA-256 values and includes an offline CPU inference stage. The run used Debian 13, AMD EPYC 9V74 cloud CPU, 2 compute threads, PyTorch 2.9.1+cpu and Chronos 3.0.0. No API key or GPU. Re-run with the same output folder to continue; each arm checks code, dataset, dependencies and chronological prefix before trusting a saved checkpoint. To repeat timings from scratch, use a fresh output folder. Timings can vary and may include a process restart if the run was resumed.

[Window-level scores, inputs' hashes and version metadata](../../results/chronos-citi-jc-2026-12-13.json). No source CSV is redistributed.
