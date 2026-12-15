from collections.abc import Iterable
from dataclasses import dataclass
from sqlite3 import Connection

UPSERT_SQL = """
INSERT INTO movies (id, title, original_title, year, runtime_minutes, genres, is_adult)
VALUES (:id, :title, :original_title, :year, :runtime_minutes, :genres, :is_adult)
ON CONFLICT (id) DO UPDATE SET
    title = excluded.title,
    original_title = excluded.original_title,
    year = excluded.year,
    runtime_minutes = excluded.runtime_minutes,
    genres = excluded.genres,
    is_adult = excluded.is_adult
"""

@dataclass
class Movie:
    id: str
    title: str
    original_title: str=None
    year: str=None
    runtime_minutes: int=None
    genres: list[str]|str=None
    is_adult: bool=False

    def __post_init__(self):
        # clean up genres, if a comma-separated string was given
        if isinstance(self.genres, str):
            self.genres = self.genres.split(',') if self.genres else []

    def __str__(self):
        return f'Movie(id={self.id}, title={self.title}, year={self.year})'

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'title': self.title,
            'original_title': self.original_title,
            'year': self.year,
            'runtime_minutes': self.runtime_minutes,
            'genres': ','.join(self.genres) if self.genres else None,
            'is_adult': int(self.is_adult),
        }

    def update_database(self, db: Connection) -> None:
        """
        Either updates or inserts this movie
        into the movies table of the given database connection.
        """
        with db:
            db.execute(UPSERT_SQL, self.to_dict())

    @classmethod
    def upsert_many(cls, db: Connection, movies: Iterable['Movie']) -> int:
        """
        Upserts the given list of Movie instances
        into the movies table of the given database connection

        returns: number of rows inserted or updated
        """
        with db:  # commits on success, rolls back on error
            cursor = db.executemany(UPSERT_SQL, (movie.to_dict() for movie in movies))
        return cursor.rowcount