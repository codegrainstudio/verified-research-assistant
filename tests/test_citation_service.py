from backend.models.schemas import ResearchPaper

from backend.services.citation_service import (
    generate_citation,
    generate_bibliography
)


# Create synthetic research paper
paper = ResearchPaper(

    paper_id="P001",

    title="Multi-Agent Artificial Intelligence",

    authors=[
        "John Smith",
        "Sarah Brown"
    ],

    year=2025,

    doi="10.0000/test-agents",

    source="Test"
)


# STEP 1: Test APA citation
apa = generate_citation(paper, "apa")

print("\nAPA CITATION")
print("-" * 60)
print(apa)

assert "Smith, J." in apa

assert "Brown, S." in apa

assert "(2025)" in apa

assert "https://doi.org/10.0000/test-agents" in apa

print("\nAPA generation: PASS")


# STEP 2: Test IEEE citation
ieee = generate_citation(
    paper,
    "ieee",
    number=2
)

print("\nIEEE CITATION")
print("-" * 60)
print(ieee)

assert ieee.startswith("[2]")

assert "J. Smith" in ieee

assert "S. Brown" in ieee

assert "10.0000/test-agents" in ieee

print("\nIEEE generation: PASS")


# STEP 3: Test BibTeX citation
bibtex = generate_citation(paper, "bibtex")

print("\nBIBTEX CITATION")
print("-" * 60)
print(bibtex)

assert "smith2025multi" in bibtex

assert "John Smith and Sarah Brown" in bibtex

assert "10.0000/test-agents" in bibtex

print("\nBibTeX generation: PASS")


# STEP 4: Test missing metadata
incomplete_paper = ResearchPaper(

    paper_id="P002",

    title="Research Without Complete Metadata",

    authors=[],

    source="Test"
)

incomplete = generate_citation(
    incomplete_paper,
    "apa"
)

assert "(n.d.)" in incomplete

assert "None" not in incomplete

print("Missing metadata handling: PASS")


# STEP 5: Test multiple citations
papers = [
    paper,
    incomplete_paper
]

bibliography = generate_bibliography(
    papers,
    "ieee"
)

assert "[1]" in bibliography

assert "[2]" in bibliography

print("Multiple paper bibliography: PASS")


# STEP 6: Test duplicate BibTeX keys
duplicate_bibliography = generate_bibliography(
    [paper, paper],
    "bibtex"
)

assert "smith2025multi," in duplicate_bibliography

assert "smith2025multi2," in duplicate_bibliography

print("Duplicate BibTeX key protection: PASS")


# STEP 7: Reject unsupported citation styles
try:

    generate_citation(paper, "invalid")

except ValueError:

    print("Invalid citation style protection: PASS")

else:

    raise AssertionError(
        "Invalid citation style was accepted."
    )


print("\nCitation generation tests passed!")