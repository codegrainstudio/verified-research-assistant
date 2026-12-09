import re

from backend.models.schemas import ResearchPaper
from backend.services.paper_service import normalize_doi


# Convert author names into citation format
def format_author(name: str, style: str) -> str:

    parts = name.strip().split()

    if len(parts) <= 1:
        return name.strip()

    surname = parts[-1]

    initials = " ".join(
        f"{part[0]}." for part in parts[:-1]
    )

    if style == "apa":
        return f"{surname}, {initials}"

    return f"{initials} {surname}"


# Retrieve available publication metadata
def get_publication(paper: ResearchPaper) -> str:

    return (
        getattr(paper, "journal", None)
        or getattr(paper, "venue", None)
        or ""
    )


# Retrieve DOI or original paper URL
def get_reference_url(paper: ResearchPaper) -> str:

    doi = normalize_doi(paper.doi)

    if doi:
        return f"https://doi.org/{doi}"

    return str(getattr(paper, "url", None) or "")


# STEP 1: Generate APA citation
def generate_apa(paper: ResearchPaper) -> str:

    authors = [
        format_author(author, "apa")
        for author in paper.authors
        if author.strip()
    ]

    if len(authors) > 20:

        author_text = (
            ", ".join(authors[:19])
            + ", ... "
            + authors[-1]
        )

    elif len(authors) > 1:

        author_text = (
            ", ".join(authors[:-1])
            + ", & "
            + authors[-1]
        )

    elif authors:

        author_text = authors[0]

    else:

        author_text = ""

    year = paper.year or "n.d."

    title = paper.title.rstrip(".")

    publication = get_publication(paper)

    url = get_reference_url(paper)

    if author_text:

        citation = f"{author_text} ({year}). {title}."

    else:

        citation = f"{title}. ({year})."

    if publication:
        citation += f" {publication}."

    if url:
        citation += f" {url}"

    return citation


# STEP 2: Generate IEEE citation
def generate_ieee(
    paper: ResearchPaper,
    number: int = 1
) -> str:

    if number < 1:
        raise ValueError(
            "Citation number must be positive."
        )

    authors = [
        format_author(author, "ieee")
        for author in paper.authors
        if author.strip()
    ]

    if len(authors) > 6:

        author_text = authors[0] + " et al."

    elif len(authors) > 1:

        author_text = (
            ", ".join(authors[:-1])
            + " and "
            + authors[-1]
        )

    elif authors:

        author_text = authors[0]

    else:

        author_text = ""

    publication = get_publication(paper)

    citation = f"[{number}] "

    if author_text:
        citation += f"{author_text}, "

    citation += f'"{paper.title.rstrip(".")}"'

    if publication:
        citation += f", {publication}"

    if paper.year:
        citation += f", {paper.year}"

    citation += "."

    doi = normalize_doi(paper.doi)

    if doi:
        citation += f" doi: {doi}."

    elif get_reference_url(paper):

        citation += (
            f" [Online]. Available: "
            f"{get_reference_url(paper)}"
        )

    return citation


# STEP 3: Escape special BibTeX characters
def escape_bibtex(value: str) -> str:

    replacements = {
        "\\": r"\textbackslash{}",
        "{": r"\{",
        "}": r"\}",
        "%": r"\%",
        "&": r"\&",
        "_": r"\_",
        "#": r"\#",
        "$": r"\$",
        "~": r"\textasciitilde{}",
        "^": r"\textasciicircum{}"
    }

    return "".join(
        replacements.get(character, character)
        for character in str(value)
    )


# Generate a stable BibTeX citation key
def generate_bibtex_key(
    paper: ResearchPaper
) -> str:

    authors = [
        author.strip()
        for author in paper.authors
        if author.strip()
    ]

    surname = (
        authors[0].split()[-1]
        if authors
        else "unknown"
    )

    year = paper.year or "nd"

    title_words = re.findall(
        r"[a-zA-Z0-9]+",
        paper.title.lower()
    )

    first_word = (
        title_words[0]
        if title_words
        else "paper"
    )

    key = f"{surname.lower()}{year}{first_word}"

    return re.sub(r"[^a-zA-Z0-9]", "", key)


# STEP 4: Generate BibTeX citation
def generate_bibtex(
    paper: ResearchPaper,
    citation_key: str | None = None
) -> str:

    key = citation_key or generate_bibtex_key(paper)

    if not re.fullmatch(r"[a-zA-Z0-9:_-]+", key):

        raise ValueError("Invalid BibTeX citation key.")

    publication = get_publication(paper)

    journal = getattr(paper, "journal", None)

    entry_type = "article" if journal else "misc"

    fields = {
        "title": paper.title,
        "author": " and ".join(paper.authors),
        "year": paper.year,
        "doi": normalize_doi(paper.doi),
        "url": get_reference_url(paper)
    }

    if journal:

        fields["journal"] = journal

    elif publication:

        fields["howpublished"] = publication

    lines = [f"@{entry_type}{{{key},"]

    for field, value in fields.items():

        if value is not None and value != "":

            safe_value = escape_bibtex(str(value))

            lines.append(
                f"  {field} = {{{safe_value}}},"
            )

    lines.append("}")

    return "\n".join(lines)


# STEP 5: Unified citation generator
def generate_citation(
    paper: ResearchPaper,
    style: str = "apa",
    number: int = 1
) -> str:

    style = style.strip().lower()

    if style == "apa":
        return generate_apa(paper)

    if style == "ieee":
        return generate_ieee(paper, number)

    if style == "bibtex":
        return generate_bibtex(paper)

    raise ValueError(
        f"Unsupported citation style: {style}"
    )


# STEP 6: Generate citations for multiple papers
def generate_bibliography(
    papers: list[ResearchPaper],
    style: str = "apa"
) -> str:

    style = style.strip().lower()

    if style not in {"apa", "ieee", "bibtex"}:
        raise ValueError("Unsupported citation style.")

    citations = []

    used_keys = set()

    # APA bibliography uses alphabetical ordering
    if style == "apa":

        papers = sorted(
            papers,
            key=lambda paper: (
                format_author(
                    paper.authors[0], "apa"
                ).casefold()
                if paper.authors
                and paper.authors[0].strip()
                else paper.title.casefold(),
                paper.year or 0,
                paper.title.casefold()
            )
        )

    for index, paper in enumerate(papers, start=1):

        if style == "bibtex":

            base_key = generate_bibtex_key(paper)

            key = base_key

            counter = 2

            # Prevent duplicate BibTeX citation keys
            while key in used_keys:

                key = f"{base_key}{counter}"

                counter += 1

            used_keys.add(key)

            citation = generate_bibtex(paper, key)

        else:

            citation = generate_citation(
                paper,
                style,
                index
            )

        citations.append(citation)

    return "\n\n".join(citations)