"""Simulate task transfers, waiting queues, and computation at cloudlets."""

from collections.abc import Iterable

from .models import CloudletConfig, TaskResult, TaskSpec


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

    return task.data_mb / min(
        source_cloudlet.bandwidth_out,
        destination_cloudlet.bandwidth_in,
    )


def calculate_service_time(
    task: TaskSpec,
    destination: int,
    cloudlets: tuple[CloudletConfig, ...],
) -> float:
    """Return how long the destination takes to compute the task."""

    return task.workload / cloudlets[destination].capacity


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


def simulate_single_cloudlet(
    tasks: Iterable[TaskSpec],
    cloudlet: CloudletConfig,
) -> list[TaskResult]:
    """Run local tasks through one FIFO cloudlet without transfer delays.

    This is an early local-only helper. The multi-cloudlet engine will route
    tasks and model remote transfers; all results are marked measured for now.
    """

    cloudlets = (cloudlet,)
    server_available_at = 0.0
    results = []

    for task in tasks:
        result = schedule_task(
            task,
            destination=0,
            cloudlets=cloudlets,
            transfers_enabled=False,
            server_available_at=server_available_at,
            is_measured=True,
        )
        results.append(result)
        server_available_at = result.finish_time

    return results
