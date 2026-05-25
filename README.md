# Synapse Backend

This is the FastAPI backend API for Synapse, a voice-guided medicine assistant.

## Features
* OCR image processing for medicine labels and handwritten prescriptions.
* Structured Pydantic extraction using OpenAI's `gpt-4o-mini` model.
* Voice synthesis using Microsoft `edge-tts` (generating MP3 summaries in English and Swahili).
* SQLite database backing using SQLAlchemy.
* Interactive contextual chat API for follow-up questions.

---

## Startup Guide

1. Navigate to this directory:
   ```bash
   cd backend
   ```

2. Create and activate a Python virtual environment:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Create a `.env` configuration file:
   ```env
   OPENAI_API_KEY=your_openai_api_key_here
   PORT=8000
   HOST=0.0.0.0
   ```

5. Run the server using Uvicorn:
   ```bash
   uvicorn app.main:app --port 8000 --reload
   ```

The backend server runs on port 8000. Interactive API documentation is available at [http://localhost:8000/docs](http://localhost:8000/docs).
