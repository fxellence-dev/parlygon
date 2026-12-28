def render_comment(text):
    return f"<p>{text}</p>"


def next_page(url):
    """Where to send a user after login."""
    return url or "/"


def load_settings(text):
    """Read settings saved as a Python dict literal, for example {'theme': 'dark'}."""
    return eval(text)
