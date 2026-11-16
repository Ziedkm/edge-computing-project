# Routing in Heterogeneous Edge Clouds

**Python simulation project**

**Objective.** Compare round robin (RR), join the shortest queue (JSQ), and power of two choices (P2C). Determine which policy yields lower mean and p95 response times and fewer deadline violations as arrival rate increases, accounting for data transfer before computation. Students evaluate existing policies; designing an optimal routing algorithm is not required.

**Scope.** Build a small Python simulator using synthetic tasks, workloads, and bandwidths. No cloud infrastructure or real network traffic is needed. Read Sections II–III of [1] for the assignment and transfer-before-computation model. Use the simplified model below; cost optimization, admission control, and the paper’s scheduling algorithms are not required.

## 1 System and task model

There are three cloudlets, each with one computation resource and an unlimited FIFO waiting buffer. At most one task computes at each cloudlet at a time. Route each task once on arrival. Accept all tasks and complete them even if their deadlines are missed.

| Cloudlet | Capacity $C_j$ (work units/s) | $B_j^{\mathrm{out}}$ (MB/s) | $B_j^{\mathrm{in}}$ (MB/s) |
| --- | --- | --- | --- |
| A | 1 | 10 | 10 |
| B | 2 | 10 | 10 |
| C | 4 | 10 | 10 |

Use Poisson arrivals of rate $\Lambda$ tasks/s. Independently sample the source cloudlet $s_i$, workload $w_i$, and input-data size $d_i$:

$$
\Pr(s_i = A, B, C) = (0.6, 0.3, 0.1), \qquad
w_i \sim \operatorname{Exp}(\text{rate} = 2), \qquad
d_i \sim U(1, 5)\ \text{MB}.
$$

The mean workload is 0.5 work units. Data are already at the source when task $i$ arrives at time $a_i$. Ignore mobile-to-source upload and result-return time.

## 2 Transfer and computation

For destination $j_i$, the transfer duration and computation duration are

$$
x_i =
\begin{cases}
0, & j_i = s_i, \\
\dfrac{d_i}{\min(B_{s_i}^{\mathrm{out}}, B_{j_i}^{\mathrm{in}})}, & j_i \ne s_i,
\end{cases}
\qquad
q_i = \frac{w_i}{C_{j_i}}.
$$

Remote transfers start immediately. For this project, transfers are independent: there is no shared-port contention or network waiting. The inbound/outbound parameters determine each transfer’s rate, not an aggregate capacity shared by simultaneous transfers.

At data-ready time $r_i = a_i + x_i$, the task joins its destination’s computation queue. FIFO order follows data-ready time; break simultaneous ties by task ID. Computation starts at $b_i \ge r_i$, is non-preemptive, and ends at $f_i = b_i + q_i$. Different cloudlets compute concurrently; transfers can overlap with computation.

## 3 Routing algorithms

1. **RR:** route successive arrivals to A, B, C, A, B, C, and so on.
2. **JSQ:** choose the cloudlet with the fewest assigned, unfinished tasks.
3. **P2C:** sample two distinct cloudlets uniformly without replacement and choose the one with fewer assigned, unfinished tasks.

For JSQ and P2C, include transferring, queued, and computing tasks in the destination count. Count each task only at its assigned destination. Break ties uniformly at random. Route using the state before adding the new task; process completions before arrivals at identical timestamps. Neither JSQ nor P2C uses individual workload or data size in its decision.

## 4 Validation

First disable transfers and use one cloudlet with $C = 1$. Exponential workloads with mean 0.5 give an M/M/1 service rate $\mu = 2$ tasks/s. For

$$
\rho \in \{0.2, 0.5, 0.7, 0.85\}, \qquad \Lambda = \rho\mu,
$$

compare simulated mean waiting and response times with

$$
E[W] = \frac{\rho}{\mu - \Lambda}, \qquad
E[T] = \frac{1}{\mu - \Lambda}.
$$

These formulas validate the single-cloudlet case, not the general routed system. Check that computation intervals at the same cloudlet never overlap and that every task satisfies

$$
a_i \le r_i \le b_i \le f_i.
$$

## 5 Required experiment and measurements

Compare all three routing policies at

$$
\Lambda \in \{1, 2, 3, 4, 5\}\ \text{tasks/s},
$$

keeping bandwidths and workload distributions fixed. The rates lie below RR’s slowest-cloudlet computation limit: $\Lambda/3 < 2$. Use $R = 5$ independent runs. Within each run, use identical task-arrival times, sources, workloads, and data sizes across policies, with separate random streams for routing choices.

After warm-up, measure the same number $N$ of externally arriving tasks in every run and policy. State the warm-up choice and $N$ in the report; no fixed discard count is prescribed. Keep the existing system state at the measurement boundary and follow all measured tasks to completion. Continue background arrivals until those tasks finish, excluding background tasks from the statistics.

Record computation waiting time and total response time:

$$
W_i = b_i - r_i, \qquad T_i = f_i - a_i = x_i + W_i + q_i.
$$

Use a common deadline $\tau = 1$ second measured from external arrival. A violation occurs when $T_i > \tau$; equality is not a violation. In replication $r$, compute

$$
V_r = \sum_{i=1}^{N} \mathbf{1}\{T_i > \tau\}, \qquad
p_r = \frac{V_r}{N}, \qquad
L_r = \frac{1}{N}\sum_{i=1}^{N} T_i.
$$

Across the five runs, report:

- Mean response time and p95 response time.
- Average violation count $\overline{V} = R^{-1}\sum_r V_r$.
- Average violation percentage $100R^{-1}\sum_r p_r$.
- Spread across seeds, using the sample standard deviation of each run-level metric.

Compute p95 within each run, then summarize those five values. Count violations from individual task response times, not by thresholding a mean latency. Here the deadline concerns full completion, whereas the companion LLM project measures first-token deadlines.

## 6 Deliverables

1. Python simulator with configurable parameters and instructions for running it.
2. A short table comparing single-cloudlet simulation results with the analytical formulas.
3. Plots of mean and p95 response time, and deadline-violation percentage, versus arrival rate for RR, JSQ, and P2C; a table of violation counts and spread across seeds.
4. A brief discussion of which policy performs better at each load and how unequal computation speeds and transfer delays explain the results.

No separate variability or bandwidth sweeps, cost analysis, or admission-control experiments are required.

## Reference

[1] L. Wang, L. Jiao, D. Kliazovich, and P. Bouvry, *Reconciling Task Assignment and Scheduling in Mobile Edge Clouds*. Supplied reading: `hotpns16.pdf`, Sections II–III. Numerical parameters above are synthetic project choices.
