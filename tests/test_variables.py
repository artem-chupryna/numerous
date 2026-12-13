import pytest

from numerous.engine.system import Subsystem
from numerous.multiphysics import EquationBase


class StringVariables(Subsystem, EquationBase):
    def __init__(self, tag='system'):
        super().__init__(tag)
        self.t1 = self.create_namespace('t1')
        self.add_parameter('var1', 'not implemented')
        self.t1.add_equations([self])


class FloatVariables(Subsystem, EquationBase):
    def __init__(self, tag='system'):
        super().__init__(tag)
        self.t1 = self.create_namespace('t1')
        self.add_parameter('var1', 1.0)
        self.t1.add_equations([self])


def test_throw_error():

    with pytest.raises(ValueError, match=r"Only numeric values allowed in variables*"):
        StringVariables()

    sys = FloatVariables()
    with pytest.raises(ValueError, match=r"Only numeric values allowed in variables*"):
        sys.t1.var1.value = "test"
