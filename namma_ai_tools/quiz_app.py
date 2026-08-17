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
    # Attempt to call Google Generative AI (Gemini/Text-Bison) if configured in st.secrets
    api_key = st.secrets.get("GEMINI_API_KEY") if "GEMINI_API_KEY" in st.secrets else st.secrets.get("GEN_API_KEY")
    if not api_key:
        st.error("No Gemini API key found in `st.secrets`. Falling back to local generator.")
        return generate_quiz_from_text_local(text, n)
    try:
        import google.generativeai as genai
    except Exception:
        st.error("`google-generativeai` package not installed. Falling back to local generator.")
        return generate_quiz_from_text_local(text, n)
    try:
        genai.configure(api_key=api_key)
        prompt = (
            f"Generate {n} multiple-choice questions (A-D) from the text below. "
            "Return JSON array with objects: question, options (list of 4), answer (letter A-D), explanation. "
            f"Text:\n{text[:3000]}"
        )
        resp = genai.generate_text(model="text-bison-1", input=prompt)
        # resp may have .text or .result
        raw = getattr(resp, 'text', None) or getattr(resp, 'output', None) or str(resp)
        # try to extract JSON from the response
        m = re.search(r"\[\s*\{(.*)\}\s*\]", raw, re.S)
        if m:
            json_text = raw[m.start(): m.end()]
            return json.loads(json_text)
        else:
            # fallback: return local
            return generate_quiz_from_text_local(text, n)
    except Exception as e:
        st.error(f"Gemini request failed: {e}\nFalling back to local generator.")
        return generate_quiz_from_text_local(text, n)

def main():
    st.title("Namma: AI Quiz & Flashcard Generator")
    st.write("Upload a textbook PDF and generate multiple-choice quizzes.")

    with st.sidebar:
        model_choice = st.selectbox("Generator", ["Local (no API)", "Gemini (requires API key)"])
        num_questions = st.slider("Number of questions", 3, 15, 7)

    uploaded = st.file_uploader("Upload PDF file", type=["pdf"])
    if uploaded is not None:
        with st.spinner("Extracting text..."):
            # pdfplumber needs a file-like object; streamlit gives BytesIO
            uploaded.seek(0)
            text = extract_text_from_pdf(io.BytesIO(uploaded.read()))
        if not text:
            st.error("Couldn't extract text from the uploaded PDF.")
            return
        st.subheader("Preview of extracted text (first 500 chars)")
        st.write(text[:500] + "...")

        if st.button("Generate Quiz"):
            with st.spinner("Generating questions..."):
                if model_choice.startswith("Gemini"):
                    questions = generate_quiz_with_gemini(text, num_questions)
                else:
                    questions = generate_quiz_from_text_local(text, num_questions)
            if not questions:
                st.warning("No questions were generated.")
                return

            st.success(f"Generated {len(questions)} questions")
            answers = {}
            for i, q in enumerate(questions):
                st.markdown(f"**Q{i+1}. {q['question']}**")
                choice = st.radio(f"Select answer {i}", [f"{chr(ord('A')+j)}. {opt}" for j, opt in enumerate(q['options'])], key=f"q_{i}")
                answers[i] = choice[0]

            if st.button("Submit Answers"):
                score = 0
                for i, q in enumerate(questions):
                    user = answers.get(i)
                    if user == q['answer']:
                        score += 1
                st.metric("Score", f"{score} / {len(questions)}")

            # allow downloading
            out = json.dumps(questions, ensure_ascii=False, indent=2)
            st.download_button("Download quiz JSON", data=out, file_name="quiz.json", mime="application/json")

    else:
        st.info("Upload a PDF on the left to begin.")

if __name__ == '__main__':
    main()
