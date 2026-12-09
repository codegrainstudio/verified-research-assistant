
import time
import requests
from backend.core.http_client import retrying_get
import xml.etree.ElementTree as ET

from backend.models.schemas import ResearchPaper


# Official NCBI E-utilities base URL
PUBMED_API_URL = (
    "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
)


def search_pubmed(
    query: str,
    limit: int = 15,
    year_from: int | None = None,
    year_to: int | None = None
) -> list[ResearchPaper]:
    """
    Search PubMed and retrieve biomedical
    research paper metadata.
    """

    # Validate search input
    if not query.strip():
        raise ValueError("Search query cannot be empty.")

    if not 1 <= limit <= 50:
        raise ValueError("Limit must be between 1 and 50.")

    if year_from and year_to and year_from > year_to:
        raise ValueError("Invalid publication year range.")

    # STEP 1: Search PubMed for relevant paper IDs
    search_params = {
        "db": "pubmed",
        "term": query,
        "retmax": limit,
        "retmode": "json",
        "sort": "relevance",
        "tool": "VerifiedResearchAssistant"
    }

    # Apply publication date filters
    if year_from or year_to:

        search_params["datetype"] = "pdat"

        search_params["mindate"] = (
            str(year_from) if year_from else "1900"
        )

        search_params["maxdate"] = (
            str(year_to) if year_to else "3000"
        )

    # Send search request
    response = retrying_get(
        f"{PUBMED_API_URL}/esearch.fcgi",
        params=search_params,
        timeout=(5, 25)
    )

    response.raise_for_status()

    # Extract matching PubMed identifiers
    paper_ids = response.json()["esearchresult"]["idlist"]

    if not paper_ids:
        return []

    # Maintain a delay between API requests
    time.sleep(0.5)

    # STEP 2: Retrieve complete paper metadata
    fetch_params = {
        "db": "pubmed",
        "id": ",".join(paper_ids),
        "retmode": "xml",
        "tool": "VerifiedResearchAssistant"
    }

    response = retrying_get(
        f"{PUBMED_API_URL}/efetch.fcgi",
        params=fetch_params,
        timeout=(5, 25)
    )

    response.raise_for_status()

    # Parse XML response
    root = ET.fromstring(response.content)

    papers = []

    for record in root.findall("PubmedArticle"):

        citation = record.find("MedlineCitation")

        if citation is None:
            continue

        article = citation.find("Article")

        if article is None:
            continue

        # Extract PubMed identifier
        pmid = citation.findtext("PMID", "")

        if not pmid:
            continue

        # Extract paper title
        title_element = article.find("ArticleTitle")

        title = (
            "".join(title_element.itertext())
            if title_element is not None
            else ""
        )

        if not title.strip():
            continue

        # Extract abstract sections
        abstract_sections = []

        for section in article.findall(
            "Abstract/AbstractText"
        ):
            text = "".join(section.itertext())

            label = section.get("Label")

            if label:
                text = f"{label}: {text}"

            abstract_sections.append(text)

        abstract = "\n".join(abstract_sections)

        # Extract author names
        authors = []

        for author in article.findall("AuthorList/Author"):

            name = " ".join(
                part for part in [
                    author.findtext("ForeName"),
                    author.findtext("LastName")
                ] if part
            )

            if not name:
                name = author.findtext("CollectiveName", "")

            if name:
                authors.append(name)

        # Extract journal name
        journal = article.findtext("Journal/Title")

        # Extract publication year
        year_text = article.findtext(
            "Journal/JournalIssue/PubDate/Year"
        )

        year = (
            int(year_text)
            if year_text and year_text.isdigit()
            else None
        )

        # Extract DOI
        doi = None

        for identifier in record.findall(
            "PubmedData/ArticleIdList/ArticleId"
        ):

            if identifier.get("IdType") == "doi":
                doi = identifier.text
                break

        # Extract publication type
        publication_type = article.findtext(
            "PublicationTypeList/PublicationType"
        )

        # Extract medical subject headings
        categories = [
            heading.text
            for heading in citation.findall(
                "MeshHeadingList/MeshHeading/DescriptorName"
            )
            if heading.text
        ]

        # Create a standardized ResearchPaper object
        paper = ResearchPaper(
            paper_id=f"PMID:{pmid}",
            title=title.strip(),
            authors=authors,
            year=year,
            abstract=abstract,
            doi=doi,

            url=(
                f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/"
            ),

            journal=journal,
            publication_type=publication_type,
            categories=categories,

            # These fields require additional verification
            pdf_url=None,
            citation_count=None,
            is_open_access=None,

            source="PubMed",
            retrieval_sources=["PubMed"]
        )

        papers.append(paper)

    return papers
