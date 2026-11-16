<!-- Purpose: provide the report structure for model, validation, experiments, and conclusions; no simulation results have been produced yet. -->
# Routing in Heterogeneous Edge Clouds

> Status: report outline only. Fill results from validated simulation outputs,
> not from fixtures or smoke runs.

## 1. Objective and system model

Compare RR, JSQ, and P2C on cloudlets with capacities 1, 2, and 4 work units/s.
Describe independent transfers before computation, data-ready FIFO ordering,
and unfinished counts that include transferring, queued, and computing tasks.

## 2. Implementation and reproducibility

Document the event ordering, shared interfaces, seed-stream separation, Python
version, dependency lock, code revision, and exact execution commands.

## 3. Analytical validation

Disable transfers and use one cloudlet with capacity 1 and workload rate 2.
For utilization 0.2, 0.5, 0.7, and 0.85, compare simulated mean waiting and
response times with E[W] = rho / (mu - lambda) and E[T] = 1 / (mu - lambda).

Add the analytical comparison table and explain observed errors once available.

## 4. Experimental protocol

- Arrival rates: 1, 2, 3, 4, and 5 tasks/s; five independent replications.
- Same exogenous task stream across policies within each replication.
- Separate routing random streams; fresh policy state for every run.
- Provisional warm-up: 10,000 arrivals; measured cohort: 50,000 arrivals.
- Preserve state after warm-up; continue background arrivals until measured
  tasks complete. Exclude warm-up and background tasks from reported metrics.
- Deadline: 1 second from arrival; only response times strictly greater than
  1 second are violations.

Justify or revise warm-up/sample sizes after pilot and sensitivity checks.

## 5. Results

No experiment results are available yet. Add:

- Mean response time versus arrival rate, by policy.
- Within-run p95 response time summarized across replications.
- Deadline-violation percentage versus arrival rate.
- Violation-count table and sample standard deviations across the five runs.

Store selected final figures in `figures/` and tables in `tables/`.

## 6. Discussion and limitations

Explain observed effects of heterogeneous computation capacities, transfer
delays, and routing choices. Discuss independent-transfer and synthetic-workload
assumptions; do not claim policy rankings before analyzing results.

## 7. Conclusion

Summarize evidence-backed findings and reproducibility instructions after the
validation and experiment stages are complete.
