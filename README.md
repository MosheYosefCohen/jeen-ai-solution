# Jeen AI Solution

## Overview

**Part 1** — A Python script that indexes PDF/DOCX documents into a PostgreSQL vector database using Google Gemini embeddings.

**Part 2** — A Langflow agent with a custom Gmail component that can send emails via Gmail API or answer general questions.

## Requirements

- Python 3.11+
- Docker (for PostgreSQL + pgvector)
- Google Gemini API key

## Setup

### 1. Configure environment variables

```bash
cp .env.example .env
```

Edit `.env` and set your Gemini API key:

```
GEMINI_API_KEY=your_actual_api_key
```

### 2. Start PostgreSQL

```bash
docker compose up -d
```

### 3. Create a virtual environment and install dependencies

```bash
python -m venv venv

# Activate the virtual environment:
# Linux / macOS:
source venv/bin/activate
# Windows (Git Bash):
source venv/Scripts/activate
# Windows (PowerShell):
# .\venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

## Usage

```bash
python index_documents.py <file_path> --strategy <fixed|sentence|paragraph>
```

### Chunking strategies

| Strategy | Description |
|----------|-------------|
| `fixed` | Fixed-size chunks (500 chars) with overlap (100 chars) |
| `sentence` | Split by sentence boundaries |
| `paragraph` | Split by paragraph boundaries (default) |

### Examples

```bash
# Index a PDF using paragraph-based splitting (default)
python index_documents.py report.pdf

# Index a DOCX using sentence-based splitting
python index_documents.py document.docx --strategy sentence

# Index with fixed-size chunks
python index_documents.py data.pdf --strategy fixed
```

## Database Schema

| Column | Type | Description |
|--------|------|-------------|
| `id` | SERIAL | Unique identifier |
| `chunk_text` | TEXT | The text chunk |
| `embedding` | vector(768) | Gemini embedding vector |
| `filename` | TEXT | Original file name |
| `split_strategy` | TEXT | Chunking strategy used |
| `created_at` | TIMESTAMPTZ | Insertion timestamp |

## Part 2 — Langflow Gmail Agent

A Langflow flow with an Agent that can:
- **Send emails** via a custom Gmail component (using Gmail API with OAuth2)
- **Answer general questions** directly without using tools

The agent uses decision logic to determine whether a user request requires sending an email or a direct response.

### Files

- `langflow/flow.json` — Exported Langflow flow (import in Langflow to use)
- `langflow/screenshots/` — Conversation, full flow, and sent email screenshots

### Setup

1. Install [Langflow Desktop](https://www.langflow.org/)
2. Import `langflow/flow.json`
3. Configure the Gmail Sender component with your OAuth credentials JSON (from Google Cloud Console)
4. Configure the Agent with your Gemini API key

## Project Structure

```
jeen-ai-solution/
├── index_documents.py      # Main script (Part 1)
├── requirements.txt        # Python dependencies
├── docker-compose.yml      # PostgreSQL + pgvector
├── .env.example            # Environment variables template
├── .gitignore
├── README.md
└── langflow/               # Part 2 - Langflow Agent
    ├── flow.json           # Exported flow
    └── screenshots/
        ├── 1-conversation.png
        ├── 2-full-flow.png
        └── 3-sent-email.png
```
