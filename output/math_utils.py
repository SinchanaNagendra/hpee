def add_numbers(a: float, b: float) -> float:
    """
    Calculates the sum of two numerical values.

    Args:
        a: The first number to add.
        b: The second number to add.

    Returns:
        The arithmetic sum of the two input numbers.

    Raises:
        TypeError: If inputs are not int or float.
    """
    if not isinstance(a, (int, float)) or not isinstance(b, (int, float)):
        raise TypeError("Inputs must be numerical values.")

    return float(a + b)