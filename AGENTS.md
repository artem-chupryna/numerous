# Contributing to Numerous Engine

Base changes on [artem-chupryna/numerous at version-0.5][base]. Check
`git remote -v` first. The remote named `origin` may point upstream.
If the fork is named `fork`, start a topic branch like this.

```sh
git fetch fork version-0.5
git switch --no-track -c fix/example fork/version-0.5
```

## Follow a simulation through the engine

Start with the [README simulation](README.md#run-a-simulation) and its
[SimpleSystem](examples/simple_sys_test/simple.py). The equation sets
`scope.x_dot` to a constant rate of 0.1. Starting at zero, `x` should reach
1.0 at ten seconds. Follow that value through these stages.

1. **Define the system.** In [multiphysics](numerous/multiphysics/),
   `EquationBase` declares states, parameters and constants. `@Equation()`
   captures the method source for parsing. In [system](numerous/engine/system/),
   an `Item` attaches equations to a namespace. A `Subsystem` groups items.
   The tags in this example form the path `system.simple0.mechanics.x`.
2. **Assemble the model.** [Model.assemble](numerous/engine/model/model.py)
   collects variables and calls [`parse_eq`][parser].
   Equations and mappings between variables form a dependency graph.
   [`MappingsGraph`][mappings] resolves mapping chains and assignments.
3. **Generate code.** [`EquationGenerator`][generator] orders the graph by
   dependency. `Model(..., use_llvm=True)` selects
   `LLVMBuilder` by default. `use_llvm=False` selects `ASTBuilder`, which
   generates Python. Both must agree on variable, state and derivative indices.
4. **Solve and record.** [Simulation](numerous/engine/simulation/simulation.py)
   uses `solver_interface.py` to connect [`CompiledModel`][runtime] and event
   callbacks to the external `numerous-solver` package. `CompiledModel` evaluates
   derivatives and records history. After `solve()`, read the result from
   `model.historian_df["system.simple0.mechanics.x"]`.

## Where to contribute

Paths below are relative to [numerous/engine](numerous/engine/) for engine
code and [tests](tests/) for tests.

- **Equation syntax or incorrect results.** Add a small reproducer like
  `basic_test/test_assign.py`. Run it with both values of `use_llvm`. If both
  fail, inspect parsing and mapping order first. For a difference between
  backends, compare `test_ast_builder/` and `test_llvm_builder/`. For LLVM
  storage changes, check that two models can run without sharing state.
  See [`test_llvm_models_keep_separate_storage`][isolation].
- **Connections and data.** Trace tags through `system/namespace.py` and
  `system/binding.py` with `test_binding.py`. For time-varying input, pair
  `system/external_mappings/` with `test_external_data.py`.
- **Solver steps and events.** Follow `model/events.py` into
  `simulation/solver_interface.py`. Check event times and state changes in
  `test_events.py` and compare stepping with a full solve in
  `test_numerous_engine_solver_interface.py`.
- **FMUs.** Start in `system/fmu_subsystem.py`. It loads an FMU through FMPy
  and uses `system/fmu_system_generator/` to build callbacks. Reproduce
  issues with the closest fixture in `test_fmu/` and report the platform.
- **Examples and documentation.** Keep the runnable README example and
  [getting-started guide](docs/source/GetStarted/GetStarted.rst) in sync with
  public API changes. Check the numerical result as well as the build.

Use trusted models, FMUs and cache files. The engine executes generated code,
loads native libraries and can deserialize cached models with pickle.

## Verify and submit a change

Run commands from the repository root. `uv` reads the Python version from
`.python-version` and dependencies from `uv.lock`. The pytest fixture in
`tests/conftest.py` clears `./tmp` before each test. Keep work files elsewhere.

```sh
uv python install
uv sync --locked
uv run --locked pytest tests/basic_test/test_assign.py::test_single_assign
```

Replace the last test with the closest regression test for your change.
For wider changes, run the full suite. For Sphinx changes, build the HTML.

```sh
uv run --locked pytest
uv run --locked --group docs sphinx-build -b html docs/source build/docs
```

Stage new files before running the audit. It uses Git's tracked file list.

```sh
uv run --locked --group lint python linters/audit.py
```

Read `lint-results/summary.md` and the per-tool logs. [CI][ci] runs eight
test jobs and checks changed Python lines with Flake8. The full audit runs in
report-only mode in CI, so check the counts even when the job passes.

Keep the diff focused. Describe the change and checks run in the PR. For bug
fixes, include the reproducer and the expected and observed results.
Push the topic branch to the fork and select the PR target explicitly with
`gh pr create --repo artem-chupryna/numerous --base version-0.5`.

[base]: https://github.com/artem-chupryna/numerous/tree/version-0.5
[parser]: numerous/engine/model/ast_parser/parser_ast.py
[mappings]: numerous/engine/model/graph_representation/mappings_graph.py
[generator]: numerous/engine/model/lowering/equations_generator.py
[runtime]: numerous/engine/model/compiled_model.py
[isolation]: tests/test_llvm_builder/test_generate_llvm.py
[ci]: .github/workflows/ci.yml
