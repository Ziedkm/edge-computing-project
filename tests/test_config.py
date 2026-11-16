"""Test YAML loading, immutable experiment records, and strict schema/value validation."""

from copy import deepcopy
from dataclasses import FrozenInstanceError

import pytest
import yaml

from edge_sim.config import ExperimentConfig, config_from_mapping, load_config
from edge_sim.models import CloudletConfig


@pytest.fixture
def config_mapping():
    """Return independent settings matching the documented experiment schema."""
    return {
        "cloudlets": [
            {"name": "A", "capacity": 1.0, "bandwidth_out": 10.0, "bandwidth_in": 10.0},
            {"name": "B", "capacity": 2.0, "bandwidth_out": 10.0, "bandwidth_in": 10.0},
            {"name": "C", "capacity": 4.0, "bandwidth_out": 10.0, "bandwidth_in": 10.0},
        ],
        "source_probabilities": [0.6, 0.3, 0.1],
        "workload_rate": 2.0,
        "data_size_mb": [1.0, 5.0],
        "transfers_enabled": True,
        "arrival_rates": [1, 2, 3, 4, 5],
        "policies": ["RR", "JSQ", "P2C"],
        "replications": 5,
        "base_seed": 2026,
        "warmup_arrivals": 10000,
        "measured_arrivals": 50000,
        "deadline_seconds": 1.0,
        "percentile": 95,
    }


@pytest.fixture
def config_path(tmp_path, config_mapping):
    path = tmp_path / "experiment.yaml"
    path.write_text(yaml.safe_dump(config_mapping), encoding="utf-8")
    return path


def test_load_valid_experiment(config_path, config_mapping):
    config = load_config(config_path)
    assert isinstance(config, ExperimentConfig)
    assert config == config_from_mapping(config_mapping)
    assert config.cloudlets == (
        CloudletConfig(name="A", capacity=1.0, bandwidth_out=10.0, bandwidth_in=10.0),
        CloudletConfig(name="B", capacity=2.0, bandwidth_out=10.0, bandwidth_in=10.0),
        CloudletConfig(name="C", capacity=4.0, bandwidth_out=10.0, bandwidth_in=10.0),
    )
    assert config.source_probabilities == (0.6, 0.3, 0.1)
    assert config.workload_rate == 2.0
    assert config.data_size_mb == (1.0, 5.0)
    assert config.transfers_enabled is True
    assert config.arrival_rates == (1.0, 2.0, 3.0, 4.0, 5.0)
    assert config.policies == ("RR", "JSQ", "P2C")
    assert config.replications == 5
    assert config.base_seed == 2026
    assert config.warmup_arrivals == 10000
    assert config.measured_arrivals == 50000
    assert config.deadline_seconds == 1.0
    assert config.percentile == 95.0
    assert isinstance(config.percentile, float)
    assert all(isinstance(rate, float) for rate in config.arrival_rates)
    assert load_config(str(config_path)) == config


@pytest.mark.parametrize("policies", [["RR"], ["JSQ"], ["RR", "JSQ"]])
def test_one_cloudlet_and_valid_boundaries(config_mapping, policies):
    config_mapping.update(
        cloudlets=[config_mapping["cloudlets"][0]],
        source_probabilities=[1],
        data_size_mb=[2, 2],
        policies=policies,
        transfers_enabled=False,
        base_seed=0,
        warmup_arrivals=0,
        replications=1,
        measured_arrivals=1,
        percentile=0.01,
    )
    config = config_from_mapping(config_mapping)
    assert len(config.cloudlets) == 1
    assert config.source_probabilities == (1.0,)
    assert config.data_size_mb == (2.0, 2.0)
    assert config.transfers_enabled is False
    assert config.warmup_arrivals == config.base_seed == 0
    assert config.replications == config.measured_arrivals == 1


def test_immutable_and_independent_of_input(config_mapping):
    original = deepcopy(config_mapping)
    config = config_from_mapping(config_mapping)
    assert config_mapping == original
    with pytest.raises(FrozenInstanceError):
        setattr(config, "base_seed", 3)
    for field in ("cloudlets", "source_probabilities", "data_size_mb", "arrival_rates", "policies"):
        assert isinstance(getattr(config, field), tuple)
    config_mapping["cloudlets"][0]["capacity"] = 999
    config_mapping["arrival_rates"].append(999)
    config_mapping["policies"].clear()
    assert config.cloudlets[0].capacity == 1.0
    assert config.arrival_rates == (1.0, 2.0, 3.0, 4.0, 5.0)
    assert config.policies == ("RR", "JSQ", "P2C")


def test_tuple_inputs_and_zero_probabilities(config_mapping):
    for key in ("cloudlets", "data_size_mb", "arrival_rates", "policies"):
        config_mapping[key] = tuple(config_mapping[key])
    config_mapping["source_probabilities"] = (0, 0, 1)
    assert config_from_mapping(config_mapping).source_probabilities == (0.0, 0.0, 1.0)


def test_probability_rounding_tolerance(config_mapping):
    config_mapping["source_probabilities"] = [0.6, 0.3, 0.1000000001]
    config_from_mapping(config_mapping)
    config_mapping["source_probabilities"] = [0.6, 0.3, 0.100001]
    with pytest.raises(ValueError, match="sum to 1"):
        config_from_mapping(config_mapping)


@pytest.mark.parametrize("key", [
    "cloudlets", "source_probabilities", "workload_rate", "data_size_mb",
    "transfers_enabled", "arrival_rates", "policies", "replications", "base_seed",
    "warmup_arrivals", "measured_arrivals", "deadline_seconds", "percentile",
])
def test_every_top_level_key_required(config_mapping, key):
    del config_mapping[key]
    with pytest.raises(ValueError, match=f"missing keys:.*{key}"):
        config_from_mapping(config_mapping)


@pytest.mark.parametrize("key", ["name", "capacity", "bandwidth_out", "bandwidth_in"])
def test_every_cloudlet_key_required(config_mapping, key):
    del config_mapping["cloudlets"][0][key]
    with pytest.raises(ValueError, match=f"cloudlets.*missing keys:.*{key}"):
        config_from_mapping(config_mapping)


@pytest.mark.parametrize("key", ["typo", 1, None])
@pytest.mark.parametrize("nested", [False, True])
def test_unknown_keys(config_mapping, key, nested):
    target = config_mapping["cloudlets"][0] if nested else config_mapping
    target[key] = 123
    with pytest.raises(ValueError, match="unknown keys"):
        config_from_mapping(config_mapping)


@pytest.mark.parametrize("value", [None, [], "config", 1, True])
def test_nonmapping_config(value):
    with pytest.raises(ValueError, match="config must be a mapping"):
        config_from_mapping(value)


@pytest.mark.parametrize("field", [
    "cloudlets", "source_probabilities", "data_size_mb", "arrival_rates", "policies",
])
@pytest.mark.parametrize("value", [[], None, "RR", 1, True, {}, {1, 2}])
def test_invalid_sequences(config_mapping, field, value):
    config_mapping[field] = value
    with pytest.raises(ValueError, match=field):
        config_from_mapping(config_mapping)


@pytest.mark.parametrize("value", [None, [], "A", 1, True])
def test_cloudlet_must_be_mapping(config_mapping, value):
    config_mapping["cloudlets"][0] = value
    with pytest.raises(ValueError, match=r"cloudlets\[0\].*mapping"):
        config_from_mapping(config_mapping)


@pytest.mark.parametrize("value", ["", "  ", None, 1, True, []])
def test_invalid_cloudlet_name(config_mapping, value):
    config_mapping["cloudlets"][0]["name"] = value
    with pytest.raises(ValueError, match=r"cloudlets\[0\].name"):
        config_from_mapping(config_mapping)


def test_duplicate_cloudlet_names(config_mapping):
    config_mapping["cloudlets"][1]["name"] = "A"
    with pytest.raises(ValueError, match="unique.*duplicate name"):
        config_from_mapping(config_mapping)


INVALID_POSITIVE_NUMBERS = [
    0, -1, float("nan"), float("inf"), -float("inf"), True, False, "1", None, [],
    10 ** 400,
]


@pytest.mark.parametrize("field", ["capacity", "bandwidth_out", "bandwidth_in"])
@pytest.mark.parametrize("value", INVALID_POSITIVE_NUMBERS)
def test_invalid_cloudlet_numbers(config_mapping, field, value):
    config_mapping["cloudlets"][0][field] = value
    with pytest.raises(ValueError, match=field):
        config_from_mapping(config_mapping)


@pytest.mark.parametrize("field", ["workload_rate", "deadline_seconds", "percentile"])
@pytest.mark.parametrize("value", INVALID_POSITIVE_NUMBERS)
def test_invalid_scalar_numbers(config_mapping, field, value):
    config_mapping[field] = value
    with pytest.raises(ValueError, match=field):
        config_from_mapping(config_mapping)


@pytest.mark.parametrize("value", INVALID_POSITIVE_NUMBERS)
def test_invalid_arrival_rate(config_mapping, value):
    config_mapping["arrival_rates"][1] = value
    with pytest.raises(ValueError, match=r"arrival_rates\[1\]"):
        config_from_mapping(config_mapping)


@pytest.mark.parametrize("index", [0, 1])
@pytest.mark.parametrize("value", INVALID_POSITIVE_NUMBERS)
def test_invalid_size_bound(config_mapping, index, value):
    config_mapping["data_size_mb"][index] = value
    with pytest.raises(ValueError, match="data_size_mb"):
        config_from_mapping(config_mapping)


@pytest.mark.parametrize("value", [[1], [1, 2, 3], [5, 1]])
def test_invalid_size_range(config_mapping, value):
    config_mapping["data_size_mb"] = value
    with pytest.raises(ValueError, match="data_size_mb"):
        config_from_mapping(config_mapping)


@pytest.mark.parametrize("value", [
    [1], [0.5, 0.5], [0.2, 0.2, 0.2], [1, 1, 1], [-0.1, 0.5, 0.6],
    [float("nan"), 0.3, 0.1], [float("inf"), 0, 0], [-float("inf"), 1, 0],
    [True, 0, 0], [False, 0, 1], ["0.6", 0.3, 0.1], [None, 0, 1],
])
def test_invalid_probabilities(config_mapping, value):
    config_mapping["source_probabilities"] = value
    with pytest.raises(ValueError, match="source_probabilities"):
        config_from_mapping(config_mapping)


@pytest.mark.parametrize("field", [
    "warmup_arrivals", "measured_arrivals", "replications", "base_seed",
])
@pytest.mark.parametrize("value", [-1, 1.0, True, False, "1", None, float("inf"), float("nan")])
def test_invalid_integer_fields(config_mapping, field, value):
    config_mapping[field] = value
    with pytest.raises(ValueError, match=f"{field}.*integer"):
        config_from_mapping(config_mapping)


@pytest.mark.parametrize("field", ["measured_arrivals", "replications"])
def test_positive_counts_reject_zero(config_mapping, field):
    config_mapping[field] = 0
    with pytest.raises(ValueError, match=f"{field}.*positive integer"):
        config_from_mapping(config_mapping)


@pytest.mark.parametrize("value", [100, 101])
def test_percentile_upper_limit(config_mapping, value):
    config_mapping["percentile"] = value
    with pytest.raises(ValueError, match="percentile.*strictly between"):
        config_from_mapping(config_mapping)


@pytest.mark.parametrize("value", [0, 1, "true", "false", None, []])
def test_transfers_requires_bool(config_mapping, value):
    config_mapping["transfers_enabled"] = value
    with pytest.raises(ValueError, match="transfers_enabled.*bool"):
        config_from_mapping(config_mapping)


@pytest.mark.parametrize("value", [["rr"], ["FCFS"], ["RR", "RR"], [1], [True], [None], [[]]])
def test_invalid_policies(config_mapping, value):
    config_mapping["policies"] = value
    with pytest.raises(ValueError, match="policies"):
        config_from_mapping(config_mapping)


def test_p2c_needs_two_cloudlets(config_mapping):
    config_mapping["cloudlets"] = config_mapping["cloudlets"][:1]
    config_mapping["source_probabilities"] = [1]
    with pytest.raises(ValueError, match="P2C requires at least two cloudlets"):
        config_from_mapping(config_mapping)


def test_p2c_accepts_two_cloudlets(config_mapping):
    config_mapping["cloudlets"] = config_mapping["cloudlets"][:2]
    config_mapping["source_probabilities"] = [0.6, 0.4]
    assert "P2C" in config_from_mapping(config_mapping).policies


@pytest.mark.parametrize("content, message", [
    ("cloudlets: [", "Invalid YAML"),
    ("!!python/object/apply:builtins.eval ['1 + 1']", "Invalid YAML"),
    ("", "mapping"),
    ("null", "mapping"),
    ("- one\n- two\n", "mapping"),
    ("42", "mapping"),
    ("cloudlets: []\n", "missing keys"),
    ("---\na: 1\n---\nb: 2\n", "Invalid YAML"),
])
def test_invalid_yaml_content(tmp_path, content, message):
    path = tmp_path / "invalid.yaml"
    path.write_text(content, encoding="utf-8")
    with pytest.raises(ValueError, match=message):
        load_config(path)


def test_yaml_value_validation(config_path, config_mapping):
    config_mapping["workload_rate"] = False
    config_path.write_text(yaml.safe_dump(config_mapping), encoding="utf-8")
    with pytest.raises(ValueError, match="workload_rate"):
        load_config(config_path)


def test_missing_file_oserror_propagates(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_config(tmp_path / "missing.yaml")
