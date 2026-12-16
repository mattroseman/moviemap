import csv
import logging
from collections.abc import Iterator
from sqlite3 import Connection

import requests
import gzip

import database
from movie import IMDB_Entity, Movie, Rating
from location import Location
import scrape

logger = logging.getLogger(__name__)

IMDB_BASICS_FILENAME = 'title.basics.tsv.gz'
IMDB_BASICS_URL = f'https://datasets.imdbws.com/{IMDB_BASICS_FILENAME}'
IMDB_BASICS_LOCAL_FILEPATH = f'data/{IMDB_BASICS_FILENAME}'

IMDB_RATINGS_FILENAME = 'title.ratings.tsv.gz'
IMDB_RATINGS_URL = f'https://datasets.imdbws.com/{IMDB_RATINGS_FILENAME}'
IMDB_RATINGS_LOCAL_FILEPATH = f'data/{IMDB_RATINGS_FILENAME}'

def download_extract_datafile(url: str, entity_class: type[IMDB_Entity]) -> Iterator[IMDB_Entity]:
    # Download dataset compressed file, locally
    filename = url.split('/')[-1]
    local_filepath = f'data/{filename}'

    try:
        response = requests.get(url)
    except requests.exceptions.RequestException as e:
        logger.error(f'Error downloading {filename}: {e}')
        return
    response.raise_for_status()

    data = response.content
    with open(local_filepath, 'wb') as f:
        f.write(data)

    logger.info(f'IMDb dataset saved to {local_filepath}')

    # Extract and yield dataset records
    with gzip.open(local_filepath, 'rt', encoding='utf-8', newline='') as f:
        reader = csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE)
        for record in reader:
            if not entity_class.is_entity_record(record):
                continue

            entity = entity_class.from_imdb_record(record)
            yield entity

def download_extract_movies() -> Iterator[Movie]:
    return download_extract_datafile(IMDB_BASICS_URL, Movie)
def download_extract_ratings() -> Iterator[Rating]:
    return download_extract_datafile(IMDB_RATINGS_URL, Rating)

def sync_movies(db: Connection, movies: Iterator[Movie]) -> None:
    """
    Upserts the given list of Movie instances
    into the movie table of the given database connection
    """
    count = Movie.upsert_many(db, movies)
    logger.info(f'Upserted {count} movies into the database')

def sync_ratings(db: Connection, ratings: Iterator[Rating]) -> None:
    """
    Upserts the given list of Rating instances
    into the movie table of the given database connection
    """
    count = Rating.upsert_many(db, ratings)
    logger.info(f'Upserted {count} ratings into the database')

def sync_locations(db: Connection) -> None:
    """
    For movies that meet some threshold criteria, scrape the shooting-location info from IMDb, and update the database.

    Obscure movies, or movies which have recently had their locations checked will be skipped.
    """
    movies = Movie.get_movies_that_need_location_update(db)
    locations = scrape.scrape_locations(movies)

    for location in locations:
        location.upsert(db)

def sync_imdb_data(db: Connection) -> None:
    """
    Downloads the latest IMDb datasets, and updates or inserts the records in the database
    """
    logger.info('Downloading latest movie dataset from IMDb')
    movies = download_extract_movies()
    sync_movies(db, movies)

    logger.info('Downloading latest rating dataset from IMDb')
    ratings = download_extract_ratings()
    sync_ratings(db, ratings)

    logger.info('Scraping location data')
    sync_locations(db)


if __name__ == '__main__':
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s %(levelname)s %(name)s: %(message)s',
    )

    db = database.connect()
    database.create_tables(db)

    sync_imdb_data(db)

    db.close()
