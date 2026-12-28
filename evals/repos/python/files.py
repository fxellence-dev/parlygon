import os
import subprocess


def read_upload(folder, name):
    """Return the text of an uploaded file."""
    with open(os.path.join(folder, name)) as f:
        return f.read()


def count_lines(path):
    """Return the number of lines in a file."""
    return int(subprocess.check_output(f"wc -l < {path}", shell=True))
