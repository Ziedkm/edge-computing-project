"""Define immutable cloudlet settings, external task inputs, and completed-task records.

Times are seconds, data sizes MB, and capacity work units per second. Source and
destination identifiers are zero-based indices into the configured cloudlets.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class CloudletConfig:
    """Describe one FIFO computation resource and its independent transfer rates."""

    name: str
    capacity: float
    bandwidth_out: float
    bandwidth_in: float


@dataclass(frozen=True)
class TaskSpec:
    """Preserve the policy-independent input for a task, numbered by arrival order."""

    task_id: int
    arrival_time: float
    source: int
    workload: float
    data_mb: float


@dataclass(frozen=True)
class TaskResult:
    """Record a completed task; derive durations from timestamps to avoid drift.

    The engine will retain warm-up state and mark the measured arrival cohort
    using is_measured. Metrics must exclude all other tasks. These records do not
    enforce engine invariants; deterministic simulator tests will check them.
    """

    task: TaskSpec
    destination: int
    ready_time: float
    start_time: float
    finish_time: float
    is_measured: bool

    @property
    def transfer_time(self) -> float:
        return self.ready_time - self.task.arrival_time

    @property
    def service_time(self) -> float:
        return self.finish_time - self.start_time

    @property
    def waiting_time(self) -> float:
        return self.start_time - self.ready_time

    @property
    def response_time(self) -> float:
        return self.finish_time - self.task.arrival_time
