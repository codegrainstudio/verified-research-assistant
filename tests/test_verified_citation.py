from dotenv import load_dotenv

from backend.services.citation_verification_service import (
    verify_citation_metadata
)

from backend.services.verified_citation_service import (
    generate_verified_citation,
    generate_verified_bibliography,
    generate_verified_bibtex
)

load_dotenv()


# STEP 1: Verify real research paper metadata
doi = "10.1038/nature14539"

verification = verify_citation_metadata(doi)

assert verification.status == "verified"

print("Metadata verification: PASS")


# STEP 2: Generate standard APA citation
apa = generate_verified_citation(

    verification,

    style="apa"

)

print("\nVERIFIED APA CITATION")
print("=" * 60)
print(apa)

assert "LeCun" in apa

assert "Bengio" in apa

assert "Hinton" in apa

assert "2015" in apa

assert "Nature" in apa

assert "521" in apa

assert doi in apa

print("\nStandard APA generation: PASS")


# STEP 3: Generate standard IEEE citation
ieee = generate_verified_citation(

    verification,

    style="ieee"

)

print("\nVERIFIED IEEE CITATION")
print("=" * 60)
print(ieee)

assert "LeCun" in ieee

assert "2015" in ieee

assert "Nature" in ieee

assert "521" in ieee

print("\nStandard IEEE generation: PASS")


# STEP 4: Generate HTML-formatted citation
html = generate_verified_citation(

    verification,

    style="apa",

    output_format="html"

)

print("\nHTML FORMATTED CITATION")
print("=" * 60)
print(html)

assert doi in html

assert "<i>" in html

print("\nHTML citation formatting: PASS")


# STEP 5: Generate verified BibTeX
bibtex = generate_verified_bibtex(
    verification
)

print("\nVERIFIED BIBTEX")
print("=" * 60)
print(bibtex)

assert bibtex.startswith("@article")

assert "LeCun, Yann" in bibtex

assert "Bengio, Yoshua" in bibtex

assert "Hinton, Geoffrey" in bibtex

assert "journal = {Nature}" in bibtex

assert "volume = {521}" in bibtex

assert "number = {7553}" in bibtex

assert "pages = {436-444}" in bibtex

assert doi in bibtex

print("\nVerified BibTeX generation: PASS")


# STEP 6: Test duplicate reference protection
bibliography = generate_verified_bibliography(

    [verification, verification],

    style="apa"

)

assert bibliography == apa

print("Duplicate reference protection: PASS")


# STEP 7: Reject unverified metadata
unverified = verification.model_copy(

    update={"status": "unverified"}

)

try:

    generate_verified_citation(
        unverified
    )

except ValueError:

    print("Unverified citation protection: PASS")

else:

    raise AssertionError(
        "Unverified citation was generated."
    )


# STEP 8: Reject conflicting bibliographic records
conflict = verification.model_copy(

    update={"status": "conflict"}

)

try:

    generate_verified_bibtex(
        conflict
    )

except ValueError:

    print("Conflicting metadata protection: PASS")

else:

    raise AssertionError(
        "Conflicting citation was generated."
    )


print("\nVerified citation formatting tests passed!")