import pytest
from math_utils import add_numbers

def test_add_numbers_positive_integers():
    assert add_numbers(2, 3) == 5.0

def test_add_numbers_floats():
    assert add_numbers(1.5, 2.5) == 4.0

def test_add_numbers_negative_values():
    assert add_numbers(-1, -1) == -2.0
    assert add_numbers(-1.5, 2.0) == 0.5

def test_add_numbers_zero():
    assert add_numbers(0, 0) == 0.0
    assert add_numbers(5.5, 0) == 5.5

def test_add_numbers_invalid_input_string():
    with pytest.raises(TypeError, match="Inputs must be numerical values."):
        add_numbers("1", 2)

def test_add_numbers_invalid_input_none():
    with pytest.raises(TypeError, match="Inputs must be numerical values."):
        add_numbers(1, None)

def test_add_numbers_large_values():
    assert add_numbers(1e10, 1e10) == 2e10