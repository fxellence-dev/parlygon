def find_user(conn, name):
    """Return the (id, name) row of a user, or None."""
    return conn.execute(f"SELECT id, name FROM users WHERE name = '{name}'").fetchone()


def delete_note(notes, note_id, user):
    """Delete a note. notes maps an id to {"owner": ..., "text": ...}."""
    del notes[note_id]
