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
- Do NOT commit API keys to GitHub. Use Streamlit's Secrets or a local `secrets.toml`.
- When deploying to Streamlit Community Cloud (https://share.streamlit.io):
	1. Create a GitHub repository and push this project.
	2. In Streamlit, click "New app", connect your GitHub repo and choose the branch and file `namma_ai_tools/quiz_app.py`.
	3. Add Secrets in the app settings for any API keys (for Gemini use `GEMINI_API_KEY` or `GEN_API_KEY`).
	4. Set the app's Python packages via `requirements.txt` in the repo.

Local secrets (for development)
- Create a local file at `%userprofile%\\.streamlit\\secrets.toml` (Windows) or `~/.streamlit/secrets.toml` (Linux/macOS) with:

```toml
[general]
GEMINI_API_KEY = "your_key_here"
```

or use environment variables when running locally.

Streamlit Cloud notes
- Streamlit will install dependencies from `requirements.txt`. Make sure `google-generativeai` is listed if you plan to use Gemini.
- On Streamlit Cloud's app page, open "Settings" → "Secrets" and paste your API key as `GEMINI_API_KEY`.

README: deployment commands (example)

```bash
# create repo locally and push (replace <your-github-url>)
git remote add origin https://github.com/<your-username>/sakshi-nammaweb-ai-tools.git
git branch -M main
git push -u origin main
```

Next steps
- Improve question quality using a stronger prompt to Gemini.
- Add spaced-repetition flashcards and per-question timers.
- Polish TTS voices and add a "play all" option.
