"""Load and strictly validate the explicit YAML experiment schema into immutable records."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, fields
from math import isclose, isfinite
from numbers import Real
from os import PathLike
from typing import Any

import yaml

from .models import CloudletConfig


@dataclass(frozen=True)
class ExperimentConfig:
    """Immutable, typed experiment settings produced by the validated loaders."""

    cloudlets: tuple[CloudletConfig, ...]
    source_probabilities: tuple[float, ...]
    workload_rate: float
    data_size_mb: tuple[float, float]
    transfers_enabled: bool
    arrival_rates: tuple[float, ...]
    policies: tuple[str, ...]
    replications: int
    base_seed: int
    warmup_arrivals: int
    measured_arrivals: int
    deadline_seconds: float
    percentile: float


def _mapping(value: Any, required: set[str], path: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping):
        raise ValueError(f"{path} must be a mapping")
    missing = required.difference(value)
    unknown = set(value).difference(required)
    problems = []
    if missing:
        problems.append("missing keys: " + ", ".join(sorted(missing)))
    if unknown:
        problems.append("unknown keys: " + ", ".join(sorted(map(repr, unknown))))
    if problems:
        raise ValueError(f"{path}: {'; '.join(problems)}")
    return value


def _sequence(value: Any, path: str) -> Sequence[Any]:
    if isinstance(value, (str, bytes, bytearray)) or not isinstance(value, Sequence):
        raise ValueError(f"{path} must be a sequence")
    if not value:
        raise ValueError(f"{path} must not be empty")
    return value


def _number(value: Any, path: str, *, positive: bool = True) -> float:
    if isinstance(value, bool) or not isinstance(value, Real):
        raise ValueError(f"{path} must be a finite number")
    try:
        result = float(value)
    except (OverflowError, ValueError) as exc:
        raise ValueError(f"{path} must be a finite number") from exc
    if not isfinite(result):
        raise ValueError(f"{path} must be a finite number")
    if positive and result <= 0:
        raise ValueError(f"{path} must be positive")
    return result


def _integer(value: Any, path: str, *, minimum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        qualifier = "nonnegative" if minimum == 0 else "positive"
        raise ValueError(f"{path} must be a {qualifier} integer")
    return value


def config_from_mapping(mapping: Mapping[str, Any]) -> ExperimentConfig:
    """Validate all required keys and values, normalizing sequences to tuples.

    Probability sums may differ from one by at most 1e-9 to accommodate
    floating-point rounding. No defaults or implicit string conversions apply.
    """
    data = _mapping(mapping, {field.name for field in fields(ExperimentConfig)}, "config")
    cloudlets = []
    names: set[str] = set()
    for index, item in enumerate(_sequence(data["cloudlets"], "cloudlets")):
        path = f"cloudlets[{index}]"
        item = _mapping(item, {"name", "capacity", "bandwidth_out", "bandwidth_in"}, path)
        name = item["name"]
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"{path}.name must be a nonempty string")
        if name in names:
            raise ValueError(f"{path}.name must be unique; duplicate name {name!r}")
        names.add(name)
        cloudlets.append(
            CloudletConfig(
                name=name,
                capacity=_number(item["capacity"], f"{path}.capacity"),
                bandwidth_out=_number(item["bandwidth_out"], f"{path}.bandwidth_out"),
                bandwidth_in=_number(item["bandwidth_in"], f"{path}.bandwidth_in"),
            )
        )

    probabilities = tuple(
        _number(value, f"source_probabilities[{index}]", positive=False)
        for index, value in enumerate(
            _sequence(data["source_probabilities"], "source_probabilities")
        )
    )
    if len(probabilities) != len(cloudlets):
        raise ValueError("source_probabilities length must match the number of cloudlets")
    if any(value < 0 for value in probabilities):
        raise ValueError("source_probabilities must be nonnegative")
    if not isclose(sum(probabilities), 1.0, rel_tol=0.0, abs_tol=1e-9):
        raise ValueError("source_probabilities must sum to 1")

    sizes = _sequence(data["data_size_mb"], "data_size_mb")
    if len(sizes) != 2:
        raise ValueError("data_size_mb must contain exactly two bounds")
    lower = _number(sizes[0], "data_size_mb[0]")
    upper = _number(sizes[1], "data_size_mb[1]")
    if lower > upper:
        raise ValueError("data_size_mb bounds must be ordered: lower <= upper")

    transfers_enabled = data["transfers_enabled"]
    if not isinstance(transfers_enabled, bool):
        raise ValueError("transfers_enabled must be a bool")

    arrival_rates = tuple(
        _number(value, f"arrival_rates[{index}]")
        for index, value in enumerate(_sequence(data["arrival_rates"], "arrival_rates"))
    )
    policies = tuple(_sequence(data["policies"], "policies"))
    for index, policy in enumerate(policies):
        if not isinstance(policy, str) or policy not in {"RR", "JSQ", "P2C"}:
            raise ValueError(f"policies[{index}] must be one of RR, JSQ, P2C")
    if len(set(policies)) != len(policies):
        raise ValueError("policies must be unique")
    if "P2C" in policies and len(cloudlets) < 2:
        raise ValueError("P2C requires at least two cloudlets")

    percentile = _number(data["percentile"], "percentile")
    if percentile >= 100:
        raise ValueError("percentile must be strictly between 0 and 100")

    return ExperimentConfig(
        cloudlets=tuple(cloudlets),
        source_probabilities=probabilities,
        workload_rate=_number(data["workload_rate"], "workload_rate"),
        data_size_mb=(lower, upper),
        transfers_enabled=transfers_enabled,
        arrival_rates=arrival_rates,
        policies=policies,
        replications=_integer(data["replications"], "replications", minimum=1),
        base_seed=_integer(data["base_seed"], "base_seed", minimum=0),
        warmup_arrivals=_integer(data["warmup_arrivals"], "warmup_arrivals", minimum=0),
        measured_arrivals=_integer(data["measured_arrivals"], "measured_arrivals", minimum=1),
        deadline_seconds=_number(data["deadline_seconds"], "deadline_seconds"),
        percentile=percentile,
    )


def load_config(path: str | PathLike[str]) -> ExperimentConfig:
    """Safely load UTF-8 YAML; report invalid content as ValueError, preserving OSError."""
    with open(path, encoding="utf-8") as stream:
        try:
            data = yaml.safe_load(stream)
        except yaml.YAMLError as exc:
            raise ValueError(f"Invalid YAML in {str(path)!r}: {exc}") from exc
    return config_from_mapping(data)
