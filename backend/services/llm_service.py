
from openai import OpenAI
from pydantic import BaseModel

# Import centralized application settings
from backend.core.config import (
    OPENAI_API_KEY,
    OPENAI_MODEL,
    MAX_OUTPUT_TOKENS
)

# Initialize a reusable OpenAI client
client = OpenAI(
    api_key=OPENAI_API_KEY,
    timeout=60.0,
    max_retries=2
)


def generate_response(prompt: str, system_prompt: str = "") -> dict:
    """
    Send a prompt to the configured LLM and return
    the generated text along with token usage.
    """

    # Send a request to the OpenAI model
    response = client.responses.create(
        model=OPENAI_MODEL,
        instructions=system_prompt,
        input=prompt,
        max_output_tokens=MAX_OUTPUT_TOKENS,
        reasoning={"effort": "low"}
    )

    # Extract token usage for future cost monitoring
    usage = response.usage

    # Return a structured result
    return {
        "text": response.output_text,
        "model": response.model,
        "input_tokens": usage.input_tokens if usage else 0,
        "output_tokens": usage.output_tokens if usage else 0,
        "total_tokens": usage.total_tokens if usage else 0
    }


def generate_structured_response(
    prompt: str,
    system_prompt: str,
    schema: type[BaseModel]
) -> dict:
    """
    Generate a structured LLM response that conforms
    to the provided Pydantic schema.
    """

    # Validate the input prompt
    if not prompt.strip():
        raise ValueError("Prompt cannot be empty.")

    # Generate and parse the structured response
    response = client.responses.parse(
        model=OPENAI_MODEL,

        # Define the agent's role and instructions
        instructions=system_prompt,

        # Provide the research task
        input=prompt,

        # Enforce the selected Pydantic schema
        text_format=schema,

        # Control API usage
        max_output_tokens=MAX_OUTPUT_TOKENS,

        reasoning={
            "effort": "low"
        },

        # Disable response storage for later API retrieval
        store=False
    )

    # Check whether response generation completed
    if response.status != "completed":

        raise RuntimeError(
            f"Structured response incomplete: "
            f"{response.status}"
        )

    # Extract the validated Pydantic object
    parsed_output = response.output_parsed

    # Reject unavailable or refused structured output
    if parsed_output is None:

        raise RuntimeError(
            "The model did not return a valid "
            "structured response."
        )

    # Retrieve actual token usage
    usage = response.usage

    # Return standardized agent results
    return {
        "parsed": parsed_output,

        "text": response.output_text,

        "model": response.model,

        "input_tokens": (
            usage.input_tokens if usage else 0
        ),

        "output_tokens": (
            usage.output_tokens if usage else 0
        ),

        "total_tokens": (
            usage.total_tokens if usage else 0
        )
    }
