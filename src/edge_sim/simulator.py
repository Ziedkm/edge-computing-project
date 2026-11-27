"""Simulate task transfers, waiting queues, and computation at cloudlets."""

from collections import deque
from collections.abc import Iterable
from heapq import heapify, heappop, heappush

from .models import CloudletConfig, TaskResult, TaskSpec

_ARRIVAL_PRIORITY = 2
_COMPLETION_PRIORITY = 0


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
    trace: list[str] | None = None,
) -> list[TaskResult]:
    """Run local tasks through one FIFO cloudlet using an event heap.

    This first-milestone simulation processes arrival and completion events in
    timestamp order. Completions win ties so the server is free before a task
    arriving at the same instant. It is a local-only prototype; the future
    multi-cloudlet engine will add routing and remote transfers.

    If trace is a list, human-readable event lines are appended to it.
    """

    cloudlets = (cloudlet,)
    results: list[TaskResult] = []
    waiting: deque[TaskSpec] = deque()
    server_busy = False

    # Event tuple: (time, priority, task_id, kind, payload).
    events = [
        (task.arrival_time, _ARRIVAL_PRIORITY, task.task_id, "arrival", task)
        for task in tasks
    ]
    heapify(events)

    def start_task(task: TaskSpec, start_time: float) -> None:
        service_time = calculate_service_time(task, 0, cloudlets)
        finish_time = start_time + service_time
        result = TaskResult(
            task=task,
            destination=0,
            ready_time=task.arrival_time,
            start_time=start_time,
            finish_time=finish_time,
            is_measured=True,
        )
        results.append(result)
        heappush(
            events,
            (finish_time, _COMPLETION_PRIORITY, task.task_id, "completion", result),
        )
        if trace is not None:
            trace.append(
                f"{start_time:6.2f}  START       task {task.task_id} "
                f"(finishes at {finish_time:.2f})"
            )

    while events:
        time, _priority, task_id, kind, payload = heappop(events)

        if kind == "arrival":
            task = payload
            if trace is not None:
                trace.append(
                    f"{time:6.2f}  ARRIVAL     task {task_id} "
                    f"(workload {task.workload:.2f})"
                )
            waiting.append(task)
            if not server_busy:
                server_busy = True
                start_task(waiting.popleft(), time)
            elif trace is not None:
                trace.append(f"{time:6.2f}  QUEUE       task {task_id} (server busy)")
            continue

        result = payload
        server_busy = False
        if trace is not None:
            trace.append(
                f"{time:6.2f}  COMPLETION  task {task_id} (server free)"
            )
        if waiting:
            server_busy = True
            start_task(waiting.popleft(), time)

    return results
