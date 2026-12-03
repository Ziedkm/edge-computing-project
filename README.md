# Routing in Heterogeneous Edge Clouds

![Python](https://img.shields.io/badge/Python-3.12%2B-3776AB?logo=python&logoColor=white)
![Project type](https://img.shields.io/badge/Project-discrete--event_simulation-7C3AED)
![Team](https://img.shields.io/badge/Team-3_people-0891B2)
![Status](https://img.shields.io/badge/Status-in_progress-F59E0B)

Compare **Round Robin (RR)**, **Join the Shortest Queue (JSQ)**, and **Power of Two Choices (P2C)** in a heterogeneous edge-computing system. The goal is a correct, reproducible comparison of response times and deadline violations—not to invent a new routing algorithm or make one policy win.

> **Current status:** the engine and analysis modules are present, and the complete suite passes with **318 tests**. See [Implementation status](#0-implementation-status) for done and remaining work.

**Source of truth:** [routing project edge computing.md](<routing project edge computing.md>). The assignment takes precedence if anything here conflicts with it. The PDF version is also included. The referenced reading, `hotpns16.pdf`, is not currently in this repository; obtain it and read Sections II–III before finalizing the model.

### Color guide

- 🔵 **Required:** specified by the assignment.
- 🟢 **Recommended:** practices that improve correctness and reproducibility.
- 🟡 **Decision / checkpoint:** agree on this before proceeding.
- 🔴 **Avoid:** mistakes that invalidate the comparison or expand the scope unnecessarily.

## Contents

0. [Implementation status](#0-implementation-status)
1. [Success criteria and scope](#1-success-criteria-and-scope)
2. [Exact simulation model](#2-exact-simulation-model)
3. [Routing policies](#3-routing-policies)
4. [Implementation structure and interfaces](#4-implementation-structure-and-interfaces)
5. [Environment and commands](#5-environment-and-commands)
6. [Three-person work split](#6-three-person-work-split)
7. [Step-by-step implementation plan](#7-step-by-step-implementation-plan)
8. [Validation and automated tests](#8-validation-and-automated-tests)
9. [Experiment protocol and statistics](#9-experiment-protocol-and-statistics)
10. [Outputs and presentation](#10-outputs-and-presentation)
11. [Reproducibility and collaboration](#11-reproducibility-and-collaboration)
12. [Final submission checklist](#12-final-submission-checklist)

## 0. Implementation status

**Last verified:** 27 November 2026. **Test suite:** 318 tests pass. Passing tests confirm that the implemented pieces behave as designed; they do **not** mean the policy comparison is complete, and they say nothing yet about which policy performs better.

### Implemented

| Area | Current state |
| --- | --- |
| Environment and packaging | Installable `src` package, pinned dependencies, pytest configured |
| Configuration | Strict YAML loading and validation for both checked-in config files |
| Shared records | `CloudletConfig`, `TaskSpec`, and `TaskResult` with derived durations |
| Setup CLI | `--help`, `--version`, and `check-config` |
| Task generation | Configuration-driven, repeatable Poisson stream with source, workload, and data size; dedicated tests |
| Routing policies | RR, JSQ, and P2C with rotation, tie, error, and non-mutation tests |
| Single-cloudlet simulator | Event-driven FIFO prototype with a hand-checked demo |
| Multi-cloudlet prototype | Routing, independent transfers, per-cloudlet FIFO, warm-up, measured cohort, background arrivals, and stopping |
| Analysis modules | Metrics, M/M/1 validation, and plotting modules implemented; validation and plotting run standalone but are not wired into the CLI |
| Test suite | 318 passing tests |

### Not implemented yet

| Area | Remaining work |
| --- | --- |
| Random streams | Identical external input per policy and independent routing streams in integrated runs |
| Validation | Choose final warm-up/measured settings from the sensitivity results and write the validation table |
| Experiment runner | 5 arrival rates × 3 policies × 5 replications = 75 saved runs |
| CLI execution | `run`, `validate`, and `summarize` subcommands |
| Outputs | Per-run CSV/JSON, metadata, figures, and tables |
| Report | Results, uncertainty, discussion, and limitations; `report/report.md` is still an outline |
| Remaining tests | End-to-end aggregation and clean-environment reproducibility |

### Latest validation run

The full `configs/validation.yaml` run completed with 10,000 warm-up and 50,000 measured tasks per replication. Waiting-time errors were **1.7%, 1.9%, 3.7%, and 7.0%** for `rho` 0.2, 0.5, 0.7, and 0.85. Response-time errors were **0.5%, 1.1%, 2.6%, and 6.0%**. The two `rho=0.85` errors exceed the 5% diagnostic threshold.

A sensitivity rerun at `rho=0.85` reduced both errors: **50,000 warm-up + 100,000 measured** gave **3.1% waiting** and **2.6% response** errors; **10,000 warm-up + 100,000 measured with 10 replications** gave **3.5%** and **3.0%**. This indicates a sample/warm-up effect rather than an engine defect. The final warm-up and sample sizes still need to be frozen by the team.

### Next step

1. Choose and freeze the final warm-up/measured settings; the sensitivity run supports 50k warm-up + 100k measured for the high load.
2. Integrate the measured engine with the experiment runner and saved outputs.
3. Add the CLI `run`, `validate`, and `summarize` commands, then produce figures and report results.
4. Pilot the full pipeline and audit a clean reproduction.

**No policy-comparison results have been produced yet.** Only the validation summary exists; do not fill the report from fixtures, smoke tests, or expected values.

## 1. Success criteria and scope

### 🔵 Required deliverables

| Deliverable | What a successful result contains |
| --- | --- |
| Configurable Python simulator | Correct event ordering, transfers, FIFO computation, all three policies, documented execution commands |
| Analytical validation | A short M/M/1 table comparing simulated and theoretical mean waiting and response times |
| Policy comparison | RR, JSQ, and P2C at arrival rates **1, 2, 3, 4, 5 tasks/s**, with **5 independent replications** each |
| Figures | Mean response time, p95 response time, and deadline-violation percentage versus arrival rate |
| Results table | Average violation counts and percentages, with sample standard deviations across replications |
| Discussion | Which policy performs better at each load, and how heterogeneous computation speeds and transfer delays explain the results |

### Keep the scope focused

- Use synthetic tasks, arrivals, workloads, and bandwidths; no real cloud accounts or network traffic are needed.
- Use a **discrete-event simulator**, not real-time sleeps, threads, or network requests.
- Use the standard library event heap; NumPy, pandas, and Matplotlib are sufficient for sampling, analysis, and plots.
- Do not implement cost optimization, admission control, a new routing policy, or the paper's scheduling algorithms.
- Separate variability and bandwidth sweeps are **not required**. Finish and verify the required study before considering any extras.
- 🟢 “Best results” means trustworthy results with justified conclusions, not selected seeds or settings that favor a preferred algorithm.

## 2. Exact simulation model

### 2.1 Cloudlets

Each cloudlet has **one non-preemptive computation resource** and an **unlimited FIFO waiting buffer**. Different cloudlets compute concurrently.

| Cloudlet | Capacity, work units/s | Outbound bandwidth, MB/s | Inbound bandwidth, MB/s |
| --- | ---: | ---: | ---: |
| A | 1 | 10 | 10 |
| B | 2 | 10 | 10 |
| C | 4 | 10 | 10 |

### 2.2 Task generation

For each external arrival, independently sample:

| Quantity | Distribution / value |
| --- | --- |
| Interarrival time | Exponential with mean `1 / arrival_rate` seconds |
| Source cloudlet | A: `0.6`, B: `0.3`, C: `0.1` |
| Workload | Exponential with rate `2`, i.e. **mean `0.5` work units** |
| Input-data size | Uniform between `1` and `5` MB |
| Deadline | `1.0` second from external arrival |

🟡 NumPy's exponential sampler takes **scale = mean**, not rate: use `scale=0.5` for workloads and `scale=1.0 / arrival_rate` for interarrival times. Use simulated seconds throughout; wall-clock runtime is a separate quantity.

### 2.3 Task lifecycle

Use these timestamps consistently:

| Symbol / field | Meaning |
| --- | --- |
| `a_i` / `arrival_time` | External arrival; choose the destination once here |
| `x_i` / `transfer_time` | Zero locally; otherwise `data_mb / min(source_out, destination_in)` |
| `r_i` / `ready_time` | `arrival_time + transfer_time`; join the computation queue here |
| `q_i` / `service_time` | `workload / destination_capacity` |
| `b_i` / `start_time` | Time computation actually starts |
| `f_i` / `finish_time` | `start_time + service_time` |

```mermaid
flowchart TD
    A[External task arrival] --> B[Choose destination once]
    B --> C{Destination equals source?}
    C -->|Yes| D[Data ready immediately]
    C -->|No| E[Independent transfer starts immediately]
    E --> D
    D --> F[Join destination FIFO queue]
    F --> G[Wait for computation resource]
    G --> H[Non-preemptive computation]
    H --> I[Record completion and metrics]
```

🔵 Model rules:

1. Accept every task and complete it, even after a missed deadline.
2. Data already exist at the source. Ignore mobile-to-source upload and result return.
3. Remote transfers start immediately, independently of all other transfers. **No shared bandwidth pool, network queue, or port contention.**
4. A task joins the computation queue only when its data are ready. Queue order is `(ready_time, task_id)`, **not external-arrival order**.
5. Transfers may overlap with computation, including computation at their destination.
6. A cloudlet can compute only one task at a time. No preemption or rerouting.

### 2.4 Event ordering and queue state

🟢 Use an event heap with deterministic keys such as `(time, priority, task_id)`. Document one consistent priority convention:

| Priority | Event | Main action |
| ---: | --- | --- |
| 0 | Computation completion | Decrement destination unfinished count, free its resource, start the next waiting task if any |
| 1 | Data ready | Enter the FIFO queue; start computation if the resource is idle |
| 2 | External arrival | Select destination from current state, increment its unfinished count, schedule data readiness |

- **Completions must be processed before external arrivals at the same timestamp.**
- Process simultaneous data-ready events by task ID so FIFO ties are deterministic.
- Local tasks become ready at the arrival timestamp; do not bypass older ready tasks.
- Increment the assigned destination's unfinished count immediately on routing, including while transferring.
- Decrement this count only on computation completion. Never count the task at both source and destination.
- For debugging, assert `unfinished = transferring + waiting + computing` at every destination.

🔴 Do not reserve a computation slot when a remote task is assigned. A later external arrival can become data-ready sooner and legitimately compute first.

## 3. Routing policies

| Policy | Required decision | Tie handling |
| --- | --- | --- |
| RR | Send successive arrivals to A, B, C, A, B, C, … | Not applicable; reset the pointer to A at the start of each replication |
| JSQ | Choose the minimum **assigned, unfinished task count** among all three destinations | Uniform random choice among all minima |
| P2C | Sample **two distinct** cloudlets uniformly without replacement; choose the one with the smaller assigned, unfinished count | Uniform random choice if the sampled counts are equal |

🔵 For JSQ and P2C, the count includes **transferring + waiting + computing** tasks. Read the state **before** adding the new task.

🔴 Do not replace task count with remaining workload, capacity-normalized load, queue waiting time, or local-data preference. Those are different policies. Neither JSQ nor P2C uses the arriving task's workload or data size.

🟢 Treat the source only as an input to transfer time, not as an extra routing criterion.

## 4. Implementation structure and interfaces

### 4.1 Proposed repository layout

The package, configuration layer, shared records, task generator, routing policies,
and simulator helpers are implemented. The layout below is the target;
`metrics.py`, `experiments.py`, `validation.py`, and `plotting.py` are not
implemented, and `simulator.py` still needs the full event-driven run loop.

```text
edge-computing-project/
├── README.md
├── RUNNING.md               # Path-safe commands for Windows
├── run-tests.cmd            # Runs pytest from any folder
├── run-tests.ps1            # PowerShell alternative
├── scripts/
│   └── single_cloudlet_event_demo.py  # Classroom event-trace demo
├── routing project edge computing.md
├── routing project edge computing.pdf
├── pyproject.toml
├── requirements-lock.txt
├── .gitignore
├── configs/
│   ├── experiment.yaml
│   └── validation.yaml
├── src/
│   └── edge_sim/
│       ├── __init__.py
│       ├── __main__.py       # Help, version, and check-config entry point
│       ├── config.py         # Config loading and input validation
│       ├── models.py         # Task, cloudlet, events, result records
│       ├── workload.py       # Implemented configuration-driven task stream
│       ├── policies.py       # Implemented and tested: RR, JSQ, P2C
│       ├── simulator.py      # Event engine, transfers, FIFO, and measurement
│       ├── metrics.py        # Implemented metric calculations
│       ├── experiments.py    # Not implemented: replication matrix and orchestration
│       ├── validation.py     # Implemented M/M/1 comparison
│       └── plotting.py       # Implemented figure generation
├── tests/
│   ├── test_config.py        # Implemented schema and loader checks
│   ├── test_cli.py           # Implemented CLI and configuration smoke tests
│   ├── test_models.py        # Implemented shared-record checks
│   ├── test_simulator.py     # Transfer, multi-cloudlet, and event tests
│   ├── test_simulation_helpers.py  # Service-time and scheduling helper tests
│   ├── test_event_ordering.py      # Event priority checks
│   ├── test_measurement.py         # Warm-up, cohort, and stopping checks
│   ├── test_engine_invariants.py   # Counts, lifecycle, and transfer checks
│   ├── test_policies.py      # Implemented RR/JSQ/P2C checks
│   ├── test_workload.py      # Implemented generator checks
│   ├── test_metrics.py       # Implemented metrics checks
│   └── test_experiments.py   # Not implemented yet
├── results/                 # Generated; ignore bulk outputs in Git
└── report/
    ├── report.md
    ├── figures/             # Selected final figures
    └── tables/              # Selected final tables
```

### 4.2 Agree on these interfaces first

🟡 All three contributors should approve these contracts before working independently:

- **Task specification:** immutable `task_id`, `arrival_time`, `source`, `workload`, `data_mb`. Assign IDs in external-arrival order, starting at zero.
- **Task result:** `TaskResult` stores its immutable `TaskSpec` as `task`, plus `destination`, `ready_time`, `start_time`, `finish_time`, and `is_measured`. `transfer_time`, `service_time`, `waiting_time`, and `response_time` are derived properties. Access the original arrival time through `result.task.arrival_time`; source and destination are zero-based cloudlet indices. `CloudletConfig` stores the static resource parameters.
- **Policy:** `select_destination(unfinished_counts, routing_rng) -> destination_index`; RR additionally keeps its own pointer. Use a new policy instance per simulation.
- **Task stream:** a repeatable, extendable sequence generated from an exogenous seed. Replaying the same seed must reproduce the same specifications by task ID, regardless of policy or routing random draws.
- **Simulator:** receives model configuration, task stream, policy, and routing RNG; returns measured task results and run metadata. Warm-up and background tasks still affect system state.
- **Metrics:** consume measured task results only, with no dependence on simulator internals.
- **Experiment runner:** iterates arrival rates, replication IDs, and policies; saves per-run metrics before aggregation.

Use dataclasses or similarly simple typed records. Keep the event engine independent from plotting and report generation.

### 4.3 Suggested main configuration

This is the implemented schema for `configs/experiment.yaml`, loaded by
`edge_sim.config.load_config` into a frozen `ExperimentConfig`. All listed fields
are required; unknown keys and invalid values are rejected. Warm-up and sample
sizes below are starting recommendations, not assignment-prescribed constants.

```yaml
cloudlets:
  - {name: A, capacity: 1.0, bandwidth_out: 10.0, bandwidth_in: 10.0}
  - {name: B, capacity: 2.0, bandwidth_out: 10.0, bandwidth_in: 10.0}
  - {name: C, capacity: 4.0, bandwidth_out: 10.0, bandwidth_in: 10.0}
source_probabilities: [0.6, 0.3, 0.1]
workload_rate: 2.0
data_size_mb: [1.0, 5.0]
transfers_enabled: true
arrival_rates: [1, 2, 3, 4, 5]
policies: [RR, JSQ, P2C]
replications: 5
base_seed: 2026
warmup_arrivals: 10000
measured_arrivals: 50000
deadline_seconds: 1.0
percentile: 95
```

Reject invalid configurations with clear messages: nonpositive capacities, bandwidths or rates; invalid probabilities; invalid size bounds; nonpositive measured counts; and unsupported policies. P2C requires at least two cloudlets; the one-cloudlet validation must use a compatible policy.

## 5. Environment and commands

### 5.1 Prerequisites

- Install **Python 3.12 or a newer version supported by the chosen dependencies**, and Git.
- Use **PowerShell** in the repository root. Quote paths containing spaces.
- Check the tools:

```powershell
py --version
git --version
```

If `py` is unavailable but `python --version` works, use `python -m venv .venv` for the creation step below.

### 5.2 Project setup

`pyproject.toml` defines the `src` package with setuptools, runtime dependencies
**numpy, pandas, matplotlib, PyYAML**, and a **dev** extra containing **pytest**.
The checked-in `requirements-lock.txt` records the tested Python 3.12 Windows
dependency set; recreate it intentionally when updating dependencies.

Then run:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe -m pip install -e ".[dev]" --no-deps
.\.venv\Scripts\python.exe -m pytest -q
```

🟢 These commands use the environment's interpreter directly: activation and execution-policy changes are unnecessary. Always use this interpreter for installation, tests, and experiments.

For a path-safe shortcut that works from any PowerShell folder, see [RUNNING.md](RUNNING.md) or use `run-tests.cmd`.

Only when intentionally updating dependencies, resolve with
`python -m pip install -e ".[dev]"` using the virtual-environment interpreter,
run the tests, then capture exact versions (restore the purpose comment at the
top of the lock file after regenerating it):

```powershell
.\.venv\Scripts\python.exe -m pip freeze --exclude-editable > requirements-lock.txt
```

The other two contributors should each create a fresh environment, install the lock file, then install the local package without re-resolving its dependencies:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe -m pip install -e ".[dev]" --no-deps
```

### 5.3 Available setup commands and target simulation interface

The following setup commands work now. A successful configuration check does
not run a simulation or establish analytical correctness.

```powershell
.\.venv\Scripts\python.exe -m edge_sim --help
.\.venv\Scripts\python.exe -m edge_sim --version
.\.venv\Scripts\python.exe -m edge_sim check-config --config configs/experiment.yaml
.\.venv\Scripts\python.exe -m edge_sim check-config --config configs/validation.yaml
.\.venv\Scripts\python.exe scripts\single_cloudlet_event_demo.py
.\.venv\Scripts\python.exe -m pytest -q
```

The equivalent installed console command is `.\.venv\Scripts\edge-sim.exe`.
Every new source/test module starts with a purpose docstring; configuration and
packaging files use leading `#` comments, and the report uses an HTML comment.

🟡 The `run`, `validate`, and `summarize` subcommands below are the agreed
**target interface, not commands already available in this repository**. The task
generator and routing policies exist, but the event engine, measurement logic,
metrics, and analysis commands are still missing. Implement those next, following
the shared contracts and deterministic checks in Sections 4 and 8.

```powershell
# Show available commands
.\.venv\Scripts\python.exe -m edge_sim --help

# Run deterministic unit and integration tests
.\.venv\Scripts\python.exe -m pytest -q

# Validate the single-cloudlet model against M/M/1 theory
.\.venv\Scripts\python.exe -m edge_sim validate --config configs/validation.yaml --output results/validation

# Short integration run; never use smoke results in the final report
.\.venv\Scripts\python.exe -m edge_sim run --config configs/experiment.yaml --warmup-arrivals 100 --measured-arrivals 1000 --output results/smoke

# Full required experiment
.\.venv\Scripts\python.exe -m edge_sim run --config configs/experiment.yaml --output results/final

# Rebuild figures and tables from saved run-level metrics
.\.venv\Scripts\python.exe -m edge_sim summarize --input results/final --output report
```

Make output handling explicit: fail if a run directory already contains results unless an intentional `--overwrite` option is given. Smoke runs and final runs must never be mixed.

## 6. Three-person work split

Split by stable module boundaries so all three people can work in parallel without repeatedly editing the same files. Each person owns implementation, tests, and documentation for their area—not just coding or report writing alone.

| Area | Person 1 — simulation engine | Person 2 — routing and experiment orchestration | Person 3 — validation and analysis |
| --- | --- | --- | --- |
| Core ownership | `models.py`, `simulator.py` | `workload.py`, `policies.py`, `config.py`, `experiments.py`, `__main__.py` | `metrics.py`, `validation.py`, `plotting.py` |
| Tests | `test_simulator.py`: event ordering, FIFO, transfers, lifecycle, stopping logic | `test_policies.py`, `test_workload.py`, `test_experiments.py`, CLI/config checks | `test_metrics.py`, analytical-validation checks, summary and plotting checks |
| Scientific responsibility | Resource state, unfinished counts, transfer overlap, warm-up state preservation, measured-cohort completion | Correct policies, replayable task streams, independent routing RNGs, paired replications, configuration snapshots | M/M/1 comparison, per-run statistics, sample SDs, warm-up sensitivity analysis, figures and interpretation |
| Writing | System model, event engine, lifecycle and stopping rules | Routing definitions, experimental setup, seed scheme, execution instructions | Validation table, results, uncertainty, limitations; assemble the report |
| Cross-review | Review Person 2's policy counts, task streams, and replication setup | Review Person 3's formulas, aggregation, and reproducible analysis commands | Review Person 1's event ordering, FIFO behavior, and measurement boundaries |

### Shared setup and integration ownership

- **Together:** read the assignment and referenced sections; approve the model, interfaces, measurement boundary, and seed scheme.
- **Person 1:** initially create `pyproject.toml`, `.gitignore`, package scaffolding, and shared model types; announce interface changes before making them.
- **Person 2:** initially create configuration files and the dependency lock after setup. Own CLI integration and the final experiment runner.
- **Person 3:** initially create the report skeleton and hand-calculated metric fixtures. Own README updates after all three approve the plan, and assemble report sections supplied by the others.
- **Together:** hand-check a tiny trace, inspect M/M/1 results, choose final warm-up and sample sizes, run clean reproductions, and review conclusions.
- **All three must understand the full pipeline** and be able to explain why a result is credible.

### Dependency-aware sequence

| Stage | Person 1 | Person 2 | Person 3 | Exit condition |
| --- | --- | --- | --- | --- |
| 1. Shared foundation | Scaffold package; define task/result interfaces | Define configuration and seed-stream contracts | Define metric/output schemas; draft report outline | All three agree on contracts; package installs |
| 2. Parallel implementation | Engine, transfers, FIFO, measurement/stopping logic, deterministic tests | Workload generator, three policies, config loader, CLI shell, replication runner | Metrics on hand-built records, M/M/1 validation harness, plotting on clearly labeled test fixtures | Components pass their own tests |
| 3. Integration | Expose engine results through the agreed interface; fix model defects | Connect policies, task streams, engine, and replication runner | Connect metrics and analytical validation; verify saved outputs | Tiny trace and single-cloudlet checks pass |
| 4. Pilot | Check state invariants, boundary behavior, and runtime | Run pilot matrix; verify paired inputs, seeds, and output completeness | Assess validation error, warm-up sensitivity, sample size, and seed spread | All three approve a frozen experiment protocol |
| 5. Final study | Independently audit a reproduction; write engine/model section | Execute the full matrix; save metadata; write policy/setup sections | Aggregate saved metrics, generate plots/tables, draft findings | 75 valid run-level records and required outputs |
| 6. Review | Review routing/orchestration and analysis conclusions | Review statistics, figures, and final commands | Review engine semantics and assemble the reviewed report | Clean-environment reproduction and checklist complete |

🟢 Person 2 can develop policies against controlled count vectors and the runner against a stub engine. Person 3 can build analysis against small, explicitly artificial fixtures while the engine is unfinished. Never present those fixtures as simulation results.

## 7. Step-by-step implementation plan

### Step 1 — Extract and freeze the specification

- [ ] Read the assignment and Sections II–III of the referenced paper; record only the simplified model required here.
- [ ] Agree on units, event priorities, task ID ordering, policy interfaces, and result schemas.
- [x] Choose the configuration format and implement strict validation for it.
- [ ] Finish and verify the separate exogenous/routing seed scheme.
- [x] Create the package, environment, config files, `.gitignore`, and report outline.

**Checkpoint:** all three contributors can explain the difference between external arrival, data-ready time, computation waiting, and total response time.

### Step 2 — Implement deterministic simulation mechanics

- [x] Implement transfer duration, computation duration, and single-task lifecycle scheduling helpers with hand-calculated tests.
- [x] Begin with a single-cloudlet FIFO run over several hand-entered arrivals and workloads.
- [x] Implement a multi-cloudlet event prototype with routing, independent transfers, and per-cloudlet FIFO queues.
- [x] Correct ready-before-arrival priority and verify it with a deterministic test.
- [x] Track assigned unfinished counts inline and decrement them only on completion.
- [x] Add focused tests for unfinished counts and independent transfer overlap.
- [x] Add lifecycle assertions for `a <= r <= b <= f` and non-overlapping computation.
- [x] Check a tiny trace by hand before introducing random inputs.

**Checkpoint:** no overlapping computations at one cloudlet; no task starts before data are ready; the trace matches manual calculations.

### Step 3 — Implement policies and reproducible random inputs

- [x] Implement RR, then JSQ, then P2C exactly as specified, with dedicated tests.
- [ ] Use `numpy.random.Generator` instances with separate exogenous and routing streams.
- [x] Add independent Poisson arrivals, sources, workloads, and data sizes through a configuration-driven seeded generator.
- [ ] Verify that policies see identical external task specifications by task ID in integrated runs.
- [x] Unit-test RR rotation, JSQ minima and tie candidates, and P2C sampling without replacement.
- [ ] Test unfinished-count updates with the integrated engine.

**Checkpoint:** rerunning an unchanged seed reproduces the same numerical results; changing routing draws does not change the external task stream.

### Step 4 — Add measurement and stopping logic

- [x] Process a configurable number of warm-up arrivals without resetting any state afterward.
- [x] Mark the next `N` external task IDs as measured.
- [x] Continue background external arrivals after the measured cohort has arrived.
- [x] Stop only when every measured task has completed; do not wait for the whole system to empty.
- [x] Compute statistics only from the measured cohort, regardless of completion order.

**Checkpoint:** each policy has exactly the same `N` measured task IDs within a replication; no warm-up or background tasks enter reported metrics.

### Step 5 — Validate, then pilot

Current coverage includes setup, policy, task-generation, simulator-helper, single-cloudlet, multi-cloudlet event, measurement, and engine-invariant tests. Validation and end-to-end aggregation tests are not ready yet.

- [x] Pass the deterministic tests in Section 8.
- [x] Run M/M/1 validation before interpreting any policy comparison.
- [x] Investigate the 7.0% waiting and 6.0% response errors at `rho=0.85`; longer warm-up/sample reduced them below 4%.
- [ ] Run a short full-pipeline smoke test.
- [ ] Pilot the lowest and highest required arrival rates; examine warm-up sensitivity and seed variability.
- [ ] Increase warm-up/sample sizes if estimates are unstable; freeze the settings before the final matrix.

**Checkpoint:** validation discrepancies are understood and corrected, not explained away after seeing preferred policy results.

### Step 6 — Run the final matrix and prepare deliverables

- [ ] Execute `5 arrival rates × 3 policies × 5 replications = 75` production simulations.
- [ ] Save run-level metrics, configuration snapshots, seed mappings, and software versions.
- [ ] Generate tables and plots from saved outputs, not manually transcribed values.
- [ ] Write the discussion from observed evidence, including uncertainty and limitations.
- [ ] Reproduce the complete workflow from a fresh environment before submission.

## 8. Validation and automated tests

### 8.1 Deterministic tests — required before the large runs

| Test | Expected behavior |
| --- | --- |
| Local task | With `C=2`, `w=1`, arrival at `0`, and an idle destination: transfer `0`, start `0`, finish `0.5` |
| Remote task | With `d=2 MB`, both relevant bandwidths `10 MB/s`, `C=4`, `w=1`, arrival `0`: ready `0.2`, finish `0.45` if idle |
| Unequal transfer links | Remote duration uses the minimum of source outbound and destination inbound bandwidths |
| Busy cloudlet | Ready tasks wait and computations never overlap |
| FIFO by readiness | An earlier external arrival with a longer transfer can compute after a later arrival whose data are ready first |
| Ready-time ties | Simultaneous ready tasks enter computation order by increasing task ID |
| Completion/arrival tie | Routing observes the just-completed task as finished |
| Unfinished counts | Include transfers, waiting, and computing; exclude completed tasks |
| Independent transfers | Overlapping transfers do not slow each other down |
| RR | First six destinations are A, B, C, A, B, C |
| JSQ | Chooses a minimum count; equal minima use the routing RNG |
| P2C | Always samples two distinct candidates and chooses only among them |
| Deadline boundary | `T=1.0` is not a violation; `T>1.0` is |
| Lifecycle identity | `a <= r <= b <= f`, and `T = x + W + q` within numerical tolerance |
| Measurement cohort | Exactly `N` measured tasks, even if warm-up/background tasks finish between them |
| Background arrivals | Arrivals continue while the last measured tasks are still transferring or waiting |
| Reproducibility | Same inputs/seeds reproduce results; routing streams cannot perturb exogenous inputs |
| Aggregation | Hand-built run records give the expected mean, p95, violations, and sample SD |

For random tie behavior, use controlled RNG inputs or a generous, documented statistical check; avoid flaky tests that expect exact uniform frequencies from a small sample.

### 8.2 M/M/1 analytical validation

🔵 Disable transfers and use **one cloudlet with capacity `C=1`**. Workloads remain exponential with mean `0.5`, giving service rate `mu=2 tasks/s`. Set every source to the single cloudlet and use a compatible routing choice such as RR.

For each utilization, set `arrival_rate = rho * mu`:

| Utilization `rho` | Arrival rate, tasks/s | Theoretical mean waiting, s | Theoretical mean response, s |
| ---: | ---: | ---: | ---: |
| 0.20 | 0.40 | 0.125000 | 0.625000 |
| 0.50 | 1.00 | 0.500000 | 1.000000 |
| 0.70 | 1.40 | 1.166667 | 1.666667 |
| 0.85 | 1.70 | 2.833333 | 3.333333 |

Use:

```text
E[W] = rho / (mu - arrival_rate)
E[T] = 1 / (mu - arrival_rate)
relative_error_percent = 100 * abs(simulated - theoretical) / theoretical
```

🟢 Suggested initial validation budget: **20,000 warm-up arrivals and 200,000 measured arrivals**, with five independent replications per utilization. Configure these separately in `configs/validation.yaml` and increase the budget if needed, especially at `rho=0.85`.

The validation table should include theoretical values, simulated replication means, sample SDs, and relative errors for both waiting and response times. Predeclare an investigation threshold, for example 5% relative error; this is a diagnostic target, not a mathematical guarantee for a finite stochastic sample. Investigate event logic and measurement bias as well as simulation length if it is exceeded.

🔴 These formulas validate the **single-cloudlet, no-transfer case only**. Do not use them as exact predictions for the heterogeneous routed system.

## 9. Experiment protocol and statistics

### 9.1 Required matrix and fairness

- Arrival rates: **1, 2, 3, 4, 5 tasks/s**.
- Policies: **RR, JSQ, P2C**.
- Independent replications per `(arrival rate, policy)`: **5**.
- Keep capacities, bandwidths, source probabilities, workload distribution, data-size distribution, and deadline unchanged.
- Within each `(arrival rate, replication)`, reuse the **same external arrivals, sources, workloads, and data sizes across all policies**.
- Give stochastic routing its **own random stream**, separate from external input generation. RR needs no routing randomness.

🟢 Derive streams reproducibly, for example with `numpy.random.SeedSequence` and fixed integer identifiers for arrival-rate index, replication, and stream role. Do not derive seeds from Python's process-dependent `hash()`.

Background arrivals may be needed for different lengths of time under different policies. Use a replayable, extendable stream: any shared task ID must have the same specification in every policy. Do not pre-generate only the warm-up and measured tasks and then accidentally stop arrivals during their completion tail.

### 9.2 Warm-up and measured cohort

Recommended starting main-study settings:

```text
warmup_arrivals = 10,000
measured_arrivals = 50,000
replications = 5
```

With zero-based task IDs:

- IDs `0` through `9,999`: warm-up arrivals.
- IDs `10,000` through `59,999`: the measured cohort.
- IDs `60,000` onward: background arrivals, generated until the measured cohort finishes.

**Preserve the complete system state at the boundary.** Warm-up tasks still in transfer, queue, or computation continue normally and affect measured tasks. Do not reset the queues, counts, RR pointer, or random streams after warm-up.

Use the same warm-up count and `N` for every production run and policy. Do not measure the first `N` completions or a policy-dependent time window.

🟡 Before production, compare pilots with longer warm-up and larger `N`, especially at arrival rate `5`. Inspect whether mean, p95, and violation estimates are materially changing relative to seed spread. Choose a defensible common budget and document it; the assignment does not prescribe a discard count.

At the highest required rate, RR sends approximately `5/3` tasks/s to A, below A's service rate of `2 tasks/s`, but A is still relatively heavily loaded. Being below this limit does not remove the need for warm-up or justify short runs.

### 9.3 Per-task and per-replication metrics

For every measured task:

```text
waiting_time = start_time - ready_time
response_time = finish_time - arrival_time
response_time = transfer_time + waiting_time + service_time
violation = response_time > 1.0
```

For replication `r` with exactly `N` measured tasks, save:

| Metric | Calculation |
| --- | --- |
| Mean response | Mean of the `N` response times |
| p95 response | 95th percentile of those `N` response times |
| Violation count `V_r` | Number of individual response times strictly above `1.0` second |
| Violation fraction `p_r` | `V_r / N` |
| Violation percentage | `100 * p_r` |
| Mean waiting | Mean of the `N` computation waiting times; useful for validation and interpretation |

🟢 Fix and document the percentile definition; for example, NumPy `percentile(..., 95, method="linear")`.

### 9.4 Across-replication summaries

For **each** `(arrival rate, policy)` and each run-level metric `m_r`, compute:

```text
mean_metric = sum(m_r) / 5
sample_sd = sqrt(sum((m_r - mean_metric)^2) / (5 - 1))
```

Use sample SD (`ddof=1`), not population SD. There should be **75 run-level records** and **15 aggregate rows**.

- Compute p95 **inside each replication first**, then report the mean and sample SD of those five p95 values.
- Average violation counts and percentages across the five replications separately. An average count can be non-integer.
- Spread of violation percentages is expressed in **percentage points**.
- Label error bars as **±1 sample SD across five replications**. They are not confidence intervals.

🔴 Do not pool all response times and label the resulting percentile “mean p95.” Do not count deadline violations by checking whether a run's mean response exceeds one second. Do not treat correlated task observations as independent replication estimates.

🟢 For close policy comparisons, inspect paired run-level differences because policies share external task streams. Describe small or inconsistent differences cautiously; five replications do not justify claiming a universal winner.

## 10. Outputs and presentation

### 10.1 Save enough information to audit every result

| Proposed output | Contents |
| --- | --- |
| `results/validation/mm1_summary.csv` | Theory, simulated means, SDs, relative errors, sample sizes, utilization |
| `results/final/run_metrics.csv` | One row per arrival rate, policy, replication; sample sizes, means, p95, violation count and percentage |
| `results/final/summary.csv` | One row per arrival rate and policy; mean and sample SD of every required run-level metric |
| `results/final/config_snapshot.yaml` | Actual effective configuration, including command-line overrides |
| `results/final/metadata.json` | Seed mapping, Python/dependency versions, code revision when available, run date, quantile method |
| `results/final/task_results.csv.gz` | Optional detailed trace for audits; keep small traces for tests and avoid committing bulk logs |
| `report/tables/` | Final validation and policy-comparison tables generated from saved CSVs |
| `report/figures/` | Three required figures, preferably in PNG and PDF |

Useful run-level columns:

```text
arrival_rate, policy, replication, exogenous_seed_key, routing_seed_key,
warmup_arrivals, measured_arrivals, mean_waiting_s, mean_response_s,
p95_response_s, violation_count, violation_percent
```

Include all seed information needed to reconstruct the streams; a base seed alone is insufficient if the stream-derivation scheme is undocumented.

### 10.2 Required figures

| Figure | X-axis | Y-axis |
| --- | --- | --- |
| Mean response | Arrival rate, tasks/s | Mean response time, seconds |
| p95 response | Arrival rate, tasks/s | Mean of per-replication p95 response times, seconds |
| Deadline violations | Arrival rate, tasks/s | Mean deadline-violation percentage, % |

🟢 Keep the same visual identity everywhere:

- 🔵 **RR:** blue `#0072B2`, circle markers, solid line.
- 🟠 **JSQ:** orange `#E69F00`, square markers, dashed line.
- 🟢 **P2C:** green `#009E73`, triangle markers, dash-dot line.

Use markers and line styles as well as color so figures remain readable in grayscale. Show all five arrival-rate ticks, units, a legend, light grid, and clearly labeled SD error bars. Use at least 300 dpi for PNG exports. State the deadline, `N`, warm-up, and replication count in captions or the experimental-setup section.

Do not use a one-second line on the **mean** plot to imply a violation rate; violations are defined per task.

### 10.3 Suggested report outline

1. **Objective and scope:** what is compared and what is intentionally excluded.
2. **System model:** capacities, task distributions, transfer rules, FIFO semantics, and policies.
3. **Implementation:** event ordering, unfinished counts, random streams, measurement cohort, and stopping rule.
4. **Validation:** deterministic tests and M/M/1 comparison table.
5. **Experimental setup:** fixed parameters, five rates, five replications, seeds, warm-up, `N`, and quantile definition.
6. **Results:** three figures and a table including violation counts, percentages, and spread.
7. **Discussion and limitations:** explain observed behavior without generalizing beyond the model.
8. **Reproduction instructions and reference.**

### Questions the discussion should answer

- Which policy has the lowest observed mean, p95, and violation percentage at each load? Do these criteria agree?
- How does RR's equal assignment interact with A, B, and C having different capacities?
- How do count-based JSQ/P2C react to slower computation and tasks still transferring?
- How does the source imbalance interact with routing and the zero-transfer local case?
- Is an observed policy gap large and consistent relative to replication-to-replication spread?
- What changes at higher load: computation waiting, transfer delay, or both?

If useful, save mean transfer and service times and per-cloudlet assignment fractions as lightweight diagnostic metrics. These help explain the required results without adding new experiment sweeps.

🔴 Do not write a winner into the report before running the study. Queue counts ignore individual task sizes and explicit speed information; the interaction with transfer delays must be measured, not assumed.

State the limitations: synthetic independent inputs, fixed capacities, independent transfers without congestion, unlimited queues, no failures, no admission control, no result-return delay, and only five replications. Results are not measurements of a real deployment.

## 11. Reproducibility and collaboration

- Keep the assignment unchanged; discuss interpretation differences before changing the implementation.
- Use small, focused commits and review each other's model-sensitive changes. Coordinate edits to shared interfaces and configuration schemas.
- Add `.venv/`, `__pycache__/`, `.pytest_cache/`, `*.egg-info/`, `build/`, `dist/`, and bulk `results/` outputs to `.gitignore`.
- Keep configuration, dependency declarations, lock file, source, tests, report, and selected final figures/tables under version control.
- Never commit secrets or environment-specific absolute paths.
- Use `pathlib` for paths and specify UTF-8 explicitly when reading/writing text.
- Keep seed identifiers and final configuration fixed after the pilot. If a bug requires rerunning, regenerate every affected comparison and note the reason.
- Record the code revision alongside final outputs, and note any uncommitted changes. Do not assume every checkout has Git metadata.
- Regenerate tables and figures from CSVs so numbers cannot drift between code and report.
- Recreate the environment from the lock file on both other contributors' machines and verify matching numerical outputs. Plot-file bytes and runtime need not match exactly.

🟢 For the first implementation, prefer sequential runs. Only add parallel execution if runtime warrants it; keep seeds assigned by experiment identifiers, not execution order. Optimize after profiling, without weakening model semantics or reducing the required sample just to get faster results.

## 12. Final submission checklist

### 🔵 Model and implementation

- [ ] Three cloudlets have capacities `1, 2, 4` and inbound/outbound bandwidths `10 MB/s`.
- [ ] Poisson arrivals, source probabilities, workload mean, and input sizes match the assignment.
- [ ] Transfer-before-computation, independent transfers, and FIFO-by-readiness are correct.
- [ ] RR, JSQ, and P2C exactly match their definitions, including ties and unfinished counts.
- [ ] Every accepted measured task finishes, even after its deadline.
- [ ] Lifecycle ordering and non-overlap tests pass.

### 🔵 Experiment and statistics

- [ ] Single-cloudlet M/M/1 validation includes all four utilizations and both mean waiting and response.
- [ ] All five required arrival rates and all three policies have five independent replications.
- [ ] Policies share identical external task specifications within each replication.
- [ ] Warm-up and `N` are stated and identical across production runs.
- [ ] State is preserved after warm-up, with background arrivals until measured tasks finish.
- [ ] Every run contains exactly `N` measured tasks and no other tasks in its statistics.
- [ ] p95 is calculated per replication before summarizing.
- [ ] Violation counts use individual `T > 1.0` checks.
- [ ] Sample SDs use `ddof=1`; labels distinguish seconds, percent, and percentage points.

### 🟢 Delivery quality

- [ ] Simulator options and final commands are documented and actually work.
- [ ] README status is updated from roadmap to implemented instructions before submission.
- [ ] No artificial fixture, smoke, or pilot result is presented as a final result.
- [ ] Saved configuration, exact dependencies, and seed mapping reproduce the study.
- [ ] The validation table, three plots, violation-count table, and seed spread are included.
- [ ] Figures are readable, consistently colored, and clear without color alone.
- [ ] Conclusions are supported by the data and explain uncertainty and limitations.
- [ ] All three contributors have reviewed the full project and reproduced the workflow.

---

**Reference:** L. Wang, L. Jiao, D. Kliazovich, and P. Bouvry, *Reconciling Task Assignment and Scheduling in Mobile Edge Clouds*, Sections II–III (`hotpns16.pdf`). Numerical values and simplified simulation requirements come from the supplied assignment.
