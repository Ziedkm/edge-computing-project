"""Check shared task-record immutability and hand-calculated lifecycle durations."""

from dataclasses import FrozenInstanceError

import pytest

from edge_sim.models import CloudletConfig, TaskResult, TaskSpec


def test_completed_task_durations():
    task = TaskSpec(task_id=0, arrival_time=1.0, source=0, workload=0.5, data_mb=2.0)
    result = TaskResult(
        task=task, destination=1, ready_time=1.2, start_time=1.5,
        finish_time=1.75, is_measured=True,
    )
    assert result.transfer_time == pytest.approx(0.2)
    assert result.waiting_time == pytest.approx(0.3)
    assert result.service_time == pytest.approx(0.25)
    assert result.response_time == pytest.approx(0.75)
    assert result.response_time == pytest.approx(
        result.transfer_time + result.waiting_time + result.service_time
    )


def test_local_task_with_no_wait():
    task = TaskSpec(0, 0.0, 0, 0.5, 1.0)
    result = TaskResult(task, 0, 0.0, 0.0, 0.5, False)
    assert result.transfer_time == result.waiting_time == 0.0
    assert result.response_time == result.service_time == 0.5
    assert not result.is_measured


@pytest.mark.parametrize(
    ("record", "field", "value"),
    [
        (CloudletConfig("A", 1.0, 10.0, 10.0), "capacity", 2.0),
        (TaskSpec(0, 0.0, 0, 0.5, 1.0), "task_id", 1),
        (TaskResult(TaskSpec(0, 0.0, 0, 0.5, 1.0), 0, 0.0, 0.0, 0.5, True),
         "finish_time", 1.0),
    ],
)
def test_shared_records_are_immutable(record, field, value):
    with pytest.raises(FrozenInstanceError):
        setattr(record, field, value)
