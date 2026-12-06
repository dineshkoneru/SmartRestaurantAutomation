# AI Restaurant Ordering (Phase 1)

## Step 1: Install (Windows, in your project folder)
    python -m venv venv
    venv\Scripts\activate
    pip install -r requirements.txt

## Step 2: Get a free Gemini API key
Create one at https://aistudio.google.com/apikey, then in the same terminal:
    set GEMINI_API_KEY=your_key_here
(PowerShell: $env:GEMINI_API_KEY="your_key_here")

## Step 3: Run
    python db.py
    streamlit run app.py

## Files
- db.py        menu + orders database (SQLite)
- ordering.py  AI logic and validation (LLM never sets prices)
- app.py       customer chat page