# baseline.py: the naive version. Sends the WHOLE knowledge base every time.
import glob
import json
import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODEL = os.getenv("GEMINI_MODEL")


def load_kb():
    text = ""
    for path in sorted(glob.glob("kb/*")):
        text += open(path, encoding="utf-8").read() + "\n"
    return text


SYSTEM_PROMPT = """You are Brew Buddy, the friendly assistant for Daily Brew coffee.
Answer ONLY using the knowledge base below. If the answer is not in it, say you
are not sure and offer to connect the customer to the support team.
Never give medical advice.

KNOWLEDGE BASE:
{kb}"""


def call_llm(system, user, model=MODEL):
    """Returns (answer_text, input_tokens, output_tokens) from real API usage."""
    response = client.models.generate_content(
        model=model,
        contents=user,
        config=types.GenerateContentConfig(system_instruction=system),
    )
    u = response.usage_metadata
    # thinking tokens are billed as output; the field is None if there are none
    tok_out = (u.candidates_token_count or 0) + (u.thoughts_token_count or 0)
    return response.text or "", u.prompt_token_count, tok_out


def answer(question):
    kb = load_kb()
    start = time.time()
    text, tok_in, tok_out = call_llm(SYSTEM_PROMPT.format(kb=kb), question)
    return {
        "question": question,
        "answer": text,
        "input_tokens": tok_in,
        "output_tokens": tok_out,
        "latency_s": round(time.time() - start, 2),
    }


if __name__ == "__main__":
    questions = [
        q.strip() for q in open("eval/questions.txt", encoding="utf-8") if q.strip()
    ]
    results = []
    for q in questions:
        results.append(answer(q))
        print(len(results), "ok")
        time.sleep(5)  # free-tier rate limit; outside the latency timer

    with open("results_baseline.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print("done:", len(results), "questions")