
from backend.models.state import AgentState


# Maximum allowed research question length
MAX_QUERY_LENGTH = 2000

# Common requests that require more clarification
VAGUE_REQUESTS = {
    "help",
    "research",
    "find",
    "search",
    "paper",
    "papers",
    "research paper",
    "find papers",
    "find research papers",
    "tell me",
    "explain"
}


def validate_research_input(question: str) -> dict:
    """
    Perform deterministic validation before executing
    the research agents or making external API calls.
    """

    # Validate input type
    if not isinstance(question, str):

        return {
            "valid": False,
            "status": "invalid_input",
            "message": "Research question must be text."
        }

    # Remove unnecessary whitespace
    normalized_question = " ".join(
        question.strip().split()
    )

    # Reject empty requests
    if not normalized_question:

        return {
            "valid": False,
            "status": "invalid_input",
            "message": (
                "Please enter a research question."
            )
        }

    # Control excessively large inputs
    if len(normalized_question) > MAX_QUERY_LENGTH:

        return {
            "valid": False,
            "status": "invalid_input",
            "message": (
                "Research question exceeds "
                "the allowed length."
            )
        }

    # Reject requests containing no letters
    if not any(
        character.isalpha()
        for character in normalized_question
    ):

        return {
            "valid": False,
            "status": "invalid_input",
            "message": (
                "Please provide a meaningful research query."
            )
        }

    # Prepare text for vague-input detection
    comparison_text = (
        normalized_question
        .casefold()
        .strip("?.!")
    )

    # Request clarification for vague instructions
    if comparison_text in VAGUE_REQUESTS:

        return {
            "valid": False,
            "status": "clarification_required",
            "message": (
                "Please specify your research topic "
                "or the question you want to investigate."
            )
        }

    # Input passed basic validation
    return {
        "valid": True,
        "status": "input_validated",
        "message": "Research input passed validation.",
        "normalized_question": normalized_question
    }


def input_guardrail_node(state: AgentState) -> dict:
    """
    Validate user input and return partial state updates
    for the future LangGraph workflow.
    """

    # Read the original research question
    question = state["research_question"]

    # Validate the research input
    result = validate_research_input(question)

    # Record validation activity
    logs = state["execution_logs"] + [
        f"Input Guardrail: {result['message']}"
    ]

    # Stop and request correction for invalid input
    if not result["valid"]:

        return {
            "input_valid": False,
            "status": result["status"],
            "current_agent": "input_guardrail",
            "clarification_message": result["message"],
            "execution_logs": logs
        }

    # Valid input can proceed to the Planner Agent
    return {
        "research_question": (
            result["normalized_question"]
        ),

        "input_valid": True,
        "status": "input_validated",
        "current_agent": "input_guardrail",
        "clarification_message": None,
        "execution_logs": logs
    }
