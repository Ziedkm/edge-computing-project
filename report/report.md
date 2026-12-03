<!-- Purpose: present the final routing-policy study, validation, results, and limitations from saved simulation outputs. -->
# Routing in Heterogeneous Edge Clouds

> Status: final simulation results are available in `results/final/`, with figures
> in `figures/` and the summary table in `tables/summary_metrics.csv`.

## Abstract

This study compares Round Robin (RR), Join the Shortest Queue (JSQ), and Power of
Two Choices (P2C) in a simulated heterogeneous edge-cloud system. Tasks arrive
according to a Poisson process, may require remote data transfer before
computation, and run at three cloudlets with capacities 1, 2, and 4 work units/s.
Across arrival rates 1–5 tasks/s and five replications, JSQ produced the lowest
mean response time, p95 response time, and deadline-violation percentage at every
tested load. RR was competitive only at the lowest load and degraded sharply as
load increased.

## 1. System model

Three cloudlets have one computation resource each and unlimited FIFO waiting
buffers:

| Cloudlet | Capacity (work units/s) | Outbound bandwidth (MB/s) | Inbound bandwidth (MB/s) |
| --- | ---: | ---: | ---: |
| A | 1 | 10 | 10 |
| B | 2 | 10 | 10 |
| C | 4 | 10 | 10 |

Arrivals are Poisson with rate Λ. Source cloudlet, workload, and data size are
sampled independently:

- Source probabilities: A = 0.6, B = 0.3, C = 0.1.
- Workload: Exponential with rate 2, mean 0.5 work units.
- Data size: Uniform on [1, 5] MB.

A task is routed once on arrival. Remote transfer time is
`d / min(source outbound, destination inbound)`; local transfer time is zero.
Transfers are independent and overlap with each other and with computation.
At data-ready time, a task enters its destination's FIFO computation queue.
FIFO order is `(ready_time, task_id)`. A cloudlet computes one task at a time,
and computation ends at `finish = start + workload / capacity`.

## 2. Implementation and reproducibility

The simulator uses a discrete-event heap with deterministic priorities:

1. Computation completion.
2. Data ready.
3. External arrival.

Thus a completion frees a cloudlet before an arrival at the same timestamp, and
data-ready ordering is applied before external arrivals. Unfinished counts include
transferring, waiting, and computing tasks. Routing reads the counts before adding
the arriving task, then increments the destination count. Counts are decremented
only when computation completes.

The experiment uses:
- 10,000 warm-up arrivals.
- 50,000 measured arrivals per run.
- Five independent replications.
- One common exogenous task stream per replication and arrival rate.
- Separate routing RNGs for each policy.
- A 1-second deadline measured from external arrival.
- A 95th percentile computed within each run, then summarized across runs.

Run commands:

```powershell
.\.venv\Scripts\python.exe -m edge_sim run --config configs/experiment.yaml --output results/final
.\.venv\Scripts\python.exe -m edge_sim summarize --input results/final --output report
```

Reproducibility metadata, including the configuration and task/routing seeds, is
stored in `results/final/metadata.json`.

## 3. Analytical validation

Transfers were disabled and one cloudlet with capacity 1 was used. With workload
rate 2, the service rate is μ = 2 tasks/s. The theoretical values are:

- `E[W] = rho / (mu - lambda)`
- `E[T] = 1 / (mu - lambda)`

| rho | λ | E[W] (s) | Simulated W (s) | Error | E[T] (s) | Simulated T (s) | Error |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0.20 | 0.4 | 0.125 | 0.123 | 1.71% | 0.625 | 0.622 | 0.51% |
| 0.50 | 1.0 | 0.500 | 0.490 | 1.91% | 1.000 | 0.989 | 1.06% |
| 0.70 | 1.4 | 1.167 | 1.124 | 3.69% | 1.667 | 1.623 | 2.65% |
| 0.85 | 1.7 | 2.833 | 2.634 | 7.04% | 3.333 | 3.133 | 6.02% |

The highest load exceeds the diagnostic 5% threshold at the nominal validation
sample size. A sensitivity rerun at rho = 0.85 reduced the errors below 4%:

| Warm-up | Measured | Replications | Waiting error | Response error |
| ---: | ---: | ---: | ---: | ---: |
| 50,000 | 100,000 | 5 | 3.06% | 2.62% |
| 10,000 | 100,000 | 10 | 3.46% | 2.96% |

This points to warm-up/sample variability rather than a defect in the event
ordering. The final experiment still uses the checked-in 10k/50k protocol; the
validation result should be read with that limitation.

## 4. Results

All 5 arrival rates × 3 policies × 5 replications produced valid run records.
The figures below show the mean, p95, and deadline-violation results.

![Mean response time versus arrival rate](figures/mean_response_vs_arrival_rate.png)

![Mean p95 response time versus arrival rate](figures/mean_p95_response_vs_arrival_rate.png)

![Deadline violation percentage versus arrival rate](figures/deadline_violations_vs_arrival_rate.png)

| Rate | Policy | Mean response (s) | SD | Mean p95 (s) | SD | Violations (%) | SD | Mean violation count |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | JSQ | 0.490 | 0.001 | 1.188 | 0.006 | 7.88 | 0.11 | 3939.2 |
| 1 | P2C | 0.495 | 0.002 | 1.205 | 0.009 | 8.18 | 0.11 | 4089.8 |
| 1 | RR | 0.500 | 0.001 | 1.225 | 0.005 | 8.50 | 0.07 | 4251.2 |
| 2 | JSQ | 0.497 | 0.001 | 1.201 | 0.007 | 8.13 | 0.14 | 4067.4 |
| 2 | P2C | 0.510 | 0.003 | 1.257 | 0.012 | 8.95 | 0.16 | 4476.6 |
| 2 | RR | 0.533 | 0.003 | 1.357 | 0.023 | 10.25 | 0.18 | 5123.4 |
| 3 | JSQ | 0.513 | 0.002 | 1.259 | 0.016 | 8.99 | 0.16 | 4492.8 |
| 3 | P2C | 0.530 | 0.002 | 1.332 | 0.011 | 10.08 | 0.15 | 5037.6 |
| 3 | RR | 0.589 | 0.005 | 1.611 | 0.030 | 13.25 | 0.27 | 6627.4 |
| 4 | JSQ | 0.534 | 0.002 | 1.342 | 0.012 | 10.19 | 0.11 | 5094.4 |
| 4 | P2C | 0.559 | 0.003 | 1.433 | 0.018 | 11.60 | 0.19 | 5798.0 |
| 4 | RR | 0.705 | 0.007 | 2.155 | 0.040 | 18.21 | 0.21 | 9104.2 |
| 5 | JSQ | 0.563 | 0.003 | 1.435 | 0.021 | 11.55 | 0.16 | 5774.8 |
| 5 | P2C | 0.590 | 0.003 | 1.540 | 0.008 | 13.14 | 0.23 | 6572.0 |
| 5 | RR | 1.040 | 0.038 | 3.963 | 0.172 | 25.80 | 0.52 | 12899.2 |

The exact values are saved in `tables/summary_metrics.csv`.

## 5. Discussion

JSQ performs best at every tested load. The gap is small at 1 task/s, where the
system is lightly utilized, and grows substantially at 5 tasks/s. At the highest
load, JSQ's mean response is 0.563 s versus 0.590 s for P2C and 1.040 s for RR.
Its p95 is 1.435 s versus 1.540 s for P2C and 3.963 s for RR. Its deadline
violation percentage is 11.55%, compared with 13.14% for P2C and 25.80% for RR.

The main explanation is the uneven cloudlet capacities. RR sends an equal share
of tasks to each destination, so the capacity-1 cloudlet becomes the bottleneck
while capacity-4 cloudlet C is underused. JSQ and P2C use queue counts to avoid
the busiest destinations. P2C is close to JSQ but slightly worse because it sees
only two randomly sampled cloudlets, so it occasionally makes a less informed
choice. Remote data transfer adds a fixed delay before computation, but its effect
is secondary to queueing at higher load.

The violation results follow the same ranking as mean and p95 response time.
Even at 1 task/s, roughly 8% of tasks exceed the 1-second deadline, because
transfer time plus service time can already exceed the deadline without long
queues. This highlights that the deadline concerns full completion, not just
queue waiting.

## 6. Limitations

- Synthetic Poisson arrivals, exponential workloads, and uniform data sizes.
- Fixed capacities and bandwidths; no real network congestion.
- Transfers are independent, with no shared-port contention.
- Unlimited FIFO buffers; no admission control or failures.
- No cost model or result-return delay.
- Five replications; the high-load validation showed sample sensitivity.
- Results describe this synthetic model, not a production deployment.

## 7. Conclusion

For this heterogeneous edge-cloud model, JSQ is the strongest of the three tested
policies across all required arrival rates. P2C is a close second, while RR is
competitive only at low load and becomes clearly worse as the system approaches
its slowest cloudlet's limit. The result is consistent with the intuition that
queue-aware routing avoids overloading the slow capacity-1 cloudlet.

## Reproduction

```powershell
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m edge_sim run --config configs/experiment.yaml --output results/final
.\.venv\Scripts\python.exe -m edge_sim summarize --input results/final --output report
```

Configuration snapshots and task/routing seeds are in
`results/final/metadata.json`.
