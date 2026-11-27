"""Define immutable cloudlet settings, external task inputs, and completed-task records.

This file defines three classes that will be used by the entire project
This class represents the fixed characteristics of a cloudlet
dat.. to generates useful methods including the constructor it avoids to write repetitive code
frozen makes the fields immutable after creation
"""

from dataclasses import dataclass
"""this class represents an incoming task before routing"""

@dataclass(frozen=True)
class CloudletConfig:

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

"""After simulation"""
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