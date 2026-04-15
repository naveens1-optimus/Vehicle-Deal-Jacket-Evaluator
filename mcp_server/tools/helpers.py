from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse
import json

import httpx

from config.settings import settings
from shared.consts.constants import FUNCTION_APP_PATHS


def _read_sse_events(response: httpx.Response) -> list[str]:
    events: list[str] = []
    current_data_lines: list[str] = []

    for line in response.iter_lines():
        if not line:
            if current_data_lines:
                events.append("\n".join(current_data_lines))
                current_data_lines = []
            continue

        if line.startswith("data:"):
            current_data_lines.append(line[5:].lstrip())

    if current_data_lines:
        events.append("\n".join(current_data_lines))

    return events


def call_function_app_endpoint(
    path_name: str,
    method: str = "GET",
    timeout: int = 10,
    body_json: dict = None,
) -> dict:
    base_url = settings.tools_connection_settings.function_app_base_url
    function_code = settings.tools_connection_settings.function_app_code

    endpoint_path = FUNCTION_APP_PATHS.get(path_name)
    if not endpoint_path:
        raise ValueError(f"Unknown Function App path name: {path_name}")

    configured_parsed = urlparse(base_url)
    full_url = urlunparse(
        (
            configured_parsed.scheme,
            configured_parsed.netloc,
            endpoint_path,
            "",
            "",
            "",
        )
    )

    parsed = urlparse(full_url)
    query_items = dict(parse_qsl(parsed.query, keep_blank_values=True))
    if function_code and "code" not in query_items:
        query_items["code"] = function_code
    url = urlunparse(parsed._replace(query=urlencode(query_items)))

    headers = {"Accept": "text/event-stream, application/json, text/plain"}
    try:
        with httpx.Client(timeout=timeout) as client:
            request_args = {}
            if body_json is not None:
                request_args["json"] = body_json
            with client.stream(method=method, url=url, headers=headers, **request_args) as response:
                content_type = response.headers.get("content-type", "").lower()

                if "text/event-stream" in content_type:
                    events = _read_sse_events(response)
                    return {
                        "ok": 200 <= response.status_code < 300,
                        "status_code": response.status_code,
                        "upstream": url,
                        "response_type": "sse",
                        "events": events,
                    }

                body = response.read().decode("utf-8", errors="replace")

                if "application/json" in content_type:
                    try:
                        payload = json.loads(body)
                    except json.JSONDecodeError:
                        payload = None
                    if payload is not None:
                        return {
                            "ok": 200 <= response.status_code < 300,
                            "status_code": response.status_code,
                            "upstream": url,
                            "response_type": "json",
                            "json": payload,
                        }

                return {
                    "ok": 200 <= response.status_code < 300,
                    "status_code": response.status_code,
                    "upstream": url,
                    "response_type": "text",
                    "body": body,
                }
    except httpx.RequestError as exc:
        return {
            "ok": False,
            "status_code": None,
            "upstream": url,
            "error": str(exc),
        }
