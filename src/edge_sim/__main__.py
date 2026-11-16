"""Expose package help, version information, and YAML configuration checks via the CLI.

Simulation, analytical validation, and summarization commands are intentionally
not exposed until their implementations are ready.
"""

import argparse
from collections.abc import Sequence

from . import __version__
from .config import load_config


def main(argv: Sequence[str] | None = None) -> int:
    """Validate command-line inputs and return an exit code suitable for scripts."""
    parser = argparse.ArgumentParser(
        prog="edge-sim",
        description="Routing in heterogeneous edge clouds: project setup tools.",
        epilog="Simulation run, validate, and summarize commands are not implemented yet.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser(
        "check-config", help="Validate YAML settings without running a simulation."
    )
    check.add_argument(
        "--config", required=True, type=str,
        help="Path to the YAML model, workload, routing, and measurement settings.",
    )
    args = parser.parse_args(argv)
    try:
        config = load_config(args.config)
    except (OSError, ValueError) as exc:
        parser.error(f"Cannot load configuration: {exc}")
    runs = len(config.arrival_rates) * len(config.policies) * config.replications
    print(f"Configuration valid: {args.config}")
    print(
        f"{len(config.cloudlets)} cloudlet(s), {len(config.arrival_rates)} arrival rate(s), "
        f"policies {', '.join(config.policies)}, {config.replications} replication(s): "
        f"{runs} planned runs."
    )
    print(
        f"Per run: {config.warmup_arrivals} warm-up arrivals, "
        f"{config.measured_arrivals} measured arrivals. No simulation was run."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
