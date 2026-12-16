import numpy as np
import pytest

from examples.n_body.benchmark import energy, square
from examples.n_body.orbit import NBody, build_simulation, trajectory


@pytest.mark.parametrize("use_llvm", [True, False])
def test_rotating_square(use_llvm):
    masses, times, exact = square()
    sim = build_simulation(masses, exact[0], times[-1], use_llvm=use_llvm)
    sim.solve()
    actual, path = trajectory(sim, len(masses))
    np.testing.assert_allclose(actual, times, rtol=0, atol=1e-13)
    np.testing.assert_allclose(path, exact, rtol=0, atol=1e-8)
    np.testing.assert_allclose(energy(masses, path), -np.sqrt(2) - 0.5, rtol=1e-8)
    sim.reset(0.0)
    sim.solve()
    repeated_times, repeated_path = trajectory(sim, len(masses))
    np.testing.assert_array_equal(repeated_times, actual)
    np.testing.assert_array_equal(repeated_path, path)

    # A Jacobian column can be strided and differ from the stored state.
    interface = sim.solver.interface
    state = interface.get_states()
    trial = np.column_stack((2 * state, np.zeros_like(state)))[:, 0]
    expected = sim.model.compiled_model.func(0.0, trial.copy())
    interface.set_states(state)
    np.testing.assert_array_equal(interface.get_deriv(0.0, trial), expected)


def test_unequal_mass_binary():
    # Separation one, total mass one, so the angular velocity is one.
    initial = [[0.75, 0, 0, 0.75], [-0.25, 0, 0, -0.25]]
    sim = build_simulation([0.25, 0.75], initial, np.pi / 2, steps=10, use_llvm=False)
    sim.solve()
    _, path = trajectory(sim, 2)
    expected = [[0, 0.75, -0.75, 0], [0, -0.25, 0.25, 0]]
    np.testing.assert_allclose(path[-1], expected, rtol=0, atol=1e-8)


def test_coincident_positions():
    with pytest.raises(ValueError, match="distinct"):
        NBody([1, 1], np.zeros((2, 4)))
