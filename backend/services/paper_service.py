
import re
from datetime import datetime

from backend.models.schemas import ResearchPaper


def normalize_title(title: str) -> str:
    """
    Normalize a title for duplicate detection.
    """

    # Remove punctuation and extra spaces
    title = re.sub(r"[^\w\s]", " ", title.lower())

    return " ".join(title.split())


def normalize_doi(doi: str | None) -> str:
    """
    Convert DOI values into a consistent format.
    """

    if not doi:
        return ""

    doi = doi.strip().lower()

    return (
        doi.removeprefix("https://doi.org/")
        .removeprefix("http://doi.org/")
    )


def metadata_score(paper: ResearchPaper) -> int:
    """
    Prefer records containing more useful metadata.
    """

    return sum([
        bool(paper.doi),
        bool(paper.abstract),
        bool(paper.pdf_url),
        bool(paper.authors),
        bool(paper.year),
        bool(paper.url)
    ])



def merge_papers(
    first: ResearchPaper,
    second: ResearchPaper
) -> ResearchPaper:
    """
    Merge duplicate paper records while preserving
    useful metadata from both research sources.
    """

    # Prefer the record with more complete metadata
    if metadata_score(second) > metadata_score(first):
        primary, secondary = second, first
    else:
        primary, secondary = first, second

    # Create a copy to protect the original record
    merged = primary.model_copy(deep=True)

    # Fill missing metadata from the secondary record
    fields = [
        "abstract",
        "doi",
        "url",
        "pdf_url",
        "publisher",
        "journal",
        "publication_type",
        "publication_date",
        "journal_reference",
        "year"
    ]

    for field in fields:

        primary_value = getattr(merged, field)
        secondary_value = getattr(secondary, field)

        if primary_value is None or primary_value == "":
            setattr(merged, field, secondary_value)

    # Preserve citation count and its original source together
    if merged.citation_count is None:
        merged.citation_count = secondary.citation_count
        merged.citation_count_source = secondary.citation_count_source

    if merged.citation_count is None:
        merged.citation_count_source = None
    
    # Preserve available author information
    if not merged.authors:
        merged.authors = secondary.authors.copy()

    # Combine research categories
    merged.categories = list(dict.fromkeys(
        primary.categories + secondary.categories
    ))

    # Preserve all retrieval sources
    merged.retrieval_sources = list(dict.fromkeys(
        primary.retrieval_sources
        + [primary.source]
        + secondary.retrieval_sources
        + [secondary.source]
    ))

    # Record whether any source identifies an open copy
    if (
        primary.is_open_access is True
        or secondary.is_open_access is True
    ):
        merged.is_open_access = True

    elif merged.is_open_access is None:
        merged.is_open_access = secondary.is_open_access

    return merged


def remove_duplicates(
    papers: list[ResearchPaper]
) -> list[ResearchPaper]:
    """
    Remove duplicate publications without incorrectly
    merging different papers that share the same title.
    """

    unique_papers = []

    for paper in papers:

        doi = normalize_doi(paper.doi)
        title = normalize_title(paper.title)

        authors = [
            normalize_title(name)
            for name in paper.authors
            if name.strip()
        ]

        duplicate_index = None
        fallback_matches = []

        for index, existing in enumerate(unique_papers):

            existing_doi = normalize_doi(existing.doi)

            # Detect repeated records from the same database
            same_source_record = (
                bool(paper.paper_id)
                and paper.paper_id == existing.paper_id
                and paper.source == existing.source
                and title == normalize_title(existing.title)
            )

            conflicting_dois = bool(
                doi and existing_doi and doi != existing_doi
            )

            if same_source_record and not conflicting_dois:
                duplicate_index = index
                break

            # Exact DOI match takes priority
            if doi and existing_doi:

                if doi == existing_doi:
                    duplicate_index = index
                    break

                # Different DOIs identify separate records
                continue

            existing_title = normalize_title(existing.title)

            existing_authors = [
                normalize_title(name)
                for name in existing.authors
                if name.strip()
            ]

            # Require stronger identity matching
            # when either publication has no DOI
            same_title = bool(
                title and title == existing_title
            )

            same_authors = bool(
                authors
                and existing_authors
                and authors == existing_authors
            )

            same_year = (
                paper.year is not None
                and existing.year is not None
                and paper.year == existing.year
            )

            if same_title and same_authors and same_year:
                fallback_matches.append(index)

        # Only accept an unambiguous fallback match
        if duplicate_index is None:
            if len(fallback_matches) == 1:
                duplicate_index = fallback_matches[0]

        if duplicate_index is None:

            unique_papers.append(paper)

        else:

            unique_papers[duplicate_index] = merge_papers(
                unique_papers[duplicate_index],
                paper
            )

    return unique_papers


def calculate_relevance(
    paper: ResearchPaper,
    query: str
) -> float:
    """
    Calculate an initial keyword-based relevance score.
    """

    # Extract unique query words
    query_words = set(normalize_title(query).split())

    if not query_words:
        return 0.0

    # Extract words from title and abstract
    title_words = set(
        normalize_title(paper.title).split()
    )

    abstract_words = set(
        normalize_title(paper.abstract).split()
    )

    # Calculate keyword overlap
    title_score = (
        len(query_words & title_words) / len(query_words)
    )

    abstract_score = (
        len(query_words & abstract_words) / len(query_words)
    )

    # Give a higher score to recent publications
    current_year = datetime.now().year

    if paper.year:
        age = max(0, current_year - paper.year)
        recency_score = 1 / (1 + age)
    else:
        recency_score = 0.0

    # Weighted relevance formula
    final_score = (
        0.60 * title_score
        + 0.30 * abstract_score
        + 0.10 * recency_score
    )

    return final_score


def rank_papers(
    papers: list[ResearchPaper],
    query: str,
    limit: int = 15
) -> list[ResearchPaper]:
    """
    Remove duplicates and rank papers by relevance.
    """

    if limit < 1:
        raise ValueError("Limit must be positive.")

    unique_papers = remove_duplicates(papers)

    # Sort papers from highest to lowest relevance
    ranked_papers = sorted(
        unique_papers,
        key=lambda paper: calculate_relevance(paper, query),
        reverse=True
    )

    return ranked_papers[:limit]
