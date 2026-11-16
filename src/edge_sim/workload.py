
from typing import Iterator

import numpy as np

from edge_sim.models import TaskSpec


def generate_tasks(arrival_rate: float, seed: int,) -> Iterator[TaskSpec]:
    
    if arrival_rate <= 0:
        raise ValueError("arrival_rate must be positive")

    # Create a random generator using a fixed seed.
    rng = np.random.default_rng(seed)

    # Start the simulation clock and task numbering.
    current_time = 0.0
    task_id = 0

    # Probability of choosing each source cloudlet.
    source_probabilities = [0.6, 0.3, 0.1]

    while True:

        # 1. Generate the time until the next task arrives.
        interarrival_time = rng.exponential(
            scale=1.0 / arrival_rate
        )

        current_time += interarrival_time

        # 2. Randomly choose the original cloudlet.
        source = int(
            rng.choice(
                [0, 1, 2],
                p=source_probabilities
            )
        )

        # 3. Generate the required computation.
        workload = float(
            rng.exponential(scale=0.5)
        )

        # 4. Generate the input data size.
        data_mb = float(
            rng.uniform(1.0, 5.0)
        )

        # 5. Create the task.
        task = TaskSpec(
            task_id=task_id,
            arrival_time=current_time,
            source=source,
            workload=workload,
            data_mb=data_mb,
        )

        yield task

        # Prepare the next task.
        task_id += 1
