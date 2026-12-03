"""Check warm-up, measured-cohort, background-arrival, and stopping behavior."""

from itertools import count

import numpy as np
import pytest

from edge_sim.models import CloudletConfig, TaskSpec
from edge_sim.simulator import simulate_multi_cloudlet


class AlwaysFirstCloudlet:
    """Route every task to cloudlet 0."""

    def select_destination(self, unfinished_counts, routing_rng):
        return 0


def test_measured_cohort_preserves_warmup_state_and_stops():
    cloudlet = CloudletConfig("A", 1.0, 10.0, 10.0)
    tasks = [
        # Warm-up task keeps the cloudlet busy until time 2.
        TaskSpec(0, 0.0, 0, 2.0, 1.0),
        # Measured task waits behind the warm-up task.
        TaskSpec(1, 1.0, 0, 1.0, 1.0),
        # Background task arrives before the measured task finishes.
        TaskSpec(2, 2.0, 0, 1.0, 1.0),
    ]

    results = simulate_multi_cloudlet(
        tasks=tasks,
        cloudlets=(cloudlet,),
        policy=AlwaysFirstCloudlet(),
        routing_rng=np.random.default_rng(0),
        transfers_enabled=False,
        warmup_arrivals=1,
        measured_arrivals=1,
    )

    measured = [result for result in results if result.is_measured]
    by_id = {result.task.task_id: result for result in results}

    assert [result.task.task_id for result in measured] == [1]
    assert by_id[0].is_measured is False
    assert by_id[1].start_time == pytest.approx(2.0)
    assert by_id[1].finish_time == pytest.approx(3.0)
    assert 2 not in by_id


def test_background_arrivals_continue_until_last_measured_task_finishes():
    cloudlet = CloudletConfig("A", 1.0, 10.0, 10.0)
    tasks = [
        TaskSpec(0, 0.0, 0, 3.0, 1.0),
        TaskSpec(1, 1.0, 0, 1.0, 1.0),
        TaskSpec(2, 2.0, 0, 1.0, 1.0),
    ]
    trace = []

    results = simulate_multi_cloudlet(
        tasks=tasks,
        cloudlets=(cloudlet,),
        policy=AlwaysFirstCloudlet(),
        routing_rng=np.random.default_rng(0),
        transfers_enabled=False,
        trace=trace,
        warmup_arrivals=0,
        measured_arrivals=1,
    )

    assert [result.task.task_id for result in results] == [0]
    assert results[0].is_measured is True
    assert any("ARRIVAL     task 1" in line for line in trace)
    assert any("ARRIVAL     task 2" in line for line in trace)
    assert not any("START       task 1" in line for line in trace)


def test_short_stream_cannot_complete_measured_cohort():
    cloudlet = CloudletConfig("A", 1.0, 10.0, 10.0)
    tasks = [TaskSpec(0, 0.0, 0, 1.0, 1.0)]

    with pytest.raises(ValueError, match="measured tasks were completed"):
        simulate_multi_cloudlet(
            tasks=tasks,
            cloudlets=(cloudlet,),
            policy=AlwaysFirstCloudlet(),
            routing_rng=np.random.default_rng(0),
            transfers_enabled=False,
            warmup_arrivals=0,
            measured_arrivals=2,
        )


def test_infinite_stream_stops_after_measured_task_completes():
    cloudlet = CloudletConfig("A", 1.0, 10.0, 10.0)

    def endless_tasks():
        for task_id in count():
            yield TaskSpec(task_id, float(task_id), 0, 0.5, 1.0)

    results = simulate_multi_cloudlet(
        tasks=endless_tasks(),
        cloudlets=(cloudlet,),
        policy=AlwaysFirstCloudlet(),
        routing_rng=np.random.default_rng(0),
        transfers_enabled=False,
        warmup_arrivals=0,
        measured_arrivals=1,
    )

    assert [result.task.task_id for result in results] == [0]
    assert results[0].is_measured is True
