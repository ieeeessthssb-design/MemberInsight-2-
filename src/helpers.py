def format_greeting(name: str) -> str:
    """Returns a sanitized greeting string."""
    clean_name = name.strip().title()
    return f"Hello, {clean_name}!!"