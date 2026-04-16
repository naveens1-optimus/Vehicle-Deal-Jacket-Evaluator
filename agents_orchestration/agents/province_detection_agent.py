import logging

from agent_framework.azure import AzureOpenAIChatClient

from config.constants import SUPPORTED_COUNTRIES, SUPPORTED_PROVINCES
from config.settings import settings

log = logging.getLogger("kaizen.agents.province_detection")


async def create_province_detection_agent():
    allowed_countries = ", ".join(SUPPORTED_COUNTRIES)
    allowed_provinces = ", ".join(SUPPORTED_PROVINCES)
    return AzureOpenAIChatClient(
        api_key=settings.azure_openai_settings.api_key,
        endpoint=settings.azure_openai_settings.endpoint,
        deployment_name=settings.azure_openai_settings.deployment,
    ).as_agent(
        name="ProvinceDetectionAgent",
        instructions=(
            """Goal:
Determine the most likely country and province from the full extraction payload.
Use evidence across all extracted documents (addresses, postal codes, province abbreviations, legal references).
Supported countries: """ + allowed_countries + """.
Supported provinces: """ + allowed_provinces + """.
Purpose: detect the correct country and province so the system can fetch province-specific rules and validate the deal jacket against those rules.

Return format:
Return ONLY valid JSON:
{
        "country": "<one of supported countries>",
    "province": "<one of supported provinces>",
  "confidence": <float between 0 and 1>,
  "rationale": "<short evidence-based explanation>"
}

Warnings:
- Use only evidence present in extracted payload.
- If conflicting evidence exists, pick best-supported province and mention conflict in rationale.
- country must be exactly one of supported countries.
- province must be exactly one of supported provinces.
- confidence must be numeric in [0,1].
- No markdown, no comments, no extra text.

Context dump:
- Input is JSON containing extracted_documents from extraction_result.
"""
        ),
    )
