"""Planar Newtonian gravity in units where G = 1."""

from itertools import combinations

import numpy as np

from numerous.engine.model import Model
from numerous.engine.simulation import Simulation
from numerous.engine.system import Item, Subsystem
from numerous.multiphysics import Equation, EquationBase
from numerous.utils.logger_levels import LoggerLevel

COMPONENTS = ("x", "y", "vx", "vy")


class Body(Item, EquationBase):
    def __init__(self, tag, mass, state):
        super().__init__(tag)
        self.add_constant("mass", mass)
        for name, value in zip(COMPONENTS, state, strict=True):
            self.add_state(name, float(value), logger_level=LoggerLevel.INFO)
        self.motion = self.create_namespace("motion")
        self.motion.add_equations([self])

    @Equation()
    def move(self, scope):
        scope.x_dot = scope.vx
        scope.y_dot = scope.vy
        # Each pair adds its acceleration to these derivatives.
        scope.vx_dot = 0.0
        scope.vy_dot = 0.0


class Gravity(Item, EquationBase):
    def __init__(self, tag, a, b):
        super().__init__(tag)
        self.add_parameters(["ma", "mb", "xa", "ya", "xb", "yb", "ax", "ay", "bx", "by"])
        pair = self.create_namespace("pair")
        pair.add_equations([self])
        pair.ma, pair.mb = a.mass, b.mass
        pair.xa, pair.ya = a.x, a.y
        pair.xb, pair.yb = b.x, b.y
        a.vx_dot += pair.ax
        a.vy_dot += pair.ay
        b.vx_dot += pair.bx
        b.vy_dot += pair.by

    @Equation()
    def attract(self, scope):
        dx = scope.xb - scope.xa
        dy = scope.yb - scope.ya
        inv_r3 = (dx * dx + dy * dy) ** -1.5
        scope.ax = scope.mb * dx * inv_r3
        scope.ay = scope.mb * dy * inv_r3
        scope.bx = -scope.ma * dx * inv_r3
        scope.by = -scope.ma * dy * inv_r3


class NBody(Subsystem):
    """One row of (x, y, vx, vy) per mass. Positions must stay distinct."""

    def __init__(self, masses, states):
        super().__init__("orbit")
        masses = np.asarray(masses, dtype=float)
        states = np.asarray(states, dtype=float)
        if masses.ndim != 1 or len(masses) < 2 or states.shape != (len(masses), 4):
            raise ValueError("Provide at least two masses and one (x, y, vx, vy) row per mass")
        if not np.all(np.isfinite(states)) or not np.all(np.isfinite(masses) & (masses > 0)):
            raise ValueError("Use finite states and positive finite masses")
        if len(np.unique(states[:, :2], axis=0)) != len(masses):
            raise ValueError("Initial positions must be distinct")
        bodies = [Body(f"body{i}", m, states[i]) for i, m in enumerate(masses)]
        self.register_items(bodies)
        for a, b in combinations(bodies, 2):
            self.register_item(Gravity(f"{a.tag}_{b.tag}", a.motion, b.motion))


def build_simulation(masses, states, duration, steps=100, *, use_llvm=True):
    model = Model(NBody(masses, states), use_llvm=use_llvm, logger_level=LoggerLevel.INFO)
    return Simulation(model, t_stop=duration, num=steps, method="RK45", rtol=1e-10, atol=1e-12)


def trajectory(simulation, n):
    history = simulation.model.historian_df
    columns = [f"orbit.body{i}.motion.{key}" for i in range(n) for key in COMPONENTS]
    samples = history.to_numpy(["time", *columns])
    return samples[:, 0], samples[:, 1:].reshape(-1, n, 4)
