# Daily Brew: Brew Buddy + Order Lookup (take-home)

## Project
Two parts:
- Part B: Brew Buddy, a customer-support assistant. Baseline sends the whole
  KB each call; goal is cheaper answers with equal quality, measured.
- Part C: internal "Where is my order?" tool (search, suggested replies, flags).

## Structure
- kb/            knowledge base entries (one entry per file)
- eval/          questions.txt, expected.md
- baseline.py    given starter code. Do NOT replace or rewrite it.
- brewbuddy.py   my improved version (BM25 retrieval)
- order_tool/    Part C code, orders.csv, tickets.csv
- ai-logs/       exported AI session logs
- results_*.json outputs from eval runs

## Stack
Python 3.13, venv, Gemini free tier via google-genai.
Keys live in .env only (loaded at runtime). Never hardcode keys.
.env.example lists variable names with empty values.

## How to run
(update as we build)
- python baseline.py
- python brewbuddy.py

## Rules for the AI
- Work one small step at a time; explain what and why before code.
- Keep code simple, commented, beginner-readable. I must understand every line.
- Do NOT add libraries or features without asking me first.
- Build on baseline.py; never replace it.
- All token/cost numbers must come from real API usage metadata. Never invent numbers.
- Never print, log or commit API keys.
- When I paste an error, help me find the root cause, not just a patch.
- If unsure about something, say so instead of guessing.