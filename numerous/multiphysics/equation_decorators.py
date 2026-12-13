# #We can have multiple equation_function in same equation class. Since equation_functions that is decorated as
# differential equations should be treated differently we have two types of decorators.
import inspect
import uuid
from functools import wraps
from textwrap import dedent

from numba import njit

from numerous.utils.generated_code import execute_model_code


class NumerousFunction:
    def __init__(self, signature=None):
        self.id = str(uuid.uuid4())
        self.signature = signature

    def __call__(self, func):
        return njit(func)


class Equation:

    def __init__(self):
        self.id = str(uuid.uuid4())

    def __call__(self, func, /):
        @wraps(func)
        def wrapper(self, scope):
            func(self, scope)

        metadata = wrapper.__dict__
        metadata.update(_equation=True, id=self.id, file=inspect.getfile(func), name=func.__name__)
        if hasattr(func, '__self__'):
            metadata["__self__"] = func.__self__
        try:
            metadata["lines"] = inspect.getsource(func)
            metadata["lineno"] = inspect.getsourcelines(func)[1]
        except OSError:
            pass
        self.name = func.__name__
        return wrapper


def add_equation(host, func):
    eq = Equation()
    eq_func = eq(func)

    host.equations.append(eq_func)


def dedent_code(code):
    return dedent(code)


class InlineEquation(Equation):

    def __call__(self, func_name, func_source=None, namespace=None):
        if func_source is None:
            return super().__call__(func_name)
        if namespace is None:
            namespace = {}
        self.name = func_name
        tries = 0
        while tries < 10:
            try:
                func_source = dedent(func_source)
                execute_model_code(func_source, namespace)
                break
            except IndentationError:

                tries += 1
                if tries > 10 - 1:
                    print(func_source)
                    raise

        func = namespace[func_name]

        @wraps(func)
        def wrapper(self, scope):
            func(self, scope)

        wrapper.__dict__.update(name=func_name, _equation=True, lines=func_source,
                                id=self.id, lineno=0, file='dynamic.py')
        return wrapper


class DifferentialEquation(Equation):

    def __init__(self, func):
        super().__init__()
        self.func = func

    def __call__(self, scope):
        scope.apply_differential_equation_rules(True)
        self.func(scope)
        scope.apply_differential_equation_rules(False)
