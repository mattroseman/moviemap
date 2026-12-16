from collections.abc import Iterable
from dataclasses import dataclass
from sqlite3 import Connection, Row
from abc import ABC, abstractmethod
from typing import Self


# IMDb datasets use this string for missing values
IMDB_NULL = '\\N'

# if a movies receives less than this number of votes, it'll be
# considered obscure and possibly excluded
OBSCURE_NUM_VOTES_THRESHOLD = 1000
# limit to how many movies will have their locations rescraped
RESCRAPE_LIMIT = 1000
RESCRAPE_DELAY_DAYS = 360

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

    def upsert(self, db: Connection) -> None:
        """upserts self to the movie table"""
        with db:
            db.execute(UPSERT_MOVIE_SQL, self.to_dict())

    @classmethod
    def upsert_many(cls, db: Connection, movies: Iterable[Self]) -> int:
        """
        Upserts the given list of Movies to the movie table

        returns: number of rows inserted or updated
        """
        with db:  # commits on success, rolls back on error
            cursor = db.executemany(UPSERT_MOVIE_SQL, (movie.to_dict() for movie in movies))

        return cursor.rowcount

    @classmethod
    def is_entity_record(cls, record: dict) -> bool:
        return record.get('titleType') == 'movie'

    @classmethod
    def from_row(cls, row: Row) -> Self:
        """create instance from a movie table row"""
        rating = None
        if row['rating_votes'] is not None:
            rating = Rating(
                movie_id=row['id'],
                average_rating=row['rating_avg'],
                num_votes=row['rating_votes']
            )

        return cls(
            id=row['id'],
            title=row['title'],
            original_title=row['original_title'],
            year=row['year'],
            runtime_minutes=row['runtime_minutes'],
            genres=row['genres'],
            is_adult=bool(row['is_adult']),
            rating=rating
        )

    def get_movies_that_need_location_update(db: Connection) -> Iterable[Self]:
        """
        Queries the database for movies that meet the criteria for location scraping.

        rules:
        1. no obscure movies will be included
        2. all movies with no previous location scrape
        3. the first 1000 movies which haven't been scraped in a year
        """
        with db:
            cursor = db.execute(
                """
                WITH relevant_movies AS (
                    SELECT * FROM movie
                    WHERE rating_votes > :num_votes:
                )

                SELECT * FROM relevant_movies
                WHERE last_location_scrape IS NULL

                UNION

                SELECT * FROM relevant_movies
                WHERE last_location_scrape < DATE('now', '-:rescrape_delay_days: days')
                LIMIT :rescrape_limit:
                """,
                {
                    'num_votes': OBSCURE_NUM_VOTES_THRESHOLD,
                    'rescrape_limit': RESCRAPE_LIMIT,
                    'rescrape_delay_days': RESCRAPE_DELAY_DAYS
                }
            )

        for row in cursor:
            movie = Movie.from_row(row)
            yield movie