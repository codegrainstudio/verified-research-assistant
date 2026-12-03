
from openai import OpenAI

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
