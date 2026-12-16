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

The optimized Numerous simulation took **35% less time per warm orbit** than
[the original example][original]. Its median was 3% below REBOUND's, with
overlapping timing ranges. REBOUND had a much shorter startup and smaller
numerical errors. All 101 time samples and every position and velocity
matched exactly between the two Numerous versions.

| Metric | Original RK45 | Optimized RK45 | REBOUND IAS15 |
| --- | ---: | ---: | ---: |
| Setup | 39.08 s | 32.70 s | 0.223 ms |
| First run | 1.52 s | 1.38 s | 5.42 ms |
| Warm median (ms) | 7.84 | 5.10 | 5.27 |
| Warm 25th–75th percentile (ms) | 7.68–7.99 | 4.95–5.26 | 5.10–5.58 |
| Maximum position error | 5.02e-10 | 5.02e-10 | 2.16e-15 |
| Maximum relative energy drift | 1.67e-10 | 1.67e-10 | 4.64e-16 |

Measurements used Windows on an AMD Ryzen 7 PRO 4750U, CPython 3.15.2 for
Numerous, CPython 3.14.10 for REBOUND 5.2.4 and NumPy 2.5.5 for both. Each
solver ran in a separate process. After the first run, we timed 12 blocks of
21 runs per solver, cycling through all six execution orders twice. The table
summarizes 252 warm orbits per solver. The CLI runs one block by default.

Setup excludes imports and includes model construction and compilation.
Each run restarts from the initial state, integrates and extracts the full
trajectory. Error calculations are outside the timer. Position error is the
largest Euclidean distance from the exact position across all bodies and
samples. Energy drift is the largest absolute change in total energy divided
by the magnitude of the initial energy.

This comparison measures the complete example at the stated solver settings.
The solvers use different error controls. Other workloads, especially close
encounters, can give different results.

### Where the warm time went

To see cumulative function times, run the profiler after the timed block.
The compiled solver appears as a single call in the Python profile.

```sh
uv run --locked python -m examples.n_body.benchmark --profile
```

Separate wall-clock measurements around each stage gave these medians.

| Stage (ms) | Original | Optimized |
| --- | ---: | ---: |
| Reset the model | 0.19 | 0.12 |
| Integrate and record samples | 6.69 | 4.56 |
| Build the history table | 0.50 | 0.26 |
| Extract times and trajectories | 0.51 | 0.09 |

Each derivative evaluation used to copy all 104 variables to recover the
16 states already supplied by RK45. The solver interface now uses that
state vector directly when contiguous. It also skips event detection when
there are no state events. Reset writes each variable once. History creation
groups numeric columns into one array, and trajectory extraction selects the
requested columns without building an intermediate pandas table.

[original]: https://github.com/artem-chupryna/numerous/tree/1228f7d/examples/n_body
[rebound]: https://github.com/hannorein/rebound
