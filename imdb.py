import logging

import requests
import gzip

logger = logging.getLogger(__name__)

IMDB_BASICS_FILENAME = 'title.basics.tsv.gz'
IMDB_BASICS_URL = f'https://datasets.imdbws.com/{IMDB_BASICS_FILENAME}'
IMDB_BASICS_LOCAL_FILEPATH = f'data/{IMDB_BASICS_FILENAME}'

def download_imdb_basics() -> str:
    """
    Downloads the latest IMDb basics dataset, as a compressed file, saved to the data directory.

    returns: full filepath to downloaded compressed file
    """
    try:
        response = requests.get(IMDB_BASICS_URL)
    except requests.exceptions.RequestException as e:
        logger.error('Error downloading %s: %s', IMDB_BASICS_FILENAME, e)
        return
    response.raise_for_status()

    basics_data = response.content
    with open(IMDB_BASICS_LOCAL_FILEPATH, 'wb') as f:
        f.write(basics_data)

    logger.info(f'IMDb basics compressed dataset saved to {IMDB_BASICS_LOCAL_FILEPATH}')
    return IMDB_BASICS_LOCAL_FILEPATH

def extract_imdb_basics(filepath: str) -> dict:
    """
    Extracts the IMDb basics compressed dataset, at the given filepath, and returns the data as a dictionary.
    """

def get_imdb_basics():
    filepath = download_imdb_basics()
    imdb_basics = extract_imdb_basics(filepath)

if __name__ == '__main__':
    logging.basicConfig(
        level=logging.DEBUG,
        format='%(asctime)s %(levelname)s %(name)s: %(message)s',
    )
    imdb_basics_filepath = download_imdb_basics()
    extract_imdb_basics(imdb_basics_filepath)
