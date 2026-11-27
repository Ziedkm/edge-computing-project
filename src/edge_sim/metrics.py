"""Compute per-replication task metrics and aggregate them across replications.

Filters completed task records to measured arrivals (`is_measured=True`),
evaluates waiting and response time statistics, percentile latency using linear
interpolation, and strict deadline violation rates (`> deadline_s`), then
aggregates replication-level summaries using sample standard deviation (`ddof=1`).
"""

import numpy as np
from dataclasses import dataclass

@dataclass(frozen=True)
class ReplicatedMetrics:
    measured_arrivals: int
    mean_waiting_s: float
    mean_response_s: float
    p95_response_s: float
    violation_count: int
    violation_fraction: float
    violation_percent: float

@dataclass(frozen=True)
class AggregatedMetrics:
    replications: int
    mean_waiting_s: float
    sd_waiting_s:float
    mean_response_s: float
    sd_response_s: float
    mean_p95_response_s: float
    sd_p95_response_s: float
    mean_violation_count: float
    sd_violation_count: float
    mean_violation_percent: float
    sd_violation_percent: float

def calculate_replicated_metrics(results, percentile=95, deadline_s=1.0):
    filtred_tasks = [task for task in results if task.is_measured]
    if len(filtred_tasks) == 0:
        raise ValueError("No measured tasks found in the results.")
    waiting_times = [task.waiting_time for task in filtred_tasks]
    response_times = [task.response_time for task in filtred_tasks]
    percentile_value = np.percentile(response_times, percentile,method='linear')
    violation_count = sum(1 for task in filtred_tasks if task.response_time > deadline_s)
    violation_fraction = violation_count / len(filtred_tasks)
    violation_percent = violation_fraction * 100
    return ReplicatedMetrics(
        measured_arrivals=len(filtred_tasks),
        mean_waiting_s=float(np.mean(waiting_times)),
        mean_response_s=float(np.mean(response_times)),
        p95_response_s=float(percentile_value),
        violation_count=violation_count,
        violation_fraction=violation_fraction,
        violation_percent=violation_percent
    )

def calculate_aggregated_metrics(replicated_metrics_list):
    if len(replicated_metrics_list) == 0:
        raise ValueError("No replicated metrics provided for aggregation.")
    waiting_times = [metrics.mean_waiting_s for metrics in replicated_metrics_list]
    response_times = [metrics.mean_response_s for metrics in replicated_metrics_list]
    p95_response_times = [metrics.p95_response_s for metrics in replicated_metrics_list]
    violation_counts = [metrics.violation_count for metrics in replicated_metrics_list]
    violation_percents = [metrics.violation_percent for metrics in replicated_metrics_list]
    if len(replicated_metrics_list) == 1:
        return AggregatedMetrics(
            replications=1,
            mean_waiting_s=waiting_times[0],
            sd_waiting_s=0.0,
            mean_response_s=response_times[0],
            sd_response_s=0.0,
            mean_p95_response_s=p95_response_times[0],
            sd_p95_response_s=0.0,
            mean_violation_count=float(violation_counts[0]),
            sd_violation_count=0.0,
            mean_violation_percent=float(violation_percents[0]),
            sd_violation_percent=0.0
        )
    else:
        return AggregatedMetrics(
            replications=len(replicated_metrics_list),
            mean_waiting_s=float(np.mean(waiting_times)),
            sd_waiting_s=float(np.std(waiting_times, ddof=1)),
            mean_response_s=float(np.mean(response_times)),
            sd_response_s=float(np.std(response_times, ddof=1)),
            mean_p95_response_s=float(np.mean(p95_response_times)),
            sd_p95_response_s=float(np.std(p95_response_times, ddof=1)),
            mean_violation_count=float(np.mean(violation_counts)),
            sd_violation_count=float(np.std(violation_counts, ddof=1)),
            mean_violation_percent=float(np.mean(violation_percents)),
            sd_violation_percent=float(np.std(violation_percents, ddof=1)))
