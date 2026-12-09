from collections import deque
from threading import Lock
from datetime import datetime, timezone


# Keep a bounded recent request history
MAX_REQUEST_HISTORY = 500

_request_history = deque(
    maxlen=MAX_REQUEST_HISTORY
)

_metrics_lock = Lock()

_total_requests = 0

_failed_requests = 0


def record_request(
    method: str,
    endpoint: str,
    status_code: int,
    duration: float
):

    """Record API performance without storing private content."""

    global _total_requests
    global _failed_requests

    record = {

        "method": method,

        "endpoint": endpoint,

        "status_code": status_code,

        "duration_seconds": round(duration, 4),

        "timestamp": datetime.now(
            timezone.utc
        ).isoformat()

    }

    with _metrics_lock:

        _total_requests += 1

        if status_code >= 400:

            _failed_requests += 1

        _request_history.append(record)


def get_performance_metrics() -> dict:

    """Calculate API performance statistics."""

    with _metrics_lock:

        history = list(_request_history)

        total = _total_requests

        failed = _failed_requests

    durations = [

        item["duration_seconds"]

        for item in history

    ]

    average = (

        sum(durations) / len(durations)

        if durations

        else 0

    )

    success_rate = (

        ((total - failed) / total) * 100

        if total

        else 0

    )

    return {

        "total_requests": total,

        "successful_requests": total - failed,

        "failed_requests": failed,

        "success_rate": round(success_rate, 2),

        "average_response_time": round(average, 4),

        "maximum_response_time": (
            max(durations) if durations else 0
        ),

        "history_size": len(history),

        "recent_requests": list(
            reversed(history[-20:])
        )

    }


def reset_performance_metrics():

    """Reset metrics for isolated testing."""

    global _total_requests
    global _failed_requests

    with _metrics_lock:

        _request_history.clear()

        _total_requests = 0

        _failed_requests = 0