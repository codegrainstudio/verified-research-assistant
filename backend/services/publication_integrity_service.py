import os
import re
import requests

from urllib.parse import quote
from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor

from dotenv import load_dotenv

from backend.services.paper_service import normalize_doi

from backend.models.integrity_schemas import (
    PublicationNotice,
    PublicationIntegrityResult
)

load_dotenv()


def check_crossref_integrity(doi: str) -> dict:
    """Retrieve publisher and Retraction Watch notices."""

    endpoint = (
        "https://api.crossref.org/works/"
        + quote(doi, safe="")
    )

    params = {}

    email = os.getenv("CROSSREF_EMAIL")

    if email:
        params["mailto"] = email

    response = requests.get(
        endpoint,
        params=params,
        timeout=15
    )

    response.raise_for_status()

    record = response.json()["message"]

    if normalize_doi(record.get("DOI")) != doi:
        raise ValueError("Crossref DOI mismatch.")

    notices = []

    # Inspect notices that updated the original publication
    for update in record.get("updated-by", []) or []:

        notice_doi = normalize_doi(
            update.get("DOI")
        ) or None

        notice_type = (
            update.get("type") or "unknown"
        ).lower()

        notices.append(
            PublicationNotice(
                source=(
                    "Crossref / Retraction Watch"
                    if update.get("source") == "retraction-watch"
                    else "Crossref"
                ),
                notice_type=notice_type,
                notice_doi=notice_doi,
                notice_url=(
                    f"https://doi.org/{notice_doi}"
                    if notice_doi
                    else None
                )
            )
        )

    return {
        "source": "Crossref",
        "notices": notices
    }


def check_openalex_integrity(doi: str) -> dict:
    """Check OpenAlex publication integrity flags."""

    endpoint = (
        "https://api.openalex.org/works/"
        "https://doi.org/"
        + quote(doi, safe="/")
    )

    params = {}

    api_key = os.getenv("OPENALEX_API_KEY")

    if api_key:
        params["api_key"] = api_key

    response = requests.get(
        endpoint,
        params=params,
        timeout=15
    )

    response.raise_for_status()

    record = response.json()

    if normalize_doi(record.get("doi")) != doi:
        raise ValueError("OpenAlex DOI mismatch.")

    notices = []

    # Explicitly require a recognized integrity flag
    if not isinstance(record.get("is_retracted"), bool):
        raise ValueError("Retraction status unavailable.")

    if record.get("is_retracted") is True:

        notices.append(
            PublicationNotice(
                source="OpenAlex",
                notice_type="retraction"
            )
        )

    elif record.get("is_pulled") is True:

        notices.append(
            PublicationNotice(
                source="OpenAlex",
                notice_type="withdrawal_or_removal"
            )
        )

    # Preserve available notice links
    for notice in record.get("pull_notice_works") or []:

        notices.append(
            PublicationNotice(
                source="OpenAlex",
                notice_type=(
                    notice.get("link_type") or "unknown"
                ),
                notice_url=notice.get("id")
            )
        )

    return {
        "source": "OpenAlex",
        "notices": notices
    }


def classify_integrity(
    notices: list[PublicationNotice],
    checked_sources: list[str]
) -> str:
    """Determine publication integrity status."""

    notice_types = {
        notice.notice_type.lower()
        for notice in notices
    }

    # Reinstatement requires careful manual review
    if "reinstatement" in notice_types:
        return "review_required"

    if notice_types.intersection({
        "retraction",
        "retract-and-replace"
    }):
        return "retracted"

    if notice_types.intersection({
        "withdrawal",
        "withdrawal_or_removal",
        "removal"
    }):
        return "withdrawn"

    if notice_types.intersection({
        "expression-of-concern",
        "expression of concern"
    }):
        return "expression_of_concern"

    if notice_types.intersection({
        "correction",
        "corrigendum",
        "erratum"
    }):
        return "corrected"

    # Do not ignore unrecognized publication notices
    if notices:
        return "review_required"

    if len(set(checked_sources)) < 2:
        return "unknown"

    return "no_issues_found"


def check_publication_integrity(
    doi: str | None
) -> PublicationIntegrityResult:

    """Check publication integrity using both databases."""

    doi = normalize_doi(doi)

    checked_sources = []
    notices = []
    errors = []

    timestamp = datetime.now(
        timezone.utc
    ).isoformat()

    # Handle absent or malformed DOI
    if not doi or not re.fullmatch(
        r"10\.\d{4,9}/\S+",
        doi
    ):

        return PublicationIntegrityResult(
            doi=doi or None,
            status="unknown",
            errors=["Missing or invalid DOI."],
            checked_at=timestamp
        )

    # Perform independent database lookups concurrently
    checks = {
        "Crossref": check_crossref_integrity,
        "OpenAlex": check_openalex_integrity
    }

    with ThreadPoolExecutor(max_workers=2) as executor:

        futures = {
            name: executor.submit(function, doi)
            for name, function in checks.items()
        }

        for name, future in futures.items():

            try:

                result = future.result()

                checked_sources.append(name)

                notices.extend(result["notices"])

            except Exception as error:

                # Do not expose credentials in errors
                errors.append(
                    f"{name}: {type(error).__name__}"
                )

    status = classify_integrity(
        notices,
        checked_sources
    )

    return PublicationIntegrityResult(
        doi=doi,
        status=status,
        checked_sources=checked_sources,
        notices=notices,
        errors=errors,
        checked_at=timestamp,

        # Pass the integrity screening gate only
        safe_to_use_as_evidence=(
            status == "no_issues_found"
        )
    )