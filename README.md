# TraceIQ

An AI-powered data lineage engine that automatically extracts and visualizes data flow from SQL and PySpark scripts using Google Gemini.

## What it does

TraceIQ parses your data pipeline scripts and builds a lineage graph showing:
- Which source tables feed into which target tables
- Column-level transformations with human-readable semantic explanations
- Real-time parsing status via WebSockets

## Tech Stack

- **Backend:** Flask, Flask-SocketIO (gevent), Flask-SQLAlchemy
- **AI Engine:** LangChain + Google Gemini 1.5 Pro
- **Database:** SQLite
- **Frontend:** (in progress)

## Project Structure

```
Traceiq/
├── backend/
│   ├── ai_engine/
│   │   └── parser.py       # LangChain + Gemini lineage extraction
│   ├── api/
│   │   └── routes.py       # REST API endpoints
│   ├── app.py              # Flask app factory + SocketIO
│   ├── models.py           # SQLAlchemy models (Project, Asset, LineageEdge)
│   └── test_engine.py
├── frontend/
├── requirements.txt
└── .gitignore
```

## Setup

1. **Clone the repo**
   ```bash
   git clone <your-repo-url>
   cd Traceiq
   ```

2. **Create and activate a virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables**

   Create `backend/.env`:
   ```
   GOOGLE_API_KEY=<your_google_api_key>
   ```

5. **Run the server**
   ```bash
   cd backend
   python app.py
   ```

   Server starts at `http://localhost:5000`

## API Endpoints

### Create a Project
```
POST /api/projects
Content-Type: application/json

{ "name": "my_pipeline", "description": "Optional description" }
```

### Trigger Lineage Parsing
```
POST /api/projects/<project_id>/parse
Content-Type: application/json

{ "script": "<your SQL or PySpark script here>" }
```

Returns `202 Accepted` immediately. Listen to the `job_status` WebSocket event for progress updates:
- `started` → parsing in progress
- `complete` → lineage persisted to DB
- `failed` → extraction error

## Data Models

- **Project** — isolated workspace for a pipeline
- **Asset** — a node in the lineage graph (table, view, PySpark job)
- **LineageEdge** — a directed edge from source asset to target asset, with AI-generated semantic explanation

## Getting a Google API Key

1. Go to [Google AI Studio](https://aistudio.google.com/app/apikey)
2. Create an API key
3. Add it to `backend/.env` as `GOOGLE_API_KEY`
