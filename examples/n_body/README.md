# Planar N-body gravity

Run the four-body example from the repository root with uv.

```sh
uv run --locked python -m examples.n_body.benchmark
```

[The model](orbit.py) uses one Numerous `Body` per point mass. Each unordered
pair shares a `Gravity` item. It computes the separation once and adds the
two accelerations to the bodies' velocity derivatives. In units with `G = 1`,
body A accelerates toward B by `mass_B * (position_B - position_A) / r³`.
The model has `N(N-1)/2` interactions. Use small systems without collisions.
There is no softening or collision handling.

## Run a different system

Supply one row of `x, y, vx, vy` per mass. This unequal-mass binary completes
a quarter orbit in `π/2` time units.

```python
import numpy as np

from examples.n_body.orbit import build_simulation, trajectory

masses = [0.25, 0.75]
states = [[0.75, 0, 0, 0.75], [-0.25, 0, 0, -0.25]]
sim = build_simulation(masses, states, duration=np.pi / 2)
sim.solve()
times, path = trajectory(sim, len(masses))
print(path[-1, :, :2])  # Approximately [[0, 0.75], [0, -0.25]]
```

## Compare four bodies

The [benchmark](benchmark.py) places four unit masses at the cardinal points
of a unit circle. The inward acceleration from the opposite mass is `1/4`.
Together, the two neighbors contribute `1/√2`. The square therefore rotates
at `ω = √(1/4 + 1/√2)`. Rotating the initial positions by `ωt` gives an
independent reference for both solvers throughout the orbit.

Run both solvers in one environment if a C compiler is available to build
[REBOUND][rebound] for Python 3.15. In PowerShell, join the lines in each
command below and omit the trailing backslash.

```sh
uv run --locked --with rebound==5.2.4 \
  python -m examples.n_body.benchmark --solver both
```

Alternatively, run Numerous with the first command on this page and use
REBOUND's Python 3.14 wheel in a separate environment.

```sh
uv run --no-project --python 3.14 --with rebound==5.2.4 --with numpy==2.5.5 \
  python -m examples.n_body.benchmark --solver rebound
```

Numerous uses LLVM and RK45 with `rtol=1e-10` and `atol=1e-12`. REBOUND uses
IAS15 with its default settings. Both start from the same state and record
positions and velocities at 101 equally spaced times over one revolution.
The benchmark checks the sample times and initial states on every run.

### Measured results for N = 4

On Windows with an AMD Ryzen 7 PRO 4750U, **REBOUND was faster and more
accurate** for this orbit. Its median run took about 24% less time. These
measurements used the separate commands above, CPython 3.15.2 for Numerous,
CPython 3.14.10 for REBOUND 5.2.4, and NumPy 2.5.5 for both.

| Metric | Numerous RK45 | REBOUND IAS15 |
| --- | ---: | ---: |
| Setup | 41.06 s | 0.250 ms |
| First run | 1.65 s | 6.03 ms |
| Median of 21 warm runs | 8.14 ms | 6.17 ms |
| Maximum position error | 5.02e-10 | 2.16e-15 |
| Maximum relative energy drift | 1.67e-10 | 4.64e-16 |

Setup excludes imports and includes model construction and compilation.
Each run restarts from the initial state, integrates and extracts the full
trajectory. Error calculations are outside the timer. Position error is the
largest Euclidean distance from the exact position across all bodies and
samples. Energy drift is the largest absolute change in total energy divided
by the magnitude of the initial energy.

This comparison measures the complete example at the stated solver settings.
The solvers use different error controls. Other workloads, especially close
encounters, can give different results.

[rebound]: https://github.com/hannorein/rebound
