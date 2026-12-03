"""Expose configuration checks, experiment runs, validation, and summarization."""

from __future__ import annotations

import argparse
import shutil
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path

from . import __version__
from .config import ExperimentConfig, load_config
from .experiments import run_and_save_experiment
from .plotting import generate_comparison_figures
from .validation import run_mm1_validation


def _load_config(parser: argparse.ArgumentParser, path: str) -> ExperimentConfig:
    try:
        return load_config(path)
    except (OSError, ValueError) as exc:
        parser.error(f"Cannot load configuration: {exc}")


def _apply_measurement_overrides(
    parser: argparse.ArgumentParser,
    config: ExperimentConfig,
    args: argparse.Namespace,
) -> ExperimentConfig:
    updates = {}
    if args.warmup_arrivals is not None:
        if args.warmup_arrivals < 0:
            parser.error("--warmup-arrivals must be nonnegative")
        updates["warmup_arrivals"] = args.warmup_arrivals
    if args.measured_arrivals is not None:
        if args.measured_arrivals <= 0:
            parser.error("--measured-arrivals must be positive")
        updates["measured_arrivals"] = args.measured_arrivals
    if args.replications is not None:
        if args.replications <= 0:
            parser.error("--replications must be positive")
        updates["replications"] = args.replications
    return replace(config, **updates) if updates else config


def _add_measurement_overrides(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--warmup-arrivals",
        type=int,
        default=None,
        help="Override the configured warm-up arrival count.",
    )
    parser.add_argument(
        "--measured-arrivals",
        type=int,
        default=None,
        help="Override the configured measured-cohort size.",
    )
    parser.add_argument(
        "--replications",
        type=int,
        default=None,
        help="Override the configured replication count.",
    )


def main(argv: Sequence[str] | None = None) -> int:
    """Validate command-line inputs and execute the selected command."""

    parser = argparse.ArgumentParser(
        prog="edge-sim",
        description="Run, validate, and summarize edge-cloud routing simulations.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)

    check = commands.add_parser(
        "check-config", help="Validate YAML settings without running a simulation."
    )
    check.add_argument(
        "--config",
        required=True,
        type=str,
        help="Path to the YAML model, workload, routing, and measurement settings.",
    )

    run = commands.add_parser(
        "run", help="Run the configured policy/replication matrix and save metrics."
    )
    run.add_argument("--config", required=True, type=str)
    run.add_argument("--output", required=True, type=str)
    run.add_argument(
        "--overwrite",
        action="store_true",
        help="Replace existing files in the output directory.",
    )
    _add_measurement_overrides(run)

    validate = commands.add_parser(
        "validate", help="Compare the single-cloudlet model with M/M/1 theory."
    )
    validate.add_argument("--config", required=True, type=str)
    validate.add_argument("--output", required=True, type=str)
    _add_measurement_overrides(validate)

    summarize = commands.add_parser(
        "summarize", help="Build figures and tables from a saved summary CSV."
    )
    summarize.add_argument(
        "--input",
        required=True,
        type=str,
        help="Experiment output directory or its summary.csv file.",
    )
    summarize.add_argument(
        "--output",
        required=True,
        type=str,
        help="Report directory for figures and tables.",
    )

    args = parser.parse_args(argv)

    if args.command == "check-config":
        config = _load_config(parser, args.config)
        runs = len(config.arrival_rates) * len(config.policies) * config.replications
        print(f"Configuration valid: {args.config}")
        print(
            f"{len(config.cloudlets)} cloudlet(s), "
            f"{len(config.arrival_rates)} arrival rate(s), "
            f"policies {', '.join(config.policies)}, "
            f"{config.replications} replication(s): {runs} planned runs."
        )
        print(
            f"Per run: {config.warmup_arrivals} warm-up arrivals, "
            f"{config.measured_arrivals} measured arrivals. No simulation was run."
        )
        return 0

    if args.command == "run":
        config = _apply_measurement_overrides(
            parser, _load_config(parser, args.config), args
        )
        runs = len(config.arrival_rates) * len(config.policies) * config.replications
        print(f"Running {runs} simulations from {args.config}")
        try:
            paths = run_and_save_experiment(
                config,
                args.output,
                overwrite=args.overwrite,
            )
        except (FileExistsError, OSError, ValueError) as exc:
            parser.error(str(exc))
        print(f"Per-run metrics: {paths['runs']}")
        print(f"Summary metrics: {paths['summary']}")
        print(f"Metadata: {paths['metadata']}")
        return 0

    if args.command == "validate":
        config = _apply_measurement_overrides(
            parser, _load_config(parser, args.config), args
        )
        output_dir = Path(args.output)
        try:
            path = run_mm1_validation(
                config,
                output_path=output_dir / "mm1_summary.csv",
            )
        except (OSError, ValueError) as exc:
            parser.error(str(exc))
        print(f"Validation summary: {path}")
        return 0

    if args.command == "summarize":
        summary_path = Path(args.input)
        if summary_path.is_dir():
            summary_path = summary_path / "summary.csv"
        output_dir = Path(args.output)
        try:
            figure_paths = generate_comparison_figures(
                summary_path,
                output_dir / "figures",
            )
        except (OSError, ValueError) as exc:
            parser.error(str(exc))

        tables_dir = output_dir / "tables"
        tables_dir.mkdir(parents=True, exist_ok=True)
        table_path = tables_dir / "summary_metrics.csv"
        shutil.copyfile(summary_path, table_path)
        print(f"Summary table: {table_path}")
        for path in figure_paths:
            print(f"Figure: {path}")
        return 0

    parser.error(f"Unsupported command: {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
