<!-- Purpose: concise project overview for the teacher; detailed setup is in RUNNING.md. -->
# Routing in Heterogeneous Edge Clouds

For setup, testing, simulation, and result generation, read [RUNNING.md](RUNNING.md) first.

## Project summary

This project compares three task-routing policies in a simulated edge-computing
system:

- Round Robin (RR)
- Join the Shortest Queue (JSQ)
- Power of Two Choices (P2C)

Each task arrives at a source cloudlet, may require a data transfer to its
destination, waits in a FIFO queue, and then runs on a cloudlet with limited
capacity. The study measures mean response time, p95 response time, and the
percentage of tasks that exceed a one-second deadline.

The final study contains 75 simulation runs: five arrival rates, three policies,
and five replications. JSQ had the lowest mean response time, p95 response time,
and deadline-violation percentage at every tested arrival rate.

## Start here

Read the complete setup and execution guide:

```text
RUNNING.md
```

It explains how to download the project, create the Python environment, install
dependencies, run the tests, run the simulator, validate the model, and
regenerate the figures and tables.

A short version:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe -m pip install -e ".[dev]" --no-deps
.\.venv\Scripts\python.exe -m pytest -q
```

Expected test result:

```text
333 passed
```

## Simulation model

There are three cloudlets. Each has one computation resource and an unlimited
FIFO queue.

| Cloudlet | Capacity (work units/s) | Outbound bandwidth (MB/s) | Inbound bandwidth (MB/s) |
| --- | ---: | ---: | ---: |
| A | 1 | 10 | 10 |
| B | 2 | 10 | 10 |
| C | 4 | 10 | 10 |

Tasks arrive as a Poisson process. The source cloudlet is sampled with
probabilities A = 0.6, B = 0.3, C = 0.1. Workloads are exponential with mean 0.5
work units, and data sizes are uniform from 1 to 5 MB.

A remote task waits for its data to arrive before computation. Transfers are
independent and can overlap with computation. Computation at a cloudlet is
non-preemptive and FIFO by data-ready time, with task ID breaking ties.

## Routing policies

RR sends consecutive arrivals to A, B, C, A, B, C, and so on.

JSQ sends each task to the cloudlet with the fewest unfinished tasks. The count
includes tasks that are transferring, waiting, or computing. Ties are broken
randomly.

P2C samples two distinct cloudlets and sends the task to the one with the smaller
unfinished count. Ties are broken randomly.

## Measurement and validation

The first 10,000 arrivals are warm-up and are not counted. The next 50,000
arrivals are measured. Background arrivals continue until all measured tasks
finish, but those background tasks are not included in the statistics.

For each run, the project reports:

- mean waiting time
- mean response time
- p95 response time within the run
- deadline violations, using response time greater than 1 second
- sample standard deviation across the five replications

The single-cloudlet case was also checked against M/M/1 theory. At the nominal
validation sample size, the waiting-time error was 1.7%, 1.9%, 3.7%, and 7.0% for
loads 0.2, 0.5, 0.7, and 0.85. A larger validation sample reduced the highest-load
error below 4%. The report records this sensitivity.

## Final result

At the highest required arrival rate, 5 tasks/s:

| Policy | Mean response (s) | Mean p95 (s) | Deadline violations |
| --- | ---: | ---: | ---: |
| JSQ | 0.563 | 1.435 | 11.55% |
| P2C | 0.590 | 1.540 | 13.14% |
| RR | 1.040 | 3.963 | 25.80% |

JSQ is the best policy in this model. P2C is close. RR is competitive only at low
load and becomes clearly worse as load increases, because it sends an equal share
of work to the slow capacity-1 cloudlet.

## Report and deliverables

The full report is:

```text
report/report.md
```

It contains the system model, implementation notes, validation table, all three
required figures, the 15-row policy comparison table, discussion, and
limitations.

Generated results:

```text
results/final/runs.csv
results/final/summary.csv
results/final/metadata.json
results/validation/mm1_summary.csv
```

Report figures and table:

```text
report/figures/mean_response_vs_arrival_rate.png
report/figures/mean_p95_response_vs_arrival_rate.png
report/figures/deadline_violations_vs_arrival_rate.png
report/tables/summary_metrics.csv
```

The raw results directory is generated locally and is not stored in Git. The
report, figures, and summary table are included in the repository.

## Main commands

Run the full study:

```powershell
.\.venv\Scripts\python.exe -m edge_sim run --config configs\experiment.yaml --output results\final
```

Regenerate figures and tables:

```powershell
.\.venv\Scripts\python.exe -m edge_sim summarize --input results\final --output report
```

Run the M/M/1 validation:

```powershell
.\.venv\Scripts\python.exe -m edge_sim validate --config configs\validation.yaml --output results\validation
```

For a smaller smoke test, use `--warmup-arrivals`, `--measured-arrivals`, and
`--replications`.

## Repository layout

```text
src/edge_sim/
  config.py        configuration loading and validation
  models.py        task, cloudlet, and result records
  workload.py      reproducible task generation
  policies.py      RR, JSQ, P2C
  simulator.py     event engine and measurement
  experiments.py   experiment matrix and saved outputs
  metrics.py       per-run and aggregate statistics
  validation.py    M/M/1 comparison
  plotting.py      figures
  __main__.py      command-line interface

tests/             automated tests
configs/           experiment and validation settings
report/            final report, figures, and table
results/           generated outputs, ignored by Git
```

## Limitations

The study uses synthetic arrivals, workloads, and data sizes. Transfers are
independent, queues are unlimited, and there are no failures or admission
controls. Results describe this model and should not be presented as measurements
of a production edge deployment.

## Documentation

- `RUNNING.md` - complete download, setup, testing, simulation, and troubleshooting guide.
- `report/report.md` - final report and results.
- `routing project edge computing.md` - supplied assignment description.
