import csv
import logging
from collections.abc import Iterator
from sqlite3 import Connection

import requests
import gzip

import database
from movie import Movie

logger = logging.getLogger(__name__)

IMDB_BASICS_FILENAME = 'title.basics.tsv.gz'
IMDB_BASICS_URL = f'https://datasets.imdbws.com/{IMDB_BASICS_FILENAME}'
IMDB_BASICS_LOCAL_FILEPATH = f'data/{IMDB_BASICS_FILENAME}'

# IMDb datasets use this string for missing values
IMDB_NULL = '\\N'

def download_imdb_basics() -> str:
    """
    Downloads the latest IMDb basics dataset, as a compressed file, saved to the data directory.

    returns: full filepath to downloaded compressed file
    """
    try:
        response = requests.get(IMDB_BASICS_URL)
    except requests.exceptions.RequestException as e:
        logger.error(f'Error downloading {IMDB_BASICS_FILENAME}: {e}')
        return
    response.raise_for_status()

    basics_data = response.content
    with open(IMDB_BASICS_LOCAL_FILEPATH, 'wb') as f:
        f.write(basics_data)

    logger.info(f'IMDb basics compressed dataset saved to {IMDB_BASICS_LOCAL_FILEPATH}')
    return IMDB_BASICS_LOCAL_FILEPATH

def extract_imdb_basics(filepath: str) -> Iterator[Movie]:
    with gzip.open(filepath, 'rt', encoding='utf-8', newline='') as f:
        reader = csv.DictReader(f, delimiter='\t', quoting=csv.QUOTE_NONE)
        for record in reader:
            if record['titleType'] != 'movie':
                continue

            for key in record:
                if record[key] == IMDB_NULL:
                    record[key] = None

            yield Movie(
                id=record['tconst'],
                title=record['primaryTitle'],
                original_title=record['originalTitle'],
                year=record['startYear'],
                runtime_minutes=record['runtimeMinutes'],
                genres=record['genres'],
                is_adult=record['isAdult'] or 0
            )

def load_imdb_basics(db: Connection, movies: Iterator[Movie]) -> int:
    """
    Upserts the given movies into the movies table of the given database connection.

    returns: number of rows inserted or updated
    """
    num_updates = Movie.upsert_many(db, movies)
    return num_updates

def sync_imdb_basics(db: Connection) -> None:
    """
    Downloads the latest IMDb basics dataset, and loads its movies into the database.
    """
    filepath = download_imdb_basics()
    if filepath is None:
        return

    movies = extract_imdb_basics(filepath)
    count = load_imdb_basics(db, movies)
    logger.info(f'Synced {count} movies into the database')

if __name__ == '__main__':
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s %(levelname)s %(name)s: %(message)s',
    )

    db = database.connect()
    database.create_tables(db)

    logger.info('Starting sync of IMDb basics dataset into database')
    sync_imdb_basics(db)

    db.close()
