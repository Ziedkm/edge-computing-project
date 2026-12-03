"""Simulate task transfers, waiting queues, and computation at cloudlets."""

from collections import deque
from collections.abc import Iterable, Sequence
from heapq import heapify, heappop, heappush  # to process events chronologically
from typing import Protocol

import numpy as np

from .models import CloudletConfig, TaskResult, TaskSpec


class RoutingPolicy(Protocol):
    """Define the routing interface shared by RR, JSQ, and P2C."""

    def select_destination(
        self,
        unfinished_counts: Sequence[int],
        routing_rng: np.random.Generator,
    ) -> int:
        ...


_COMPLETION_PRIORITY = 0
_READY_PRIORITY = 1
_ARRIVAL_PRIORITY = 2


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

        server_busy = False
        if trace is not None:
            trace.append(
                f"{time:6.2f}  COMPLETION  task {task_id} (server free)"
            )
        if waiting:
            server_busy = True
            start_task(waiting.popleft(), time)

    return results


def simulate_multi_cloudlet(
    tasks: Iterable[TaskSpec],
    cloudlets: tuple[CloudletConfig, ...],
    policy: RoutingPolicy,
    routing_rng: np.random.Generator,
    transfers_enabled: bool = True,
    trace: list[str] | None = None,
    warmup_arrivals: int = 0,
    measured_arrivals: int | None = None,
) -> list[TaskResult]:
    """Simulate arrivals, transfers, queues, and computation across cloudlets.

    Routing happens when a task arrives. Its ready event occurs after its
    transfer delay. Each cloudlet has an independent FIFO queue ordered by
    (ready_time, task_id).

    Events are processed in this order at equal timestamps:
        1. Completion
        2. Data ready
        3. Arrival

    With ``measured_arrivals=None``, every supplied task is measured and the
    complete finite stream is processed. When ``measured_arrivals`` is set, the
    first ``warmup_arrivals`` tasks are simulated normally, the next
    ``measured_arrivals`` tasks are marked measured, and background arrivals
    continue until every measured task has completed. Warm-up state is kept at
    the measurement boundary; warm-up and background results have
    ``is_measured=False``. Results are returned in task-ID order.
    """

    if not cloudlets:
        raise ValueError("At least one cloudlet is required.")
    if warmup_arrivals < 0:
        raise ValueError("warmup_arrivals must be nonnegative.")
    if measured_arrivals is not None and measured_arrivals <= 0:
        raise ValueError("measured_arrivals must be positive when provided.")
    if measured_arrivals is None and warmup_arrivals != 0:
        raise ValueError("warmup_arrivals requires measured_arrivals.")

    measure_cohort = measured_arrivals is not None
    number_of_cloudlets = len(cloudlets)

    # One ready-time heap and one busy flag for each cloudlet.
    waiting_queues: list[list[tuple[float, int, TaskSpec, bool]]] = [
        [] for _ in cloudlets
    ]
    server_busy = [False] * number_of_cloudlets

    # Number of routed tasks that have not completed at each cloudlet.
    unfinished_counts = [0] * number_of_cloudlets

    results: list[TaskResult] = []
    events: list[tuple[float, int, int, str, object]] = []

    task_iterator = iter(tasks)
    next_task = next(task_iterator, None)
    seen_task_ids: set[int] = set()
    arrival_sequence = 0

    def schedule_next_arrival() -> None:
        """Pull one external task into the event heap, keeping the stream lazy."""

        nonlocal next_task, arrival_sequence

        if next_task is None:
            return

        task = next_task
        if task.task_id in seen_task_ids:
            raise ValueError(f"Duplicate task ID: {task.task_id}")
        seen_task_ids.add(task.task_id)

        if measure_cohort:
            is_measured = (
                warmup_arrivals
                <= arrival_sequence
                < warmup_arrivals + measured_arrivals
            )
        else:
            is_measured = True

        heappush(
            events,
            (
                task.arrival_time,
                _ARRIVAL_PRIORITY,
                task.task_id,
                "arrival",
                (task, is_measured),
            ),
        )
        arrival_sequence += 1
        next_task = next(task_iterator, None)

    def start_next_task(destination: int, current_time: float) -> None:
        """Start the earliest-ready task waiting at one cloudlet."""

        queue = waiting_queues[destination]

        if server_busy[destination] or not queue:
            return

        ready_time, task_id, task, is_measured = heappop(queue)

        start_time = max(current_time, ready_time)
        service_time = calculate_service_time(task, destination, cloudlets)
        finish_time = start_time + service_time

        result = TaskResult(
            task=task,
            destination=destination,
            ready_time=ready_time,
            start_time=start_time,
            finish_time=finish_time,
            is_measured=is_measured,
        )
        results.append(result)
        server_busy[destination] = True

        heappush(
            events,
            (
                finish_time,
                _COMPLETION_PRIORITY,
                task_id,
                "completion",
                result,
            ),
        )

        if trace is not None:
            trace.append(
                f"{start_time:6.2f}  START       task {task_id} "
                f"on cloudlet {destination} "
                f"(finishes at {finish_time:.2f})"
            )

    measured_completed = 0
    schedule_next_arrival()

    while events:
        time, _priority, task_id, kind, payload = heappop(events)

        if kind == "arrival":
            if not isinstance(payload, tuple):
                raise RuntimeError("Invalid arrival event payload.")

            task, is_measured = payload
            if not isinstance(task, TaskSpec):
                raise RuntimeError("Invalid task in arrival event.")

            if trace is not None:
                trace.append(f"{time:6.2f}  ARRIVAL     task {task_id}")

            destination = policy.select_destination(
                unfinished_counts,
                routing_rng,
            )

            if not 0 <= destination < number_of_cloudlets:
                raise ValueError(
                    f"Policy selected invalid cloudlet index: {destination}"
                )

            # The task is unfinished from the moment it is routed.
            unfinished_counts[destination] += 1

            transfer_time = calculate_transfer_time(
                task,
                destination,
                cloudlets,
                transfers_enabled,
            )
            ready_time = task.arrival_time + transfer_time

            if trace is not None:
                trace.append(
                    f"{time:6.2f}  ROUTING     task {task_id} "
                    f"-> cloudlet {destination}"
                )
                if transfer_time > 0:
                    trace.append(
                        f"{time:6.2f}  TRANSFER    task {task_id} "
                        f"(ready at {ready_time:.2f})"
                    )

            # Keep the arrival stream extendable for background arrivals.
            schedule_next_arrival()

            heappush(
                events,
                (
                    ready_time,
                    _READY_PRIORITY,
                    task_id,
                    "ready",
                    (task, destination, is_measured),
                ),
            )
            continue

        if kind == "ready":
            if not isinstance(payload, tuple) or len(payload) != 3:
                raise RuntimeError("Invalid ready event payload.")

            task, destination, is_measured = payload
            if not isinstance(task, TaskSpec):
                raise RuntimeError("Invalid task in ready event.")

            if trace is not None:
                trace.append(
                    f"{time:6.2f}  READY       task {task_id} "
                    f"at cloudlet {destination}"
                )

            # Heap ordering guarantees earliest ready time, then task ID.
            heappush(
                waiting_queues[destination],
                (time, task_id, task, is_measured),
            )
            start_next_task(destination, time)
            continue

        if kind == "completion":
            if not isinstance(payload, TaskResult):
                raise RuntimeError("Invalid completion event payload.")

            result = payload
            destination = result.destination

            server_busy[destination] = False
            unfinished_counts[destination] -= 1

            if result.is_measured:
                measured_completed += 1

            if trace is not None:
                trace.append(
                    f"{time:6.2f}  COMPLETION  task {task_id} "
                    f"on cloudlet {destination}"
                )

            if measure_cohort and measured_completed == measured_arrivals:
                break

            start_next_task(destination, time)
            continue

        raise RuntimeError(f"Unknown event type: {kind}")

    if measure_cohort and measured_completed < measured_arrivals:
        raise ValueError(
            "Task stream ended before all measured tasks completed."
        )

    return sorted(results, key=lambda result: result.task.task_id)
