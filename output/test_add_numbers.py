from add_numbers import add_numbers


def test_add_two_integers():
    """Test adding two positive integers."""
    assert add_numbers(5, 3) == 8


def test_add_two_floats():
    """Test adding two positive floats."""
    assert add_numbers(5.5, 3.2) == 8.7


def test_add_integer_and_float():
    """Test adding an integer and a float."""
    assert add_numbers(10, 2.5) == 12.5


def test_add_float_and_integer():
    """Test adding a float and an integer."""
    assert add_numbers(2.5, 10) == 12.5


def test_add_negative_integers():
    """Test adding two negative integers."""
    assert add_numbers(-7, -4) == -11


def test_add_negative_floats():
    """Test adding two negative floats."""
    assert add_numbers(-7.5, -4.2) == -11.7


def test_add_positive_and_negative_integer():
    """Test adding a positive and a negative integer."""
    assert add_numbers(-7, 4) == -3


def test_add_positive_and_negative_float():
    """Test adding a positive and a negative float."""
    assert add_numbers(-7.5, 4.2) == -3.3


def test_add_zero_to_integer():
    """Test adding zero to an integer."""
    assert add_numbers(0, 5) == 5
    assert add_numbers(5, 0) == 5


def test_add_zero_to_float():
    """Test adding zero to a float."""
    assert add_numbers(0.0, 5.5) == 5.5
    assert add_numbers(5.5, 0.0) == 5.5


def test_add_large_numbers():
    """Test adding large numbers."""
    assert add_numbers(1000000, 2000000) == 3000000
    assert add_numbers(123456789.123, 987654321.987) == 1111111111.11


def test_add_mixed_zero_and_non_zero():
    """Test adding zero with other numbers, including mixed types."""
    assert add_numbers(0, 0) == 0
    assert add_numbers(0.0, 0) == 0.0
    assert add_numbers(0, 0.0) == 0.0
    assert add_numbers(0.0, 0.0) == 0.0


def test_add_result_type_integer():
    """Test that the return type is int when both inputs are int."""
    result = add_numbers(5, 3)
    assert result == 8
    assert isinstance(result, int)


def test_add_result_type_float_from_float_inputs():
    """Test that the return type is float when inputs are floats."""
    result = add_numbers(5.0, 3.0)
    assert result == 8.0
    assert isinstance(result, float)


def test_add_result_type_float_from_mixed_inputs():
    """Test that the return type is float when inputs are mixed int/float."""
    result = add_numbers(5, 3.0)
    assert result == 8.0
    assert isinstance(result, float)

    result = add_numbers(5.0, 3)
    assert result == 8.0
    assert isinstance(result, float)