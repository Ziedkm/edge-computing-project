"""Check event priority when a transfer becomes ready and another task arrives."""

import numpy as np

from edge_sim.models import CloudletConfig, TaskSpec
from edge_sim.simulator import simulate_multi_cloudlet


class FixedDestinations:
    """Return a pre-scripted destination for each routing decision."""

    def __init__(self, destinations):
        self._destinations = iter(destinations)

    def select_destination(self, unfinished_counts, routing_rng):
        return next(self._destinations)


def test_ready_event_precedes_arrival_at_same_timestamp():
    cloudlets = (
        CloudletConfig("A", 10.0, 1.0, 1.0),
        CloudletConfig("B", 10.0, 1.0, 1.0),
    )
    tasks = [
        # Routed to B, so its 1 MB transfer takes 1 second and becomes ready at 1.0.
        TaskSpec(0, 0.0, 0, 0.1, 1.0),
        # Arrives at the same instant that task 0 becomes ready.
        TaskSpec(1, 1.0, 0, 0.1, 1.0),
    ]
    trace = []

    results = simulate_multi_cloudlet(
        tasks=tasks,
        cloudlets=cloudlets,
        policy=FixedDestinations([1, 0]),
        routing_rng=np.random.default_rng(0),
        transfers_enabled=True,
        trace=trace,
    )

    ready_index = next(
        index for index, line in enumerate(trace) if "READY       task 0" in line
    )
    arrival_index = next(
        index for index, line in enumerate(trace) if "ARRIVAL     task 1" in line
    )

    assert ready_index < arrival_index
    assert results[0].destination == 1
    assert results[1].destination == 0
