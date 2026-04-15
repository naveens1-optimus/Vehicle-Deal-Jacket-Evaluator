
# Mistral OCR extraction tool for MCP server (FastMCP style, not agent_framework function tool)
from tools.helpers import call_function_app_endpoint

def mistral_ocr_extract(url: str) -> str:
    """
    Extracts text from a PDF at the given URL using the Mistral Document AI OCR service (calls Function App endpoint).
    Returns OCR text as a plain string for downstream LLM classification.
    """
    response = call_function_app_endpoint(
        path_name="ocr_extract",
        method="POST",
        timeout=120,
        body_json={"url": url, "mode": "classification"}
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
