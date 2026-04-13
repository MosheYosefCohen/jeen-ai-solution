# Jeen AI Solution - Document Indexing

## Overview

A Python script that indexes PDF/DOCX documents into a PostgreSQL vector database for RAG (Retrieval-Augmented Generation) applications.

The script extracts text, splits it into chunks using a chosen strategy, generates embeddings via Google Gemini API, and stores everything in PostgreSQL with pgvector.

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

## Project Structure

```
jeen-ai-solution/
├── index_documents.py      # Main script
├── requirements.txt        # Python dependencies
├── docker-compose.yml      # PostgreSQL + pgvector
├── .env.example            # Environment variables template
├── .gitignore
├── README.md
└── langflow/               # Part 2 - Langflow Agent
    ├── flow.json
    └── screenshots/
```
