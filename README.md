# Numerous Engine

[![CI](https://github.com/fossilfree/numerous/actions/workflows/ci.yml/badge.svg)](https://github.com/fossilfree/numerous/actions/workflows/ci.yml)

Numerous is a Python engine for modelling and simulating physical systems.
Define equations on reusable components, connect them into a subsystem, and
integrate the resulting model. The engine can compile equations with LLVM and
records simulation results in a pandas-backed historian.

## Get started with Version 0.5

From a checkout of this branch, install the pinned Python interpreter and
dependencies with [uv][uv-install].

```sh
uv python install
uv sync --locked
```

The checkout pins CPython 3.15.2. The lockfile records exact dependency versions
for development, CI, and optional tools.

## Run a simulation

Save this example as `demo.py` in the repository root and run
`uv run python demo.py`. The simulated value starts at zero and grows at 0.1
units per second, reaching approximately 1.0 at ten seconds.

```python
from examples.simple_sys_test.simple import SimpleSystem
from numerous.engine.model import Model
from numerous.engine.simulation import Simulation

model = Model(SimpleSystem("system", k=0.1))
simulation = Simulation(model, t_start=0, t_stop=10, num=100)
simulation.solve()
print(model.historian_df["system.simple0.mechanics.x"].iloc[-1])
```

The [bouncing-ball notebook][ball] illustrates events and impacts. The
[two-tanks notebook][tanks] illustrates coupled components. Plotting
dependencies are available with `uv sync --locked --group examples`.

## Development

```sh
uv run --locked pytest
uv run --locked --group docs sphinx-build -b html docs/source docs/build/html
uv build
```

GitHub Actions runs tests on eight Ubuntu workers and uploads a JUnit report for
each. Run `uv run --locked pytest --store-durations` to refresh the timings used
for sharding. Each push and pull request also checks changed Python lines with
Flake8. A successful push to upstream `master` builds and uploads the release
distributions using the `PYPI_TOKEN` Actions secret.

The [Numerous documentation][docs] covers equations, systems, and simulations.
The project is distributed under the [BSD 3-Clause license][license].

### Repository lint report

From the repository root, run the same audit as GitHub Actions.

```sh
uv run --locked --group lint python linters/audit.py --report-only
```

The audit writes per-tool counts to `lint-results/summary.md` and full
diagnostics
to the same directory. CI uploads these files as the **lint-results** artifact.
Omit `--report-only` to return a failing exit code for findings. An incomplete
audit fails in either mode.

Flake8 checks tracked Python files. Ruff adds checks for NumPy usage, common
bugs, and Python modernization, including notebook code. The engine package
also gets type checking (ty), security checks (Bandit), and dependency checks
(deptry). Codespell checks source and documentation, sphinx-lint checks
reStructuredText, and rumdl checks Markdown. The configuration checks cover
YAML (yamllint), workflow syntax and embedded shell commands (actionlint with
ShellCheck), workflow security (zizmor in offline mode), Dockerfiles (Hadolint),
and package metadata (validate-pyproject).

[uv-install]: https://docs.astral.sh/uv/getting-started/installation/
[ball]: examples/Bouncing_Ball/Bouncing%20Ball%20Example.ipynb
[tanks]: examples/Two_Tanks_System/TwoTanks_System.ipynb
[docs]: https://numerous.readthedocs.io/
[license]: LICENSE.txt
