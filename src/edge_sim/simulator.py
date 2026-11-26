"""Simulate task transfers, waiting queues, and computation at cloudlets."""

from .models import CloudletConfig, TaskSpec,TaskResult


def calculate_transfer_time(
    task: TaskSpec,
    destination: int,
    cloudlets: tuple[CloudletConfig, ...],
    transfers_enabled: bool,
) -> float:
    """Return the time needed to move a task's data to its destination."""

    if not transfers_enabled:
        return 0.0

    if task.source == destination:
        return 0.0

    source_cloudlet = cloudlets[task.source]
    destination_cloudlet = cloudlets[destination]

    return task.data_mb / min(source_cloudlet.bandwidth_out, destination_cloudlet.bandwidth_in)

def calculate_service_time(
    task: TaskSpec,
    destination: int,
    cloudlets: tuple[CloudletConfig, ...],
) -> float:
    """Return how long the destination takes to compute the task."""

    destination_cloudlet = cloudlets[destination]
    return task.workload / destination_cloudlet.capacity

def schedule_task(
    task: TaskSpec,
    destination: int,
    cloudlets: tuple[CloudletConfig, ...],
    transfers_enabled: bool,
    server_available_at: float,
    is_measured: bool,
) -> TaskResult:
    """Schedule one task on its destination and record its lifecycle.

    server_available_at is when the destination can start its next computation.
    """

    transfer_time = calculate_transfer_time(
        task, destination, cloudlets, transfers_enabled
    )
    service_time = calculate_service_time(task, destination, cloudlets)

    # TODO: Calculate these three timestamps.
    ready_time = task.arrival_time + transfer_time
    start_time = max(ready_time, server_available_at)
    finish_time = start_time + service_time

    return TaskResult(
        task=task,
        destination=destination,
        ready_time=ready_time,
        start_time=start_time,
        finish_time=finish_time,
        is_measured=is_measured,
    )
