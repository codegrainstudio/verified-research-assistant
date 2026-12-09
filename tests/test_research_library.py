from pathlib import Path
from tempfile import TemporaryDirectory

from backend.models.schemas import ResearchPaper

from backend.services.library_service import (
    save_reference,
    list_references,
    get_reference,
    delete_reference
)


# Use an isolated test database
with TemporaryDirectory() as directory:

    database_path = Path(directory) / "test_library.sqlite3"

    # Create synthetic research papers
    paper_one = ResearchPaper(

        paper_id="P001",

        title="Retrieval Augmented Generation",

        authors=["Test Author A"],

        year=2025,

        abstract="Research on retrieval augmented generation.",

        doi="10.0000/test-rag",

        source="Test"

    )

    paper_two = ResearchPaper(

        paper_id="P002",

        title="Multi-Agent Artificial Intelligence",

        authors=["Test Author B"],

        year=2026,

        abstract="Research on multi-agent architectures.",

        source="Test"

    )

    # STEP 1: Save research papers
    first = save_reference(

        paper_one,

        notes="Relevant to literature review.",

        tags=["RAG", "AI", "RAG"],

        database_path=database_path

    )

    second = save_reference(

        paper_two,

        tags=["Agents", "AI"],

        database_path=database_path

    )

    references = list_references(
        database_path=database_path
    )

    assert len(references) == 2

    assert first.tags == ["rag", "ai"]

    print("Reference storage: PASS")
    print("Tag deduplication: PASS")

    # STEP 2: Prevent duplicate references
    duplicate = save_reference(

        paper_one,

        database_path=database_path

    )

    assert duplicate.reference_id == first.reference_id

    assert len(list_references(
        database_path=database_path
    )) == 2

    print("Duplicate reference protection: PASS")

    # STEP 3: Update reference notes
    updated = save_reference(

        paper_one,

        notes="Important paper for SLR synthesis.",

        database_path=database_path

    )

    assert updated.notes == "Important paper for SLR synthesis."

    assert updated.tags == first.tags

    assert updated.saved_at == first.saved_at

    print("Reference update: PASS")
    print("Existing metadata preservation: PASS")

    # STEP 4: Search saved references
    search_results = list_references(

        query="retrieval",

        database_path=database_path

    )

    assert len(search_results) == 1

    print("Library keyword search: PASS")

    # STEP 5: Filter references by tags
    tagged_results = list_references(

        tag="agents",

        database_path=database_path

    )

    assert len(tagged_results) == 1

    assert tagged_results[0].reference_id == second.reference_id

    print("Tag filtering: PASS")

    # STEP 6: Retrieve persisted reference
    restored = get_reference(

        first.reference_id,

        database_path=database_path

    )

    assert restored is not None

    assert restored.notes == updated.notes

    print("SQLite persistence: PASS")

    # STEP 7: Remove selected test reference
    assert delete_reference(

        second.reference_id,

        database_path=database_path

    )

    assert len(list_references(
        database_path=database_path
    )) == 1

    print("Reference removal: PASS")

    # Display remaining saved references
    print("\nSAVED REFERENCES")
    print("-" * 50)

    for item in list_references(
        database_path=database_path
    ):

        print("Title:", item.paper.title)
        print("Year:", item.paper.year)
        print("DOI:", item.paper.doi)
        print("Notes:", item.notes)
        print("Tags:", item.tags)

    print("\nResearch library tests passed!")