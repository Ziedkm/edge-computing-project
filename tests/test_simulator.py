"""Check transfer calculations and single-cloudlet simulation."""

import numpy as np
import pytest

from edge_sim.models import CloudletConfig, TaskSpec
from edge_sim.simulator import (
    calculate_transfer_time,
    simulate_single_cloudlet,
    simulate_multi_cloudlet,
)
from edge_sim.policies import RoundRobinPolicy

class AlwaysFirstCloudlet:
    """Always route tasks to cloudlet 0 for deterministic tests."""

    def select_destination(self, unfinished_counts, routing_rng):
        return 0

def test_warmup_tasks_are_not_measured():
    cloudlets = (
        CloudletConfig("A", 1.0, 10.0, 10.0),
    )

    tasks = [
        TaskSpec(
            task_id=i,
            arrival_time=float(i),
            source=0,
            workload=2.0,
            data_mb=1.0,
        )
        for i in range(5)
    ]

    results = simulate_multi_cloudlet(
        tasks=tasks,
        cloudlets=cloudlets,
        policy=RoundRobinPolicy(),
        routing_rng=np.random.default_rng(42),
        warmup_arrivals=2,
    )

    assert len(results) == 5

    assert [r.is_measured for r in results] == [
        False, False, True, True, True
    ]

    assert results[2].start_time == pytest.approx(4.0)
def test_measurement_phase():
    cloudlets = (
        CloudletConfig("A", 1.0, 10.0, 10.0),
    )

    tasks = [
        TaskSpec(
            task_id=i,
            arrival_time=float(i),
            source=0,
            workload=2.0,
            data_mb=1.0,
        )
        for i in range(8)
    ]

    results = simulate_multi_cloudlet(
        tasks=tasks,
        cloudlets=cloudlets,
        policy=RoundRobinPolicy(),
        routing_rng=np.random.default_rng(42),
        warmup_arrivals=2,
        measured_arrivals=3,
    )

    measured_ids = [
        r.task.task_id
        for r in results
        if r.is_measured
    ]

    assert measured_ids == [2, 3, 4]
    assert len(measured_ids) == 3
def test_background_arrivals_and_stopping():
    cloudlets = (
        CloudletConfig("A", 1.0, 10.0, 10.0),
    )

    def task_stream():
        i = 0

        while True:
            yield TaskSpec(
                task_id=i,
                arrival_time=float(i),
                source=0,
                workload=2.0,
                data_mb=1.0,
            )
            i += 1

    trace = []

    results = simulate_multi_cloudlet(
        tasks=task_stream(),
        cloudlets=cloudlets,
        policy=RoundRobinPolicy(),
        routing_rng=np.random.default_rng(42),
        warmup_arrivals=2,
        measured_arrivals=3,
        trace=trace,
    )

    measured_ids = [
        r.task.task_id
        for r in results
        if r.is_measured
    ]

    assert measured_ids == [2, 3, 4]

    assert any("ARRIVAL     task 5" in line for line in trace)

    assert max(r.finish_time for r in results) == pytest.approx(10.0)

    assert len(results) == 5
def test_remote_transfer_uses_slower_bandwidth():
    cloudlets = (
        CloudletConfig("A", 1.0, 10.0, 10.0),
        CloudletConfig("B", 2.0, 10.0, 5.0),
    )

    task = TaskSpec(
        task_id=0,
        arrival_time=0.0,
        source=0,
        workload=0.5,
        data_mb=2.0,
    )

    duration = calculate_transfer_time(task, 1, cloudlets, True)

    assert duration == pytest.approx(0.4)


def test_single_cloudlet_fifo():
    cloudlet = CloudletConfig("A", 1.0, 10.0, 10.0)

    tasks = [
        TaskSpec(0, 0.0, 0, 1.0, 1.0),
        TaskSpec(1, 0.5, 0, 1.0, 1.0),
        TaskSpec(2, 0.8, 0, 0.5, 1.0),
    ]

    results = simulate_single_cloudlet(tasks, cloudlet)

    assert results[0].finish_time == pytest.approx(1.0)

    assert results[1].start_time == pytest.approx(1.0)
    assert results[1].waiting_time == pytest.approx(0.5)

    assert results[2].start_time == pytest.approx(2.0)
    assert results[2].finish_time == pytest.approx(2.5)
def test_multi_cloudlet_computes_independently():
    cloudlets = (
        CloudletConfig("A", 1.0, 10.0, 10.0),
        CloudletConfig("B", 2.0, 10.0, 10.0),
    )

    tasks = [
        TaskSpec(0, 0.0, 0, 2.0, 1.0),
        TaskSpec(1, 0.0, 1, 4.0, 1.0),
    ]

    trace = []

    results = simulate_multi_cloudlet(
        tasks=tasks,
        cloudlets=cloudlets,
        policy=RoundRobinPolicy(),
        routing_rng=np.random.default_rng(42),
        transfers_enabled=False,
        trace=trace,
    )

    print("\n=== SIMULATION TRACE ===")

    for event in trace:
        print(event)

    print("\n=== RESULTS ===")

    for result in results:
        print(result)

    assert results[0].destination == 0
    assert results[1].destination == 1

    assert results[0].start_time == pytest.approx(0.0)
    assert results[1].start_time == pytest.approx(0.0)

    assert results[0].finish_time == pytest.approx(2.0)
    assert results[1].finish_time == pytest.approx(2.0)


def test_multi_cloudlet_fifo_uses_ready_time_then_task_id():
    cloudlets = (
        CloudletConfig("A", 1.0, 1.0, 1.0),
        CloudletConfig("B", 1.0, 1.0, 1.0),
    )

    tasks = [
        # Occupies cloudlet 0 until time 2.
        TaskSpec(0, 0.0, 0, 2.0, 1.0),

        # Ready at time 1.
        TaskSpec(10, 0.0, 1, 1.0, 1.0),

        # Also ready at time 1, but has the smaller task ID.
        TaskSpec(2, 0.5, 1, 1.0, 0.5),
    ]

    results = simulate_multi_cloudlet(
        tasks=tasks,
        cloudlets=cloudlets,
        policy=AlwaysFirstCloudlet(),
        routing_rng=np.random.default_rng(42),
        transfers_enabled=True,
    )

    results_by_id = {result.task.task_id: result for result in results}

    assert results_by_id[0].start_time == pytest.approx(0.0)

    # Both tasks are ready at time 1.
    assert results_by_id[2].ready_time == pytest.approx(1.0)
    assert results_by_id[10].ready_time == pytest.approx(1.0)

    # Task 2 wins the tie because its ID is smaller.
    assert results_by_id[2].start_time == pytest.approx(2.0)
    assert results_by_id[10].start_time == pytest.approx(3.0)


def test_completion_is_processed_before_arrival_at_same_time():
    cloudlets = (
        CloudletConfig("A", 1.0, 10.0, 10.0),
    )

    tasks = [
        TaskSpec(0, 0.0, 0, 1.0, 1.0),
        TaskSpec(1, 1.0, 0, 1.0, 1.0),
    ]

    trace = []

    results = simulate_multi_cloudlet(
        tasks=tasks,
        cloudlets=cloudlets,
        policy=AlwaysFirstCloudlet(),
        routing_rng=np.random.default_rng(42),
        transfers_enabled=False,
        trace=trace,
    )

    completion_index = next(
        i for i, line in enumerate(trace)
        if "COMPLETION  task 0" in line
    )

    arrival_index = next(
        i for i, line in enumerate(trace)
        if "ARRIVAL     task 1" in line
    )

    assert completion_index < arrival_index
    assert results[1].start_time == pytest.approx(1.0)