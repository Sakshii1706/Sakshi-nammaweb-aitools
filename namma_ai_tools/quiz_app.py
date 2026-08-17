import streamlit as st
import io
import re
import random
import json
try:
    import pdfplumber
except Exception:
    pdfplumber = None

st.set_page_config(page_title="Namma Quiz Generator", layout="wide")

def extract_text_from_pdf(uploaded_file):
    if pdfplumber:
        text = []
        with pdfplumber.open(uploaded_file) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text()
                if page_text:
                    text.append(page_text)
        return "\n".join(text)
    else:
        # fallback: try reading raw bytes and naive split
        try:
            data = uploaded_file.read().decode("utf-8", errors="ignore")
            return data
        except Exception:
            return ""

def split_sentences(text):
    # naive sentence splitter
    candidates = re.split(r'(?<=[.!?])\s+', text.replace('\n', ' '))
    candidates = [s.strip() for s in candidates if len(s.strip()) > 30]
    return candidates


def clean_text(text: str) -> str:
    """Clean common PDF extraction noise while preserving real content."""
    if not text:
        return text
    # normalize newlines and spaces
    text = text.replace('\r\n', '\n').replace('\r', '\n')
    # remove common editor signatures like 'indd'
    text = re.sub(r'(?i)\bindd\b', '', text)
    # remove timestamps and dates
    text = re.sub(r'\b\d{1,2}[-/]\w{3,9}[-/]\d{2,4}\b', ' ', text)
    text = re.sub(r'\b\d{1,2}:\d{2}:\d{2}(?:\s?[AP]M)?\b', ' ', text)
    # collapse runs of punctuation and repeated digits >=3 to single
    text = re.sub(r'([\d\W])\1{2,}', r"\1", text)
    # collapse long repeated letters (3 or more)
    text = re.sub(r'(\w)\1{2,}', r'\1', text)
    # split into lines and filter
    lines = [ln.strip() for ln in text.split('\n')]
    filtered = []
    counts = {}
    for ln in lines:
        if not ln:
            continue
        # skip lines that are only digits or digits with punctuation
        if re.fullmatch(r'[\d\s\-_.]{1,8}', ln):
            continue
        # skip lines that look like file signatures/dates
        if re.search(r'\b\d{2,4}[\-\/]\d{1,2}[\-\/]\d{1,2}\b', ln):
            continue
        # skip lines with too many non-letter characters
        non_letters = len(re.findall(r'[^A-Za-z\s]', ln))
        if non_letters / max(1, len(ln)) > 0.4:
            continue
        filtered.append(ln)
        counts[ln] = counts.get(ln, 0) + 1
    # remove repeated headers/footers that appear more than twice
    final_lines = []
    for ln in filtered:
        if counts.get(ln, 0) > 2 and len(ln) < 60:
            continue
        final_lines.append(ln)
    cleaned = '\n'.join(final_lines)
    # remove excessive blank lines and collapse long whitespace
    cleaned = re.sub(r'\n{2,}', '\n\n', cleaned)
    cleaned = re.sub(r'[ \t]{2,}', ' ', cleaned)
    return cleaned.strip()

def generate_quiz_from_text_local(text, n=5):
    sentences = split_sentences(text)
    if not sentences:
        return []
    random.shuffle(sentences)
    questions = []
    all_words = re.findall(r"\w+", text)
    for s in sentences[: n * 3]:
        words = re.findall(r"\w+", s)
        # prefer capitalized / proper-looking words, else long words
        cap_words = [w for w in words if w[0].isupper() and len(w) > 3]
        long_words = cap_words or [w for w in words if len(w) > 6]
        if not long_words:
            continue
        answer = random.choice(long_words)
        question_text = s.replace(answer, "_____", 1)
        # create distractors by picking other long words or scrambling
        distractors = set()
        tries = 0
        while len(distractors) < 3 and tries < 50:
            tries += 1
            cand = random.choice(all_words)
            if cand.lower() != answer.lower() and len(cand) > 3:
                distractors.add(cand)
        distractors = list(distractors)[:3]
        options = distractors + [answer]
        random.shuffle(options)
        correct_letter = chr(ord('A') + options.index(answer))
        questions.append({
            "question": question_text,
            "options": options,
            "answer": correct_letter,
            "answer_text": answer,
            "explanation": "Auto-generated local question"
        })
        if len(questions) >= n:
            break
    return questions


def generate_quiz_with_gemini(text, n=5):
    api_key = st.secrets.get("GEMINI_API_KEY", "")
    if not api_key:
        st.error("No Gemini API key found in `st.secrets`. Falling back to local generator.")
        return generate_quiz_from_text_local(text, n)
    try:
        from google import genai
        from google.genai import types
    except Exception:
        st.error("`google-genai` package not installed. Falling back to local generator.")
        return generate_quiz_from_text_local(text, n)
    try:
        client = genai.Client(api_key=api_key)
        prompt = (
            f"You are an exam question generator for school textbooks. "
            f"Generate exactly {n} multiple-choice questions (A-D) based ONLY on the provided textbook excerpt. "
            "Do NOT use outside knowledge or invent facts beyond the text. Do NOT copy any existing questions from the text. "
            "Return ONLY a JSON array of objects with these fields: \n"
            "{\n  \"question\": string,\n  \"options\": [string,string,string,string],\n  \"answer\": one of \"A\"/\"B\"/\"C\"/\"D\",\n  \"explanation\": string\n}\n"
            "Ensure options are plausible distractors and the correct answer is indicated by the letter. "
            f"Text:\n```{text[:15000]}```"
        )
        response = client.models.generate_content(
            model="gemini-3.6-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json"
            )
        )
        raw = getattr(response, 'text', None) or getattr(response, 'output', None) or str(response)
        # Attempt to find JSON in the response; try common wrappers
        m = re.search(r'\[\s*\{.*?\}\s*\]', raw, re.S)
        if m:
            json_text = raw[m.start(): m.end()]
            try:
                return json.loads(json_text)
            except Exception:
                pass
        m2 = re.search(r'```json\s*(\[.*?\])\s*```', raw, re.S)
        if m2:
            try:
                return json.loads(m2.group(1))
            except Exception:
                pass
        return generate_quiz_from_text_local(text, n)
    except Exception as e:
        st.error(f"Gemini request failed: {e}\nFalling back to local generator.")
        return generate_quiz_from_text_local(text, n)


def render_quiz(questions):
    """Render quiz UI from a questions list stored in session_state.
    Uses `answer_{i}` keys in `st.session_state` to persist per-question selections.
    """
    # prepare flashcards export data
    flashcards = []
    for i, q in enumerate(questions):
        flashcards.append({
            "question": q.get('question',''),
            "answer": q.get('answer_text', q.get('options')[ord(q.get('answer','A')) - ord('A')] if q.get('answer') else ''),
            "explanation": q.get('explanation','')
        })
        st.markdown(f"**Q{i+1}. {q['question']}**")
        # radio with a placeholder so no option is selected by default
        opts = [f"{chr(ord('A')+j)}. {opt}" for j, opt in enumerate(q['options'])]
        radio_opts = ["-- Select --"] + opts
        sel = st.radio(f"", radio_opts, key=f"answer_{i}")
        # determine user's chosen letter or None
        user_choice = None if sel == "-- Select --" else sel[0]

        # feedback: show colored indicators only after user selects a real option
        if user_choice is None:
            # show neutral options (no feedback)
            for lbl in opts:
                st.write(f"⚪ {lbl}")
        else:
            correct = q.get('answer')
            for j, opt in enumerate(q['options']):
                letter = chr(ord('A')+j)
                label = f"{letter}. {opt}"
                if letter == user_choice:
                    if user_choice == correct:
                        st.write(f"🟢 {label}")
                    else:
                        st.write(f"🔴 {label}")
                elif letter == correct:
                    # reveal correct answer if user selected wrong
                    if user_choice != correct:
                        st.write(f"🟢 {label}")
                    else:
                        st.write(f"⚪ {label}")
                else:
                    st.write(f"⚪ {label}")

    # Submit Answers button gathers from session_state
    if st.button("Submit Answers"):
        score = 0
        for i, q in enumerate(questions):
            sel = st.session_state.get(f"answer_{i}", "-- Select --")
            user = None if sel == "-- Select --" else sel[0]
            correct = q.get('answer')
            if user == correct:
                score += 1
                st.success(f"Q{i+1}: Correct")
            else:
                idx = ord(correct) - ord('A') if correct and len(correct) == 1 else None
                correct_text = q['options'][idx] if idx is not None and 0 <= idx < len(q['options']) else q.get('answer_text', '')
                st.error(f"Q{i+1}: Incorrect — Correct: {correct} ({correct_text})")
                if q.get('explanation'):
                    st.write(f"Explanation: {q['explanation']}")
        st.metric("Score", f"{score} / {len(questions)}")

    # allow downloading quiz JSON
    out = json.dumps(questions, ensure_ascii=False, indent=2)
    st.download_button("Download quiz JSON", data=out, file_name="quiz.json", mime="application/json")
    # flashcards export (JSON & CSV)
    flash_json = json.dumps(flashcards, ensure_ascii=False, indent=2)
    st.download_button("Download flashcards (JSON)", data=flash_json, file_name="flashcards.json", mime="application/json")
    # CSV
    try:
        import csv
        from io import StringIO
        sio = StringIO()
        writer = csv.writer(sio)
        writer.writerow(["question","answer","explanation"])
        for f in flashcards:
            writer.writerow([f.get('question',''), f.get('answer',''), f.get('explanation','')])
        st.download_button("Download flashcards (CSV)", data=sio.getvalue(), file_name="flashcards.csv", mime="text/csv")
    except Exception:
        pass

def main():
    st.title("Namma: AI Quiz & Flashcard Generator")
    st.write("Upload a textbook PDF and generate multiple-choice quizzes.")

    with st.sidebar:
        model_choice = st.selectbox("Generator", ["Local (no API)", "Gemini (requires API key)"])
        num_questions = st.slider("Number of questions", 3, 15, 7)

    # session state initialization for quiz and persistence across reruns
    if "quiz" not in st.session_state:
        st.session_state.quiz = None
    if "uploaded_bytes" not in st.session_state:
        st.session_state.uploaded_bytes = None
    if "cleaned_text" not in st.session_state:
        st.session_state.cleaned_text = None
    uploaded = st.file_uploader("Upload PDF file", type=["pdf"])
    if uploaded is not None:
        # persist uploaded bytes so they survive reruns
        uploaded.seek(0)
        data = uploaded.read()
        st.session_state.uploaded_bytes = data
        with st.spinner("Extracting text..."):
            text = extract_text_from_pdf(io.BytesIO(data))
        if not text:
            st.error("Couldn't extract text from the uploaded PDF.")
            return
        cleaned = clean_text(text)
        st.session_state.cleaned_text = cleaned
        st.subheader("Preview of cleaned extracted text (first 500 chars)")
        st.write(cleaned[:500] + "...")

        # Generate quiz and store in session_state so it persists across reruns
        if st.button("Generate Quiz"):
            with st.spinner("Generating questions..."):
                if model_choice.startswith("Gemini"):
                    questions = generate_quiz_with_gemini(cleaned, num_questions)
                else:
                    questions = generate_quiz_from_text_local(cleaned, num_questions)
            if not questions:
                st.warning("No questions were generated.")
                return

            st.session_state.quiz = questions
            # initialize per-question answer keys to placeholder
            for i in range(len(questions)):
                st.session_state.setdefault(f"answer_{i}", "-- Select --")
            st.success(f"Generated {len(questions)} questions")

        # If a quiz exists in session_state, render it via helper
        if st.session_state.quiz:
            render_quiz(st.session_state.quiz)

    else:
        st.info("Upload a PDF on the left to begin.")

    # If a quiz was previously generated, render it even when uploader is not active
    if st.session_state.get("quiz"):
        render_quiz(st.session_state.quiz)

if __name__ == '__main__':
    main()
