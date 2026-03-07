import pytest
import random
import string
from string_reverser import reverse_string

def test_reverse_string_empty():
    """
    Test with an empty string.
    """
    s = ""
    expected = s[::-1]  # Ground truth
    assert reverse_string(s) == expected

def test_reverse_string_single_character():
    """
    Test with a single character string.
    """
    s = "a"
    expected = s[::-1]  # Ground truth
    assert reverse_string(s) == expected

@pytest.mark.parametrize("input_string", [
    "hello",
    "Python",
    "madam",
    "racecar",
    "level",
    "A",
    "Z",
])
def test_reverse_string_basic_cases(input_string):
    """
    Test with basic strings, including palindromes.
    """
    expected = input_string[::-1]  # Ground truth
    assert reverse_string(input_string) == expected

@pytest.mark.parametrize("input_string", [
    "hello world",
    " Python is fun! ",
    "   leading and trailing spaces   ",
    "multiple  spaces   in   middle",
])
def test_reverse_string_with_spaces(input_string):
    """
    Test with strings containing spaces.
    """
    expected = input_string[::-1]  # Ground truth
    assert reverse_string(input_string) == expected

@pytest.mark.parametrize("input_string", [
    "!@#$%^&*()",
    "Hello, World!",
    "12345",
    "abc123xyz",
    "~!@#$%^&*()_+`-=[]{}\\|;:'\",./<>?",
])
def test_reverse_string_with_special_characters_and_numbers(input_string):
    """
    Test with strings containing special characters and numbers.
    """
    expected = input_string[::-1]  # Ground truth
    assert reverse_string(input_string) == expected

@pytest.mark.parametrize("input_string", [
    "你好世界",  # Chinese characters
    "résumé",    # French characters with accent
    "안녕하세요",  # Korean characters
    "こんにちは", # Japanese characters
    "🚀✨🎉",   # Emoji characters
    "Café",      # Another accented character
])
def test_reverse_string_with_unicode_characters(input_string):
    """
    Test with strings containing various Unicode characters (including emojis).
    """
    expected = input_string[::-1]  # Ground truth
    assert reverse_string(input_string) == expected

def test_reverse_string_long_random_string():
    """
    Test with a long randomly generated string to ensure robustness.
    """
    # Generate a long string with a mix of characters
    characters = string.ascii_letters + string.digits + string.punctuation + " "
    long_string = ''.join(random.choice(characters) for _ in range(1000))
    
    expected = long_string[::-1]  # Ground truth
    assert reverse_string(long_string) == expected

def test_reverse_string_very_long_random_string():
    """
    Test with an even longer randomly generated string.
    """
    characters = string.ascii_letters + string.digits + " "
    very_long_string = ''.join(random.choice(characters) for _ in range(10000))
    
    expected = very_long_string[::-1]  # Ground truth
    assert reverse_string(very_long_string) == expected

def test_reverse_string_mixed_case():
    """
    Test with a string containing mixed upper and lower case characters.
    """
    s = "PyThOn Is FuN"
    expected = s[::-1]  # Ground truth
    assert reverse_string(s) == expected

def test_reverse_string_with_newline_and_tab():
    """
    Test with strings containing newline and tab characters.
    """
    s = "line1\nline2\tline3"
    expected = s[::-1]  # Ground truth
    assert reverse_string(s) == expected