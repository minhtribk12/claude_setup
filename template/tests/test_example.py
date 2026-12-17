import pytest

from package_name.example import clamp


@pytest.mark.parametrize(("value", "expected"), [(5.0, 5.0), (-1.0, 0.0), (11.0, 10.0)])
def test_clamp_limits_value_to_range(value: float, expected: float) -> None:
    assert clamp(value, 0.0, 10.0) == expected


def test_clamp_rejects_reversed_range() -> None:
    with pytest.raises(ValueError, match="above"):
        clamp(1.0, 10.0, 0.0)
