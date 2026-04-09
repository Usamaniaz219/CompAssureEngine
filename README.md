# Compliance Assurance Engine 

## Overview

Compliance Assurance Engine is a robust video compliance auditing system designed to automatically analyze and evaluate video content against regulatory and brand guidelines. It implements an AI driven, highly scalable pipeline that integrates state of the art Azure AI Services with the powerful workflow orchestration of LangGraph.

The system downloads a target video (e.g., from YouTube), processes the audio and visual components using Azure Video Indexer to extract transcripts and OCR data, and then leverages a Retrieval Augmented Generation (RAG) system using Azure OpenAI and Azure AI Search to confidently audit the content against established brand rules.

## Core Architecture

The workflow is modeled as a Directed Acyclic Graph (DAG) using **LangGraph**, where nodes correspond to distinct processing phases. The current architecture features a clean two-step pipeline:

```mermaid
graph TD
    A([Start: Video URL]) --> B[Indexer Node]
    
    subgraph B_Phase [Indexer Phase]
        B --> C[Download Video <br/> yt-dlp]
        C --> D[Upload & Index <br/> Azure Video Indexer]
        D --> E[Extract Transcript & OCR]
    end
    
    E --> F[Compliance Auditor Node]
    
    subgraph F_Phase [Auditor Phase]
        F --> G[Retrieve Brand Rules <br/> Azure AI Search]
        G --> H[Analyze Content RAG <br/> Azure OpenAI]
    end
    
    H --> I([End: Strict JSON Result <br/> PASS/FAIL & Violations])
    
    style A fill:#D5E8D4,stroke:#82B366,stroke-width:2px,color:#000
    style B fill:#DAE8FC,stroke:#6C8EBF,stroke-width:2px,color:#000
    style F fill:#DAE8FC,stroke:#6C8EBF,stroke-width:2px,color:#000
    style I fill:#FFE6CC,stroke:#D79B00,stroke-width:2px,color:#000
```

## Key Technologies
- **Python >= 3.12**
- **LangGraph & LangChain**: For workflow orchestration and connecting LLMs to tools.
- **FastAPI**: To expose the workflow as a REST API.
- **Pydantic**: For type safety, API model validation, and structured output formatting.
- **Azure AI Services**:
  - *Azure Video Indexer* (Video Analytics and Transcription)
  - *Azure OpenAI* (LLM Chat & Embedding Generation)
  - *Azure AI Search* (Vector Database for RAG)
- **yt-dlp**: Seamless YouTube video downloading functionality.

## Setup & configuration

The project requires multiple environment variables for Azure configurations. Create a `.env` file at the root:

```env
# Azure Video Indexer
AZURE_VI_ACCOUNT_ID="your_account_id"
AZURE_VI_LOCATION="your_vi_location"
AZURE_SUBSCRIPTION_ID="your_sub_id"
AZURE_RESOURCE_GROUP="your_resource_group"
AZURE_VI_NAME="your_vi_account_name"

# Azure OpenAI
AZURE_OPENAI_CHAT_DEPLOYMENT="your_chat_deployment_name"
AZURE_OPENAI_API_VERSION="your_api_version"

# Azure AI Search (Vector Database)
AZURE_SEARCH_ENDPOINT="your_search_endpoint"
AZURE_SEARCH_API_KEY="your_search_key"
AZURE_SEARCH_INDEX_NAME="your_index_name"

# Telemetry (Optional)
APPLICATIONINSIGHTS_CONNECTION_STRING="InstrumentationKey=..."
```

*(Note: Identity is managed by `DefaultAzureCredential`, so ensure you are authenticated in Azure CLI before running.)*

## Running the Application

### 1. CLI Execution
To simulate a video compliance audit request from the command line:
```bash
python main.py
```
This will output the initial inputs, execute the compliance workflow, and print a formatted summary report to the console showing pass/fail status and violations found.

### 2. FastAPI Web Server
To run the server and expose the `/audit` HTTP REST endpoint:
```bash
uv run uvicorn backend.src.api.server:app --reload
```

Once running:
- **API Documentation**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **Health Check**: `GET http://localhost:8000/health`
- **Main Audit Endpoint**: `POST http://localhost:8000/audit`

Example cURL request:
```bash
curl -X 'POST' \
  'http://localhost:8000/audit' \
  -H 'accept: application/json' \
  -H 'Content-Type: application/json' \
  -d '{
  "video_url": "https://youtu.be/dT7S75eYhcQ"
}'
```

## Extensibility

Due to the LangGraph design, new nodes can easily be introduced to the pipeline in `backend/src/graph/workflow.py`. For example, one could add an `alert_node` to automatically email stakeholders if a critical brand violation occurs or an `audio_analyzer_node` to check for copyright strike material.
