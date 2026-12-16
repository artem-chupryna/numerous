"""Compare one orbit against the exact motion of four unit masses."""

import argparse
from itertools import combinations
from statistics import median
from time import perf_counter

import numpy as np


def square(steps=100):
    """Return masses, output times and the exact (x, y, vx, vy) trajectory."""
    # Two neighbors at distance sqrt(2), one opposite at distance 2.
    omega = np.sqrt(1 / np.sqrt(2) + 1 / 4)
    times = np.linspace(0, 2 * np.pi / omega, steps + 1)
    x, y = np.cos(omega * times), np.sin(omega * times)
    positions = np.empty((len(times), 4, 2))
    positions[:, 0] = np.column_stack((x, y))
    positions[:, 1] = np.column_stack((-y, x))
    positions[:, 2:] = -positions[:, :2]
    velocities = omega * np.stack((-positions[:, :, 1], positions[:, :, 0]), axis=-1)
    return np.ones(4), times, np.concatenate((positions, velocities), axis=-1)


def numerous_run(masses, initial, times):
    from examples.n_body.orbit import build_simulation, trajectory

    start = perf_counter()
    sim = build_simulation(masses, initial, times[-1], len(times) - 1)
    setup = perf_counter() - start

    def run():
        sim.reset(0.0)
        sim.solve()
        return trajectory(sim, len(masses))

    return setup, run


def rebound_run(masses, initial, times):
    import rebound

    start = perf_counter()
    original = rebound.Simulation()
    original.G = 1.0
    original.integrator = "ias15"
    for mass, (x, y, vx, vy) in zip(masses, initial, strict=True):
        original.add(m=mass, x=x, y=y, vx=vx, vy=vy)
    setup = perf_counter() - start

    def run():
        sim = original.copy()
        samples = np.empty((len(times), len(masses), 6))
        actual = np.empty_like(times)
        for i, t in enumerate(times):
            if i:
                sim.integrate(t, exact_finish_time=1)
            actual[i] = sim.t
            sim.serialize_particle_data(xyzvxvyvz=samples[i])
        return actual, samples[:, :, [0, 1, 3, 4]]

    return setup, run


def energy(masses, path):
    kinetic = 0.5 * (masses * np.sum(path[:, :, 2:] ** 2, axis=-1)).sum(axis=1)
    potential = np.zeros(len(path))
    for i, j in combinations(range(len(masses)), 2):
        distance = np.linalg.norm(path[:, i, :2] - path[:, j, :2], axis=-1)
        potential -= masses[i] * masses[j] / distance
    return kinetic + potential


def benchmark(name, prepare, repeats=21, *, profile=False):
    masses, times, exact = square()
    setup, run = prepare(masses, exact[0], times)
    elapsed = []
    max_error = max_drift = 0.0
    for _ in range(repeats + 1):
        start = perf_counter()
        actual, path = run()
        elapsed.append(perf_counter() - start)
        np.testing.assert_allclose(actual, times, rtol=0, atol=1e-13)
        if path.shape != exact.shape or not np.isfinite(path).all():
            raise ValueError(f"{name} returned an invalid trajectory")
        np.testing.assert_allclose(path[0], exact[0], rtol=0, atol=1e-14)
        errors = np.linalg.norm(path[:, :, :2] - exact[:, :, :2], axis=-1)
        total = energy(masses, path)
        max_error = max(max_error, errors.max())
        max_drift = max(max_drift, np.max(np.abs((total - total[0]) / total[0])))

    warm = median(elapsed[1:])
    print(f"{name} (4 bodies, {len(times)} samples, one orbit)")
    print(f"  Setup {setup * 1000:.3f} ms, first run {elapsed[0] * 1000:.3f} ms")
    print(f"  Median of {repeats} warm runs {warm * 1000:.3f} ms")
    print(f"  Max position error {max_error:.4e}, max relative energy drift {max_drift:.4e}")
    if profile:
        import cProfile
        import pstats

        # Keep instrumentation and validation out of the measured runs.
        with cProfile.Profile() as profiler:
            for _ in range(repeats):
                run()
        pstats.Stats(profiler).strip_dirs().sort_stats("cumulative").print_stats(18)
    return warm, max_error, max_drift


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--solver", choices=("numerous", "rebound", "both"), default="numerous")
    parser.add_argument("--profile", action="store_true", help="Profile additional warm runs after timing")
    args = parser.parse_args()
    results = {}
    if args.solver in ("numerous", "both"):
        results["Numerous"] = benchmark("Numerous RK45 (LLVM)", numerous_run, profile=args.profile)
    if args.solver in ("rebound", "both"):
        results["REBOUND"] = benchmark("REBOUND IAS15", rebound_run, profile=args.profile)
    if args.solver == "both":
        for label, a, b in zip(("Warm time", "Position error", "Energy drift"),
                               results["Numerous"], results["REBOUND"], strict=True):
            winner = "tie" if a == b else ("Numerous" if a < b else "REBOUND")
            print(f"{label} (lower is better): {winner}")
