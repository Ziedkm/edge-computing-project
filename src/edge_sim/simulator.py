"""Simulate task transfers, waiting queues, and computation at cloudlets."""

from .models import CloudletConfig, TaskSpec
from .models import TaskResult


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
def simulate_single_cloudlet(
    tasks,
    cloudlet: CloudletConfig
) -> list[TaskResult]:

    results = []
    available_time = 0.0

    for task in tasks:

        ready_time = task.arrival_time

        start_time = max(
            ready_time,
            available_time
        )

        service_time = task.workload / cloudlet.capacity

        finish_time = start_time + service_time

        available_time = finish_time

        result = TaskResult(
            task=task,
            destination=0,
            ready_time=ready_time,
            start_time=start_time,
            finish_time=finish_time,
            is_measured=True
        )

        results.append(result)

    return results
