# brewbuddy.py: improved version using BM25 retrieval (sends only top-k KB entries).
import glob
import json
import math
import os
import re
import time

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
MODEL = os.getenv("GEMINI_MODEL")

SYSTEM_PROMPT = """You are Brew Buddy, the friendly assistant for Daily Brew coffee.
Answer ONLY using the knowledge base below. If the answer is not in it, say you
are not sure and offer to connect the customer to the support team.
Never give medical advice.

KNOWLEDGE BASE:
{kb}"""


def tokenize(text):
    """Lowercase alphanumeric words (keeps numbers like 150, 540, 48)."""
    return re.findall(r"[a-z0-9]+", text.lower())


def load_kb_docs():
    """Returns list of dicts: [{'path': ..., 'text': ..., 'tokens': [...]}, ...]"""
    docs = []
    for path in sorted(glob.glob("kb/*")):
        text = open(path, encoding="utf-8").read().strip()
        docs.append({"path": path, "text": text, "tokens": tokenize(text)})
    return docs


def retrieve_bm25(query, docs, top_k=3, k1=1.5, b=0.75):
    """Ranks KB docs using BM25 and returns the top_k most relevant entries."""
    q_tokens = tokenize(query)
    N = len(docs)
    avgdl = sum(len(d["tokens"]) for d in docs) / max(N, 1)

    # Document frequency (df): how many docs contain each term
    df = {}
    for d in docs:
        for term in set(d["tokens"]):
            df[term] = df.get(term, 0) + 1

    scored = []
    for d in docs:
        doc_len = len(d["tokens"])
        tf_map = {}
        for t in d["tokens"]:
            tf_map[t] = tf_map.get(t, 0) + 1

        score = 0.0
        for term in q_tokens:
            if term not in tf_map:
                continue
            tf = tf_map[term]
            # Standard BM25 IDF formula
            idf = math.log((N - df[term] + 0.5) / (df[term] + 0.5) + 1.0)
            denom = tf + k1 * (1 - b + b * (doc_len / avgdl))
            score += idf * ((tf * (k1 + 1)) / denom)

        scored.append((score, d))

    # Sort highest score first
    scored.sort(key=lambda x: x[0], reverse=True)
    return [d for _, d in scored[:top_k]]


def call_llm(system, user, model=MODEL):
    """Returns (answer_text, input_tokens, output_tokens) from real API usage."""
    response = client.models.generate_content(
        model=model,
        contents=user,
        config=types.GenerateContentConfig(system_instruction=system),
    )
    u = response.usage_metadata
    tok_out = (u.candidates_token_count or 0) + (u.thoughts_token_count or 0)
    return response.text or "", u.prompt_token_count, tok_out


def answer(question, docs, top_k=3):
    start = time.time()
    top_docs = retrieve_bm25(question, docs, top_k=top_k)
    kb_chunk = "\n\n".join(d["text"] for d in top_docs)
    retrieved_ids = [os.path.basename(d["path"]) for d in top_docs]

    text, tok_in, tok_out = call_llm(SYSTEM_PROMPT.format(kb=kb_chunk), question)
    return {
        "question": question,
        "retrieved": retrieved_ids,
        "answer": text,
        "input_tokens": tok_in,
        "output_tokens": tok_out,
        "latency_s": round(time.time() - start, 2),
    }


if __name__ == "__main__":
    docs = load_kb_docs()
    questions = [
        q.strip() for q in open("eval/questions.txt", encoding="utf-8") if q.strip()
    ]
    results = []
    for q in questions:
        results.append(answer(q, docs, top_k=3))
        print(len(results), "ok ->", results[-1]["retrieved"])
        time.sleep(5)  # free-tier rate limit; outside the latency timer

    with open("results_mine.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print("done:", len(results), "questions")