# Daily Brew: Brew Buddy + Order Lookup

Take-home assignment implementing:
- **Part B:** Cost-optimized Brew Buddy customer-support assistant using BM25 retrieval (`brewbuddy.py`) compared against the full-KB baseline (`baseline.py`).
- **Part C:** Internal "Where is my order?" CLI tool for support staff (`order_tool/lookup.py`) backed by CSV + indexed SQLite.

---

## Setup (under 5 minutes)

1. Clone the repository and open the folder:
   `git clone [https://github.com/PrashantSolanki6124/daily-brew-assistant.git](https://github.com/PrashantSolanki6124/daily-brew-assistant.git) && cd daily-brew-assistant`
2. Create and activate a virtual environment:
   `python -m venv venv && source venv/Scripts/activate` (use `venv\Scripts\activate` in Windows CMD)
3. Install dependencies:
   `pip install -r requirements.txt`
4. Copy `.env.example` to `.env` and set `GEMINI_API_KEY` and `GEMINI_MODEL=gemini-3.5-flash-lite`.
5. Run Part B (Brew Buddy):
   `python baseline.py` and `python brewbuddy.py`
6. Run Part C (Order Lookup Tool):
   `python order_tool/generate_data.py` and `python order_tool/lookup.py`

---

## Part B: Brew Buddy Results

### Technique Chosen & Why
I implemented **BM25 retrieval** (`top_k=3`) in `brewbuddy.py` using pure Python (`math`, `re`) with zero extra dependencies. Instead of sending all 17 KB documents on every query, BM25 ranks entries by term frequency, inverse document frequency, and document length, sending only the top 3 matching entries.

### Measured Results (`gemini-3.5-flash-lite`, 15 eval questions)

| Version | Avg input tokens | Avg output tokens | Est. cost per 1,000 questions (₹) | Avg latency (s) | Good answers (out of 15) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Baseline** | 1187.2 | 33.9 | ₹37.48 | 4.47 | 14 |
| **Mine (BM25 top-3)** | 282.9 | 42.7 | ₹16.29 | 4.31 | 14 |

* **Input token reduction:** **76.2%** fewer input tokens (`1187.2` -> `282.9`).
* **Cost formula:**
  `Cost per 1,000 questions (₹) = ((Avg_Input * 1000 / 1,000,000) * $0.30 + (Avg_Output * 1000 / 1,000,000) * $2.50) * 85`
  *(Actual spend during testing was ₹0 on the Gemini free tier; estimated paid-tier cost uses `gemini-3.5-flash-lite` list rates of $0.30/1M input and $2.50/1M output at 1 USD = ₹85, including `thoughts_token_count` in output tokens.)*
* **Quality observation:** Both scored **14/15**. Baseline missed the `2–6°C` temperature detail on Q2 when reading all 17 entries at once, whereas BM25 missed Q7 (`"cold brew kitne din chalega?"`) because lexical keyword overlap couldn't map Hinglish phrasing to English storage terms (`kb-001.txt`).

### Bonus: Multi-Country Expansion (Dubai Launch)
To support Dubai (AED pricing, local delivery timelines, and English/Arabic customers) without duplicating code, I would separate market settings into a config file (`config/dubai.json` vs `config/india.json`) defining currency, shipping SLAs, support hours, and KB folder path (`kb/ae/` vs `kb/in/`), while keeping shared global policies (like `health-safety`) in `kb/common/`. At runtime, `COUNTRY=ae` selects the right config and KB folder, and the system prompt instructs Brew Buddy to reply in the customer's language (English or Arabic).

---

## Part C: Order Lookup Tool

* `order_tool/generate_data.py`: Preserves the 4 starter orders and 2 starter tickets, expands `orders.csv` to 1,000 realistic rows and `tickets.csv` to 24 rows, and builds `order_tool/orders.db` with B-tree indexes.
* `order_tool/lookup.py`: Interactive CLI to:
  1. Search by **Phone, Order ID, or AWB** and display all orders for that customer **newest first**.
  2. View **open tickets**, auto-generate a status-aware **suggested reply** (`packed` / `shipped` / `delivered` / `returned`), and **edit before sending/closing**.
  3. Flag orders **shipped > 7 days ago and still undelivered**, and customers with **> 1 open ticket**.

### If we had 1 lakh (100,000) orders, would search still be fast?
Yes, with SQLite indexes it stays fast (under a few milliseconds), whereas scanning `orders.csv` line-by-line would be O(N) and slow down linearly as data grows. In `generate_data.py`, I created **B-tree indexes** on `customer_phone` (`idx_orders_phone`) and `awb` (`idx_orders_awb`), alongside the primary key index on `order_id`. B-tree indexes give **O(log N)** lookup time—for 1,00,000 rows, log2(100,000) is ~17 comparisons instead of 1,00,000 row scans.

---

## What I Would Do With Another Week

1. **Hybrid Retrieval (BM25 + Embeddings):** Combine BM25 with multilingual embeddings so Hinglish queries like *"cold brew kitne din chalega?"* (which failed lexical BM25 on Q7) match English KB documents semantically.
2. **Deterministic Order-Status Fast Path:** Detect order-status queries and route them directly to `orders.db` without an LLM call, cutting cost and latency to zero for tracking questions.
3. **Always-Include Safety Rule + LLM-as-Judge:** Pin `kb-003.txt` (medical safety) in the system prompt regardless of retrieval rank, and automate evaluation with an LLM-as-judge script alongside human review.