# test_gemini.py: one-off sanity check for the Gemini key and token usage.
# Usage:
#   python test_gemini.py models   -> list models your key can call
#   python test_gemini.py          -> make one small call using GEMINI_MODEL
import os
import sys

from dotenv import load_dotenv   # reads the .env file into environment variables
from google import genai         # Google's official SDK

load_dotenv()                    # after this, os.getenv can see values from .env
api_key = os.getenv("GEMINI_API_KEY")
model = os.getenv("GEMINI_MODEL")

if not api_key:
    sys.exit("GEMINI_API_KEY is missing. Check your .env file.")

client = genai.Client(api_key=api_key)

# Mode 1: list the models that support text generation
if len(sys.argv) > 1 and sys.argv[1] == "models":
    for m in client.models.list():
        if "generateContent" in (m.supported_actions or []):
            print(m.name.replace("models/", ""))   # strip the "models/" prefix
    sys.exit()

# Mode 2: one real call
if not model:
    sys.exit("GEMINI_MODEL is empty. Run: python test_gemini.py models")

response = client.models.generate_content(
    model=model,
    contents="Say hello to a coffee lover in 5 words.",
)

print("Answer:", response.text)

# usage_metadata is the real token count reported by the API
u = response.usage_metadata
print("input tokens   :", u.prompt_token_count)
print("output tokens  :", u.candidates_token_count)
print("thinking tokens:", u.thoughts_token_count)   # None if the model doesn't think
print("total tokens   :", u.total_token_count)