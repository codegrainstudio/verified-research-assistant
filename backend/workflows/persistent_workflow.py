from pathlib import Path
from contextlib import asynccontextmanager

import aiosqlite

from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

from backend.workflows.checkpoint_service import (
    create_checkpoint_serializer
)

from backend.workflows.research_workflow import (
    build_research_workflow
)


# Permanent checkpoint database location
PROJECT_ROOT = Path(__file__).resolve().parents[2]

CHECKPOINT_DB = (
    PROJECT_ROOT / "data" / "checkpoints.sqlite3"
)


@asynccontextmanager
async def open_persistent_workflow(
    database_path: str | Path = CHECKPOINT_DB
):
    """
    Open a persistent LangGraph workflow using SQLite.
    Automatically close the database connection after use.
    """

    database_path = Path(database_path)

    # Create database directory if missing
    database_path.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    async with aiosqlite.connect(
        str(database_path)
    ) as connection:

        # Allow concurrent database reads
        await connection.execute(
            "PRAGMA journal_mode=WAL"
        )

        # Wait briefly if database is busy
        await connection.execute(
            "PRAGMA busy_timeout=5000"
        )

        # Create secure persistent checkpointer
        checkpointer = AsyncSqliteSaver(
            connection,
            serde=create_checkpoint_serializer()
        )

        # Compile workflow using SQLite checkpoint storage
        workflow = build_research_workflow(
            checkpointer=checkpointer
        )

        yield workflow