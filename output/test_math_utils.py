from math_utils import add_numbers

def test_add_numbers_positive():
    assert add_numbers(5.5, 4.5) == 10.0

def test_add_numbers_negative():
    assert add_numbers(-1.0, -2.0) == -3.0

def test_add_numbers_zero():
    assert add_numbers(0.0, 0.0) == 0.0

def test_add_numbers_mixed():
    assert add_numbers(-1.5, 2.5) == 1.0

def test_add_numbers_large_floats():
    assert add_numbers(1e10, 2e10) == 3e10