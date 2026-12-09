import time

from threading import Lock
from concurrent.futures import ThreadPoolExecutor
from collections import OrderedDict

from backend.models.schemas import Evidence

from backend.models.integrity_schemas import (
    PublicationIntegrityResult
)

from backend.services.paper_service import normalize_doi

from backend.services.publication_integrity_service import (
    check_publication_integrity
)


# Cache publication integrity checks for one hour
CACHE_TTL = 3600

MAX_CACHE_SIZE = 512

MAX_WORKERS = 3


# Thread-safe bounded integrity cache
_integrity_cache = OrderedDict()

_cache_lock = Lock()


# Cache performance monitoring counters
_cache_hits = 0

_cache_misses = 0


def clear_integrity_cache():

    """Clear cached results and reset cache statistics."""

    global _cache_hits
    global _cache_misses

    with _cache_lock:

        _integrity_cache.clear()

        _cache_hits = 0

        _cache_misses = 0


def check_integrity_cached(
    doi: str
) -> PublicationIntegrityResult:

    """Reuse recent integrity checks."""

    global _cache_hits
    global _cache_misses

    doi = normalize_doi(doi)

    # STEP 1: Check cached result
    with _cache_lock:

        cached = _integrity_cache.get(doi)

        if cached:

            timestamp, result = cached

            # Reuse cached result if it remains valid
            if time.monotonic() - timestamp < CACHE_TTL:

                _cache_hits += 1

                _integrity_cache.move_to_end(doi)

                return result

            # Remove expired cache entry
            del _integrity_cache[doi]

        # Count missing or expired cache entries
        _cache_misses += 1

    # STEP 2: Retrieve actual publication integrity
    result = check_publication_integrity(doi)

    # Do not cache incomplete checks
    if result.errors or result.status == "unknown":

        return result

    # STEP 3: Store completed result
    with _cache_lock:

        _integrity_cache[doi] = (

            time.monotonic(),

            result

        )

        _integrity_cache.move_to_end(doi)

        # Prevent unlimited RAM consumption
        while len(_integrity_cache) > MAX_CACHE_SIZE:

            _integrity_cache.popitem(last=False)

    return result


def get_evidence_doi(
    evidence: Evidence
) -> str:

    """Retrieve a DOI without guessing publication identity."""

    if evidence.source_doi:

        return normalize_doi(
            evidence.source_doi
        )

    url = evidence.source_url or ""

    if url.lower().startswith((

        "https://doi.org/",

        "http://doi.org/"

    )):

        return normalize_doi(url)

    return ""


def screen_evidence(
    evidence_items: list[Evidence]
) -> dict:

    """Screen candidates before sending evidence to the LLM."""

    candidates = [

        Evidence.model_validate(item)

        for item in evidence_items

    ]

    # STEP 1: Collect unique publication identifiers
    dois = list(dict.fromkeys(

        doi

        for item in candidates

        if (doi := get_evidence_doi(item))

    ))

    integrity_results = {}

    # STEP 2: Check unique publications concurrently
    if dois:

        workers = min(
            MAX_WORKERS,
            len(dois)
        )

        with ThreadPoolExecutor(
            max_workers=workers
        ) as executor:

            futures = {

                doi: executor.submit(
                    check_integrity_cached,
                    doi
                )

                for doi in dois

            }

            for doi, future in futures.items():

                try:

                    integrity_results[doi] = (
                        future.result()
                    )

                except Exception:

                    integrity_results[doi] = None

    accepted = []

    excluded = []

    warnings = []

    # STEP 3: Evaluate each evidence passage
    for item in candidates:

        item = item.model_copy(deep=True)

        doi = get_evidence_doi(item)

        # Handle legacy academic evidence identifiers
        is_academic = (

            item.source_kind in {

                "academic_abstract",

                "academic_full_text"

            }

            or item.evidence_id.startswith("PAPER-")

        )

        # Preserve DOI-based results
        if doi:

            integrity = integrity_results.get(doi)

            item.source_doi = doi

            item.integrity_status = (

                integrity.status

                if integrity

                else "unknown"

            )

            # Accept only publications passing integrity screening
            if (

                integrity is None

                or not integrity.safe_to_use_as_evidence

            ):

                excluded.append(item)

                warnings.append(

                    f"{item.evidence_id}: "
                    f"{item.integrity_status}"

                )

                continue

        elif is_academic:

            # A missing DOI must not be treated as verified
            item.integrity_status = "unknown"

            excluded.append(item)

            warnings.append(

                f"{item.evidence_id}: "
                "Academic publication DOI unavailable."

            )

            continue

        else:

            # Local PDF and general web evidence are
            # usable as passages, not integrity-verified papers
            item.integrity_status = (
                "not_applicable_or_unknown"
            )

            warnings.append(

                f"{item.evidence_id}: "
                "Publication integrity not established."

            )

        accepted.append(item)

    return {

        "accepted": accepted,

        "excluded": excluded,

        "warnings": warnings,

        "total_checked": len(dois),

        "total_accepted": len(accepted),

        "total_excluded": len(excluded)

    }


def get_integrity_cache_metrics() -> dict:

    """Expose cache efficiency and usage statistics."""

    with _cache_lock:

        # Remove expired entries before reporting cache size
        now = time.monotonic()

        expired_dois = [

            doi

            for doi, (timestamp, _) in _integrity_cache.items()

            if now - timestamp >= CACHE_TTL

        ]

        for doi in expired_dois:

            del _integrity_cache[doi]

        # Calculate total cache lookups
        total = _cache_hits + _cache_misses

        # Calculate percentage of successful cache lookups
        hit_rate = (

            (_cache_hits / total) * 100

            if total

            else 0

        )

        return {

            "cached_publications": len(
                _integrity_cache
            ),

            "cache_hits": _cache_hits,

            "cache_misses": _cache_misses,

            "hit_rate": round(hit_rate, 2),

            "ttl_seconds": CACHE_TTL,

            "maximum_cache_size": MAX_CACHE_SIZE

        }