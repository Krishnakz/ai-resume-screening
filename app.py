import os
import json
import math

from flask import Flask, render_template, request, jsonify
from dotenv import load_dotenv
from werkzeug.exceptions import RequestEntityTooLarge
from pypdf import PdfReader
from google import genai
from google.genai import types


# ==========================================
# LOAD ENVIRONMENT VARIABLES
# ==========================================

load_dotenv()


# ==========================================
# FLASK APP
# ==========================================

app = Flask(__name__)

# Maximum upload size: 16 MB
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024


# ==========================================
# GEMINI CONFIGURATION
# ==========================================

API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    raise ValueError(
        "GEMINI_API_KEY not found. "
        "Please add your API key to the .env file."
    )


# Use model from .env
# Default fallback model
GEMINI_MODEL = os.getenv(
    "GEMINI_MODEL",
    "gemini-2.5-flash"
)


# Create Gemini client
client = genai.Client(
    api_key=API_KEY
)


# ==========================================
# PDF TEXT EXTRACTION
# ==========================================

def extract_pdf_text(pdf_file):

    try:
        reader = PdfReader(pdf_file)

        text = ""

        for page in reader.pages:

            page_text = page.extract_text()

            if page_text:
                text += page_text + "\n"

        return text.strip()

    except Exception as e:

        raise Exception(
            f"Unable to read PDF: {str(e)}"
        )


# ==========================================
# HOME PAGE
# ==========================================

@app.route("/")
def home():

    return render_template(
        "index.html"
    )


# ==========================================
# ANALYZE RESUMES
# ==========================================

@app.route("/analyze", methods=["POST"])
def analyze_resumes():

    try:

        # Get job description
        job_description = request.form.get(
            "job_description",
            ""
        ).strip()


        # Validate job description
        if not job_description:

            return jsonify({
                "success": False,
                "error": "Please enter a job description."
            }), 400


        # Get uploaded resumes
        resumes = request.files.getlist(
            "resumes"
        )


        # Validate uploaded files
        if not resumes:

            return jsonify({
                "success": False,
                "error": "Please upload at least one resume."
            }), 400


        # Limit batch work and document prompting; do not accept unbounded workloads.
        if len(resumes) > 10:
            return jsonify({"success": False, "error": "Upload at most 10 resumes per batch."}), 400
        if len(job_description) > 12000:
            return jsonify({"success": False, "error": "Job description is too long."}), 400

        candidates = []


        # ==========================================
        # PROCESS EACH RESUME
        # ==========================================

        for resume in resumes:

            filename = resume.filename


            # Skip empty filename
            if not filename:
                continue


            # Validate PDF
            if not filename.lower().endswith(".pdf"):

                candidates.append({

                    "candidate_name": "Invalid File",

                    "filename": filename,

                    "overall_score": 0,

                    "skills_score": 0,

                    "experience_score": 0,

                    "education_score": 0,

                    "matching_skills": [],

                    "missing_skills": [],

                    "strengths": [],

                    "weaknesses": [],

                    "recommendation":
                        "Only PDF files are supported.",

                    "summary":
                        "This file was skipped because it is not a PDF.",

                    "error":
                        "Invalid file format"

                })

                continue


            try:

                print(
                    f"\nAnalyzing: {filename}"
                )


                # ==========================================
                # EXTRACT PDF TEXT
                # ==========================================

                resume_text = extract_pdf_text(
                    resume
                )


                if len(resume_text) > 60000:
                    raise ValueError("Extracted document text exceeds the processing limit.")

                if not resume_text:

                    candidates.append({

                        "candidate_name": "Unknown",

                        "filename": filename,

                        "overall_score": 0,

                        "skills_score": 0,

                        "experience_score": 0,

                        "education_score": 0,

                        "matching_skills": [],

                        "missing_skills": [],

                        "strengths": [],

                        "weaknesses": [],

                        "recommendation":
                            "Unable to analyze this resume.",

                        "summary":
                            "No readable text was found in the PDF.",

                        "error":
                            "Empty or scanned PDF"

                    })

                    continue


                # ==========================================
                # GEMINI PROMPT
                # ==========================================

                prompt = f"""
You are an AI-powered resume screening system.

Compare the candidate resume with the job description.

Evaluate ONLY professional and job-related qualifications.

Do not evaluate or infer:

- Age
- Gender
- Religion
- Race
- Nationality
- Marital status
- Disability
- Political beliefs
- Any other protected personal characteristic


JOB DESCRIPTION:

{job_description}


CANDIDATE RESUME:

{resume_text}


Return ONLY valid JSON.

Use exactly this structure:

{{
    "candidate_name": "Candidate name or Unknown",
    "overall_score": 0,
    "skills_score": 0,
    "experience_score": 0,
    "education_score": 0,
    "matching_skills": [],
    "missing_skills": [],
    "strengths": [],
    "weaknesses": [],
    "recommendation": "",
    "summary": ""
}}


SCORING INSTRUCTIONS:

overall_score:
Overall suitability for the job.

skills_score:
Match between required job skills and candidate skills.

experience_score:
Relevance of candidate experience.

education_score:
Relevance of education and certifications.

All scores must be numbers between 0 and 100.

matching_skills:
List of relevant skills found in both the resume and job description.

missing_skills:
Important job skills not found in the resume.

strengths:
3 to 5 concise strengths.

weaknesses:
Relevant gaps or areas for improvement.

recommendation:
Choose a concise recommendation such as:
"Strong Match"
"Good Match"
"Partial Match"
"Low Match"

summary:
Give a concise 2 to 3 sentence professional summary.
"""


                # ==========================================
                # CALL GEMINI
                # ==========================================

                print(
                    f"Using model: {GEMINI_MODEL}"
                )


                response = client.models.generate_content(

                    model=GEMINI_MODEL,

                    contents=prompt,

                    config=types.GenerateContentConfig(

                        response_mime_type=
                        "application/json"

                    )

                )


                # ==========================================
                # VALIDATE RESPONSE
                # ==========================================

                if not response.text:

                    raise Exception(
                        "Gemini returned an empty response."
                    )


                result_text = response.text.strip()


                print(
                    "Gemini response received successfully."
                )


                # Convert JSON response
                result = json.loads(result_text)
                if not isinstance(result, dict):
                    raise ValueError("Expected an object from the AI provider.")


                # ==========================================
                # ADD DEFAULT VALUES
                # ==========================================

                result.setdefault(
                    "candidate_name",
                    "Unknown"
                )

                result.setdefault(
                    "overall_score",
                    0
                )

                result.setdefault(
                    "skills_score",
                    0
                )

                result.setdefault(
                    "experience_score",
                    0
                )

                result.setdefault(
                    "education_score",
                    0
                )

                result.setdefault(
                    "matching_skills",
                    []
                )

                result.setdefault(
                    "missing_skills",
                    []
                )

                result.setdefault(
                    "strengths",
                    []
                )

                result.setdefault(
                    "weaknesses",
                    []
                )

                result.setdefault(
                    "recommendation",
                    ""
                )

                result.setdefault(
                    "summary",
                    ""
                )


                # ==========================================
                # SAFE SCORE CONVERSION
                # ==========================================

                def clean_score(value):

                    try:

                        score = float(value)
                        if not math.isfinite(score):
                            return 0

                        return round(
                            max(
                                0,
                                min(
                                    100,
                                    score
                                )
                            ),
                            1
                        )

                    except Exception:

                        return 0


                result["overall_score"] = clean_score(
                    result.get(
                        "overall_score"
                    )
                )

                result["skills_score"] = clean_score(
                    result.get(
                        "skills_score"
                    )
                )

                result["experience_score"] = clean_score(
                    result.get(
                        "experience_score"
                    )
                )

                result["education_score"] = clean_score(
                    result.get(
                        "education_score"
                    )
                )


                # Add filename
                result["filename"] = filename


                # Add candidate
                candidates.append(
                    result
                )


                print(
                    f"Successfully analyzed: {filename}"
                )


            # ==========================================
            # HANDLE INDIVIDUAL RESUME ERROR
            # ==========================================

            except Exception as e:

                error_message = "Unable to analyze this document. Please check its format or try again."

                print(
                    f"\nERROR analyzing {filename}:"
                )

                print(
                    error_message
                )


                candidates.append({

                    "candidate_name":
                        "Analysis Failed",

                    "filename":
                        filename,

                    "overall_score":
                        0,

                    "skills_score":
                        0,

                    "experience_score":
                        0,

                    "education_score":
                        0,

                    "matching_skills":
                        [],

                    "missing_skills":
                        [],

                    "strengths":
                        [],

                    "weaknesses":
                        [],

                    "recommendation":
                        "AI analysis could not be completed.",

                    "summary":
                        "Please check the error details.",

                    # IMPORTANT:
                    # Actual error sent to frontend
                    "error":
                        error_message

                })


        # ==========================================
        # CHECK CANDIDATES
        # ==========================================

        if not candidates:

            return jsonify({

                "success": False,

                "error":
                    "No valid resume files were uploaded."

            }), 400


        # ==========================================
        # SORT BY SCORE
        # ==========================================

        candidates.sort(

            key=lambda x: x.get(
                "overall_score",
                0
            ),

            reverse=True

        )


        # ==========================================
        # ADD RANKING
        # ==========================================

        for index, candidate in enumerate(
            candidates,
            start=1
        ):

            candidate["rank"] = index


        # ==========================================
        # RETURN RESULTS
        # ==========================================

        return jsonify({

            "success": True,

            "total_candidates":
                len(candidates),

            "candidates":
                candidates

        })


    # ==========================================
    # SERVER ERROR
    # ==========================================

    except RequestEntityTooLarge:
        raise
    except Exception as e:

        error_message = "Unable to process this request. Please try again."

        print(
            "\nSERVER ERROR:"
        )

        print(
            error_message
        )


        return jsonify({

            "success": False,

            "error":
                error_message

        }), 500


# ==========================================
# FILE TOO LARGE ERROR
# ==========================================

@app.errorhandler(413)
def file_too_large(error):

    return jsonify({

        "success": False,

        "error":
            "File is too large. Maximum allowed size is 16 MB."

    }), 413


# ==========================================
# START SERVER
# ==========================================

if __name__ == "__main__":

    print("\n" + "=" * 50)

    print(
        "AI RESUME SCREENING SYSTEM STARTED"
    )

    print(
        f"Gemini Model: {GEMINI_MODEL}"
    )

    print(
        "Open: http://127.0.0.1:5000"
    )

    print("=" * 50 + "\n")


    app.run(

        host="127.0.0.1",

        port=5000,

        debug=False

    )