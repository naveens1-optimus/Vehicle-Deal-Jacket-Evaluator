# Document Intelligence Platform

An AI-powered multi-agent platform that processes automotive deal jacket PDFs — classifying, splitting, extracting, and validating documents against consistency rules and regulatory requirements.

---

## Architecture

The platform is composed of four independently runnable services:

| Service | Description | Default Port |
|---|---|---|
| `agents_orchestration` | FastAPI orchestration service — runs the multi-agent workflow | `8090` |
| `mcp_server` | FastMCP tool server — provides OCR, PDF split, and rules retrieval tools | `8050` |
| `tools` | Azure Functions app — backend compute for OCR, PDF splitting, and AI Search | `7071` |
| `ui_react` | React + Vite frontend | `5174` |

### Processing Pipeline

```
Upload PDF
    → Classify
    → Split
    → Extract (batched, parallel)
    → [Address Check ‖ Vehicle Check ‖ F&I Alignment ‖ Signature Presence]
    → Consistency Aggregation
    → Province Detection
    → [Automotive Rules ‖ Provincial Rules ‖ Federal Rules]
    → Rules Aggregation
```

Each stage persists incremental state to Azure Cosmos DB keyed by `session_id`.

---

## Prerequisites

- Python 3.11+
- Node.js 18+ (for `ui_react`)
- [Azure Functions Core Tools v4](https://learn.microsoft.com/en-us/azure/azure-functions/functions-run-local) (for `tools`)
- Azure resources:
  - Azure OpenAI (GPT-4o deployment)
  - Azure Blob Storage (containers: `deal-jacket-docs`, `split-documents`)
  - Azure Cosmos DB NoSQL (database + container)
  - Azure AI Search (rules index)
  - Mistral OCR model endpoint (Azure AI Foundry)
  - Application Insights _(optional, for telemetry)_

---

## Service Setup

### 1. `tools` — Azure Functions App

Configure `tools/local.settings.json`:

```json
{
  "IsEncrypted": false,
  "Values": {
    "AzureWebJobsStorage": "UseDevelopmentStorage=true",
    "FUNCTIONS_WORKER_RUNTIME": "python",
    "FUNCTION_APP_HEALTH_ROUTE": "health",
    "BLOB_STORAGE_CONNECTION_STRING": "<your-blob-connection-string>",
    "BLOB_STORAGE_SPLIT_DOCUMENT_CONTAINER_NAME": "split-documents",
    "BLOB_STORAGE_DEAL_JACKET_CONTAINER_NAME": "deal-jacket-docs",
    "MISTRAL_OCR_MODEL": "mistral-document-ai-2512",
    "MISTRAL_OCR_MAX_PAGES": "1",
    "MISTRAL_OCR_MAX_MB": "1",
    "MISTRAL_OCR_TIMEOUT_SECONDS": "180",
    "MISTRAL_OCR_RETRY_ATTEMPTS": "3",
    "MISTRAL_OCR_RETRY_BASE_DELAY_SECONDS": "60",
    "MISTRAL_OCR_ENDPOINT": "<your-azure-openai-endpoint>",
    "MISTRAL_OCR_API_KEY": "<your-azure-openai-api-key>",
    "AZURE_AI_SEARCH_ENDPOINT": "<your-ai-search-endpoint>",
    "AZURE_AI_SEARCH_INDEX_NAME": "rules-index",
    "AZURE_AI_SEARCH_API_KEY": "<your-ai-search-api-key>",
    "APPLICATIONINSIGHTS_CONNECTION_STRING": "<optional>"
  }
}
```

Install and run:

```bash
cd tools
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt
func host start
```

Starts on `http://localhost:7071`. Exposed routes:

| Route | Method | Description |
|---|---|---|
| `/api/health` | GET | Health check |
| `/api/pdf/split` | POST | Split PDF by page ranges and upload to blob |
| `/api/ocr/extract` | POST | Run Mistral OCR on a blob URL |
| `/api/rules/raw` | POST | Retrieve rules from Azure AI Search |
| `/api/url_extractor` | POST | Azure Cognitive Search custom skill |

---

### 2. `mcp_server` — FastMCP Tool Server

The MCP server wraps the Azure Functions endpoints as MCP tools consumed by the orchestration agents.

Create `mcp_server/.env`:

```env
FUNCTION_APP_BASE_URL=http://localhost:7071
APPLICATIONINSIGHTS_CONNECTION_STRING=<optional>
```

Install and run:

```bash
cd mcp_server
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt
python app.py
```

Starts on `http://localhost:8050/mcp`.

Registered tools:

| Tool | Description |
|---|---|
| `health` | Health check |
| `mistral_ocr_extract` | OCR extraction via Mistral model |
| `pdf_split` | Split PDF and upload to blob storage |
| `get_raw_rules` | Retrieve raw regulatory rules from AI Search |

---

### 3. `agents_orchestration` — Orchestration Service

Create `agents_orchestration/.env`:

```env
# Azure OpenAI
AZURE_OPENAI_ENDPOINT=<your-azure-openai-endpoint>
AZURE_OPENAI_API_KEY=<your-azure-openai-api-key>
AZURE_OPENAI_DEPLOYMENT=gpt-4o
AZURE_OPENAI_API_VERSION=2024-02-15-preview

# Azure Blob Storage
BLOB_STORAGE_CONNECTION_STRING=<your-blob-connection-string>
BLOB_STORAGE_DEAL_JACKET_CONTAINER_NAME=deal-jacket-docs

# MCP Server
MCP_SERVER_URL=http://localhost:8050/mcp
MCP_SERVER_REQUEST_TIMEOUT_SECONDS=300

# Cosmos DB
COSMOS_ENDPOINT=<your-cosmos-endpoint>
COSMOS_KEY=<your-cosmos-key>
COSMOS_DATABASE=<your-database-name>
COSMOS_CONTAINER=<your-container-name>

# Extraction tuning
EXTRACTION_BATCH_SIZE=5
EXTRACTION_RETRY_ATTEMPTS=3
EXTRACTION_RETRY_BASE_DELAY_SECONDS=60

# Logging (optional)
APPLICATIONINSIGHTS_CONNECTION_STRING=<optional>
```

Install and run:

```bash
cd agents_orchestration
python -m venv .venv
.venv\Scripts\activate          # Windows
pip install -r requirements.txt
python app.py
```

Starts on `http://localhost:8090`.

---

### 4. `ui_react` — React Frontend

```bash
cd ui_react
npm install
npm run dev
```

Starts on `http://localhost:5174`.

Build for production:

```bash
npm run build
```

---

## Running All Services Locally

Start services in this order — each depends on the one before it:

```
1. tools               → http://localhost:7071   (func host start)
2. mcp_server          → http://localhost:8050   (python app.py)
3. agents_orchestration → http://localhost:8090  (python app.py)
4. ui_react            → http://localhost:5174   (npm run dev)
```

---

## Docker

Each backend service has a `Dockerfile` and `compose.yaml`.

```bash
# Orchestration service
cd agents_orchestration
docker compose up --build

# MCP server
cd mcp_server
docker compose up --build
```

Both images expose the app on internal port `8000`. Update `compose.yaml` to map to the desired host port.

---

## API Reference

### `POST /process/upload`

Upload a deal jacket PDF. Returns a session ID and blob URL to pass to the stream endpoint.

**Request:** `multipart/form-data`

| Field | Type | Required |
|---|---|---|
| `file` | PDF file | Yes |

**Response `200`:**
```json
{
  "url": "https://<account>.blob.core.windows.net/<container>/uploads/<session-id>/deal-jacket.pdf",
  "session_id": "session-a1b2c3d4e5f6",
  "file_name": "deal-jacket.pdf"
}
```

| Status | Cause |
|---|---|
| `400` | File is not a PDF or is empty |
| `500` | Blob upload failure |

---

### `POST /process/stream`

Start the document processing workflow. Returns results as a Server-Sent Events (SSE) stream that stays open until all agents complete.

**Request:** `application/json`

```json
{
  "url": "https://.../deal-jacket.pdf",
  "session_id": "session-a1b2c3d4e5f6"
}
```

**Response:** `text/event-stream`

Each SSE frame:
```
data: WorkflowEvent(type='output', executor_id='<agent_id>', iteration=0, data={...})
```

Only `type='output'` events carry result data. Other types (`start`, `end`) are lifecycle signals.

**Event sequence:**

| Order | `executor_id` | Data |
|---|---|---|
| 1 | `classify_agent` | Document types, page ranges, confidence scores |
| 2 | `split_agent` | Split blob URL per document |
| 3 | `extraction_agent` | Structured extracted fields per document |
| 4 | `consistency_aggregator` | `address_check`, `vehicle_check`, `fi_alignment_check`, `signature_presence_check` |
| 5 | `province_detection_agent` | Inferred country and province |
| 6 | `rules_validation_aggregator` | `automotive_rules_check`, `provincial_rules_check`, `federal_rules_check` |

Each flag carries `status`: `"pass"` / `"fail"` / `"review"`.

---

### `GET /blob/sas-token`

Generate a short-lived SAS URL for a split document blob, enabling direct browser access.

**Query parameter:**

| Param | Required | Description |
|---|---|---|
| `blob_url` | Yes | Full blob storage URL |

**Response `200`:**
```json
{
  "sas_url": "https://<account>.blob.core.windows.net/...?sv=...&sig=..."
}
```

---

### `GET /health`

Returns `{"status": "ok"}`. Use for container liveness probes.

---

## Supported Scope

| Dimension | Values |
|---|---|
| Countries | Canada |
| Provinces | Alberta, Ontario |
| Rule domains | Automotive Regulatory, Provincial, Federal |

---

## Project Structure

```
agents_orchestration/
  agents/           Agent definitions (one per task)
  executers/        Executor classes wrapping each agent
  workflows/        DAG workflow assembly
  models/           Pydantic state and result models
  services/         Cosmos DB service interface and implementation
  controllers/      HTTP route handlers
  config/           Settings, env loading, constants
  DI/               Dependency injection container
  utilities/        SSE helpers, response parsing, consistency utilities

mcp_server/
  tools/            MCP tool definitions (OCR, split, rules)
  config/           Settings and env loading

tools/
  function_app.py   All HTTP-triggered Azure Functions
  services/         OCR, blob, AI Search service implementations
  utilities/        PDF split utilities
  config/           Settings and env loading

ui_react/
  src/              React application source
```
