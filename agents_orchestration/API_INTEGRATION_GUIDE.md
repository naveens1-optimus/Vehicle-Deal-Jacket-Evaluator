# Kaizen Agents Orchestration — API Integration Guide

This guide documents the three public HTTP endpoints exposed by the Agents Orchestration service.

**Base URL:** `https://ca-kaizen-client-ce-dev-01.salmonsmoke-3c58e626.canadaeast.azurecontainerapps.io`

**Endpoints covered:**
- `POST /process/upload`
- `POST /process/stream`
- `GET /blob/sas-token`

---

## 1. POST /process/upload

### Contract

| Field | Value |
|---|---|
| Method | `POST` |
| URL | `/process/upload` |
| Content-Type | `multipart/form-data` |

**Form field:**

| Field | Type | Required | Notes |
|---|---|---|---|
| `file` | File (PDF) | Yes | Only `.pdf` accepted. Non-PDF or empty returns 400. |

### Success Response — `200 OK`

```json
{
  "url": "https://<account>.blob.core.windows.net/<container>/uploads/session-a1b2c3d4e5f6/deal-jacket.pdf",
  "session_id": "session-a1b2c3d4e5f6",
  "file_name": "deal-jacket.pdf"
}
```

### Failure Responses

| Status | Condition | `detail` value |
|---|---|---|
| `400` | File is not a PDF | `Only PDF uploads are supported` |
| `400` | File is empty | `Uploaded file is empty` |
| `500` | Blob upload error | `Failed to upload deal jacket` |

**Failure body shape:**

```json
{ "detail": "<message>" }
```

### How to use the response

- `url` — pass this as the `url` field in the subsequent `POST /process/stream` call.
- `session_id` — pass this as the `session_id` field in the subsequent `POST /process/stream` call.
- `file_name` — informational, display only.

---

## 2. POST /process/stream

### Contract

| Field | Value |
|---|---|
| Method | `POST` |
| URL | `/process/stream` |
| Content-Type | `application/json` |
| Accept | `text/event-stream` |

**Request body:**

```json
{
  "url": "https://.../deal-jacket.pdf",
  "session_id": "session-a1b2c3d4e5f6"
}
```

| Field | Type | Required |
|---|---|---|
| `url` | string | Yes |
| `session_id` | string | Yes |

### Failure Response

| Status | Condition | `detail` value |
|---|---|---|
| `400` | Missing `url` or `session_id` | `Missing url or session_id` |
| `500` | Internal workflow setup failure | error text |

### Success Response — `200 OK` (SSE Stream)

- Content-Type: `text/event-stream`
- Response body is a continuous SSE stream. Connection stays open until all agents complete.

---

### SSE Transport Format

Every message from the server follows standard SSE format:

```
data: <payload>\n\n
```

Each `data:` line carries a single event payload string. Double newline (`\n\n`) marks the end of one event frame.

---

### Chunk Payload Format (WorkflowEvent)

Each payload is a Python-repr-style string in this shape:

```
WorkflowEvent(type='<event_type>', executor_id='<agent_id>', iteration=<n>, data=<data>)
```

| Field | Description |
|---|---|
| `type` | Event kind. Key value for output chunks is `'output'`. Other values like `'start'`, `'end'` may also appear. |
| `executor_id` | Identifies which agent produced this event. Use this to decide which part of your UI state to update. |
| `iteration` | Iteration counter for this executor run. Usually `0`. |
| `data` | The agent's output payload. Shape varies per executor — see below. |

**Only events with `type='output'` carry result data.** Other event types are lifecycle signals and can be used to show a loading/progress indicator.

---

### Chunk Progression — Agent by Agent

Agents run sequentially and in parallel groups. Chunks arrive in this order:

#### Chunk 1 — classify_agent

Raw SSE frame:
```
data: WorkflowEvent(type='output', executor_id='classify_agent', iteration=0, data={'documents': [...], 'pdf_url': '...'})

```

`data` shape:
```json
{
  "documents": [
    {
      "type": "MVPA",
      "pages": "1-3",
      "confidence": 0.97,
      "evidence": "Motor Vehicle Purchase Agreement header found on page 1"
    },
    {
      "type": "Insurance Certificate",
      "pages": "4-5",
      "confidence": 0.91,
      "evidence": "Insurance policy number and provider on page 4"
    }
  ],
  "pdf_url": "https://.../deal-jacket.pdf"
}
```

→ Use this to populate your **Classification Result** view: document types, page ranges, confidence scores.

---

#### Chunk 2 — split_agent

`data` shape:
```json
{
  "documents": [
    {
      "type": "MVPA",
      "pages": "1-3",
      "split_document_url": "https://.../session-xxx/MVPA.pdf"
    },
    {
      "type": "Insurance Certificate",
      "pages": "4-5",
      "split_document_url": "https://.../session-xxx/Insurance_Certificate.pdf"
    }
  ]
}
```

→ Use this to populate your **Split Result** view. The `split_document_url` per document is used as input to `GET /blob/sas-token` when the user opens a finding for review.

---

#### Chunk 3 — extraction_agent

`data` shape:
```json
{
  "extracted_documents": [
    {
      "type": "MVPA",
      "pages": "1-3",
      "split_document_url": "https://.../session-xxx/MVPA.pdf",
      "extracted_data": {
        "buyer_name": "John Doe",
        "vehicle_make": "Toyota",
        "vehicle_model": "Camry",
        "vin": "1HGCM82633A004352",
        "sale_price": 32000
      }
    }
  ]
}
```

→ Use this to populate your **Extraction Result** view per document type. `extracted_data` is a free-form object — fields vary by document type.

---

#### Chunks 4a-4d — consistency_aggregator

The consistency aggregator emits one `output` event carrying results for all four consistency checks together.

`data` shape:
```json
{
  "address_check": {
    "check_domain": "address_consistency",
    "documents": [
      {
        "type": "MVPA",
        "pages": "1-3",
        "split_document_url": "https://.../MVPA.pdf",
        "flags": [
          {
            "check_type": "buyer_address_match",
            "status": "pass",
            "comment": "Buyer address is consistent across all documents"
          }
        ]
      }
    ]
  },
  "vehicle_check": {
    "check_domain": "vehicle_consistency",
    "documents": [
      {
        "type": "MVPA",
        "pages": "1-3",
        "split_document_url": "https://.../MVPA.pdf",
        "flags": [
          {
            "check_type": "vin_match",
            "status": "fail",
            "comment": "VIN on MVPA does not match VIN on Insurance Certificate"
          }
        ]
      }
    ]
  },
  "fi_alignment_check": {
    "check_domain": "fi_alignment",
    "documents": [
      {
        "type": "Finance Agreement",
        "pages": "6-8",
        "split_document_url": "https://.../Finance_Agreement.pdf",
        "flags": [
          {
            "check_type": "finance_amount_match",
            "status": "review",
            "comment": "Finance amount differs by $200 from sale price — manual review recommended"
          }
        ]
      }
    ]
  },
  "signature_presence_check": {
    "check_domain": "signature_presence",
    "documents": [
      {
        "type": "MVPA",
        "pages": "1-3",
        "split_document_url": "https://.../MVPA.pdf",
        "flags": [
          {
            "check_type": "buyer_signature",
            "status": "pass",
            "comment": "Buyer signature present on page 3"
          }
        ]
      }
    ]
  }
}
```

→ Use the four sub-keys to populate four separate flag views:
- `address_check` → Address Flags
- `vehicle_check` → Vehicle Flags
- `fi_alignment_check` → F&I Alignment Flags
- `signature_presence_check` → Signature Flags

Each flag has a `status` field:
- `"pass"` — no issue found
- `"fail"` — issue found
- `"review"` — ambiguous, needs manual review

---

#### Chunk 5 — province_detection_agent

`data` shape:
```json
{
  "country": "Canada",
  "province": "Ontario",
  "confidence": 0.95,
  "rationale": "Address on MVPA shows Ontario postal code. Provincial tax forms for ON are present."
}
```

→ Use this to populate your **Province Detection** view. Province is also used internally to determine which provincial rules apply.

---

#### Chunk 6 — rules_validation_aggregator

The rules validation aggregator emits one `output` event carrying results for all three rule domains.

`data` shape:
```json
{
  "automotive_rules_check": {
    "check_domain": "automotive_rules",
    "documents": [
      {
        "type": "MVPA",
        "pages": "1-3",
        "split_document_url": "https://.../MVPA.pdf",
        "flags": [
          {
            "check_type": "odometer_disclosure",
            "status": "pass",
            "comment": "Odometer disclosure statement is present and signed"
          }
        ]
      }
    ]
  },
  "provincial_rules_check": {
    "check_domain": "provincial_rules",
    "documents": [
      {
        "type": "MVPA",
        "pages": "1-3",
        "split_document_url": "https://.../MVPA.pdf",
        "flags": [
          {
            "check_type": "ontario_bill_of_sale",
            "status": "fail",
            "comment": "Ontario Bill of Sale form is missing from deal jacket"
          }
        ]
      }
    ]
  },
  "federal_rules_check": {
    "check_domain": "federal_rules",
    "documents": [
      {
        "type": "MVPA",
        "pages": "1-3",
        "split_document_url": "https://.../MVPA.pdf",
        "flags": [
          {
            "check_type": "ppsa_lien_check",
            "status": "pass",
            "comment": "No PPSA liens found against VIN"
          }
        ]
      }
    ]
  }
}
```

→ Use the three sub-keys to populate three separate rule flag views:
- `automotive_rules_check` → Automotive Rules Flags
- `provincial_rules_check` → Provincial Rules Flags
- `federal_rules_check` → Federal Rules Flags

Flag `status` values are the same as consistency: `"pass"`, `"fail"`, `"review"`.

---

### Full Final Workflow State

After all chunks are received, you have the complete state. Merge each chunk's `data` under the matching key:

```json
{
  "session_id": "session-a1b2c3d4e5f6",

  "classify_result": {
    "pdf_url": "https://.../deal-jacket.pdf",
    "documents": [
      { "type": "MVPA", "pages": "1-3", "confidence": 0.97, "evidence": "..." },
      { "type": "Insurance Certificate", "pages": "4-5", "confidence": 0.91, "evidence": "..." }
    ]
  },

  "split_result": {
    "documents": [
      { "type": "MVPA", "pages": "1-3", "split_document_url": "https://..." },
      { "type": "Insurance Certificate", "pages": "4-5", "split_document_url": "https://..." }
    ]
  },

  "extraction_result": {
    "extracted_documents": [
      {
        "type": "MVPA",
        "pages": "1-3",
        "split_document_url": "https://...",
        "extracted_data": {
          "buyer_name": "John Doe",
          "vehicle_make": "Toyota",
          "vehicle_model": "Camry",
          "vin": "1HGCM82633A004352",
          "sale_price": 32000
        }
      }
    ]
  },

  "consistency_result": {
    "address_check": {
      "check_domain": "address_consistency",
      "documents": [
        {
          "type": "MVPA", "pages": "1-3", "split_document_url": "https://...",
          "flags": [ { "check_type": "buyer_address_match", "status": "pass", "comment": "..." } ]
        }
      ]
    },
    "vehicle_check": {
      "check_domain": "vehicle_consistency",
      "documents": [
        {
          "type": "MVPA", "pages": "1-3", "split_document_url": "https://...",
          "flags": [ { "check_type": "vin_match", "status": "fail", "comment": "..." } ]
        }
      ]
    },
    "fi_alignment_check": {
      "check_domain": "fi_alignment",
      "documents": [
        {
          "type": "Finance Agreement", "pages": "6-8", "split_document_url": "https://...",
          "flags": [ { "check_type": "finance_amount_match", "status": "review", "comment": "..." } ]
        }
      ]
    },
    "signature_presence_check": {
      "check_domain": "signature_presence",
      "documents": [
        {
          "type": "MVPA", "pages": "1-3", "split_document_url": "https://...",
          "flags": [ { "check_type": "buyer_signature", "status": "pass", "comment": "..." } ]
        }
      ]
    }
  },

  "province_detection_result": {
    "country": "Canada",
    "province": "Ontario",
    "confidence": 0.95,
    "rationale": "Address on MVPA shows Ontario postal code."
  },

  "rules_validation_result": {
    "automotive_rules_check": {
      "check_domain": "automotive_rules",
      "documents": [
        {
          "type": "MVPA", "pages": "1-3", "split_document_url": "https://...",
          "flags": [ { "check_type": "odometer_disclosure", "status": "pass", "comment": "..." } ]
        }
      ]
    },
    "provincial_rules_check": {
      "check_domain": "provincial_rules",
      "documents": [
        {
          "type": "MVPA", "pages": "1-3", "split_document_url": "https://...",
          "flags": [ { "check_type": "ontario_bill_of_sale", "status": "fail", "comment": "..." } ]
        }
      ]
    },
    "federal_rules_check": {
      "check_domain": "federal_rules",
      "documents": [
        {
          "type": "MVPA", "pages": "1-3", "split_document_url": "https://...",
          "flags": [ { "check_type": "ppsa_lien_check", "status": "pass", "comment": "..." } ]
        }
      ]
    }
  }
}
```

### Initial State (Before First Chunk)

When the stream connection is first opened, your state object should be initialized as:

```json
{
  "session_id": "session-a1b2c3d4e5f6",
  "classify_result": null,
  "split_result": null,
  "extraction_result": null,
  "consistency_result": null,
  "province_detection_result": null,
  "rules_validation_result": null
}
```

As each `output` chunk arrives, set the corresponding key from null to the populated object. Your UI sections can check for null to show a loading state.

### executor_id to State Key Mapping

| `executor_id` in chunk | State key to populate |
|---|---|
| `classify_agent` | `classify_result` |
| `split_agent` | `split_result` |
| `extraction_agent` | `extraction_result` |
| `consistency_aggregator` | `consistency_result` |
| `province_detection_agent` | `province_detection_result` |
| `rules_validation_aggregator` | `rules_validation_result` |

---

## 3. GET /blob/sas-token

### Contract

| Field | Value |
|---|---|
| Method | `GET` |
| URL | `/blob/sas-token` |
| Query params | `url`, `expiry_minutes` |

**Query parameters:**

| Param | Type | Required | Default | Constraints |
|---|---|---|---|---|
| `url` | string (URL-encoded) | Yes | — | Must be a valid blob URL: `https://<account>.blob.core.windows.net/<container>/<blob>` |
| `expiry_minutes` | integer | No | `15` | Min `1`, Max `60` |

**Example request:**

```
GET /blob/sas-token?url=https%3A%2F%2Faccount.blob.core.windows.net%2Fcontainer%2Fsession-xxx%2FMVPA.pdf&expiry_minutes=15
```

### Success Response — `200 OK`

```json
{
  "sas_url": "https://<account>.blob.core.windows.net/<container>/<path>?sv=...&se=...&sr=b&sp=r&sig=...",
  "expiry_minutes": 15
}
```

### Failure Responses

| Status | Condition | `detail` value |
|---|---|---|
| `400` | Invalid blob URL format or account key unavailable | error text |
| `500` | Unexpected server error | `Failed to generate SAS token` |

### How to use the response

- Take `sas_url` and use it as a direct URL to load or display the PDF document.
- The URL is a time-limited read-only link to the split document stored in blob storage.
- After `expiry_minutes`, the link expires. Call this endpoint again with the same `url` to get a fresh SAS link.

**When to call this endpoint:**
- When a user clicks on any finding/flag that has a `split_document_url`.
- Pass the `split_document_url` value (from `split_result`, `consistency_result`, or `rules_validation_result`) as the `url` query param.

---

## Flow 1 — Upload PDF then Process

Use this when you have a local PDF file to upload.

**Step 1:** Upload the file.

```
POST /process/upload
Content-Type: multipart/form-data

file: <binary PDF>
```

**Step 2:** Use the upload response to start streaming.

```json
// From upload response:
{
  "url": "https://<account>.blob.core.windows.net/.../deal-jacket.pdf",
  "session_id": "session-a1b2c3d4e5f6",
  "file_name": "deal-jacket.pdf"
}
```

**Step 3:** Start the pipeline stream.

```
POST /process/stream
Content-Type: application/json
Accept: text/event-stream

{
  "url": "<url from step 2>",
  "session_id": "<session_id from step 2>"
}
```

**Step 4:** Read SSE chunks and merge each output event into your state object (see chunk progression above).

**Step 5 (on finding click):** Call SAS endpoint using `split_document_url` from any flag.

```
GET /blob/sas-token?url=<encoded_split_document_url>
```

Use returned `sas_url` to load or display the PDF.

---

## Flow 2 — Enter PDF URL then Process

Use this when you already have a publicly accessible or blob PDF URL.

**Step 1:** Generate a session ID on your side (e.g. `session-` + random hex), or use any stable identifier.

**Step 2:** Start the pipeline stream directly.

```
POST /process/stream
Content-Type: application/json
Accept: text/event-stream

{
  "url": "https://<your-pdf-url>/deal-jacket.pdf",
  "session_id": "session-a1b2c3d4e5f6"
}
```

**Step 3:** Read SSE chunks and merge each output event into your state object.

**Step 4 (on finding click):** Call SAS endpoint using `split_document_url`.

```
GET /blob/sas-token?url=<encoded_split_document_url>
```

---

## What to Display After Each Chunk

| Chunk (`executor_id`) | State key populated | What to show |
|---|---|---|
| `classify_agent` | `classify_result` | Document types, page ranges, confidence |
| `split_agent` | `split_result` | Split document list with links |
| `extraction_agent` | `extraction_result` | Extracted fields per document |
| `consistency_aggregator` | `consistency_result` | Address, Vehicle, F&I, Signature flags |
| `province_detection_agent` | `province_detection_result` | Detected country and province |
| `rules_validation_aggregator` | `rules_validation_result` | Automotive, Provincial, Federal rule flags |

For consistency and rules flags, each flag has:
- `check_type` — name of the check
- `status` — `"pass"` / `"fail"` / `"review"`
- `comment` — human-readable explanation

---


