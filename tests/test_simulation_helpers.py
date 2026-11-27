"""Check computation durations and single-task lifecycle scheduling helpers.

These tests live separately from the shared single-cloudlet tests so helper
coverage is not lost when `tests/test_simulator.py` is updated by another owner.
"""

import pytest

from edge_sim.models import CloudletConfig, TaskSpec
from edge_sim.simulator import calculate_service_time, schedule_task


@pytest.mark.parametrize(
    ("destination", "expected"),
    [(0, 1.0), (1, 0.5), (2, 0.25)],
)
def test_service_time_depends_on_capacity(destination, expected):
    cloudlets = (
        CloudletConfig("A", 1.0, 10.0, 10.0),
        CloudletConfig("B", 2.0, 10.0, 10.0),
        CloudletConfig("C", 4.0, 10.0, 10.0),
    )
    task = TaskSpec(0, 0.0, 0, 1.0, 1.0)

    duration = calculate_service_time(task, destination, cloudlets)

    assert duration == pytest.approx(expected)


def test_scheduled_task_waits_for_busy_cloudlet():
    cloudlets = (CloudletConfig("A", 1.0, 10.0, 10.0),)
    task = TaskSpec(0, 0.0, 0, 0.5, 2.0)

    result = schedule_task(
        task,
        destination=0,
        cloudlets=cloudlets,
        transfers_enabled=True,
        server_available_at=1.0,
        is_measured=True,
    )

    assert result.ready_time == pytest.approx(0.0)
    assert result.start_time == pytest.approx(1.0)
    assert result.finish_time == pytest.approx(1.5)


def test_scheduled_remote_task_transfers_before_computing():
    cloudlets = (
        CloudletConfig("A", 1.0, 10.0, 10.0),
        CloudletConfig("B", 2.0, 10.0, 10.0),
    )
    task = TaskSpec(0, 0.5, 0, 1.0, 2.0)

    result = schedule_task(
        task,
        destination=1,
        cloudlets=cloudlets,
        transfers_enabled=True,
        server_available_at=1.0,
        is_measured=True,
    )

    assert result.transfer_time == pytest.approx(0.2)
    assert result.ready_time == pytest.approx(0.7)
    assert result.start_time == pytest.approx(1.0)
    assert result.service_time == pytest.approx(0.5)
    assert result.finish_time == pytest.approx(1.5)
