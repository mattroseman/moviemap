from dataclasses import dataclass

import utils


@dataclass
class Location:
    id: str | None
    location: str
    latitude: float | None
    longitude: float | None
    geohash: str | None
    geocode_id: str | None
    geocode_result: str | None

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

