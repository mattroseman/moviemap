import logging
import sqlite3
from sqlite3 import Connection

DB_FILEPATH = "data/moviemap.db"

logger = logging.getLogger(__name__)

SCHEMA = """
CREATE TABLE IF NOT EXISTS movies (
    id              TEXT PRIMARY KEY,  -- IMDb title ID, e.g. 'tt0111161'
    title           TEXT NOT NULL,
    original_title  TEXT,
    year            INTEGER,
    runtime_minutes INTEGER,
    genres          TEXT,              -- comma-separated, as in the IMDb dataset
    is_adult        INTEGER NOT NULL DEFAULT 0,
    rating_avg      REAL,
    rating_votes    INTEGER
);
"""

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

