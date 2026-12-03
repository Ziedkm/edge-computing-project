"""Run the policy/replication matrix and save per-run and summary metrics.

The runner generates the same exogenous task stream for every policy within a
replication, uses a separate routing RNG per policy, and writes per-run metrics
before aggregating across replications.
"""

from __future__ import annotations

import csv
import json
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

from . import __version__
from .config import ExperimentConfig
from .metrics import (
    AggregatedMetrics,
    ReplicatedMetrics,
    calculate_aggregated_metrics,
    calculate_replicated_metrics,
)
from .policies import JSQPolicy, P2CPolicy, RoundRobinPolicy
from .simulator import simulate_multi_cloudlet
from .workload import generate_tasks

POLICY_FACTORIES = {
    "RR": RoundRobinPolicy,
    "JSQ": JSQPolicy,
    "P2C": P2CPolicy,
}

RUN_COLUMNS = [
    "arrival_rate",
    "replication",
    "policy",
    "task_seed",
    "routing_seed",
    "measured_arrivals",
    "mean_waiting_s",
    "mean_response_s",
    "p95_response_s",
    "violation_count",
    "violation_fraction",
    "violation_percent",
]

SUMMARY_COLUMNS = [
    "arrival_rate",
    "policy",
    "replications",
    "mean_waiting_s",
    "sd_waiting_s",
    "mean_response_s",
    "sd_response_s",
    "mean_p95_response_s",
    "sd_p95_response_s",
    "mean_violation_count",
    "sd_violation_count",
    "mean_violation_percent",
    "sd_violation_percent",
]


@dataclass(frozen=True)
class RunRecord:
    """Store one (arrival rate, replication, policy) result and its seeds."""

    arrival_rate: float
    replication: int
    policy: str
    task_seed: int
    routing_seed: int
    metrics: ReplicatedMetrics

    def as_row(self) -> dict[str, object]:
        return {
            "arrival_rate": self.arrival_rate,
            "replication": self.replication,
            "policy": self.policy,
            "task_seed": self.task_seed,
            "routing_seed": self.routing_seed,
            "measured_arrivals": self.metrics.measured_arrivals,
            "mean_waiting_s": self.metrics.mean_waiting_s,
            "mean_response_s": self.metrics.mean_response_s,
            "p95_response_s": self.metrics.p95_response_s,
            "violation_count": self.metrics.violation_count,
            "violation_fraction": self.metrics.violation_fraction,
            "violation_percent": self.metrics.violation_percent,
        }


@dataclass(frozen=True)
class SummaryRecord:
    """Store aggregated metrics for one (arrival rate, policy) group."""

    arrival_rate: float
    policy: str
    metrics: AggregatedMetrics

    def as_row(self) -> dict[str, object]:
        row = {
            "arrival_rate": self.arrival_rate,
            "policy": self.policy,
        }
        row.update(asdict(self.metrics))
        return row


def _task_seed(config: ExperimentConfig, rate_index: int, replication: int) -> int:
    return config.base_seed + replication * 10_000 + rate_index


def _routing_seed(
    config: ExperimentConfig,
    rate_index: int,
    replication: int,
    policy_index: int,
) -> int:
    return (
        config.base_seed
        + 1_000_000
        + replication * 10_000
        + rate_index * 100
        + policy_index
    )


def run_replication(
    config: ExperimentConfig,
    arrival_rate: float,
    rate_index: int,
    replication: int,
    policy_name: str,
) -> RunRecord:
    """Run one replication for one policy using a paired task stream."""

    try:
        policy_factory = POLICY_FACTORIES[policy_name]
    except KeyError as exc:
        raise ValueError(f"Unsupported policy: {policy_name}") from exc

    policy_index = config.policies.index(policy_name)
    task_seed = _task_seed(config, rate_index, replication)
    routing_seed = _routing_seed(
        config, rate_index, replication, policy_index
    )

    results = simulate_multi_cloudlet(
        tasks=generate_tasks(arrival_rate, task_seed, config),
        cloudlets=config.cloudlets,
        policy=policy_factory(),
        routing_rng=np.random.default_rng(routing_seed),
        transfers_enabled=config.transfers_enabled,
        warmup_arrivals=config.warmup_arrivals,
        measured_arrivals=config.measured_arrivals,
    )
    metrics = calculate_replicated_metrics(
        results,
        percentile=config.percentile,
        deadline_s=config.deadline_seconds,
    )

    return RunRecord(
        arrival_rate=arrival_rate,
        replication=replication,
        policy=policy_name,
        task_seed=task_seed,
        routing_seed=routing_seed,
        metrics=metrics,
    )


def run_experiment(config: ExperimentConfig) -> tuple[RunRecord, ...]:
    """Run every arrival rate, replication, and policy in the configuration."""

    records = []
    for rate_index, arrival_rate in enumerate(config.arrival_rates):
        for replication in range(config.replications):
            for policy_name in config.policies:
                records.append(
                    run_replication(
                        config=config,
                        arrival_rate=arrival_rate,
                        rate_index=rate_index,
                        replication=replication,
                        policy_name=policy_name,
                    )
                )
    return tuple(records)


def aggregate_runs(records: tuple[RunRecord, ...]) -> tuple[SummaryRecord, ...]:
    """Aggregate per-run metrics by arrival rate and policy."""

    groups: dict[tuple[float, str], list[RunRecord]] = {}
    for record in records:
        groups.setdefault((record.arrival_rate, record.policy), []).append(record)

    summaries = []
    for (arrival_rate, policy), group in sorted(groups.items()):
        summaries.append(
            SummaryRecord(
                arrival_rate=arrival_rate,
                policy=policy,
                metrics=calculate_aggregated_metrics(
                    [record.metrics for record in group]
                ),
            )
        )
    return tuple(summaries)


def _write_csv(path: Path, columns: list[str], rows: list[dict[str, object]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def write_experiment_outputs(
    records: tuple[RunRecord, ...],
    config: ExperimentConfig,
    output_dir: str | Path,
    *,
    overwrite: bool = False,
) -> dict[str, Path]:
    """Write per-run metrics, summary metrics, and reproducibility metadata."""

    path = Path(output_dir)
    if path.exists() and any(path.iterdir()) and not overwrite:
        raise FileExistsError(
            f"Output directory already contains files: {path}. "
            "Use overwrite=True to replace them."
        )

    path.mkdir(parents=True, exist_ok=True)
    summaries = aggregate_runs(records)

    run_path = path / "runs.csv"
    summary_path = path / "summary.csv"
    metadata_path = path / "metadata.json"

    _write_csv(run_path, RUN_COLUMNS, [record.as_row() for record in records])
    _write_csv(
        summary_path,
        SUMMARY_COLUMNS,
        [summary.as_row() for summary in summaries],
    )

    metadata = {
        "software_version": __version__,
        "config": asdict(config),
        "runs": [
            {
                "arrival_rate": record.arrival_rate,
                "replication": record.replication,
                "policy": record.policy,
                "task_seed": record.task_seed,
                "routing_seed": record.routing_seed,
            }
            for record in records
        ],
    }
    with metadata_path.open("w", encoding="utf-8") as stream:
        json.dump(metadata, stream, indent=2)

    return {
        "runs": run_path,
        "summary": summary_path,
        "metadata": metadata_path,
    }


def run_and_save_experiment(
    config: ExperimentConfig,
    output_dir: str | Path,
    *,
    overwrite: bool = False,
) -> dict[str, Path]:
    """Run the full matrix and save its outputs."""

    records = run_experiment(config)
    return write_experiment_outputs(
        records,
        config,
        output_dir,
        overwrite=overwrite,
    )
