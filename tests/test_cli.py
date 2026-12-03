"""Exercise the installed module CLI, checked-in configurations, and actionable errors."""

import subprocess
import sys
from pathlib import Path

import pytest

from edge_sim import __version__
from edge_sim.__main__ import main
from edge_sim.config import load_config

ROOT = Path(__file__).resolve().parents[1]


def test_help_lists_available_commands(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--help"])
    assert exc.value.code == 0
    output = capsys.readouterr().out
    assert "check-config" in output
    assert "run" in output
    assert "validate" in output
    assert "summarize" in output


def test_version(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--version"])
    assert exc.value.code == 0
    assert __version__ != "0+unknown"
    assert capsys.readouterr().out.strip() == f"edge-sim {__version__}"


@pytest.mark.parametrize("filename, runs", [("experiment.yaml", 75), ("validation.yaml", 20)])
def test_check_repository_configuration(filename, runs, capsys):
    path = ROOT / "configs" / filename
    assert main(["check-config", "--config", str(path)]) == 0
    output = capsys.readouterr().out
    assert "Configuration valid" in output
    assert f"{runs} planned runs" in output
    assert "No simulation was run" in output


def test_validation_configuration_matches_mm1_model():
    config = load_config(ROOT / "configs" / "validation.yaml")
    assert len(config.cloudlets) == 1
    assert config.cloudlets[0].capacity == 1.0
    assert config.workload_rate == 2.0
    assert config.arrival_rates == (0.4, 1.0, 1.4, 1.7)
    assert config.source_probabilities == (1.0,)
    assert config.policies == ("RR",)
    assert not config.transfers_enabled


@pytest.mark.parametrize("content", ["cloudlets: [", "{}", "\u00e9: invalid schema"])
def test_bad_config_has_no_traceback(tmp_path, capsys, content):
    path = tmp_path / "invalid.yaml"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(SystemExit) as exc:
        main(["check-config", "--config", str(path)])
    assert exc.value.code == 2
    error = capsys.readouterr().err
    assert "Cannot load configuration" in error
    assert "Traceback" not in error


def test_missing_file_has_actionable_error(tmp_path, capsys):
    with pytest.raises(SystemExit) as exc:
        main(["check-config", "--config", str(tmp_path / "missing.yaml")])
    assert exc.value.code == 2
    assert "Cannot load configuration" in capsys.readouterr().err


@pytest.mark.parametrize("args", [[], ["check-config"]])
def test_missing_command_is_rejected(args):
    with pytest.raises(SystemExit) as exc:
        main(args)
    assert exc.value.code == 2


def test_installed_module_runs_outside_repository(tmp_path):
    result = subprocess.run(
        [sys.executable, "-m", "edge_sim", "--help"],
        cwd=tmp_path, capture_output=True, text=True, timeout=15, check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "check-config" in result.stdout
    assert "summarize" in result.stdout


def test_run_command_saves_small_experiment(tmp_path, capsys):
    output = tmp_path / "run"
    code = main(
        [
            "run",
            "--config",
            str(ROOT / "configs" / "experiment.yaml"),
            "--output",
            str(output),
            "--warmup-arrivals",
            "2",
            "--measured-arrivals",
            "3",
            "--replications",
            "1",
        ]
    )

    assert code == 0
    assert (output / "runs.csv").exists()
    assert (output / "summary.csv").exists()
    assert (output / "metadata.json").exists()
    assert "running 15 simulations" in capsys.readouterr().out.lower()


def test_validate_command_writes_summary(tmp_path):
    output = tmp_path / "validation"
    code = main(
        [
            "validate",
            "--config",
            str(ROOT / "configs" / "validation.yaml"),
            "--output",
            str(output),
            "--warmup-arrivals",
            "2",
            "--measured-arrivals",
            "3",
            "--replications",
            "2",
        ]
    )

    assert code == 0
    assert (output / "mm1_summary.csv").exists()


def test_summarize_command_writes_figures_and_table(tmp_path):
    summary = tmp_path / "summary.csv"
    summary.write_text(
        "arrival_rate,policy,mean_response_s,sd_response_s,"
        "mean_p95_response_s,sd_p95_response_s,"
        "mean_violation_percent,sd_violation_percent\n"
        "1,RR,1.0,0.1,1.5,0.1,10.0,1.0\n",
        encoding="utf-8",
    )
    output = tmp_path / "report"

    code = main(
        [
            "summarize",
            "--input",
            str(tmp_path),
            "--output",
            str(output),
        ]
    )

    assert code == 0
    assert (output / "tables" / "summary_metrics.csv").exists()
    assert (output / "figures" / "mean_response_vs_arrival_rate.png").exists()
    assert (output / "figures" / "mean_p95_response_vs_arrival_rate.png").exists()
    assert (output / "figures" / "deadline_violations_vs_arrival_rate.png").exists()
