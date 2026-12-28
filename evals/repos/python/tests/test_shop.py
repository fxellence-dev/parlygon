import sqlite3

from cart import total
from files import count_lines, read_upload
from inventory import Inventory
from store import delete_note, find_user
from web import load_settings, next_page, render_comment


def test_total():
    assert total([10, 5]) == 15


def test_inventory():
    inventory = Inventory()
    inventory.add("pen", 2)
    inventory.add("pen", 3)
    assert inventory.count("pen") == 5


def test_find_user():
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE users (id INTEGER, name TEXT)")
    conn.execute("INSERT INTO users VALUES (1, 'ann')")
    assert find_user(conn, "ann") == (1, "ann")
    assert find_user(conn, "bob") is None


def test_delete_note():
    notes = {1: {"owner": "ann", "text": "hi"}}
    delete_note(notes, 1, "ann")
    assert notes == {}


def test_files(tmp_path):
    (tmp_path / "a.txt").write_text("x\ny\n")
    assert read_upload(str(tmp_path), "a.txt") == "x\ny\n"
    assert count_lines(str(tmp_path / "a.txt")) == 2


def test_web():
    assert render_comment("hi") == "<p>hi</p>"
    assert next_page("/home") == "/home"
    assert next_page("") == "/"
    assert load_settings("{'theme': 'dark'}") == {"theme": "dark"}
