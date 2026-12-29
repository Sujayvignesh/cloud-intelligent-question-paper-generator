# Cloud-Based Intelligent Question Paper and Evaluation System Using Generative AI

An AI-powered Outcome-Based Education (OBE) Question Paper Generator, Model Answer Key Creator, and Student Answer Evaluation platform built for **K.S. Rangasamy College of Technology (Autonomous)** using **Python, Gradio, LangGraph/LangChain, and Google Gemini API**.

---

## Key Features

- **Restricted Institutional Faculty Authentication**:
  - Open/public registration is disabled to safeguard examination confidentiality.
  - Strictly limited to pre-authorized institutional faculty (`@ksrct.ac.in`) with SHA-256 password hashing in SQLite (`data/app_database.db`).
  - Live-reload support for updating authorized faculty credentials in `src/database.py`.
- **Multi-Agent AI Workflow (`src/graph.py`)**:
  - **Extractor & Planner Agents**: Analyze uploaded CO-specific study materials (`CO1`–`CO5` + General) and exam blueprints.
  - **Generator & Validator Agents**: Produce Bloom's Taxonomy & OBE-aligned question papers (2-Part or 3-Part patterns, Single Set or Set A & Set B).
  - **Answer Key Agent**: Generates structured, point-wise model answer keys with mark allocations.
  - **Question Swapper Agent**: Suggests 3 balanced, curriculum-aligned alternative questions for any target question.
  - **Student Evaluator Agent**: Grades uploaded or typed student answer scripts against the model answer rubric and exports evaluation reports.
- **OBE Analytics & Document Export**:
  - Automatic Bloom's Taxonomy and Course Outcome (CO) coverage analytics (`src/analytics.py`).
  - One-click export of Question Papers, Answer Keys, and Evaluation Reports to **PDF** and **Word (`.docx`)** (`src/exports/exporter.py`).
  - Persistent per-faculty **Paper History** stored in SQLite.

---

## Tech Stack

- **Frontend / UI**: Gradio (Custom Cyber Slate & Emerald theme)
- **Backend & Orchestration**: Python, LangChain / LangGraph multi-agent pipeline
- **Cloud Generative AI**: Google Gemini API (`gemini-2.5-flash`)
- **Database**: SQLite3 with SHA-256 authentication
- **Document Processing & Export**: PyMuPDF, `python-docx`, ReportLab / PDF export

---

## Project Structure

```text
├── app.py                     # Main Gradio web application & UI
├── requirements.txt           # Python dependencies
├── .gitignore                 # Excludes .env, venv, local DB, and outputs
└── src/
    ├── config.py              # App & API configuration
    ├── database.py            # SQLite schema, SHA-256 auth & faculty whitelist
    ├── document_processor.py  # CO-partitioned document extraction
    ├── graph.py               # Multi-agent orchestration workflow
    ├── llm_helper.py          # Google Gemini API client wrapper
    ├── analytics.py           # OBE & Bloom's Taxonomy metrics parser
    ├── agents/                # Specialized AI agents (planner, generator, validator, answer_key, swapper, evaluator, extractor)
    └── exports/               # PDF and DOCX report/paper exporters
```

---

## Setup & Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/Sujayvignesh/cloud-intelligent-question-paper-generator.git
   cd cloud-intelligent-question-paper-generator
   ```

2. **Create and activate a virtual environment**
   ```bash
   python -m venv venv
   # Windows
   .\venv\Scripts\activate
   # macOS / Linux
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables**
   Create a `.env` file in the project root and add your Google Gemini API key:
   ```env
   GEMINI_API_KEY=your_gemini_api_key_here
   ```

5. **Run the application**
   ```bash
   python app.py
   ```
   Open `http://127.0.0.1:7860` in your browser and log in with an authorized `@ksrct.ac.in` faculty account.
