import sqlite3
from contextlib import contextmanager

from .settings import DATA, ROOT


@contextmanager
def database():
    connection = sqlite3.connect(DATA / "dispatch.db")
    connection.row_factory = sqlite3.Row
    try:
        with connection:
            yield connection
    finally:
        connection.close()


def setup():
    with database() as connection:
        connection.executescript((ROOT / "data/seed.sql").read_text())


def rows(sql, *params):
    with database() as connection:
        result = connection.execute(sql, params)
        return [dict(row) for row in result]


def shipment(key):
    found = rows("SELECT * FROM shipments WHERE id=?", key)
    if not found:
        raise ValueError("Unknown shipment")
    return found[0]

