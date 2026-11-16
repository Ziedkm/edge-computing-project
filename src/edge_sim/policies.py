
from typing import Sequence
import numpy as np


class RoundRobinPolicy:

    def __init__(self):
        self.next_destination = 0

    def select_destination(self, unfinished_counts: Sequence[int], routing_rng: np.random.Generator) -> int:

        number_of_cloudlets = len(unfinished_counts)

        if number_of_cloudlets < 1:
            raise ValueError("At least one cloudlet is required.")

        destination = self.next_destination

        self.next_destination = (self.next_destination + 1) % number_of_cloudlets

        return destination


class JSQPolicy:
    """Choose the cloudlet with the fewest unfinished tasks."""

    def select_destination(
        self,
        unfinished_counts: Sequence[int],
        routing_rng: np.random.Generator
    ) -> int:

        if len(unfinished_counts) < 1:
            raise ValueError("At least one cloudlet is required.")

        counts = np.asarray(unfinished_counts)

        if np.any(counts < 0):
            raise ValueError("Unfinished counts cannot be negative.")

        minimum = np.min(counts)

        # Find every cloudlet having the minimum count.
        candidates = np.flatnonzero(counts == minimum)

        # Choose randomly if there is a tie.
        return int(routing_rng.choice(candidates))


class P2CPolicy:
    """Choose two random cloudlets and select the shorter queue."""

    def select_destination(
        self,
        unfinished_counts: Sequence[int],
        routing_rng: np.random.Generator
    ) -> int:

        number_of_cloudlets = len(unfinished_counts)

        if number_of_cloudlets < 2:
            raise ValueError(
                "P2C requires at least two cloudlets."
            )

        counts = np.asarray(unfinished_counts)

        if np.any(counts < 0):
            raise ValueError("Unfinished counts cannot be negative.")

        # Randomly select two DIFFERENT cloudlets.
        candidates = routing_rng.choice(
            number_of_cloudlets,
            size=2,
            replace=False
        )

        first = int(candidates[0])
        second = int(candidates[1])

        # Choose the cloudlet with fewer unfinished tasks.
        if counts[first] < counts[second]:
            return first

        if counts[second] < counts[first]:
            return second

        # Random choice if both counts are equal.
        return int(routing_rng.choice(candidates))
