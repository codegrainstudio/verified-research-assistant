from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer


def create_checkpoint_serializer():
    """
    Allow only explicitly registered project models
    during checkpoint deserialization.
    """

    return JsonPlusSerializer(

        pickle_fallback=False,

        allowed_msgpack_modules=[

            ("backend.models.schemas", "ResearchPlan"),
            ("backend.models.schemas", "ResearchTask"),
            ("backend.models.schemas", "ResearchPaper"),
            ("backend.models.schemas", "Evidence"),
            ("backend.models.schemas", "VerifiedClaim"),
            ("backend.models.schemas", "ResearchReport"),
            ("backend.models.schemas", "DocumentChunk")

        ]
    )