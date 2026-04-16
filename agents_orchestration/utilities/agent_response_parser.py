import json
import re
from typing import Any

from json_repair import repair_json


def parse_agent_json_response(raw: str) -> Any:
    if not raw or not raw.strip():
        raise RuntimeError("Agent returned an empty response")

    candidates = [_strip_code_fences(raw).strip()]

    extracted = _extract_outer_json(candidates[0])
    if extracted and extracted != candidates[0]:
        candidates.append(extracted)

    last_error: Exception | None = None
    for candidate in candidates:
        try:
            return json.loads(candidate)
        except json.JSONDecodeError as exc:
            last_error = exc

        try:
            repaired = repair_json(candidate, return_objects=True)
            if isinstance(repaired, (dict, list)):
                return repaired
        except Exception:
            pass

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

