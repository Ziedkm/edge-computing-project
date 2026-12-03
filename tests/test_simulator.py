
"""Test transfers, FIFO queues, computation, and simulation logic."""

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
    """Always route tasks to cloudlet A."""

    def select_destination(self, unfinished_counts, routing_rng):
        return 0


# ---------------------------------------------------------
# TEST 1: Remote transfer bandwidth
# ---------------------------------------------------------

def test_remote_transfer_uses_slower_bandwidth():
    cloudlets = (
        CloudletConfig("A", 1.0, 10.0, 10.0),
        CloudletConfig("B", 2.0, 10.0, 5.0),
        CloudletConfig("C", 4.0, 10.0, 10.0),
    )

    task = TaskSpec(
        task_id=0,
        arrival_time=0.0,
        source=0,
        workload=0.5,
        data_mb=2.0,
    )

    duration = calculate_transfer_time(
        task, 1, cloudlets, True
    )

    assert duration == pytest.approx(0.4)


# ---------------------------------------------------------
# TEST 2: Single-cloudlet FIFO
# ---------------------------------------------------------

def test_single_cloudlet_fifo():
    cloudlet = CloudletConfig("A", 1.0, 10.0, 10.0)

    tasks = [
        TaskSpec(0, 0.0, 0, 2.0, 1.0),
        TaskSpec(1, 0.5, 0, 1.0, 1.0),
        TaskSpec(2, 1.0, 0, 1.0, 1.0),
    ]

    results = simulate_single_cloudlet(
        tasks=tasks,
        cloudlet=cloudlet,
    )

    assert len(results) == 3

    assert results[0].start_time == pytest.approx(0.0)
    assert results[0].finish_time == pytest.approx(2.0)

    assert results[1].start_time == pytest.approx(2.0)
    assert results[1].finish_time == pytest.approx(3.0)

    assert results[2].start_time == pytest.approx(3.0)
    assert results[2].finish_time == pytest.approx(4.0)


# ---------------------------------------------------------
# TEST 3: Cloudlets compute independently
# ---------------------------------------------------------

def test_multi_cloudlet_computes_independently():
    cloudlets = (
        CloudletConfig("A", 1.0, 10.0, 10.0),
        CloudletConfig("B", 2.0, 10.0, 10.0),
        CloudletConfig("C", 4.0, 10.0, 10.0),
    )

    tasks = [
        TaskSpec(0, 0.0, 0, 2.0, 1.0),
        TaskSpec(1, 0.0, 1, 4.0, 1.0),
        TaskSpec(2, 0.0, 2, 8.0, 1.0),
    ]

    results = simulate_multi_cloudlet(
        tasks=tasks,
        cloudlets=cloudlets,
        policy=RoundRobinPolicy(),
        routing_rng=np.random.default_rng(42),
        transfers_enabled=False,
    )

    assert len(results) == 3

    assert [r.destination for r in results] == [0, 1, 2]

    for r in results:
        assert r.start_time == pytest.approx(0.0)
        assert r.finish_time == pytest.approx(2.0)


# ---------------------------------------------------------
# TEST 4: FIFO by ready time and task ID
# ---------------------------------------------------------

def test_multi_cloudlet_fifo_uses_ready_time_then_task_id():
    cloudlets = (
        CloudletConfig("A", 1.0, 1.0, 1.0),
        CloudletConfig("B", 2.0, 1.0, 1.0),
        CloudletConfig("C", 4.0, 1.0, 1.0),
    )

    tasks = [
        TaskSpec(0, 0.0, 0, 2.0, 1.0),
        TaskSpec(10, 0.0, 1, 1.0, 1.0),
        TaskSpec(2, 0.5, 2, 1.0, 0.5),
    ]

    results = simulate_multi_cloudlet(
        tasks=tasks,
        cloudlets=cloudlets,
        policy=AlwaysFirstCloudlet(),
        routing_rng=np.random.default_rng(42),
        transfers_enabled=True,
    )

    by_id = {
        r.task.task_id: r
        for r in results
    }

    assert by_id[0].finish_time == pytest.approx(2.0)

    assert by_id[2].ready_time == pytest.approx(1.0)
    assert by_id[10].ready_time == pytest.approx(1.0)

    assert by_id[2].start_time == pytest.approx(2.0)
    assert by_id[10].start_time == pytest.approx(3.0)


# ---------------------------------------------------------
# TEST 5: Completion before simultaneous arrival
# ---------------------------------------------------------

def test_completion_is_processed_before_arrival_at_same_time():
    cloudlets = (
        CloudletConfig("A", 1.0, 10.0, 10.0),
        CloudletConfig("B", 2.0, 10.0, 10.0),
        CloudletConfig("C", 4.0, 10.0, 10.0),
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


# ---------------------------------------------------------
# TEST 6: Warm-up phase
# ---------------------------------------------------------

def test_warmup_tasks_are_not_measured():
    cloudlets = (
        CloudletConfig("A", 1.0, 10.0, 10.0),
        CloudletConfig("B", 2.0, 10.0, 10.0),
        CloudletConfig("C", 4.0, 10.0, 10.0),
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
        policy=AlwaysFirstCloudlet(),
        routing_rng=np.random.default_rng(42),
        warmup_arrivals=2,
    )

    assert len(results) == 5

    assert [r.is_measured for r in results] == [
        False, False, True, True, True
    ]

    assert results[2].start_time == pytest.approx(4.0)


# ---------------------------------------------------------
# TEST 7: Measurement phase
# ---------------------------------------------------------

def test_measurement_phase():
    cloudlets = (
        CloudletConfig("A", 1.0, 10.0, 10.0),
        CloudletConfig("B", 2.0, 10.0, 10.0),
        CloudletConfig("C", 4.0, 10.0, 10.0),
    )

    tasks = [
        TaskSpec(
            task_id=i,
            arrival_time=float(i),
            source=i % 3,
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


# ---------------------------------------------------------
# TEST 8: Background arrivals and stopping condition
# ---------------------------------------------------------

def test_background_arrivals_and_stopping():
    cloudlets = (
        CloudletConfig("A", 1.0, 10.0, 10.0),
        CloudletConfig("B", 2.0, 10.0, 10.0),
        CloudletConfig("C", 4.0, 10.0, 10.0),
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
        policy=AlwaysFirstCloudlet(),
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

    assert any(
        "ARRIVAL     task 5" in line
        for line in trace
    )

    assert max(
        r.finish_time for r in results
    ) == pytest.approx(10.0)

    assert len(results) == 5


# ---------------------------------------------------------
# TEST 9: Independent transfers
# ---------------------------------------------------------

def test_independent_transfers():
    cloudlets = (
        CloudletConfig("A", 1.0, 10.0, 10.0),
        CloudletConfig("B", 2.0, 10.0, 10.0),
        CloudletConfig("C", 4.0, 10.0, 10.0),
    )

    tasks = [
        TaskSpec(0, 0.0, 1, 1.0, 2.0),
        TaskSpec(1, 0.0, 2, 1.0, 2.0),
        TaskSpec(2, 0.0, 0, 1.0, 2.0),
    ]

    results = simulate_multi_cloudlet(
        tasks=tasks,
        cloudlets=cloudlets,
        policy=RoundRobinPolicy(),
        routing_rng=np.random.default_rng(42),
    )

    assert len(results) == 3

    assert [r.destination for r in results] == [0, 1, 2]

    for r in results:
        assert r.ready_time == pytest.approx(0.2)
        assert r.transfer_time == pytest.approx(0.2)


# ---------------------------------------------------------
# TEST 10: Task lifecycle
# ---------------------------------------------------------

def test_task_lifecycle():
    cloudlets = (
        CloudletConfig("A", 1.0, 10.0, 10.0),
        CloudletConfig("B", 2.0, 10.0, 10.0),
        CloudletConfig("C", 4.0, 10.0, 10.0),
    )

    tasks = [
        TaskSpec(i, i * 0.1, (i + 1) % 3, 1.0, 2.0)
        for i in range(12)
    ]

    results = simulate_multi_cloudlet(
        tasks=tasks,
        cloudlets=cloudlets,
        policy=RoundRobinPolicy(),
        routing_rng=np.random.default_rng(42),
    )

    assert len(results) == 12

    assert {r.destination for r in results} == {0, 1, 2}

    for r in results:
        assert (
            r.task.arrival_time
            <= r.ready_time
            <= r.start_time
            <= r.finish_time
        )

        assert r.response_time == pytest.approx(
            r.transfer_time
            + r.waiting_time
            + r.service_time
        )

        assert r.service_time == pytest.approx(
            r.task.workload
            / cloudlets[r.destination].capacity
        )


# ---------------------------------------------------------
# TEST 11: Computations never overlap
# ---------------------------------------------------------

def test_computations_never_overlap():
    cloudlets = (
        CloudletConfig("A", 1.0, 10.0, 10.0),
        CloudletConfig("B", 2.0, 10.0, 10.0),
        CloudletConfig("C", 4.0, 10.0, 10.0),
    )

    tasks = [
        TaskSpec(i, i * 0.1, 0, 2.0, 1.0)
        for i in range(30)
    ]

    results = simulate_multi_cloudlet(
        tasks=tasks,
        cloudlets=cloudlets,
        policy=RoundRobinPolicy(),
        routing_rng=np.random.default_rng(42),
    )

    assert len(results) == 30

    for destination in range(len(cloudlets)):

        assigned = sorted(
            [
                r for r in results
                if r.destination == destination
            ],
            key=lambda r: r.start_time,
        )

        assert len(assigned) == 10

        for previous, current in zip(
            assigned, assigned[1:]
        ):
            assert previous.finish_time <= current.start_time


# ---------------------------------------------------------
# TEST 12: Unfinished task counts
# ---------------------------------------------------------

def test_unfinished_task_counts():
    cloudlets = (
        CloudletConfig("A", 1.0, 10.0, 10.0),
        CloudletConfig("B", 2.0, 10.0, 10.0),
        CloudletConfig("C", 4.0, 10.0, 10.0),
    )

    observed_counts = []

    class RecordingPolicy:

        def select_destination(
            self, unfinished_counts, routing_rng
        ):
            observed_counts.append(
                tuple(unfinished_counts)
            )

            return 0

    tasks = [
        TaskSpec(0, 0.0, 0, 2.0, 1.0),
        TaskSpec(1, 0.1, 0, 1.0, 1.0),
        TaskSpec(2, 0.2, 1, 1.0, 5.0),
        TaskSpec(3, 0.3, 2, 1.0, 1.0),
        TaskSpec(4, 2.0, 0, 1.0, 1.0),
    ]

    results = simulate_multi_cloudlet(
        tasks=tasks,
        cloudlets=cloudlets,
        policy=RecordingPolicy(),
        routing_rng=np.random.default_rng(42),
    )

    assert observed_counts == [
        (0, 0, 0),
        (1, 0, 0),
        (2, 0, 0),
        (3, 0, 0),
        (3, 0, 0),
    ]

    assert len(results) == 5
