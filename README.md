# AI Resume Analyzer

A full-stack **AI Resume Analyzer** & ATS Readiness Studio built with Flask, vanilla ES6 JavaScript, and a dual-engine architecture:

1. **Instant Local ATS & NLP Engine** (works 100% offline with zero API keys required)
2. **Optional LLM Deep-Dive** supporting **Google Gemini** and **OpenAI / OpenAI-compatible** APIs

## Features

- **Multi-Format Upload**: Extract text from `.pdf`, `.docx`, `.txt`, `.md`, and `.rtf` files via drag-and-drop, or paste resume text directly.
- **Weighted Scoring Model (0–100)**:
  - **ATS Readiness**: Contact completeness, standard section detection, word-count/page-length heuristics.
  - **Impact & Metrics**: Quantified achievement ratio (`%`, `$`, multipliers, user/system scale) and strong action verb usage.
  - **Job & Keyword Match**: Compares your resume against a target job description, separating matched skills, missing high/medium-priority skills, and domain terms.
  - **Clarity & Tone**: Flags passive phrases (`Responsible for`, `Worked on`), clichés, first-person pronouns, and repeated opening verbs.
- **Interactive Bullet Coach**: Scores every experience bullet, explains specific weaknesses, generates STAR-method rewrites, and lets you test custom bullets.
- **AI Deep-Dive (Optional)**: Executive critique, role-fit strengths & gaps, tailored professional summary rewrite, AI bullet rewrites, and likely interview questions.
- **One-Click Export**: Download reports as Markdown (`.md`), JSON (`.json`), or print-ready PDF.

## Quick Start

```bash
cd /Users/admin/.gemini/antigravity/scratch/ai-resume-analyzer
python3 app.py
```

Then open `http://127.0.0.1:5050` in your browser.

### Optional: Enable LLM Critique

Either enter your Gemini or OpenAI key inside the **AI Settings** drawer in the UI, or export it before starting the server:

```bash
export GEMINI_API_KEY="your-key-here"
python3 app.py
```

For enhanced PDF extraction on complex layouts/fonts, you can optionally install `pypdf`:

```bash
pip install pypdf
```

## Running Tests

```bash
python3 -m pytest -v
```
# AI-RESUME-ANALYZER
