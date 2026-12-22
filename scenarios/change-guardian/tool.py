import sqlite3


def rehearse(width, capacity):
    # Exercise an actual bounded write in an isolated in-memory database.
    with sqlite3.connect(":memory:") as test:
        test.execute(
            f"CREATE TABLE receiver(id TEXT CHECK(length(id) <= {int(capacity)}))"
        )
        try:
            test.execute("INSERT INTO receiver VALUES (?)", ("A" * width,))
        except sqlite3.IntegrityError:
            return False
    return True


def ready(width, capacity):
    return width <= capacity


reason = "Identifier exceeds receiver capacity."
success = "Sandbox write verified."
