import logging
import sqlite3
from collections.abc import Iterable, Mapping, Sequence

DB_FILEPATH = 'data/moviemap.db'

with open('schema.sql', 'r') as f:
    SCHEMA = f.read()

logger = logging.getLogger(__name__)

type Params = Mapping | Sequence


class Database:
    def __init__(self, filepath: str = DB_FILEPATH):
        self.filepath = filepath
        self.conn = sqlite3.connect(filepath)
        logger.info(f'Connected to database: {filepath}')

    def close(self) -> None:
        self.conn.close()

    def create_tables(self) -> None:
        """creates any database tables that don't already exist"""
        self.conn.executescript(SCHEMA)

    def query(self, sql: str, params: Params = ()) -> list[dict]:
        """
        executes the given sql, with the given params

        params: tuple of parameter values to insert into the given query
            or dictionary of keyworded parameter values
        return: [{"column_1": value, "column_2": value, ...}, ...]
            for each result row, empty if there are none
        """
        with self.conn:
            cursor = self.conn.execute(sql, params)
            if cursor.description is None:
                return []

            # convert each row to dicts
            columns = [column[0] for column in cursor.description]
            return [dict(zip(columns, row)) for row in cursor]

    def query_batch(self, sql: str, params: Iterable[Params]) -> int:
        """
        runs the single statement once for each param given

        return: number of rows affected
        """
        with self.conn:
            return self.conn.executemany(sql, params).rowcount


db = Database()
