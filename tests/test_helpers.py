from src.helpers import format_greeting

def test_format_greeting():
    result = format_greeting("  alice ")
    assert result == "Hello, Alice!"