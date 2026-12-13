from collections.abc import Callable

import numpy as np


class ParsedEventFunction:
    def __init__(self, func, ast_func, closure_variables):
        self.func = func
        self.ast_func = ast_func
        self.closure_variables = closure_variables


class Condition(ParsedEventFunction):
    type = 'condition'


class Action(ParsedEventFunction):
    type = 'action'


class NumerousEvent:
    """
    Base event for numerous engine
    """
    key: str
    compiled: bool
    is_external: bool
    compiled_functions: dict[str, Callable] | None
    action: Action
    parent_path: list[str] | None


class StateEvent(NumerousEvent):
    """
    A variant of :class:`~engine.numerous_event.NumerousEvent` which is used to generate state events. This is used
    internally in numerous engine.
    """

    def __init__(self, key: str, condition: Condition, action: Action, direction: int, compiled: bool = False,
                 terminal: bool = False, compiled_functions=None,
                 is_external: bool = False, parent_path: list[str] | None = None):
        """

        :param key: an identifier
        :param condition: a :class:`~engine.numerous_events.Condition` object containing the condition functions
        used for root finding to check if state event is triggered
        :param action: an :class:`~engine.numerous_events.Action` object containing the action functions
        :param direction: a value that is either positive or negative depending on the direction of the event trigger
        :param compiled: an internal parameter
        :param terminal: an internal parameter
        :param compiled_functions: an internal parameter
        :param is_external: a bool, which determines if the action function is external or not (and will be compiled or
        not). This allows the user to create custom action functions that are not necessarily numba compilable.
        :param parent_path: internal parameter related to the item path, for which the event belongs to.
        """
        self.key = key
        self.condition = condition
        self.action = action
        self.compiled = compiled
        self.compiled_functions = compiled_functions
        self.direction = direction
        self.terminal = terminal
        self.is_external = is_external
        self.parent_path = parent_path


class TimestampEvent(NumerousEvent):
    """
    A variant of :class:`~engine.numerous_event.NumerousEvent` which is used to generate time stamp events. This is used
    internally in numerous engine.
    """

    def __init__(self, key: str, action: Action, timestamps: list | np.ndarray | None = None, periodicity: float | None = None,
                 compiled_functions=None, is_external: bool = False, parent_path: list[str] | None = None):
        """
        initialization function for time stamped events

        :param key: an identifier
        :param action: an :class:`~engine.numerous_events.Action` object containing the action functions
        :param timestamps: an optional list of timestamps given as a list or np array
        :type timestamps: Optional[List, :class:`numpy.ndarray`]
        :param periodicity: an optional parameter that is used instead of timestamps when using a fixed periodicity for
        calling the action function.
        :param compiled_functions: internal parameter
        :param is_external: a bool, which determines if the action function is external or not (and will be compiled or
        not). This allows the user to create custom action functions that are not necessarily numba compilable.
        :param parent_path: internal parameter related to the item path, for which the event belongs to.
        """
        self.key = key
        self.action = action
        self.compiled_functions = compiled_functions

        if timestamps is not None and not isinstance(timestamps, (list, np.ndarray)):
            raise AssertionError("timestamps must be list or np array")
        has_timestamps = timestamps is not None and len(timestamps) > 0
        if periodicity and has_timestamps:
            raise AssertionError("you cannot specify both timestamps and periodicity for a time-stamp event")
        if not periodicity and not has_timestamps:
            raise AssertionError("you must specify at least timestamps or periodicity")

        self.timestamps = np.array(timestamps) if isinstance(timestamps, list) else timestamps
        self.periodicity = periodicity
        self.is_external = is_external
        self.parent_path = parent_path
