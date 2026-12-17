"""Placeholder so the checks have code to run on. Delete with tests/test_example.py."""


def clamp(value: float, low: float, high: float) -> float:
    """Return value limited to the range low..high."""
    if low > high:
        raise ValueError(f"low {low} is above high {high}")
    return max(low, min(value, high))
