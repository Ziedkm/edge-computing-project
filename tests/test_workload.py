"""Test the repeatable artificial task stream."""

from itertools import islice

import pytest

from edge_sim.workload import generate_tasks


def take_tasks(count=20, rate=2.0, seed=123):
    return list(islice(generate_tasks(rate, seed), count))


def test_same_seed_replays_same_tasks():
    assert take_tasks() == take_tasks()


def test_task_ids_and_arrival_order():
    tasks = take_tasks()

    assert [task.task_id for task in tasks] == list(range(20))
    assert all(
        earlier.arrival_time < later.arrival_time
        for earlier, later in zip(tasks, tasks[1:])
    )


def test_generated_task_values_are_valid():
    tasks = take_tasks(count=100)

    assert {task.source for task in tasks} == {0, 1, 2}

    assert all(task.workload > 0 for task in tasks)
    assert all(1.0 <= task.data_mb <= 5.0 for task in tasks)


def test_different_seeds_produce_different_tasks():
    assert take_tasks(seed=1) != take_tasks(seed=2)


@pytest.mark.parametrize("rate", [0, -1])
def test_invalid_arrival_rate_is_rejected(rate):
    with pytest.raises(ValueError):
        next(generate_tasks(rate, seed=123))
