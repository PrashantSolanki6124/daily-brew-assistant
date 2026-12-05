# AI Notes: Mistakes Caught & Decisions Made

## 3 Places Where the AI Was Wrong or Sub-Optimal (and How I Caught & Fixed Them)

1. **Mismatched Environment Variable Name in `baseline.py`**
   * **What happened:** While implementing `call_llm` in `baseline.py`, the AI wrote `BIG_MODEL = os.getenv("GEMINI_BIG_MODEL")`, even though Step 2 had configured `.env` and `.env.example` with `GEMINI_MODEL`.
   * **How I caught it:** Reviewed the generated file against `.env.example` before running it; `GEMINI_BIG_MODEL` would have resolved to `None` and failed at runtime.
   * **Fix:** Changed the variable to `os.getenv("GEMINI_MODEL")` so `.env` matched and both baseline and retrieval ran on the exact same model.

2. **Wrong Shell & Timeline Assumptions During Initial Setup**
   * **What happened:** The AI initially generated a 5-day schedule and gave Unix/Git Bash commands (`grep`, `pip freeze | grep`, heredocs) while my VS Code terminal defaulted to Windows PowerShell, and skipped creating `venv` in the newly moved project folder.
   * **How I caught it:** PowerShell rejected the bash commands, and I checked my actual submission deadline (<24 hours) and folder path.
   * **Fix:** Switched the integrated terminal to Git Bash, created and activated `venv` explicitly before installing packages, and had the AI compress the plan to prioritize mandatory deliverables first.

3. **Running `lookup.py` Before Database Initialization (`no such table: orders`)**
   * **What happened:** When testing Part C, running `lookup.py` before `generate_data.py` caused `sqlite3.connect("order_tool/orders.db")` to silently create an empty `.db` file and crash with `sqlite3.OperationalError: no such table: orders`.
   * **How I caught it:** Hit the traceback when searching `DB10231` on the first run.
   * **Fix:** Ran `python order_tool/generate_data.py` first to populate `orders.csv`, `tickets.csv`, and the indexed SQLite tables before launching `lookup.py`.

---

## 1 Decision I Made Against the AI's Suggestion (and Why)

* **Using the Same Model (`gemini-3.5-flash-lite`) for Both Baseline and Improved Versions Instead of Mixing Two Models:**
  * **AI's suggestion:** Use a larger model (`GEMINI_BIG_MODEL`) for `baseline.py` and a smaller model for `brewbuddy.py`, plus add a 3-row comparison table.
  * **My decision:** I ran both `baseline.py` and `brewbuddy.py` on the **exact same model** (`gemini-3.5-flash-lite`) and kept a clean 2-row comparison table.
  * **Why:** Changing both the retrieval method and the model at the same time mixes two variables, making it impossible to prove how much token and cost reduction came specifically from BM25 retrieval. Keeping the model constant made the measurement honest and controlled.