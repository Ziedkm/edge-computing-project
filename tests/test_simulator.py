"""Check transfer calculations and single-cloudlet simulation."""

import pytest

from edge_sim.models import CloudletConfig, TaskSpec
from edge_sim.simulator import calculate_transfer_time
from edge_sim.simulator import simulate_single_cloudlet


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
