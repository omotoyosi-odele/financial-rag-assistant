from langchain_core.tools import tool


@tool
def absolute_change(old_value: float, new_value: float) -> float:
    """Calculate the absolute change between two numerical values."""
    return new_value - old_value


@tool
def percentage_change(old_value: float, new_value: float) -> float:
    """Calculate the percentage change from an old value to a new value."""
    if old_value == 0:
        raise ValueError("Cannot calculate percentage change from zero.")

    return ((new_value - old_value) / old_value) * 100
