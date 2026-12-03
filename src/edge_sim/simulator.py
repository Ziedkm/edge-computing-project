
"""Simulate task transfers, waiting queues, and computation at cloudlets."""

from collections import deque
from collections.abc import Iterable, Sequence
from heapq import heapify, heappop, heappush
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
    """Schedule one task and record its lifecycle."""

    transfer_time = calculate_transfer_time(
        task,
        destination,
        cloudlets,
        transfers_enabled,
    )

    service_time = calculate_service_time(
        task,
        destination,
        cloudlets,
    )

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
    """Run local tasks through one FIFO cloudlet using an event heap."""

    cloudlets = (cloudlet,)

    results: list[TaskResult] = []

    waiting: deque[TaskSpec] = deque()

    server_busy = False

    # Create arrival events.
    events = [
        (
            task.arrival_time,
            _ARRIVAL_PRIORITY,
            task.task_id,
            "arrival",
            task,
        )
        for task in tasks
    ]

    heapify(events)

    def start_task(
        task: TaskSpec,
        start_time: float,
    ) -> None:

        service_time = calculate_service_time(
            task,
            0,
            cloudlets,
        )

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
            (
                finish_time,
                _COMPLETION_PRIORITY,
                task.task_id,
                "completion",
                result,
            ),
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

                start_task(
                    waiting.popleft(),
                    time,
                )

            elif trace is not None:

                trace.append(
                    f"{time:6.2f}  QUEUE       task {task_id} "
                    f"(server busy)"
                )

            continue

        server_busy = False

        if trace is not None:
            trace.append(
                f"{time:6.2f}  COMPLETION  task {task_id} "
                f"(server free)"
            )

        if waiting:

            server_busy = True

            start_task(
                waiting.popleft(),
                time,
            )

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
    """Simulate arrivals, transfers, queues, and computation.

    Each cloudlet has an independent FIFO computation queue.

    Events at identical timestamps are processed in this order:
        1. Completion
        2. Arrival
        3. Data ready

    Warm-up tasks affect system state but are not measured.

    When measured_arrivals is specified, background arrivals
    continue until all measured tasks have completed.

    When measured_arrivals is None, the entire finite task
    stream is processed.

    Results contain completed tasks in task-ID order.
    """

    # ---------------------------------------------------------
    # Input validation
    # ---------------------------------------------------------

    if not cloudlets:
        raise ValueError(
            "At least one cloudlet is required."
        )

    if warmup_arrivals < 0:
        raise ValueError(
            "Warm-up arrivals cannot be negative."
        )

    if (
        measured_arrivals is not None
        and measured_arrivals <= 0
    ):
        raise ValueError(
            "Measured arrivals must be positive."
        )

    # ---------------------------------------------------------
    # Continuous task stream
    # ---------------------------------------------------------

    task_iterator = iter(tasks)

    seen_task_ids: set[int] = set()

    last_arrival_key: tuple[float, int] | None = None

    number_of_cloudlets = len(cloudlets)

    # ---------------------------------------------------------
    # Cloudlet state
    # ---------------------------------------------------------

    waiting_queues: list[
        list[tuple[float, int, TaskSpec]]
    ] = [
        [] for _ in cloudlets
    ]

    server_busy = [False] * number_of_cloudlets

    unfinished_counts = [0] * number_of_cloudlets

    results: list[TaskResult] = []

    completed_measured = 0

    # Event format:
    # (time, priority, task_id, event_type, payload)

    events: list[
        tuple[float, int, int, str, object]
    ] = []

    # ---------------------------------------------------------
    # Schedule the next external arrival
    # ---------------------------------------------------------

    def schedule_next_arrival() -> None:

        nonlocal last_arrival_key

        task = next(task_iterator, None)

        if task is None:
            return

        if task.task_id in seen_task_ids:
            raise ValueError(
                "Task IDs must be unique."
            )

        arrival_key = (
            task.arrival_time,
            task.task_id,
        )

        if (
            last_arrival_key is not None
            and arrival_key < last_arrival_key
        ):
            raise ValueError(
                "Tasks must be provided in chronological order."
            )

        last_arrival_key = arrival_key

        seen_task_ids.add(task.task_id)

        heappush(
            events,
            (
                task.arrival_time,
                _ARRIVAL_PRIORITY,
                task.task_id,
                "arrival",
                task,
            ),
        )

    # ---------------------------------------------------------
    # Start the next waiting task
    # ---------------------------------------------------------

    def start_next_task(
        destination: int,
        current_time: float,
    ) -> None:

        queue = waiting_queues[destination]

        if server_busy[destination] or not queue:
            return

        ready_time, task_id, task = heappop(queue)

        start_time = max(
            current_time,
            ready_time,
        )

        service_time = calculate_service_time(
            task,
            destination,
            cloudlets,
        )

        finish_time = start_time + service_time

        result = TaskResult(
            task=task,
            destination=destination,
            ready_time=ready_time,
            start_time=start_time,
            finish_time=finish_time,
            is_measured=(
                task.task_id >= warmup_arrivals
                and (
                    measured_arrivals is None
                    or task.task_id
                    < warmup_arrivals + measured_arrivals
                )
            ),
        )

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

    # ---------------------------------------------------------
    # Main simulation loop
    # ---------------------------------------------------------

    schedule_next_arrival()

    while events:

        time, _priority, task_id, kind, payload = heappop(events)

        # -----------------------------------------------------
        # EVENT 1: Task arrival and routing
        # -----------------------------------------------------

        if kind == "arrival":

            if not isinstance(payload, TaskSpec):
                raise RuntimeError(
                    "Invalid arrival event payload."
                )

            task = payload

            if trace is not None:
                trace.append(
                    f"{time:6.2f}  ARRIVAL     task {task_id}"
                )

            # Select the destination using the routing policy.

            destination = policy.select_destination(
                unfinished_counts,
                routing_rng,
            )

            if not 0 <= destination < number_of_cloudlets:
                raise ValueError(
                    f"Policy selected invalid cloudlet "
                    f"index: {destination}"
                )

            # Count the task as unfinished immediately.

            unfinished_counts[destination] += 1

            # Calculate transfer duration.

            transfer_time = calculate_transfer_time(
                task,
                destination,
                cloudlets,
                transfers_enabled,
            )

            ready_time = (
                task.arrival_time + transfer_time
            )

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

            # Schedule the data-ready event.

            heappush(
                events,
                (
                    ready_time,
                    _READY_PRIORITY,
                    task_id,
                    "ready",
                    (task, destination),
                ),
            )

            # Retrieve the next external task.
            # This also permits background arrivals.

            schedule_next_arrival()

            continue

        # -----------------------------------------------------
        # EVENT 2: Task becomes ready after data transfer
        # -----------------------------------------------------

        if kind == "ready":

            if (
                not isinstance(payload, tuple)
                or len(payload) != 2
            ):
                raise RuntimeError(
                    "Invalid ready event payload."
                )

            task, destination = payload

            if not isinstance(task, TaskSpec):
                raise RuntimeError(
                    "Invalid task in ready event."
                )

            if trace is not None:
                trace.append(
                    f"{time:6.2f}  READY       task {task_id} "
                    f"at cloudlet {destination}"
                )

            # FIFO ordered by ready time, then task ID.

            heappush(
                waiting_queues[destination],
                (
                    time,
                    task_id,
                    task,
                ),
            )

            # Start computation if the cloudlet is available.

            start_next_task(
                destination,
                time,
            )

            continue

        # -----------------------------------------------------
        # EVENT 3: Computation completes
        # -----------------------------------------------------

        if kind == "completion":

            if not isinstance(payload, TaskResult):
                raise RuntimeError(
                    "Invalid completion event payload."
                )

            result = payload

            destination = result.destination

            # Free the cloudlet.

            server_busy[destination] = False

            # Remove the completed task from unfinished counts.

            unfinished_counts[destination] -= 1

            # Store only completed results.

            results.append(result)

            if trace is not None:
                trace.append(
                    f"{time:6.2f}  COMPLETION  task {task_id} "
                    f"on cloudlet {destination}"
                )

            # Update the measured-task completion counter.

            if result.is_measured:

                completed_measured += 1

            # Stop when all measured tasks have completed.

            if (
                measured_arrivals is not None
                and completed_measured == measured_arrivals
            ):
                break

            # Start the next waiting task.

            start_next_task(
                destination,
                time,
            )

            continue

        raise RuntimeError(
            f"Unknown event type: {kind}"
        )

    # ---------------------------------------------------------
    # Verify the measurement cohort
    # ---------------------------------------------------------

    if (
        measured_arrivals is not None
        and completed_measured != measured_arrivals
    ):
        raise ValueError(
            "Not enough measured tasks were completed."
        )

    # Return completed tasks in task-ID order.

    return sorted(
        results,
        key=lambda result: result.task.task_id,
    )
