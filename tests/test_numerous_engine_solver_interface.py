import pytest

from numerous.engine.model import Model
from numerous.engine.simulation import Simulation
from numerous.engine.system import Item, Subsystem
from numerous.multiphysics import Equation, EquationBase
from numerous.utils.historian import InMemoryHistorian
from numerous.utils.logger_levels import LoggerLevel


class AbsTestSystem(Subsystem):
    def __init__(self, tag='abstestsys', item: Item = None):
        super().__init__(tag)
        self.register_item(item)


class AbsTestItem(Item, EquationBase):
    def __init__(self, tag='abstest'):
        super().__init__(tag)
        self.t1 = self.create_namespace('t1')
        self.add_state('x', 0, logger_level=LoggerLevel.INFO)
        self.add_state('y', 10, logger_level=LoggerLevel.INFO)
        self.add_constant('x_max', 1)
        self.add_constant('k', 0.01)
        self.t1.add_equations([self])

    @Equation()
    def eval(self, scope):

        x_dot = 0
        y_dot = 0.001 * (scope.x - scope.y)

        # The equation compiler handles one comparison per condition.
        if scope.y < 0:
            x_dot = -scope.k * scope.y if scope.x <= scope.x_max else 0
        if scope.y > 0:
            x_dot = -scope.k * scope.y if scope.x >= -scope.x_max else 0

        scope.x_dot = x_dot
        scope.y_dot = y_dot


@pytest.fixture
def model():
    def i_model(historian_max_size=2000, historian=None):
        if historian is None:
            historian = InMemoryHistorian()
        sys = AbsTestSystem(item=AbsTestItem())
        historian.max_size = historian_max_size
        return Model(system=sys, logger_level=LoggerLevel.INFO, use_llvm=True, historian=historian)

    return i_model


@pytest.fixture
def variables(model: model):
    return model().get_variables()


@pytest.fixture
def simulation(model: model, variables: variables):
    def fn(method: str, historian_max_size=2000, historian=None):
        model_o = model(historian_max_size=historian_max_size, historian=historian)
        model_o.update_variables(variables)
        sim = Simulation(model_o, t_start=0, t_stop=1000, num=1000, method=method)
        sim.reset(0)
        sim.model.historian_df = None
        return sim

    return fn


@pytest.fixture
def step_solver(simulation: simulation):
    def fn(method: str, historian_max_size=2000, historian=None):
        sim = simulation(method=method, historian_max_size=historian_max_size, historian=historian)
        t = 0
        dt = 1
        while True:
            sim.step_solve(t, dt)
            t += dt
            if t >= 1000:
                break
        sim.model.create_historian_df()
        return sim.model.historian_df

    return fn


@pytest.fixture
def normal_solver(simulation: simulation):
    def fn(method: str, historian_max_size=2000, historian=None):
        sim = simulation(method=method, historian_max_size=historian_max_size,
                         historian=historian)
        sim.solve()
        return sim.model.historian_df

    return fn


def test_numerous_solver(normal_solver: normal_solver, step_solver: step_solver):
    rel = 1e-6
    df_step = step_solver(method='RK45', historian=InMemoryHistorian(),
                          historian_max_size=2000)
    df_normal_solver = normal_solver(method='RK45', historian=InMemoryHistorian(),
                                     historian_max_size=2000)

    assert df_step['abstestsys.abstest.t1.x'].values == pytest.approx(df_normal_solver['abstestsys.abstest.t1.x'].values,
                                                                      rel=rel), \
        f"results do not match within relative tolerance {rel}"


def test_store_historian(normal_solver: normal_solver, step_solver: step_solver):
    results = {}
    for solver, name in zip([normal_solver, step_solver], ["normal_solver", "step_solver"], strict=False):

        df_split = solver(method='RK45', historian=InMemoryHistorian(),
                          historian_max_size=10)

        df_single = solver(method='RK45', historian=InMemoryHistorian(),
                           historian_max_size=2000)

        results.update({name: [df_split, df_single]})

        assert pytest.approx(df_split["abstestsys.abstest.t1.x"]) == df_single["abstestsys.abstest.t1.x"], \
            f"failed for {name}"
        assert pytest.approx(df_split["abstestsys.abstest.t1.y"]) == df_single["abstestsys.abstest.t1.y"], \
            "failed for {name}"
