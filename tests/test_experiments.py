"""Check the experiment matrix, paired seeds, aggregation, and saved outputs."""

import csv
import json
from dataclasses import replace
from pathlib import Path

import pytest

from edge_sim.config import load_config
from edge_sim.experiments import (
    aggregate_runs,
    run_and_save_experiment,
    run_experiment,
)

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def small_config():
    base = load_config(ROOT / "configs" / "experiment.yaml")
    return replace(
        base,
        arrival_rates=(1.0,),
        policies=("RR", "JSQ", "P2C"),
        replications=2,
        warmup_arrivals=20,
        measured_arrivals=50,
    )


def test_matrix_pairs_tasks_and_separates_routing_streams(small_config):
    records = run_experiment(small_config)

    assert len(records) == 6
    assert all(record.metrics.measured_arrivals == 50 for record in records)

    for replication in range(small_config.replications):
        group = [
            record
            for record in records
            if record.replication == replication
        ]
        assert len(group) == 3
        assert len({record.task_seed for record in group}) == 1
        assert len({record.routing_seed for record in group}) == 3

    summaries = aggregate_runs(records)
    assert len(summaries) == 3
    assert all(summary.metrics.replications == 2 for summary in summaries)


def test_outputs_contain_runs_summary_and_metadata(small_config, tmp_path):
    output = tmp_path / "experiment"
    paths = run_and_save_experiment(small_config, output)

    with paths["runs"].open(encoding="utf-8") as stream:
        runs = list(csv.DictReader(stream))
    with paths["summary"].open(encoding="utf-8") as stream:
        summary = list(csv.DictReader(stream))
    with paths["metadata"].open(encoding="utf-8") as stream:
        metadata = json.load(stream)

    assert len(runs) == 6
    assert len(summary) == 3
    assert metadata["config"]["replications"] == 2
    assert len(metadata["runs"]) == 6
    assert set(summary[0]) >= {
        "arrival_rate",
        "policy",
        "mean_response_s",
        "sd_response_s",
        "mean_p95_response_s",
        "sd_p95_response_s",
        "mean_violation_percent",
        "sd_violation_percent",
    }


def test_existing_output_requires_overwrite(small_config, tmp_path):
    output = tmp_path / "experiment"
    output.mkdir()
    (output / "old.txt").write_text("old", encoding="utf-8")

    with pytest.raises(FileExistsError, match="overwrite"):
        run_and_save_experiment(small_config, output)

    paths = run_and_save_experiment(small_config, output, overwrite=True)
    assert paths["summary"].exists()
