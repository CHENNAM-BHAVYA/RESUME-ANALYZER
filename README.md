# Resume Analyzer

A lightweight Flask app that accepts candidate resumes (PDF/DOCX), parses content, and scores matches against recruiter job posts using a combination of skill matching, ATS audit, experience alignment, and TF-IDF semantic similarity.

## DEPLOYMENT LINK:https://resume-analyzer-u15z.onrender.com  

## Key Features
- Upload and parse resumes (PDF/DOCX).
- Auto-evaluate resumes against job posts with a composite scoring model.
- Recruiter dashboard to view jobs and candidate match scores.
- Candidate dashboard to upload resumes and view matches.

## Quick Start (Developer)
1. Create and activate a Python virtual environment (recommended):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Ensure the upload folder exists or set `UPLOAD_FOLDER` in `config.py`.
4. Initialize the database (the app creates tables automatically on start).
5. Run the app in development mode:

```bash
python app.py
```

6. Open http://127.0.0.1:5000 in your browser.

## Run Tests

```bash
python -m pytest -q
```

## Project Structure
- [app.py](app.py): Flask application, routes for recruiter and candidate flows, file upload handling, and auto-scoring orchestration.
- [parser.py](parser.py): Resume parsing and scoring logic (skills extraction, experience parsing, TF-IDF similarity, final scoring weights).
- [models.py](models.py): SQLAlchemy models for `User`, `Job`, `Resume`, and `ResumeScore`.
- [config.py](config.py): App configuration constants (upload folder, allowed file extensions, DB URI).
- [test_screener.py](test_screener.py): Unit tests for core screening logic.
- [templates/](templates): HTML templates for pages.
- [static/](static): CSS and client assets.

## How Scoring Works (high-level)
- Skills (40%): Hard vs soft skills matched from a vocabulary; weighted 70/30 (hard/soft).
- ATS Formatting Audit (20%): Checks presence of email, phone, LinkedIn, and section headings.
- Experience & Title (20%): Extracted years of experience vs required years, plus title keyword match.
- Semantic Readability (20%): TF-IDF similarity between resume text and job description, plus word count and action-verb checks.

The final `overall_score` is a weighted sum of these components and saved in `ResumeScore` records.

## Notes for New Contributors
- Start by reading [parser.py](parser.py) to understand how resumes are analyzed.
- Add new skills to the `HARD_SKILLS` / `SOFT_SKILLS` lists in [parser.py](parser.py).
- For production use, replace the Flask dev server with a WSGI server and secure configuration values.

## Suggested Improvements (good first tasks)
- Add clear docstrings and module-level explanations in `app.py`, `parser.py`, and `models.py`.
- Provide a `.env.example` and instructions to configure `Config` via environment variables.
- Add more unit tests for `parser.py` helpers (date parsing, skill extraction, TF-IDF).
- Add a CONTRIBUTING.md with setup steps for contributors.

---

If you want, I can:
- Add docstrings and short inline comments to `parser.py` and `app.py`.
- Create `.env.example` and update `config.py` to read env vars.
- Add CONTRIBUTING.md and basic architecture diagram.

Which of these should I do next?
