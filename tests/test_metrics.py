"""Unit tests for per-replication and cross-replication simulation metrics."""

import numpy as np
import pytest
from edge_sim.metrics import ReplicatedMetrics, AggregatedMetrics, calculate_replicated_metrics, calculate_aggregated_metrics
from edge_sim.models import TaskSpec, TaskResult


def make_task_results(id, arrival_time, source, workload, data_size, destination = 0,waiting_s = 0.0, service_s=0.0, is_measured = True):
    task = TaskSpec(id, arrival_time, source, workload, data_size)
    ready_time = arrival_time
    start_time = ready_time + waiting_s
    finish_time = start_time + service_s
    return TaskResult(
        task= task,
        destination = destination,
        ready_time = ready_time,
        start_time = start_time,
        finish_time= finish_time,
        is_measured= is_measured
    )


def test_calculated_replicated_metrics():
    """Calculate metrics for one replication."""
    results = []
    a=make_task_results(id=1, arrival_time=0.0, source=0, workload=1.0, data_size=1.0, waiting_s=5.0, service_s=5.0, is_measured=False)
    b=make_task_results(id=2, arrival_time=1.0, source=0, workload=1.0, data_size=1.0, waiting_s=0.1, service_s=0.3, is_measured=True)
    c=make_task_results(id=3, arrival_time=2.0, source=0, workload=1.0, data_size=1.0, waiting_s=0.2, service_s=0.4, is_measured=True)
    d=make_task_results(id=4, arrival_time=3.0, source=0, workload=1.0, data_size=1.0, waiting_s=0.3, service_s=0.7, is_measured=True)
    e=make_task_results(id=5, arrival_time=4.0, source=0, workload=1.0, data_size=1.0, waiting_s=0.4, service_s=0.8, is_measured=True)
    results.append(a)
    results.append(b)
    results.append(c)
    results.append(d)
    results.append(e)
    metrics = calculate_replicated_metrics(results= results)
    assert metrics.measured_arrivals == 4
    assert metrics.mean_waiting_s == pytest.approx(0.25)
    assert metrics.mean_response_s == pytest.approx(0.80)
    assert metrics.p95_response_s == pytest.approx(1.17)
    assert metrics.violation_count == 1
    assert metrics.violation_fraction == pytest.approx(0.25)
    assert metrics.violation_percent == pytest.approx(25.0)

def test_calculated_replicated_metrics_empty_raises():
    """Raise ValueError when the task list is empty."""
    with pytest.raises(ValueError):
        calculate_replicated_metrics([])

def test_calculated_replicated_metrics_no_measured_task_raises():
    """Raise ValueError when all tasks have is_measured=False."""
    results = [
            make_task_results(id=1, arrival_time=0.0, source=0, workload=1.0, data_size=1.0, waiting_s=0.2, service_s=0.3, is_measured=False),
            make_task_results(id=2, arrival_time=1.0, source=0, workload=1.0, data_size=1.0, waiting_s=0.4, service_s=0.8, is_measured=False),
        ]
    with pytest.raises(ValueError):
        calculate_replicated_metrics(results)

def test_calculate_aggregated_metrics_empty_raises():
    """Raise ValueError when the replications list is empty."""
    with pytest.raises(ValueError):
        calculate_aggregated_metrics([])

def test_calculate_aggregated_metrics_single_replication():
    """Check aggregation with a single replication (standard deviations equal 0.0)."""
    rep1 = ReplicatedMetrics(
        measured_arrivals=4,
        mean_waiting_s=0.25,
        mean_response_s=0.80,
        p95_response_s=1.17,
        violation_count=1,
        violation_fraction=0.25,
        violation_percent=25.0,
    )

    agg = calculate_aggregated_metrics([rep1])

    assert agg.replications == 1
    assert agg.mean_waiting_s == pytest.approx(0.25)
    assert agg.sd_waiting_s == pytest.approx(0.0)
    assert agg.mean_response_s == pytest.approx(0.80)
    assert agg.sd_response_s == pytest.approx(0.0)
    assert agg.mean_p95_response_s == pytest.approx(1.17)
    assert agg.sd_p95_response_s == pytest.approx(0.0)
    assert agg.mean_violation_count == pytest.approx(1.0)
    assert agg.sd_violation_count == pytest.approx(0.0)
    assert agg.mean_violation_percent == pytest.approx(25.0)
    assert agg.sd_violation_percent == pytest.approx(0.0)


def test_calculate_aggregated_metrics_multiple_replications():
    """Check aggregation across multiple replications using sample standard deviation (ddof=1)."""
    rep1 = ReplicatedMetrics(
        measured_arrivals=4,
        mean_waiting_s=0.20,
        mean_response_s=0.60,
        p95_response_s=0.90,
        violation_count=0,
        violation_fraction=0.0,
        violation_percent=0.0,
    )
    rep2 = ReplicatedMetrics(
        measured_arrivals=4,
        mean_waiting_s=0.40,
        mean_response_s=1.00,
        p95_response_s=1.30,
        violation_count=2,
        violation_fraction=0.5,
        violation_percent=50.0,
    )

    agg = calculate_aggregated_metrics([rep1, rep2])

    assert agg.replications == 2
    assert agg.mean_waiting_s == pytest.approx(0.30)
    assert agg.sd_waiting_s == pytest.approx(float(np.std([0.20, 0.40], ddof=1)))
    assert agg.mean_response_s == pytest.approx(0.80)
    assert agg.sd_response_s == pytest.approx(float(np.std([0.60, 1.00], ddof=1)))
    assert agg.mean_p95_response_s == pytest.approx(1.10)
    assert agg.sd_p95_response_s == pytest.approx(float(np.std([0.90, 1.30], ddof=1)))
    assert agg.mean_violation_count == pytest.approx(1.0)
    assert agg.sd_violation_count == pytest.approx(float(np.std([0, 2], ddof=1)))
    assert agg.mean_violation_percent == pytest.approx(25.0)
    assert agg.sd_violation_percent == pytest.approx(float(np.std([0.0, 50.0], ddof=1)))
