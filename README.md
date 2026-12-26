# AI Resume Screening — batch PDF comparison prototype

An educational Flask prototype that demonstrates extracting text from multiple resumes and comparing job-related qualifications with a supplied job description. This is separate from the individual [AI Resume Analyzer](https://github.com/Krishnakz/Ai-Resume-Analyize).

## Workflow
- Flask accepts multiple PDF uploads and a job description, with a 16 MB request limit, maximum 10 documents and bounded extracted-text/job-description inputs.
- pypdf extracts native text; invalid formats, scanned/empty PDFs and individual analysis errors are handled.
- Gemini receives a structured prompt asking for job-related skills, experience, education, gaps and a summary while instructing the model not to infer protected characteristics.
- JSON results have default fields, bounded numeric estimates, and a demonstration ranking. The frontend presents the output.

## Local reproduction
Install Python, create a virtual environment, and run `pip install -r requirements.txt`. Set your own private `GEMINI_API_KEY` in a local `.env` and optionally set `GEMINI_MODEL` (default Gemini 2.5 Flash). Run `python app.py` and open http://127.0.0.1:5000/. Use only fictional resumes and a fictitious job description for testing. Test invalid file formats and empty PDFs; no personal dataset is required.

## Responsible use
This is not a validated hiring or ATS system. AI-generated scoring and ranking may be inaccurate or biased despite prompt instructions. Do not use outputs to accept, reject or determine employment eligibility, and do not upload actual applicant data to the prototype. Text is sent to an external AI service. Owner consent, privacy controls, independent accuracy/fairness assessment, additional operational safeguards and human review are prerequisites to any real-world application. No benchmark, fairness guarantee, model training, or live deployment is claimed.

## Reproducible verification (2026-12-26)
Run `python -m unittest test_portfolio -v` after installing requirements. The 7 automated cases were executed locally and all passed. They use fictional native-text PDF fixtures generated in memory and a mocked Gemini response; no credentials, applicant data, or network calls are required. Tests cover missing inputs, unsupported files, empty PDFs, score bounds and demo ordering, invalid model response isolation, batch size and request-size limits. These are functional regression tests, not measurements of model accuracy, fairness, real-world performance, or ATS validity.

[Reproducible tests](https://github.com/Krishnakz/ai-resume-screening/blob/main/test_portfolio.py)
