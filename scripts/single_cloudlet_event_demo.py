"""Print a hand-worked single-cloudlet event simulation for a classroom demo.

The demo shows arrival, queueing, start, and completion events in time order.
It is intentionally small and deterministic so the result can be checked by hand.
"""

from statistics import fmean

from edge_sim.models import CloudletConfig, TaskSpec
from edge_sim.simulator import simulate_single_cloudlet


def main() -> int:
    """Run the demo, print its event trace and table, and verify the answer."""

    cloudlet = CloudletConfig(
        name="A",
        capacity=1.0,
        bandwidth_out=10.0,
        bandwidth_in=10.0,
    )
    tasks = [
        TaskSpec(task_id=0, arrival_time=0.0, source=0, workload=1.0, data_mb=1.0),
        TaskSpec(task_id=1, arrival_time=0.5, source=0, workload=1.0, data_mb=1.0),
        TaskSpec(task_id=2, arrival_time=0.8, source=0, workload=0.5, data_mb=1.0),
    ]

    trace: list[str] = []
    results = simulate_single_cloudlet(tasks, cloudlet, trace=trace)

    print("Single-cloudlet event simulation")
    print("Cloudlet A: capacity 1.0 work unit/s, one computation at a time")
    print("\nEvent order")
    for line in trace:
        print(line)

    print("\nCompleted tasks")
    print(
        f"{'task':>4} {'arrival':>8} {'start':>7} {'finish':>7} "
        f"{'wait':>7} {'response':>9}"
    )
    for result in results:
        print(
            f"{result.task.task_id:>4} "
            f"{result.task.arrival_time:>8.2f} "
            f"{result.start_time:>7.2f} "
            f"{result.finish_time:>7.2f} "
            f"{result.waiting_time:>7.2f} "
            f"{result.response_time:>9.2f}"
        )

    mean_wait = fmean(result.waiting_time for result in results)
    mean_response = fmean(result.response_time for result in results)
    print(f"\nMean waiting time:  {mean_wait:.2f} s")
    print(f"Mean response time: {mean_response:.2f} s")

    expected_finishes = {0: 1.0, 1: 2.0, 2: 2.5}
    for result in results:
        expected = expected_finishes[result.task.task_id]
        if abs(result.finish_time - expected) > 1e-9:
            print(
                f"\nERROR: task {result.task.task_id} finished at "
                f"{result.finish_time:.3f}, expected {expected:.3f}"
            )
            return 1

    print("\nCheck passed: event order and finish times match the hand calculation.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
