from typing import Union


def add_numbers(num1: Union[int, float], num2: Union[int, float]) -> Union[int, float]:
    """Adds two numbers together.

    This function takes two numerical inputs (integers or floats) and returns their sum.
    The return type will be `int` if both inputs are `int`, otherwise it will be `float`.

    Args:
        num1: The first number to add. Can be an int or a float.
        num2: The second number to add. Can be an int or a float.

    Returns:
        The sum of num1 and num2. The type will be int if both inputs are int,
        otherwise it will be float.

    Examples:
        >>> add_numbers(5, 3)
        8
        >>> add_numbers(5.5, 3.2)
        8.7
        >>> add_numbers(10, 2.5)
        12.5
        >>> add_numbers(-7, 4)
        -3
    """
    return num1 + num2