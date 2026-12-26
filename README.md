# InsurTech Platform

An AI-powered insurance document assistant built using Retrieval-Augmented Generation (RAG), Python, FastAPI, Spring Boot and modern backend technologies.

The platform uses the German General Accident Insurance Conditions (Allgemeine Unfallversicherungsbedingungen – AUB 2020) published by the German Insurance Association (GDV) as its initial knowledge source.

The project aims to demonstrate how document-grounded AI capabilities can be integrated into a structured backend application.

## Project Overview

The platform follows a service-oriented architecture:

- **Python RAG service:** Document processing, embeddings, semantic retrieval and LLM-based answer generation.
- **Spring Boot application:** Main application backend, API orchestration, business logic, security and persistence. (Planned)
- **Frontend:** User interface for interacting with the insurance assistant. (Planned)

### Architecture

```text
                    Frontend
                       |
                       v
               Spring Boot API
                  (Planned)
                       |
                       v
                FastAPI Service
                       |
                       v
                  RAG Pipeline
                       |
              +--------+--------+
              |                 |
              v                 v
           Qdrant             Ollama
        Vector Search    Local AI Models
```

The Python service is responsible for AI and document retrieval. Spring Boot will serve as the main application backend and communicate with the Python service through HTTP APIs.

## Technology Stack

### Python RAG Backend

| Technology | Purpose |
|---|---|
| Python | Core RAG implementation |
| FastAPI | REST API |
| Uvicorn | ASGI server |
| PyMuPDF | PDF text extraction |
| Jina Embeddings v2 Base DE | German-capable text embeddings |
| Ollama | Local model execution |
| Qwen3 4B Instruct | Answer generation |
| Qdrant | Vector database |
| Pydantic | API request and response validation |
| PyYAML | Configuration management |

### Planned Application Backend

| Technology | Purpose |
|---|---|
| Java | Main backend language |
| Spring Boot | Application framework |
| Spring Web | REST APIs |
| Spring Security | Authentication and authorization |
| Spring Data JPA | Database access |
| PostgreSQL | Application persistence |
| Maven | Dependency and build management |

## Repository Structure

```text
insurtech-platform/
│
├── backend/
│   ├── python/
│   │   ├── config/
│   │   │   ├── paths.py
│   │   │   ├── paths.yaml
│   │   │   ├── settings.py
│   │   │   └── settings.yaml
│   │   │
│   │   ├── scripts/
│   │   │
│   │   ├── src/
│   │   │   └── aub_rag/
│   │   │       ├── api/
│   │   │       ├── embeddings/
│   │   │       ├── generation/
│   │   │       ├── retrieval/
│   │   │       └── vector_store/
│   │   │
│   │   └── environment.yml
│   │
│   └── java/
│
├── data/
│   ├── raw/
│   ├── interim/
│   └── processed/
│
├── docs/
│
├── frontend/
│
├── docker-compose.yml
└── README.md
```

## Python RAG Pipeline

The RAG pipeline consists of the following stages.

### 1. Document Acquisition and Extraction

- Source document: GDV AUB 2020 PDF.
- PDF extraction using PyMuPDF.
- Extracted text and layout information are preserved for subsequent processing.

### 2. Text Normalization

- Unicode normalization.
- Whitespace and special-character normalization.
- Removal of repeated headers.
- Handling of hyphenated words and formatting artifacts.
- Preservation of page references.

### 3. Document Structure Analysis

The document is reconstructed into a hierarchical structure using sections, subsections and content elements.

Content types include:

- Paragraphs
- Lists
- Tables
- Examples
- Notes

### 4. Chunking

A structure-aware chunking strategy is used to preserve document context.

- Maximum chunk size: 1,000 characters.
- Chunks do not cross section boundaries.
- Section metadata and page references are preserved.
- Oversized content elements are kept intact.

The current processed document produces 94 chunks.

### 5. Embeddings

Text embeddings are generated locally using:

**Model:** `jina/jina-embeddings-v2-base-de`

- Embedding dimension: 768
- Language support: German and English
- Runtime: Ollama

### 6. Vector Storage

Embeddings are stored in Qdrant.

| Setting | Value |
|---|---|
| Collection | `gdv_aub` |
| Vector dimension | 768 |
| Distance metric | Cosine |
| Current document points | 94 |

Each vector contains its associated document text and provenance metadata.

### 7. Retrieval

The user's question is embedded using the same embedding model.

Qdrant retrieves the most relevant document chunks using semantic similarity.

Retrieved metadata includes:

- Chunk ID
- Section number
- Section title
- Section path
- Page references
- Similarity score

### 8. Answer Generation

The retrieved document excerpts are passed to the local LLM.

**Model:** `qwen3:4b-instruct`

The generation prompt instructs the model to:

- Answer using the supplied document context.
- Avoid unsupported insurance claims.
- Acknowledge insufficient information.
- Cite supporting passages.
- Respond in the requested language.

## Getting Started

### Prerequisites

Install the following:

- Windows 10/11 or a compatible operating system.
- Miniconda or Anaconda.
- Docker Desktop.
- Ollama.

### 1. Clone the Repository

```bash
git clone <repository-url>
cd insurtech-platform
```

### 2. Set Up the Python Environment

From the repository root:

```bash
conda env create -f backend/python/environment.yml
conda activate aub-rag
```

If the environment already exists:

```bash
conda env update -n aub-rag -f backend/python/environment.yml
```

### 3. Download the Required Ollama Models

```bash
ollama pull jina/jina-embeddings-v2-base-de
ollama pull qwen3:4b-instruct
```

Make sure Ollama is running before starting the RAG service.

### 4. Start Qdrant

From the repository root:

```bash
docker compose up -d
```

Qdrant is configured to run locally at:

```text
http://localhost:6333
```

### 5. Prepare the GDV AUB Document

Place the GDV AUB 2020 PDF in:

```text
data/raw/gdv/aub/gdv_aub.pdf
```

The document processing and indexing scripts are located in:

```text
backend/python/scripts/
```

Run the corresponding processing, embedding and ingestion scripts to build the document collection before querying the service.

### 6. Start the FastAPI Service

Open a terminal:

```bash
cd backend/python
conda activate aub-rag
```

Start the API:

```bash
python -m uvicorn src.aub_rag.api.main:app --reload
```

The API is available at:

```text
http://127.0.0.1:8000
```

Interactive API documentation:

```text
http://127.0.0.1:8000/docs
```

## API Reference

### Health Check

**GET** `/health`

Checks whether the FastAPI application is running.

Example response:

```json
{
  "status": "ok",
  "rag_pipeline": "initialized"
}
```

### Submit a RAG Query

**POST** `/api/v1/rag/query`

Example request:

```json
{
  "question": "Wo und wann gilt der Versicherungsschutz?",
  "response_language": "English",
  "top_k": 5
}
```

Supported response languages:

- English
- German

Example response structure:

```json
{
  "question": "Wo und wann gilt der Versicherungsschutz?",
  "response_language": "English",
  "answer": "The insurance coverage applies worldwide and 24 hours a day.",
  "sources": [
    {
      "source_id": 1,
      "chunk_id": "gdv_aub_2020_0001",
      "document_id": "gdv_aub_2020",
      "section_number": "1.2",
      "section_title": "Geltungsbereich",
      "section_path": [],
      "page_start": 5,
      "page_end": 5,
      "score": 0.6314
    }
  ]
}
```

The answer and source metadata are returned separately so that consuming applications can display the generated response and its supporting document references.

## Configuration

Application settings are managed through YAML files.

- `config/settings.yaml`: Model configuration, vector database settings and application parameters.
- `config/paths.yaml`: Project directories and document artifact paths.
- `config/settings.py`: Settings loading and validation.
- `config/paths.py`: Project path resolution and directory management.

No `.env` file is currently required because the local configuration does not contain API keys, passwords or other secrets.

## Development Status

| Component | Status |
|---|---|
| PDF extraction and normalization | Completed |
| Document structure reconstruction | Completed |
| Structure-aware chunking | Completed |
| Local embedding generation | Completed |
| Qdrant integration | Completed |
| Semantic retrieval | Completed |
| Local LLM integration | Completed |
| Source metadata and provenance | Completed |
| FastAPI REST API | Implemented and tested |
| Automated API tests | Pending |
| Spring Boot backend | Planned |
| PostgreSQL persistence | Planned |
| Authentication and authorization | Planned |
| Frontend | Planned |
| Evaluation and performance report | Planned |

## Future Development

1. Add automated API tests and dependency health checks.
2. Integrate the Python RAG service with Spring Boot.
3. Implement conversation and message management.
4. Add PostgreSQL persistence.
5. Implement authentication and authorization.
6. Build a frontend for interacting with the assistant.
7. Evaluate retrieval quality, answer grounding and system performance.

## Notes

This project is a technical demonstration of document-grounded AI integration in an insurance application. Generated answers should not be treated as legal advice or as a substitute for reviewing the applicable insurance contract.

The initial knowledge source is the GDV AUB 2020 document. The scope of supported questions is therefore limited by the content and completeness of that document.
