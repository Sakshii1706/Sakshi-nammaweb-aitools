# Namma AI Quiz Generator

This is a Streamlit app that generates multiple-choice quizzes from an uploaded PDF textbook.

Features
- Upload a PDF and extract text (uses `pdfplumber`)
- Local rule-based quiz generation (works without any API key)
- Optional Gemini/Text-Bison integration (requires `GEMINI_API_KEY` or `GEN_API_KEY` in `st.secrets` and `google-generativeai` installed)
- Download generated quiz as JSON and take the quiz in-browser

Quick start (local)

1. Create a virtual environment and install dependencies:

```bash
python -m venv .venv
source .venv/bin/activate  # or .venv\Scripts\activate on Windows
pip install -r requirements.txt
```

2. Run the app:

```bash
streamlit run quiz_app.py
```

Deployment notes
- Do NOT commit API keys to GitHub. When deploying to Streamlit Community Cloud, set `GEMINI_API_KEY` or `GEN_API_KEY` in the app's Secrets.
- If you enable Gemini, make sure `google-generativeai` is available in `requirements.txt` and the model name in the code matches the one you want to use.

Next steps
- Improve question quality using a stronger prompt to Gemini
- Add flashcard exports and spaced-repetition scheduling
- Add audio readout using `gtts` or `edge-tts`
