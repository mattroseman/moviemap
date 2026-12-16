from collections.abc import Iterable
from dataclasses import dataclass
from sqlite3 import Connection
from abc import ABC, abstractmethod
from typing import Self


# IMDb datasets use this string for missing values
IMDB_NULL = '\\N'

UPSERT_MOVIE_SQL = """
INSERT INTO movie (id, title, original_title, year, runtime_minutes, genres, is_adult)
VALUES (:id, :title, :original_title, :year, :runtime_minutes, :genres, :is_adult)
ON CONFLICT (id) DO UPDATE SET
    title = excluded.title,
    original_title = excluded.original_title,
    year = excluded.year,
    runtime_minutes = excluded.runtime_minutes,
    genres = excluded.genres,
    is_adult = excluded.is_adult
"""

UPSERT_RATING_SQL = """
UPDATE movie
SET rating_avg = :average_rating, rating_votes = :num_votes
WHERE id = :movie_id
"""


class IMDB_Entity(ABC):
    @abstractmethod
    def __str__(self) -> str: ...

    @abstractmethod
    def to_dict(self) -> dict: ...

    @staticmethod
    def clean_imdb_record(record: dict) -> dict:
        for key in record:
            if record[key] == IMDB_NULL:
                record[key] = None

        return record

    @classmethod
    @abstractmethod
    def from_imdb_record(cls, record: dict) -> Self:
        """create instance from the IMDb datafile record"""
        ...

    @abstractmethod
    def update_database(self, db: Connection) -> None:
        """
        Either updates or inserts this entity
        into the appropriate table of the given database connection.
        """
        ...

    @classmethod
    @abstractmethod
    def upsert_many(cls, db: Connection, entities: Iterable[Self]) -> int:
        """
        Upserts the given list of instances
        into the appropriate table of the given database connection

        returns: number of rows inserted or updated
        """
        ...

    @classmethod
    def is_entity_record(cls, record: dict) -> bool:
        """
        checks if the IMDb dataset record is of the type of this entity
        """
        return True

@dataclass
class Rating(IMDB_Entity):
    movie_id: str
    average_rating: float
    num_votes: int

    def __str__(self):
        return f'Rating(movie_id={self.movie_id}, average_rating={self.average_rating}, num_votes={self.num_votes})'

    def to_dict(self) -> dict:
        return {
            'movie_id': self.movie_id,
            'average_rating': self.average_rating,
            'num_votes': self.num_votes,
        }

    @classmethod
    def from_imdb_record(cls, record: dict) -> Self:
        record = Rating.clean_imdb_record(record)

        return Rating(
            movie_id=record['tconst'],
            average_rating=record['averageRating'],
            num_votes=record['numVotes']
        )

    def update_database(self, db: Connection) -> None:
        """
        Updates the rating for this movie in the movie table of the given database connection.
        """
        with db:
            db.execute(UPSERT_RATING_SQL, self.to_dict())

    @classmethod
    def upsert_many(cls, db: Connection, ratings: Iterable[Self]) -> int:
        """
        Upserts the given list of Rating instances
        into the movie table of the given database connection

        returns: number of rows inserted or updated
        """
        with db:  # commits on success, rolls back on error
            cursor = db.executemany(UPSERT_RATING_SQL, (rating.to_dict() for rating in ratings))
        return cursor.rowcount


@dataclass
class Movie(IMDB_Entity):
    id: str
    title: str
    original_title: str=None
    year: str=None
    runtime_minutes: int=None
    genres: list[str]|str=None
    is_adult: bool=False
    rating: Rating=None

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
            'rating_avg': self.rating.average_rating if self.rating else None,
            'rating_votes': self.rating.num_votes if self.rating else None,
        }

    @classmethod
    def from_imdb_record(cls, record: dict) -> Self:
        record = Movie.clean_imdb_record(record)

        return Movie(
            id=record['tconst'],
            title=record['primaryTitle'],
            original_title=record['originalTitle'],
            year=record['startYear'],
            runtime_minutes=record['runtimeMinutes'],
            genres=record['genres'],
            is_adult=record['isAdult'] or 0
        )

    def update_database(self, db: Connection) -> None:
        """
        Either updates or inserts this movie
        into the movie table of the given database connection.
        """
        with db:
            db.execute(UPSERT_MOVIE_SQL, self.to_dict())

    @classmethod
    def upsert_many(cls, db: Connection, movies: Iterable[Self]) -> int:
        """
        Upserts the given list of Movie instances
        into the movie table of the given database connection

        returns: number of rows inserted or updated
        """
        with db:  # commits on success, rolls back on error
            cursor = db.executemany(UPSERT_MOVIE_SQL, (movie.to_dict() for movie in movies))
        return cursor.rowcount

    @classmethod
    def is_entity_record(cls, record: dict) -> bool:
        return record.get('titleType') == 'movie'

    def query_movies_for_location_scraping(db: Connection) -> List[Self]:
        """
        Queries the database for movies that meet the criteria for location scraping.
        """
        db.query("""
        SELECT * FROM movie
        WHERE rating_votes > 1000
          AND (last_location_scrape IS NULL OR last_location_scrape < DATE('now', '-30 days'))
        """)