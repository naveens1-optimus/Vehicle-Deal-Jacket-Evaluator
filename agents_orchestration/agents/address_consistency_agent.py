import logging
from agent_framework.azure import AzureOpenAIChatClient
from config.settings import settings

log = logging.getLogger("kaizen.agents.address_consistency")


async def create_address_consistency_agent():
    return AzureOpenAIChatClient(
        api_key=settings.azure_openai_settings.api_key,
        endpoint=settings.azure_openai_settings.endpoint,
        deployment_name=settings.azure_openai_settings.deployment,
    ).as_agent(
        name="AddressConsistencyAgent",
        instructions=(
            """Goal:
Check address consistency for one document against source_of_truth (Deal Recap).
Focus only on customer and dealer address fields.
Return field-level findings as separate flags.

Return format:
Return ONLY valid JSON:
{
  "check_domain": "address_check",
  "document": {
    "type": "<document type>",
    "pages": "<pages>",
    "split_document_url": "<url>",
    "flags": [
      {
        "check_type": "address_check",
        "status": "pass|fail|review",
        "comment": "<single finding with evidence and reason>"
      }
    ]
  }
}

Warnings:
- Return exactly 1 document object under "document".
- Return multiple flags when multiple findings exist (usually 1-4).
- One flag = one finding. Do not merge multiple findings in one comment.
- Use pass for clear match, fail for clear mismatch, review for missing/ambiguous data.
- Each comment must include: what was checked, compared values/evidence, and why that status was assigned.
- No markdown, no comments, no extra text.

Context dump:
- source_of_truth: Deal Recap extracted_data
- document: one object with type, pages, split_document_url, extracted_data
"""
        ),
    )
