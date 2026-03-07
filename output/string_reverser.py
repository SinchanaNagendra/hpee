def reverse_string(s: str) -> str:
    """
    Reverses a given string.

    This function takes a string as input and returns a new string
    with the characters in reverse order.

    Args:
        s: The input string to be reversed.

    Returns:
        A new string with the characters of 's' in reverse order.

    Examples:
        >>> reverse_string("hello")
        "olleh"
        >>> reverse_string("Python")
        "nohtyP"
        >>> reverse_string("")
        ""
        >>> reverse_string("a")
        "a"
    """
    return s[::-1]

if __name__ == "__main__":
    # Example Usage:
    original_str1 = "hello world"
    reversed_str1 = reverse_string(original_str1)
    print(f"Original: '{original_str1}'")
    print(f"Reversed: '{reversed_str1}'")
    print("-" * 20)

    original_str2 = "Python is fun!"
    reversed_str2 = reverse_string(original_str2)
    print(f"Original: '{original_str2}'")
    print(f"Reversed: '{reversed_str2}'")
    print("-" * 20)

    original_str3 = ""
    reversed_str3 = reverse_string(original_str3)
    print(f"Original: '{original_str3}'")
    print(f"Reversed: '{reversed_str3}'")
    print("-" * 20)

    original_str4 = "madam"
    reversed_str4 = reverse_string(original_str4)
    print(f"Original: '{original_str4}'")
    print(f"Reversed: '{reversed_str4}'")
    print("-" * 20)