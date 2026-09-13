import os
import json

from flask import Flask, render_template, request, jsonify
from pypdf import PdfReader
from dotenv import load_dotenv
from google import genai


# ==============================
# LOAD ENVIRONMENT VARIABLES
# ==============================

load_dotenv()


# ==============================
# CREATE FLASK APP
# ==============================

app = Flask(__name__)


# ==============================
# GEMINI CLIENT
# ==============================

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)


# ==============================
# HOME PAGE
# ==============================

@app.route("/")
def home():

    return render_template("index.html")


# ==============================
# SUMMARIZE STUDY MATERIAL
# ==============================

@app.route("/summarize", methods=["POST"])
def summarize():

    data = request.get_json()

    material = data.get(
        "material",
        ""
    ).strip()


    if not material:

        return jsonify({
            "summary": "Please enter some study material."
        }), 400


    prompt = f"""
You are an AI Study Assistant.

Summarize the following study material in simple language.

Use:
- Clear headings
- Bullet points
- Important concepts
- Definitions
- Examples

Study material:
{material}
"""


    response = client.models.generate_content(
        model="gemini-3.6-flash",
        contents=prompt
    )


    return jsonify({
        "summary": response.text
    })


# ==============================
# ASK QUESTION FROM STUDY MATERIAL
# ==============================

@app.route("/ask", methods=["POST"])
def ask():

    question = request.form.get(
        "question",
        ""
    ).strip()


    material = request.form.get(
        "material",
        ""
    ).strip()


    if not question:

        return "Please enter a question."


    if not material:

        return "Please enter or upload some study material first."


    prompt = f"""
You are an AI Study Assistant.

Answer the student's question using ONLY the study material provided below.

Study material:
{material}

Student question:
{question}

Instructions:
- Give a simple and clear explanation.
- Use important points from the study material.
- Give an example when useful.
- Do not invent information that is not supported by the study material.
- If the answer is not available in the study material, say:

"This information is not available in the provided study material."
"""


    response = client.models.generate_content(
        model="gemini-3.6-flash",
        contents=prompt
    )


    return response.text


# ==============================
# GENERATE INTERACTIVE QUIZ
# ==============================

@app.route("/quiz", methods=["POST"])
def quiz():

    data = request.get_json()

    material = data.get(
        "material",
        ""
    ).strip()


    if not material:

        return jsonify({
            "quiz": []
        }), 400


    prompt = f"""
You are an AI Study Assistant.

Create exactly 5 multiple-choice questions from the study material.

Return ONLY valid JSON in this exact format:

[
  {{
    "question": "Question text",
    "options": [
      "Option A",
      "Option B",
      "Option C",
      "Option D"
    ],
    "answer": "Option A"
  }}
]

Rules:
- Create exactly 5 questions.
- Each question must have exactly 4 options.
- The answer must exactly match one of the options.
- Do not add Markdown.
- Do not add explanations outside the JSON.
- Use only the provided study material.

Study material:
{material}
"""


    response = client.models.generate_content(
        model="gemini-3.6-flash",
        contents=prompt
    )


    try:

        quiz_data = json.loads(
            response.text
        )


        return jsonify({
            "quiz": quiz_data
        })


    except Exception as e:

        print("Quiz Error:", e)


        return jsonify({

            "quiz": [],

            "error":
                "Could not create quiz. Please try again."

        }), 500


# ==============================
# UPLOAD PDF
# ==============================

@app.route("/upload_pdf", methods=["POST"])
def upload_pdf():

    # Check if file exists

    if "file" not in request.files:

        return jsonify({
            "error": "No file uploaded."
        }), 400


    file = request.files["file"]


    # Check filename

    if file.filename == "":

        return jsonify({
            "error": "Please select a PDF file."
        }), 400


    # Check PDF extension

    if not file.filename.lower().endswith(".pdf"):

        return jsonify({
            "error": "Only PDF files are allowed."
        }), 400


    try:

        # Read PDF

        reader = PdfReader(file)


        text = ""


        # Extract text from every page

        for page in reader.pages:

            page_text = page.extract_text()


            if page_text:

                text += page_text + "\n"


        # Check extracted text

        if not text.strip():

            return jsonify({
                "error":
                    "Could not extract text from this PDF."
            }), 400


        # Return extracted text

        return jsonify({

            "message":
                "PDF uploaded successfully.",

            "text":
                text

        })


    except Exception as e:

        print(
            "PDF Error:",
            e
        )


        return jsonify({

            "error":
                "Could not read the PDF."

        }), 500


# ==============================
# RUN APPLICATION
# ==============================

if __name__ == "__main__":

    app.run(
        debug=True
    )