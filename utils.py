import hashlib
import json
from collections.abc import Iterable

def hash_id(values: Iterable[str | int] | str | int) -> str:
    """generates a unique hash ID, off a given set of hashable values"""
    # if single value, convert to iterable
    if isinstance(values, (str, int)):
        values = [values]

    # serialize to delineate values, and avoid collisions
    serialized = json.dumps(list(values))
    return hashlib.sha256(serialized.encode('utf-8')).hexdigest()
