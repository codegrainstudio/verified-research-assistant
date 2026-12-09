import json
import sqlite3

from pathlib import Path
from hashlib import sha256
from datetime import datetime, timezone
from contextlib import closing

from backend.models.schemas import ResearchPaper

from backend.models.library_schemas import SavedReference

from backend.services.paper_service import (
    normalize_doi,
    normalize_title
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

LIBRARY_DB = PROJECT_ROOT / "data" / "research_library.sqlite3"


def initialize_library(database_path=LIBRARY_DB):
    """Initialize the persistent research library."""

    database_path = Path(database_path)

    database_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with closing(sqlite3.connect(database_path)) as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS research_references (
                reference_id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                paper_json TEXT NOT NULL,
                notes TEXT NOT NULL,
                tags_json TEXT NOT NULL,
                saved_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)

        connection.commit()


def generate_reference_id(paper: ResearchPaper) -> str:
    """Generate a stable reference identifier."""

    doi = normalize_doi(paper.doi)

    # Prefer DOI for duplicate detection
    if doi:

        identity = f"DOI:{doi}"

    else:

        identity = (
            f"TITLE:{normalize_title(paper.title)}:"
            f"{paper.year}"
        )

    return sha256(
        identity.encode("utf-8")
    ).hexdigest()


def row_to_reference(row) -> SavedReference:
    """Convert a SQLite record into a structured reference."""

    return SavedReference(

        reference_id=row["reference_id"],

        paper=ResearchPaper.model_validate_json(
            row["paper_json"]
        ),

        notes=row["notes"],

        tags=json.loads(row["tags_json"]),

        saved_at=row["saved_at"],

        updated_at=row["updated_at"]

    )


def save_reference(
    paper: ResearchPaper,
    notes: str | None = None,
    tags: list[str] | None = None,
    database_path=LIBRARY_DB
) -> SavedReference:
    """Save or update a research paper in the library."""

    initialize_library(database_path)

    paper = ResearchPaper.model_validate(paper)

    reference_id = generate_reference_id(paper)

    timestamp = datetime.now(timezone.utc).isoformat()

    with closing(sqlite3.connect(database_path)) as connection:

        connection.row_factory = sqlite3.Row

        # Check whether the reference already exists
        existing = connection.execute(
            """
            SELECT * FROM research_references
            WHERE reference_id = ?
            """,
            (reference_id,)
        ).fetchone()

        # Preserve existing notes and tags unless explicitly updated
        final_notes = (
            notes
            if notes is not None
            else existing["notes"] if existing else ""
        )

        final_tags = (
            tags
            if tags is not None
            else json.loads(existing["tags_json"])
            if existing else []
        )

        # Clean and deduplicate tags
        final_tags = list(dict.fromkeys(
            tag.strip().lower()
            for tag in final_tags
            if tag.strip()
        ))

        saved_at = (
            existing["saved_at"]
            if existing
            else timestamp
        )

        # Insert or update without creating duplicate rows
        connection.execute(
            """
            INSERT INTO research_references (
                reference_id,
                title,
                paper_json,
                notes,
                tags_json,
                saved_at,
                updated_at
            )

            VALUES (?, ?, ?, ?, ?, ?, ?)

            ON CONFLICT(reference_id) DO UPDATE SET
                title = excluded.title,
                paper_json = excluded.paper_json,
                notes = excluded.notes,
                tags_json = excluded.tags_json,
                updated_at = excluded.updated_at
            """,

            (
                reference_id,
                paper.title,
                paper.model_dump_json(),
                final_notes,
                json.dumps(final_tags),
                saved_at,
                timestamp
            )
        )

        connection.commit()

        row = connection.execute(
            """
            SELECT * FROM research_references
            WHERE reference_id = ?
            """,
            (reference_id,)
        ).fetchone()

        return row_to_reference(row)


def list_references(
    query: str | None = None,
    tag: str | None = None,
    database_path=LIBRARY_DB
) -> list[SavedReference]:
    """Retrieve and filter saved research papers."""

    initialize_library(database_path)

    with closing(sqlite3.connect(database_path)) as connection:

        connection.row_factory = sqlite3.Row

        rows = connection.execute(
            """
            SELECT * FROM research_references
            ORDER BY updated_at DESC
            """
        ).fetchall()

    references = [
        row_to_reference(row)
        for row in rows
    ]

    # Search titles, abstracts, authors, DOI and notes
    if query and query.strip():

        query = query.strip().casefold()

        references = [

            item for item in references

            if query in " ".join([
                item.paper.title,
                item.paper.abstract or "",
                " ".join(item.paper.authors),
                item.paper.doi or "",
                item.notes,
                " ".join(item.tags)
            ]).casefold()

        ]

    # Filter by research tag
    if tag and tag.strip():

        references = [

            item for item in references

            if tag.strip().lower() in item.tags

        ]

    return references


def get_reference(
    reference_id: str,
    database_path=LIBRARY_DB
) -> SavedReference | None:
    """Retrieve an individual saved reference."""

    initialize_library(database_path)

    with closing(sqlite3.connect(database_path)) as connection:

        connection.row_factory = sqlite3.Row

        row = connection.execute(
            """
            SELECT * FROM research_references
            WHERE reference_id = ?
            """,
            (reference_id,)
        ).fetchone()

        return row_to_reference(row) if row else None


def delete_reference(
    reference_id: str,
    database_path=LIBRARY_DB
) -> bool:
    """Remove an explicitly selected reference."""

    initialize_library(database_path)

    with closing(sqlite3.connect(database_path)) as connection:

        cursor = connection.execute(
            """
            DELETE FROM research_references
            WHERE reference_id = ?
            """,
            (reference_id,)
        )

        connection.commit()

        return cursor.rowcount > 0