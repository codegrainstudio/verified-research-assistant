
import json
import time
import sqlite3
import hashlib

from pathlib import Path
from contextlib import closing

from backend.models.schemas import Evidence


# Locate the main project directory
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Store the cache database locally
CACHE_DB_PATH = PROJECT_ROOT / "data" / "web_cache.db"

# Cache validity: 24 hours
CACHE_TTL = 24 * 60 * 60


def initialize_cache():
    """
    Create the SQLite cache database and table.
    """

    CACHE_DB_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with closing(sqlite3.connect(CACHE_DB_PATH)) as connection:

        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS web_cache (
                cache_key TEXT PRIMARY KEY,
                response TEXT NOT NULL,
                created_at REAL NOT NULL
            )
            """
        )

        connection.commit()


def generate_cache_key(
    query: str,
    limit: int,
    trusted_domains: list[str] | None
) -> str:
    """
    Generate a unique key for a search configuration.
    """

    # Normalize the search configuration
    configuration = {
        "query": " ".join(query.strip().split()),
        "limit": limit,
        "domains": sorted(
            set(
                domain.strip().lower()
                for domain in (trusted_domains or [])
            )
        )
    }

    serialized = json.dumps(
        configuration,
        sort_keys=True
    )

    # Generate a consistent SHA-256 hash
    return hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()


def get_cached_result(cache_key: str) -> dict | None:
    """
    Retrieve a cached result if it has not expired.
    """

    initialize_cache()

    with closing(sqlite3.connect(CACHE_DB_PATH)) as connection:

        row = connection.execute(
            """
            SELECT response, created_at
            FROM web_cache
            WHERE cache_key = ?
            """,
            (cache_key,)
        ).fetchone()

        # No cached result available
        if row is None:
            return None

        response, created_at = row

        # Remove expired cache records
        if time.time() - created_at >= CACHE_TTL:

            connection.execute(
                """
                DELETE FROM web_cache
                WHERE cache_key = ?
                """,
                (cache_key,)
            )

            connection.commit()

            return None

        # Convert stored JSON into a dictionary
        result = json.loads(response)

        # Reconstruct Pydantic evidence objects
        result["evidence"] = [
            Evidence.model_validate(item)
            for item in result["evidence"]
        ]

        result["cache_hit"] = True

        return result


def save_cached_result(
    cache_key: str,
    result: dict
):
    """
    Save successful search results to SQLite.
    """

    # Do not cache failed or empty searches
    if result.get("status") != "success":
        return

    if not result.get("evidence"):
        return

    initialize_cache()

    # Convert Evidence objects into JSON-compatible data
    serializable = result.copy()

    serializable["evidence"] = [
        item.model_dump(mode="json")
        for item in result["evidence"]
    ]

    response = json.dumps(serializable)

    with closing(sqlite3.connect(CACHE_DB_PATH)) as connection:

        connection.execute(
            """
            INSERT OR REPLACE INTO web_cache
            (cache_key, response, created_at)
            VALUES (?, ?, ?)
            """,
            (
                cache_key,
                response,
                time.time()
            )
        )

        connection.commit()
