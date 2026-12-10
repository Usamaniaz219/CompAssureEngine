# Compliance Assurance Engine

[![CI](https://github.com/Usamaniaz219/CompAssureEngine/actions/workflows/ci.yml/badge.svg?branch=develop)](https://github.com/Usamaniaz219/CompAssureEngine/actions/workflows/ci.yml)
[![Python 3.13](https://img.shields.io/badge/python-3.13-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![LangGraph](https://img.shields.io/badge/LangGraph-1C3C3C?logo=langgraph&logoColor=white)](https://langchain-ai.github.io/langgraph/)
[![Azure](https://img.shields.io/badge/Azure%20AI-0078D4)](https://azure.microsoft.com/products/ai-services)
[![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)

Audits a video ad against brand and regulatory rules and returns a **PASS/FAIL** verdict with a list of violations.

Give it a video URL. It downloads the video, extracts the spoken transcript and on-screen text with Azure Video Indexer, retrieves the most relevant rules from your guideline PDFs in Azure AI Search, and asks Azure OpenAI to check the content against those rules. The result is structured JSON, available from a CLI or a FastAPI endpoint.

## How it works

The workflow is a two-node [LangGraph](https://langchain-ai.github.io/langgraph/) graph:

```mermaid
graph TD
    A([Video URL]) --> B[Indexer node]

    subgraph B_Phase [Indexer]
        B --> C[Download video<br/>yt-dlp]
        C --> D[Upload and index<br/>Azure Video Indexer]
        D --> E[Extract transcript and OCR text]
    end

    E --> F[Auditor node]

    subgraph F_Phase [Auditor]
        F --> G[Retrieve relevant rules<br/>Azure AI Search]
        G --> H[Check content against rules<br/>Azure OpenAI]
    end

    H --> I([JSON result<br/>PASS/FAIL and violations])

    style A fill:#D5E8D4,stroke:#82B366,stroke-width:2px,color:#000
    style B fill:#DAE8FC,stroke:#6C8EBF,stroke-width:2px,color:#000
    style F fill:#DAE8FC,stroke:#6C8EBF,stroke-width:2px,color:#000
    style I fill:#FFE6CC,stroke:#D79B00,stroke-width:2px,color:#000
```

1. **Index the rules (once).** `backend/scripts/index_documents.py` splits the guideline PDFs in `backend/data/` into chunks, embeds them with Azure OpenAI, and stores them in an Azure AI Search index.
2. **Indexer node.** Downloads the video with `yt-dlp`, uploads it to Azure Video Indexer, waits for processing, and keeps the transcript and OCR text.
3. **Auditor node.** Uses the transcript and OCR text as a query to retrieve the 3 most relevant rule chunks, then asks the chat model to list each violation with a category, severity and description, and to return an overall `PASS` or `FAIL` plus a summary report.

If the video can't be processed (for example, no transcript is produced), the audit is skipped and the result is `FAIL` with the reason in the report.

## Tech stack

| Area | Tools |
| --- | --- |
| Orchestration | LangGraph, LangChain |
| Video analysis | Azure Video Indexer, yt-dlp |
| Retrieval | Azure AI Search, Azure OpenAI embeddings (`text-embedding-3-small`) |
| Reasoning | Azure OpenAI chat model |
| API | FastAPI, Pydantic, Uvicorn |
| Observability | Azure Monitor OpenTelemetry (Application Insights), optional |
| Tooling | Python 3.13, uv |

## Project structure

```
├── main.py                          # CLI: runs one audit and prints the report
├── backend/
│   ├── data/                        # Guideline PDFs to index as rules
│   ├── scripts/index_documents.py   # Loads the PDFs into Azure AI Search
│   └── src/
│       ├── api/server.py            # FastAPI app: POST /audit, GET /health
│       ├── api/telemetry.py         # Application Insights setup
│       ├── graph/workflow.py        # LangGraph graph: indexer → auditor
│       ├── graph/nodes.py           # Indexer and auditor nodes
│       ├── graph/state.py           # Shared graph state and result schema
│       └── services/video_indexer.py  # Azure Video Indexer client
├── tests/                           # Pytest suite with Azure faked out
├── pyproject.toml
└── uv.lock
```

## Getting started

### Prerequisites

- Python 3.13 and [uv](https://docs.astral.sh/uv/)
- An Azure subscription with:
  - an **Azure Video Indexer** account
  - an **Azure OpenAI** resource with a chat deployment and an embedding deployment named `text-embedding-3-small`
  - an **Azure AI Search** service
- The [Azure CLI](https://learn.microsoft.com/cli/azure/), signed in with `az login`. Video Indexer access uses `DefaultAzureCredential`.

### 1. Install

```bash
git clone https://github.com/Usamaniaz219/CompAssureEngine.git
cd CompAssureEngine
uv sync
```

### 2. Configure

Create a `.env` file in the project root:

```env
# Azure Video Indexer
AZURE_VI_ACCOUNT_ID="your_account_id"
AZURE_VI_LOCATION="your_vi_location"
AZURE_SUBSCRIPTION_ID="your_subscription_id"
AZURE_RESOURCE_GROUP="your_resource_group"
AZURE_VI_NAME="your_vi_account_name"

# Azure OpenAI
AZURE_OPENAI_ENDPOINT="https://your-resource.openai.azure.com/"
AZURE_OPENAI_API_KEY="your_openai_key"
AZURE_OPENAI_API_VERSION="2024-02-01"
AZURE_OPENAI_CHAT_DEPLOYMENT="your_chat_deployment_name"
AZURE_OPENAI_EMBEDDING_DEPLOYMENT="text-embedding-3-small"

# Azure AI Search
AZURE_SEARCH_ENDPOINT="https://your-search.search.windows.net"
AZURE_SEARCH_API_KEY="your_search_key"
AZURE_SEARCH_INDEX_NAME="your_index_name"

# Optional: Application Insights telemetry
APPLICATIONINSIGHTS_CONNECTION_STRING="InstrumentationKey=..."
```

### 3. Load the rules

Put your brand or regulatory guideline PDFs in `backend/data/`, then index them. The repo includes one sample rule set, the FTC's public-domain [*Disclosures 101 for Social Media Influencers*](backend/data/1001a-influencer-guide-508_1.pdf).

```bash
uv run python backend/scripts/index_documents.py
```

Run this again whenever the guideline PDFs change. Without this step the auditor has no rules to check against.

### 4. Run an audit

**From the command line** (audits the sample video URL set in `main.py`):

```bash
uv run python main.py
```

**As an API:**

```bash
uv run uvicorn backend.src.api.server:app --reload
```

- Interactive docs: http://localhost:8000/docs
- Health check: `GET /health`
- Audit: `POST /audit`

```bash
curl -X POST http://localhost:8000/audit \
  -H "Content-Type: application/json" \
  -d '{"video_url": "https://youtu.be/dT7S75eYhcQ"}'
```

Example response shape:

```json
{
  "session_id": "3f1c…",
  "video_id": "vid_3f1c2a9b",
  "status": "FAIL",
  "final_report": "Summary of the audit…",
  "compliance_results": [
    {
      "category": "Claim Validation",
      "severity": "CRITICAL",
      "description": "The ad makes a performance claim with no supporting evidence."
    }
  ]
}
```

## Tests

```bash
uv sync
uv run pytest -v
```

The tests replace Azure Video Indexer, Azure OpenAI and Azure AI Search with fakes, so they need no credentials and cost nothing. They run the LangGraph pipeline end to end: a clean video passing, violations being reported (including LLM output wrapped in a Markdown code fence), unsupported URLs, duplicate uploads reusing the existing Azure video, and unparseable LLM output failing safely. They also cover the FastAPI endpoints and the Video Indexer response parser.

## Extending the pipeline

New steps are new nodes in `backend/src/graph/workflow.py`. For example, an `alert_node` could email stakeholders when a critical violation is found, or an `audio_analyzer_node` could check for copyrighted music.

## License

Released under the [MIT License](LICENSE).
