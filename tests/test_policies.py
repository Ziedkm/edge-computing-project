"""Test how the RR, JSQ, and P2C policies choose cloudlets."""

import numpy as np

from edge_sim.policies import JSQPolicy, RoundRobinPolicy,P2CPolicy
import pytest

@pytest.mark.parametrize(
    "policy",
    [RoundRobinPolicy(), JSQPolicy(), P2CPolicy()],
)
def test_policies_reject_empty_counts(policy):
    with pytest.raises(ValueError):
        policy.select_destination([], np.random.default_rng(0))


def test_p2c_requires_at_least_two_cloudlets():
    with pytest.raises(ValueError):
        P2CPolicy().select_destination([0], np.random.default_rng(0))


@pytest.mark.parametrize(
    "policy",
    [RoundRobinPolicy(), JSQPolicy(), P2CPolicy()],
)
def test_policies_do_not_change_counts(policy):
    counts = [4, 1, 3]
    policy.select_destination(counts, np.random.default_rng(0))
    assert counts == [4, 1, 3]


def test_round_robin_cycles_through_cloudlets():
    policy = RoundRobinPolicy()
    rng = np.random.default_rng(7)
    unfinished_counts = [0, 0, 0]

    destinations = [
        policy.select_destination(unfinished_counts, rng)
        for _ in range(6)
    ]

    expected = [0, 1, 2, 0, 1, 2]
    assert destinations == expected

def test_jsq_chooses_the_least_busy_cloudlet():
    policy = JSQPolicy()
    rng = np.random.default_rng(7)

    destination = policy.select_destination([4, 1, 3], rng)

    # TODO: Replace ... with the index of the least busy cloudlet.
    assert destination == 1

def test_jsq_breaks_ties_only_between_least_busy():
    policy = JSQPolicy()
    rng = np.random.default_rng(11)

    seen = {
        policy.select_destination([0, 2, 0], rng)
        for _ in range(50)
    }

    assert seen == {0, 2}

def test_p2c_chooses_less_busy_cloudlet():
    policy = P2CPolicy()
    rng = np.random.default_rng(7)

    # With only two cloudlets, P2C must take the quieter one.
    assert policy.select_destination([0, 4], rng) == 0
    assert policy.select_destination([4, 0], rng) == 1


def test_p2c_never_chooses_the_busiest():
    policy = P2CPolicy()
    rng = np.random.default_rng(3)

    # A is busy, while B and C are less busy.
    seen = {
        policy.select_destination([9, 0, 1], rng)
        for _ in range(100)
    }

    # TODO: Which indexes may P2C choose?
    assert seen == {1, 2}
