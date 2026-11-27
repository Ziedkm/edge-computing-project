"""Check transfer calculations before building the simulation engine."""

import pytest

from edge_sim.models import CloudletConfig, TaskSpec
from edge_sim.simulator import calculate_transfer_time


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
