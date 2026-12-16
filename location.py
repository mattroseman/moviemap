from dataclasses import dataclass
from sqlite3 import Connection
from collections.abc import Iterable
from typing import Self

import utils

UPSERT_LOCATION_SQL = """
INSERT INTO location (id, location, latitude, longitude, geohash, geocode_id, geocode_result)
VALUES (:id, :location, :latitude, :longitude, :geohash, :geocode_id, :geocode_result)
ON CONFLICT (id) DO UPDATE SET
    -- don't override these columns to null
    latitude = COALESCE(excluded.latitude, location.latitude),
    longitude = COALESCE(excluded.longitude, location.longitude),
    geohash = COALESCE(excluded.geohash, location.geohash),
    geocode_id = COALESCE(excluded.geocode_id, location.geocode_id),
    geocode_result = COALESCE(excluded.geocode_result, location.geocode_result)
"""

UPSERT_MOVIE_LOCATION_MAP_SQL = """
INSERT INTO movie_location_map (movie_id, location_id, description)
VALUES (:movie_id, :location_id, :description)
ON CONFLICT (movie_id, location_id) DO UPDATE SET
    description = excluded.description
"""


@dataclass
class Location:
    id: str | None
    location: str
    latitude: float | None
    longitude: float | None
    geohash: str | None
    geocode_id: str | None
    geocode_result: str | None
    movie_id: str | None = None
    description: str | None = None  # scene notes, for this location in the movie

    def __post_init__(self):
        if self.id is None:
            # SHA-256 hex digest of the location string
            self.id = utils.hash_id([self.location])

    def __str__(self) -> str:
        return f'Location(id={self.id}, location="{self.location}", geohash="{self.geohash}")'

    def to_dict(self) -> dict:
        return {
            'id': self.id,
            'location': self.location,
            'latitude': self.latitude,
            'longitude': self.longitude,
            'geohash': self.geohash,
            'geocode_id': self.geocode_id,
            'geocode_result': self.geocode_result
        }

    def upsert(self, db: Connection) -> None:
        """upserts this location and its mapping to its movie"""
        with db:
            db.execute(UPSERT_LOCATION_SQL, self.to_dict())
            if self.movie_id is not None:
                db.execute(
                    UPSERT_MOVIE_LOCATION_MAP_SQL,
                    {'movie_id': self.movie_id, 'location_id': self.id, 'description': self.description}
                )

    @classmethod
    def upsert_many(cls, db: Connection, locations: Iterable[Self]) -> int:
        """
        upserts the given locations, and the movie mappings of those with a movie_id, in one transaction

        returns: number of location rows inserted or updated
        """
        locations = list(locations)

        with db:
            cursor = db.executemany(UPSERT_LOCATION_SQL, (location.to_dict() for location in locations))
            db.executemany(
                UPSERT_MOVIE_LOCATION_MAP_SQL,
                (
                    {'movie_id': location.movie_id, 'location_id': location.id, 'description': location.description}
                    for location in locations
                    if location.movie_id is not None
                )
            )
        return cursor.rowcount