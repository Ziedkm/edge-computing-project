"""Generate reproducible synthetic task arrivals from validated experiment settings."""

from collections.abc import Iterator

import numpy as np

from edge_sim.config import ExperimentConfig
from edge_sim.models import TaskSpec


def generate_tasks(
    arrival_rate: float,
    seed: int,
    config: ExperimentConfig,
) -> Iterator[TaskSpec]:
    """Yield tasks from a seeded Poisson stream using the given settings."""

    if arrival_rate <= 0:
        raise ValueError("arrival_rate must be positive")

    rng = np.random.default_rng(seed)

    current_time = 0.0
    task_id = 0

    while True:
        current_time += float(rng.exponential(scale=1.0 / arrival_rate))

        source = int(
            rng.choice(
                len(config.source_probabilities),
                p=config.source_probabilities,
            )
        )

        workload = float(
            rng.exponential(scale=1.0 / config.workload_rate)
        )

        data_mb = float(
            rng.uniform(*config.data_size_mb)
        )

        yield TaskSpec(
            task_id=task_id,
            arrival_time=current_time,
            source=source,
            workload=workload,
            data_mb=data_mb,
        )

        task_id += 1
