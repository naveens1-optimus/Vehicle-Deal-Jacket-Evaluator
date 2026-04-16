
# Mistral OCR extraction tool for MCP server (FastMCP style, not agent_framework function tool)
from tools.helpers import call_function_app_endpoint

def mistral_ocr_extract(url: str, mode: str = "structured") -> str:
    """
    Extracts text from a PDF at the given URL using the Mistral Document AI OCR service (calls Function App endpoint).
    
    Args:
        url: The URL of the PDF document
        mode: Extraction mode - "classification" for classification tasks or "structured" for structured data extraction
    
    Returns OCR text as a plain string for downstream processing.
    """
    response = call_function_app_endpoint(
        path_name="ocr_extract",
        method="POST",
        timeout=300,
        body_json={"url": url, "mode": mode}
    )

    if not response.get("ok"):
        raise RuntimeError(f"OCR extraction failed: {response}")

    if response.get("response_type") == "json":
        payload = response.get("json") or {}
        result = payload.get("result")
        if isinstance(result, str):
            return result
        raise RuntimeError(f"OCR response missing 'result': {payload}")

    raise RuntimeError(f"Unexpected OCR response type: {response}")
