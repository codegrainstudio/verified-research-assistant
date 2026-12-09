import time
import random
import requests


# Temporary server errors eligible for retry
RETRYABLE_STATUS_CODES = {502, 503, 504}


def retrying_get(
    url: str,
    *,
    timeout: tuple[int, int] = (5, 20),
    **kwargs
) -> requests.Response:
    """
    Execute an HTTP GET request with a bounded retry.

    Preserve API rate limits and avoid unnecessary retries.
    """

    max_retries = 1

    for attempt in range(max_retries + 1):

        try:

            response = requests.get(
                url,
                timeout=timeout,
                **kwargs
            )

            # Do not automatically retry rate-limited requests
            if response.status_code == 429:
                return response

            # Respect server-requested waiting periods
            if response.headers.get("Retry-After"):
                return response

            # Retry only temporary server failures
            if (
                response.status_code in RETRYABLE_STATUS_CODES
                and attempt < max_retries
            ):
                response.close()

                delay = (2 ** attempt) + random.uniform(0, 0.5)
                time.sleep(delay)

                continue

            return response

        except requests.exceptions.SSLError:

            # Never bypass certificate verification
            raise

        except requests.exceptions.ReadTimeout:

            # Avoid repeating an already slow request
            raise

        except requests.exceptions.ConnectionError:

            if attempt >= max_retries:
                raise

            delay = (2 ** attempt) + random.uniform(0, 0.5)
            time.sleep(delay)

    raise RuntimeError("Request failed after retry.")