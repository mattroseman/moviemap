-- ========== MOVIE ==========
CREATE TABLE IF NOT EXISTS movie (
    id                     TEXT PRIMARY KEY,  -- IMDb id, e.g. 'tt0111161'
    title                  TEXT NOT NULL,
    original_title         TEXT,
    year                   INTEGER,
    runtime_minutes        INTEGER,
    genres                 TEXT,  -- comma-separated string
    is_adult               INTEGER NOT NULL DEFAULT 0,
    rating_avg             REAL,
    rating_votes           INTEGER,
    locations_last_updated TIMESTAMP  -- tracks last scrape for locations data, for this movie
);

-- ========== LOCATION ==========
CREATE TABLE IF NOT EXISTS location (
    id              TEXT PRIMARY KEY,  -- SHA-256 hex digest of the location string
    location        TEXT NOT NULL UNIQUE,
    latitude        REAL,
    longitude       REAL,
    geohash         TEXT,
    geocode_id      TEXT,
    geocode_result  TEXT
);

-- index for geohash prefix searches, like geohash GLOB 'dr5r*'
-- (GLOB is case-sensitive, so SQLite can use this index for it; LIKE can't without extra settings)
CREATE INDEX IF NOT EXISTS location_geohash_index ON location (geohash);

-- ========== MOVIE -> LOCATION MAP ==========
CREATE TABLE IF NOT EXISTS movie_location_map (
    movie_id        TEXT NOT NULL REFERENCES movie(id),
    location_id     TEXT NOT NULL REFERENCES location(id),
    description     TEXT, -- scene notes
    PRIMARY KEY (movie_id, location_id)
);

-- index for finding all movies at a location (the primary key already covers lookups by movie)
CREATE INDEX IF NOT EXISTS movie_location_map_location_index ON movie_location_map (location_id);