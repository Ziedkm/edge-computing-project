"""Run the real config, task generator, policies, and engine together."""

from itertools import islice
from pathlib import Path

import numpy as np
import pytest

from edge_sim.config import load_config
from edge_sim.policies import JSQPolicy, P2CPolicy, RoundRobinPolicy
from edge_sim.simulator import simulate_multi_cloudlet
from edge_sim.workload import generate_tasks

ROOT = Path(__file__).resolve().parents[1]
CONFIG = load_config(ROOT / "configs" / "experiment.yaml")


@pytest.mark.parametrize(
    "policy_factory",
    [RoundRobinPolicy, JSQPolicy, P2CPolicy],
)
def test_real_configuration_measures_the_same_cohort(policy_factory):
    tasks = list(
        islice(
            generate_tasks(
                arrival_rate=3.0,
                seed=CONFIG.base_seed,
                config=CONFIG,
            ),
            200,
        )
    )

    results = simulate_multi_cloudlet(
        tasks=tasks,
        cloudlets=CONFIG.cloudlets,
        policy=policy_factory(),
        routing_rng=np.random.default_rng(CONFIG.base_seed),
        transfers_enabled=CONFIG.transfers_enabled,
        warmup_arrivals=50,
        measured_arrivals=100,
    )

    measured_ids = [
        result.task.task_id for result in results if result.is_measured
    ]

    assert measured_ids == list(range(50, 150))
    assert all(result.task.arrival_time <= result.finish_time for result in results)
