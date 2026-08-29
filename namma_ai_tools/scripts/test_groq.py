import streamlit as st
from groq import Groq


print("================================")
print("GROQ MODEL ACCESS TEST")
print("================================")


# ---------------------------------------------------------
# Load key from Streamlit secrets
# ---------------------------------------------------------

try:
    api_key = st.secrets.get("GROQ_API_KEY")
except Exception as e:
    print("Could not read Streamlit secrets.")
    print(repr(e))
    raise SystemExit(1)


print(
    "Key loaded:",
    bool(api_key)
)


if not api_key:
    print()
    print("ERROR: GROQ_API_KEY was not found.")
    raise SystemExit(1)


print(
    "Key prefix:",
    api_key[:8] + "..."
)


# ---------------------------------------------------------
# Create Groq client
# ---------------------------------------------------------

try:

    client = Groq(
        api_key=api_key
    )

except Exception as e:

    print()
    print("Could not create Groq client.")
    print(repr(e))
    raise SystemExit(1)


# ---------------------------------------------------------
# List models available to THIS API KEY
# ---------------------------------------------------------

print()
print("================================")
print("MODELS AVAILABLE TO THIS KEY")
print("================================")


try:

    models = client.models.list()

    model_ids = sorted(
        model.id
        for model in models.data
    )

    if not model_ids:

        print(
            "No models were returned."
        )

    else:

        for model_id in model_ids:
            print(
                model_id
            )

except Exception as e:

    print()
    print(
        "MODEL LIST FAILED:"
    )
    print(
        repr(e)
    )

    raise SystemExit(1)


# ---------------------------------------------------------
# Try a small list of candidate models automatically
# ---------------------------------------------------------

candidates = [
    "openai/gpt-oss-20b",
    "openai/gpt-oss-120b",
    "llama-3.1-8b-instant",
    "llama-3.3-70b-versatile",
    "meta-llama/llama-4-scout-17b-16e-instruct",
    "meta-llama/llama-4-maverick-17b-128e-instruct",
]


available_set = set(
    model_ids
)


print()
print("================================")
print("TESTING ACCESSIBLE CANDIDATES")
print("================================")


working_model = None


for model_name in candidates:

    print()
    print(
        "Testing:",
        model_name
    )

    if model_name not in available_set:

        print(
            "NOT AVAILABLE TO THIS KEY"
        )

        continue

    try:

        response = (
            client.chat.completions.create(
                model=model_name,
                messages=[
                    {
                        "role": "user",
                        "content": (
                            "Reply with exactly "
                            "the word SUCCESS."
                        ),
                    }
                ],
                temperature=0,
                max_completion_tokens=10,
            )
        )

        answer = (
            response
            .choices[0]
            .message
            .content
        )

        print(
            "WORKS:"
        )

        print(
            answer
        )

        working_model = model_name

        break

    except Exception as e:

        print(
            "FAILED:"
        )

        print(
            repr(e)
        )


# ---------------------------------------------------------
# Final result
# ---------------------------------------------------------

print()
print("================================")
print("FINAL RESULT")
print("================================")


if working_model:

    print(
        "WORKING MODEL:"
    )

    print(
        working_model
    )

    print()
    print(
        "Use this model in quiz_app.py:"
    )

    print(
        f'GROQ_MODEL = "{working_model}"'
    )

else:

    print(
        "NO CANDIDATE MODEL WORKED."
    )

    print()
    print(
        "The API key is valid, but the "
        "Groq project may have model "
        "restrictions or account-level access "
        "limitations."
    )

print("================================")