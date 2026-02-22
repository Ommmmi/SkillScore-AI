# AI Resume Analyzer

An interactive Streamlit app for analyzing resumes and matching them to job descriptions using lightweight NLP techniques. It parses resumes, scores structure and skills, checks ATS compatibility, and provides actionable insights and downloads.

## Features

- Upload and preview PDF resumes
- Resume parsing (skills, pages, basics) via pyresparser
- Resume Score based on sections and core tech keywords
- Job Fit Score using TF‑IDF cosine similarity to a pasted job description
- Skill Gap Analysis with top missing keywords
- ATS checks (tables, images, short length, non‑ASCII, special symbols)
- Visualizations (skill distribution, score chart)
- Gamification badges
- PII masking toggle for email/phone
- Optional NER summary (PERSON/ORG/GPE/DATE) when spaCy model is installed
- Exports: PDF report, CSV of skills, JSON report
- Simple Admin view with example charts and downloadable report

## Requirements

- Python 3.8+
- Dependencies from `requirements.txt`:
  - streamlit, pandas, pdfminer3, pyresparser, plotly, streamlit-tags, Pillow, fpdf
  - scikit-learn, spacy
  - pafy (optional YouTube title fetch; may require `yt-dlp`)

Install all dependencies:

```bash
pip install -r requirements.txt
```

To enable the named-entity view and richer linguistic features, install the small English model (optional; skip if it fails):

```bash
python -m spacy download en_core_web_sm
```

If the download fails due to network or permissions, you can skip this step — the app runs without it (entity view will be unavailable).

If Pafy title fetching fails, install yt-dlp (optional):

```bash
pip install yt-dlp
```

## Run

```bash
streamlit run main.py
```

This opens the app in your browser. Choose “User” for analysis or “Admin” for sample dashboards.

## Usage

1. Upload a PDF resume.
2. View the inline PDF, parsed skills, and Resume Score.
3. Paste a job description to see:
   - Skill Gap Analysis
   - Job Fit Score with top missing keywords and overlap
4. Review ATS checks and visualizations.
5. Download reports (PDF, CSV, JSON).
6. Optionally enable PII masking and NER summary (if spaCy model installed).

## Notes & Troubleshooting

- The app gracefully falls back to a blank spaCy pipeline if `en_core_web_sm` is not installed; entity display simply won’t be offered.
- Pafy may need `yt-dlp` or `youtube-dl`; if titles fail, the app uses a safe fallback.
- If `pyresparser` fails to load its spaCy model config, the app automatically falls back to a simple built‑in parser (regex‑based email/phone, common skill lookup, and page count). No extra steps are required.

## Project Structure (minimal)

- `main.py` — Streamlit app
- `Courses.py` — curated course/video lists
- `requirements.txt` — dependencies
- `Uploaded_Resumes/` — uploaded files (created at runtime)

---

Made for quick, practical resume insights with lightweight NLP.

