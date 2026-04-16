from tools.helpers import call_function_app_endpoint


def get_raw_rules(query: str, province: str, rule_type: str) -> str:
    """
    Fetches raw rules from Azure AI Search (via Function App endpoint)
    and returns a single merged plain string.

    Input:
    - query: search query text
    - province: province filter
    - rule_type: rule type filter

    Output:
    - A single plain string containing all top results merged together.
    - If no hits are found, returns "No matching rules found."
    """
    response = call_function_app_endpoint(
        path_name="get_raw_rules",
        method="POST",
        timeout=120,
        body_json={"query": query, "province": province, "rule_type": rule_type},
    )

    if not response.get("ok"):
        raise RuntimeError(f"AI search failed: {response}")

    if response.get("response_type") == "text":
        body = response.get("body")
        if isinstance(body, str):
            return body
        raise RuntimeError(f"AI search response missing text body: {response}")

    if response.get("response_type") == "json":
        payload = response.get("json") or {}
        result = payload.get("result")
        if isinstance(result, str):
            return result
        raise RuntimeError(f"AI search response missing 'result' string: {payload}")

    raise RuntimeError(f"Unexpected AI search response type: {response}")
