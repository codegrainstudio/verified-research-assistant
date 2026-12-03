
import os
from dotenv import load_dotenv

# Load environment variables from the .env file
load_dotenv()

# OpenAI API configuration
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-6-luna")

# Maximum retries for unsupported research claims
MAX_VERIFICATION_RETRIES = 2

# Default maximum output tokens per LLM request
MAX_OUTPUT_TOKENS = 2000

# Default number of research papers to retrieve
DEFAULT_PAPER_LIMIT = 15

# Validate the API key
if not OPENAI_API_KEY:
    raise ValueError("OPENAI_API_KEY is missing from the .env file.")
