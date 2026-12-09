import time

from uuid import uuid4

from threading import Lock


# Lightweight temporary session storage
SESSION_TTL = 3600

MAX_SESSIONS = 32

_sessions = {}

_lock = Lock()


def create_review_session(
    kind: str,
    data: dict
) -> str:

    with _lock:

        now = time.monotonic()

        # Remove expired inactive sessions
        for session_id in list(_sessions):

            session = _sessions[session_id]

            if (
                not session["processing"]
                and now - session["created_at"] > SESSION_TTL
            ):

                del _sessions[session_id]

        if len(_sessions) >= MAX_SESSIONS:

            raise ValueError(
                "Review session capacity reached."
            )

        session_id = str(uuid4())

        _sessions[session_id] = {

            "kind": kind,

            "data": data,

            "created_at": now,

            "processing": False,

            "completed": False

        }

        return session_id


def begin_review(
    session_id: str,
    kind: str
) -> dict:

    with _lock:

        session = _sessions.get(session_id)

        if session is None:

            raise KeyError("Review session not found.")

        if session["kind"] != kind:

            raise ValueError("Invalid review session type.")

        if (
            session["processing"]
            or session["completed"]
        ):

            raise RuntimeError(
                "Review is processing or already completed."
            )

        if (
            time.monotonic() - session["created_at"]
            > SESSION_TTL
        ):

            raise KeyError("Review session expired.")

        session["processing"] = True

        return session["data"]


def finish_review(
    session_id: str,
    completed: bool
):

    with _lock:

        session = _sessions.get(session_id)

        if session:

            session["processing"] = False

            session["completed"] = completed