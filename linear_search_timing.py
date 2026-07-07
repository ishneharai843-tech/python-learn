"""Run timing experiments for linear search across input sizes.

This script supports tutor guidance:
1) Run linear search on different input sizes.
2) Record approximate times.
3) Repeat and compare patterns.
4) Use timing to support (not replace) Big-O reasoning.
"""

from __future__ import annotations

import random
import statistics
import time
from dataclasses import dataclass


@dataclass
class TimingResult:
    size: int
    average_ms: float
    stdev_ms: float
    minimum_ms: float
    maximum_ms: float


def linear_search(values: list[int], target: int) -> int:
    """Return index of target in values, or -1 if not found."""
    for index, value in enumerate(values):
        if value == target:
            return index
    return -1


def run_trials(size: int, trials: int = 15) -> TimingResult:
    """Measure worst-case linear search time over repeated trials."""
    data = list(range(size))
    target = -1  # Not in list, forcing full scan each time.
    trial_times_ms: list[float] = []

    for _ in range(trials):
        start = time.perf_counter()
        linear_search(data, target)
        end = time.perf_counter()
        trial_times_ms.append((end - start) * 1000)

    return TimingResult(
        size=size,
        average_ms=statistics.mean(trial_times_ms),
        stdev_ms=statistics.stdev(trial_times_ms) if len(trial_times_ms) > 1 else 0.0,
        minimum_ms=min(trial_times_ms),
        maximum_ms=max(trial_times_ms),
    )


def print_table(results: list[TimingResult]) -> None:
    print("Linear Search Timing (Worst-Case: target not found)")
    print("-" * 85)
    print(f"{'n':>10} | {'avg (ms)':>12} | {'std dev':>12} | {'min':>12} | {'max':>12}")
    print("-" * 85)

    for result in results:
        print(
            f"{result.size:>10} | "
            f"{result.average_ms:>12.4f} | "
            f"{result.stdev_ms:>12.4f} | "
            f"{result.minimum_ms:>12.4f} | "
            f"{result.maximum_ms:>12.4f}"
        )

    print("-" * 85)
    print("\nPattern comparison:")
    for previous, current in zip(results, results[1:]):
        size_ratio = current.size / previous.size
        time_ratio = current.average_ms / previous.average_ms if previous.average_ms else float("inf")
        print(
            f"n: {previous.size:>7} -> {current.size:<7} "
            f"(x{size_ratio:>5.2f}) | avg time ratio ~ x{time_ratio:>5.2f}"
        )

    print("\nInterpretation:")
    print(
        "The timing trend should generally grow proportionally with n, "
        "which supports linear-search Big-O of O(n)."
    )
    print(
        "Small fluctuations are normal due to CPU scheduling and runtime overhead, "
        "so timing data supports but does not replace the asymptotic reasoning."
    )


def main() -> None:
    # Shuffle sizes so one-off environmental changes affect all scales more fairly.
    sizes = [1_000, 5_000, 10_000, 25_000, 50_000, 100_000, 250_000, 500_000]
    shuffled = sizes[:]
    random.seed(42)
    random.shuffle(shuffled)

    interim: dict[int, TimingResult] = {}
    for n in shuffled:
        interim[n] = run_trials(size=n, trials=20)

    ordered_results = [interim[n] for n in sizes]
    print_table(ordered_results)


if __name__ == "__main__":
    main()
