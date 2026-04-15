# PDF split tool for MCP server (FastMCP style, not agent_framework function tool)
from typing import List
from tools.helpers import call_function_app_endpoint


def pdf_split(pdf_url: str, documents: List[dict], session_id: str = "") -> List[dict]:
    """
    Splits a PDF by document type and page ranges, uploads each split to blob storage,
    and returns a consolidated list of documents with their split_document_url.

    Each item in `documents` must have:
        - type: str  (document type name)
        - pages: str (page spec such as "1", "2-3", "4,9")

    Returns a list of:
        { "type": str, "pages": str, "split_document_url": str }
    """
    response = call_function_app_endpoint(
        path_name="pdf_split",
        method="POST",
        timeout=120,
        body_json={"pdf_url": pdf_url, "documents": documents, "session_id": session_id},
    )

    if not response.get("ok"):
        raise RuntimeError(f"PDF split failed: {response}")

    if response.get("response_type") == "json":
        payload = response.get("json") or {}
        result = payload.get("documents")
        if isinstance(result, list):
            return result
        raise RuntimeError(f"PDF split response missing 'documents': {payload}")

    raise RuntimeError(f"Unexpected PDF split response type: {response}")
