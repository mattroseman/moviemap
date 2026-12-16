import logging
import sqlite3
from sqlite3 import Connection

DB_FILEPATH = "data/moviemap.db"

SCHEMA = ""
with open("schema.sql", "r") as f:
    SCHEMA = f.read()

logger = logging.getLogger(__name__)


def create_tables(conn: Connection) -> None:
    """
    Creates any database tables that don't already exist.
    """
    conn.executescript(SCHEMA)

def connect() -> Connection:
    conn = None

    try:
        conn = sqlite3.connect(DB_FILEPATH)
        logger.info(f"Connected to database: {DB_FILEPATH}")
    except sqlite3.Error as e:
        logger.error(e)

    return conn

