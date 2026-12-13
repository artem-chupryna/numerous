from types import CodeType


def execute_model_code(code: str | CodeType, namespace: dict) -> None:
    """Execute generated equations and callbacks in their model namespace.

    Models, inline equations and FMUs must come from a trusted source.
    The namespace isolates symbols between models and grants full Python access.
    """
    exec(code, namespace)  # nosec B102
