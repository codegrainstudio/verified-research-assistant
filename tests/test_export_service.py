from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

import pymupdf

from docx import Document

from dotenv import load_dotenv

from backend.services.export_service import (
    export_document,
    export_bibtex
)

from backend.services.citation_verification_service import (
    verify_citation_metadata
)

from backend.services.verified_citation_service import (
    generate_verified_citation
)

load_dotenv()


# STEP 1: Retrieve verified publication information
verification = verify_citation_metadata(
    "10.1038/nature14539"
)

assert verification.status == "verified"

reference = generate_verified_citation(
    verification,
    style="apa"
)

ieee = generate_verified_citation(
    verification,
    style="ieee"
)

assert ieee.startswith("[1] ")

print("IEEE spacing correction: PASS")


# STEP 2: Prepare sample research report
title = "Artificial Intelligence Research Report"

content = f"""
# Introduction

This is a sample research report generated
by the Verified Research Assistant.

# Methodology

- Academic database retrieval
- Citation metadata verification
- Human approval
- Evidence-based research synthesis

# Verification Results

The publication metadata was compared
using Crossref and OpenAlex.

# References

{reference}
"""


# STEP 3: Create isolated export test directory
with TemporaryDirectory() as directory:

    output_directory = Path(directory)

    # Generate PDF document
    pdf = export_document(

        title,

        content,

        "pdf"

    )

    assert pdf["content"].startswith(b"%PDF")

    pdf_path = (
        output_directory / pdf["filename"]
    )

    pdf_path.write_bytes(pdf["content"])

    # Validate generated PDF text
    with pymupdf.open(

        stream=pdf["content"],

        filetype="pdf"

    ) as document:

        pdf_text = "\n".join(

            page.get_text()

            for page in document

        )

        assert title in pdf_text

        assert "LeCun" in pdf_text

        assert len(document) >= 1

        print("PDF pages:", len(document))

    print("PDF export: PASS")


    # STEP 4: Generate editable Word document
    word = export_document(

        title,

        content,

        "docx"

    )

    word_path = (
        output_directory / word["filename"]
    )

    word_path.write_bytes(word["content"])

    document = Document(

        BytesIO(word["content"])

    )

    word_text = "\n".join(

        paragraph.text

        for paragraph in document.paragraphs

    )

    assert title in word_text

    assert "Methodology" in word_text

    assert "LeCun" in word_text

    print("DOCX export: PASS")


    # STEP 5: Generate verified BibTeX
    bibtex = export_bibtex(

        [verification, verification]

    )

    bibtex_text = bibtex.decode("utf-8")

    assert bibtex_text.count("@article") == 1

    assert "10.1038/nature14539" in bibtex_text

    bibtex_path = (

        output_directory / "references.bib"

    )

    bibtex_path.write_bytes(bibtex)

    print("BibTeX export: PASS")

    print("Duplicate reference protection: PASS")


    # STEP 6: Validate file sizes
    print("\nGENERATED FILES")
    print("=" * 60)

    for path in output_directory.iterdir():

        assert path.stat().st_size > 0

        print(

            path.name,

            "-",

            path.stat().st_size,

            "bytes"

        )


    # STEP 7: Reject invalid export format
    try:

        export_document(

            title,

            content,

            "invalid"

        )

    except ValueError:

        print("\nInvalid format protection: PASS")

    else:

        raise AssertionError(
            "Invalid export format was accepted."
        )


    # STEP 8: Reject empty document content
    try:

        export_document(

            title,

            "",

            "pdf"

        )

    except ValueError:

        print("Empty document protection: PASS")

    else:

        raise AssertionError(
            "Empty document was accepted."
        )


    # STEP 9: Reject unverified references
    unverified = verification.model_copy(

        update={"status": "unverified"}

    )

    try:

        export_bibtex([unverified])

    except ValueError:

        print("Unverified reference protection: PASS")

    else:

        raise AssertionError(
            "Unverified reference was exported."
        )


print("\nExport system tests passed!")