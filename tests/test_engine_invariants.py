"""Check engine invariants: unfinished counts, lifecycle order, and overlap."""

import numpy as np
import pytest

from edge_sim.models import CloudletConfig, TaskSpec
from edge_sim.policies import RoundRobinPolicy
from edge_sim.simulator import simulate_multi_cloudlet


class RecordingPolicy:
    """Record the unfinished-count snapshot seen by every routing decision."""

    def __init__(self):
        self.history = []

    def select_destination(self, unfinished_counts, routing_rng):
        self.history.append(tuple(unfinished_counts))
        return 0


class FixedDestinations:
    """Return a pre-scripted destination for each routing decision."""

    def __init__(self, destinations):
        self._destinations = iter(destinations)

    def select_destination(self, unfinished_counts, routing_rng):
        return next(self._destinations)


def test_counts_include_transferring_waiting_and_computing_tasks():
    cloudlets = (
        CloudletConfig("A", 1.0, 1.0, 1.0),
        CloudletConfig("B", 1.0, 1.0, 1.0),
    )
    tasks = [
        TaskSpec(0, 0.0, 1, 2.0, 1.0),   # transferring until ready at 1.0
        TaskSpec(1, 0.5, 0, 1.0, 1.0),   # local, starts while task 0 transfers
        TaskSpec(2, 0.8, 1, 1.0, 1.0),   # remote, waits behind earlier tasks
        TaskSpec(3, 2.4, 0, 1.0, 1.0),   # local, routes while task 0 computes
    ]
    policy = RecordingPolicy()

    results = simulate_multi_cloudlet(
        tasks=tasks,
        cloudlets=cloudlets,
        policy=policy,
        routing_rng=np.random.default_rng(0),
        transfers_enabled=True,
    )

    assert len(results) == 4
    assert policy.history == [(0, 0), (1, 0), (2, 0), (2, 0)]


def test_lifecycle_order_and_non_overlapping_computation():
    cloudlets = (
        CloudletConfig("A", 1.0, 10.0, 10.0),
        CloudletConfig("B", 2.0, 10.0, 10.0),
    )
    tasks = [
        TaskSpec(0, 0.0, 0, 1.0, 1.0),
        TaskSpec(1, 0.1, 1, 2.0, 2.0),
        TaskSpec(2, 0.2, 0, 0.5, 1.0),
        TaskSpec(3, 0.3, 1, 1.0, 1.0),
    ]

    results = simulate_multi_cloudlet(
        tasks=tasks,
        cloudlets=cloudlets,
        policy=RoundRobinPolicy(),
        routing_rng=np.random.default_rng(0),
        transfers_enabled=True,
    )

    for result in results:
        assert (
            result.task.arrival_time
            <= result.ready_time
            <= result.start_time
            <= result.finish_time
        )
        expected_service = result.task.workload / cloudlets[result.destination].capacity
        assert result.service_time == pytest.approx(expected_service)

    for destination in range(len(cloudlets)):
        starts = sorted(
            (result for result in results if result.destination == destination),
            key=lambda result: result.start_time,
        )
        for earlier, later in zip(starts, starts[1:]):
            assert earlier.finish_time <= later.start_time


def test_independent_transfers_overlap_without_sharing_bandwidth():
    cloudlets = (
        CloudletConfig("A", 10.0, 1.0, 1.0),
        CloudletConfig("B", 10.0, 1.0, 1.0),
    )
    tasks = [
        TaskSpec(0, 0.0, 0, 0.1, 1.0),
        TaskSpec(1, 0.0, 1, 0.1, 1.0),
    ]

    results = simulate_multi_cloudlet(
        tasks=tasks,
        cloudlets=cloudlets,
        policy=FixedDestinations([1, 0]),
        routing_rng=np.random.default_rng(0),
        transfers_enabled=True,
    )

    assert results[0].ready_time == pytest.approx(1.0)
    assert results[1].ready_time == pytest.approx(1.0)
    assert results[0].start_time == pytest.approx(1.0)
    assert results[1].start_time == pytest.approx(1.0)
