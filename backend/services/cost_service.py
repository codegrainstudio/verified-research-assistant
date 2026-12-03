
from backend.models.state import AgentState


# Standard model pricing in USD per 1 million tokens
MODEL_PRICING = {
    "gpt-6-luna": {
        "input": 0.10,
        "output": 0.50
    }
}


def calculate_cost(
    model: str,
    input_tokens: int,
    output_tokens: int
) -> float:
    """
    Calculate the estimated cost of an LLM request in USD.
    """

    # Check whether pricing is available for the model
    if model not in MODEL_PRICING:
        raise ValueError(f"Pricing unavailable for model: {model}")

    pricing = MODEL_PRICING[model]

    # Calculate input and output costs separately
    input_cost = (input_tokens / 1_000_000) * pricing["input"]

    output_cost = (output_tokens / 1_000_000) * pricing["output"]

    return input_cost + output_cost


def update_token_usage(
    state: AgentState,
    response: dict
) -> dict:
    """
    Calculate cumulative token usage and estimated cost.
    Return partial state updates for the LangGraph workflow.
    """

    # Calculate the cost of the current LLM request
    request_cost = calculate_cost(
        model=response["model"],
        input_tokens=response["input_tokens"],
        output_tokens=response["output_tokens"]
    )

    # Add current request usage to previous usage
    return {
        "input_tokens": (
            state["input_tokens"] + response["input_tokens"]
        ),

        "output_tokens": (
            state["output_tokens"] + response["output_tokens"]
        ),

        "total_tokens": (
            state["total_tokens"] + response["total_tokens"]
        ),

        "estimated_cost": (
            state["estimated_cost"] + request_cost
        )
    }
