import json
import re
from typing import Any


def parse_agent_json_response(raw: str) -> Any:
    if not raw or not raw.strip():
        raise RuntimeError("Agent returned an empty response")

    candidates = [_strip_code_fences(raw).strip()]

    extracted = _extract_outer_json(candidates[0])
    if extracted and extracted != candidates[0]:
        candidates.append(extracted)

    for candidate in list(candidates):
        repaired = _repair_common_json_issues(candidate)
        if repaired != candidate:
            candidates.append(repaired)

    last_error: Exception | None = None
    for candidate in candidates:
        try:
            return json.loads(candidate)
        except json.JSONDecodeError as exc:
            last_error = exc

    raise last_error or RuntimeError("Failed to parse agent JSON response")


def _strip_code_fences(text: str) -> str:
    stripped = text.strip()
    if stripped.startswith("```"):
        stripped = re.sub(r"^```[a-zA-Z0-9_-]*\s*", "", stripped)
        stripped = re.sub(r"\s*```$", "", stripped)
    return stripped.strip()


def _extract_outer_json(text: str) -> str:
    start_object = text.find("{")
    start_array = text.find("[")

    starts = [index for index in (start_object, start_array) if index != -1]
    if not starts:
        return text

    start = min(starts)
    end_object = text.rfind("}")
    end_array = text.rfind("]")
    end = max(end_object, end_array)

    if end == -1 or end <= start:
        return text

    return text[start:end + 1]


def _repair_common_json_issues(text: str) -> str:
    repaired = text
    repaired = re.sub(r"^\s*//.*$", "", repaired, flags=re.MULTILINE)
    repaired = re.sub(r"(?m)([^:\\])//.*$", r"\1", repaired)
    repaired = re.sub(r",\s*([}\]])", r"\1", repaired)
    return repaired.strip()