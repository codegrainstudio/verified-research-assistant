
# Import the OpenAI client for communication with the LLM
from openai import OpenAI

# Import dotenv to load environment variables from the .env file
from dotenv import load_dotenv

# Import os to access environment variables
import os

# Load the API key from the .env file
load_dotenv()

api_key = os.getenv("OPENAI_API_KEY")

# Check whether the API key is available
if not api_key:
    raise ValueError("OpenAI API key is missing.")

# Initialize the OpenAI client
client = OpenAI(api_key=api_key)

print("Sending request to OpenAI...")

# Send a simple test prompt to the language model
response = client.responses.create(
    model=os.getenv("OPENAI_MODEL"),
    input="Explain Agentic AI in two simple sentences."
)

# Display the generated response
print("\nOpenAI connection successful!")
print("\nAI Response:")
print(response.output_text)
