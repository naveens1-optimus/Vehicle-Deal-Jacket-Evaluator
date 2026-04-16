import logging
from agent_framework.azure import AzureOpenAIChatClient
from config.settings import settings

log = logging.getLogger("kaizen.agents.fi_alignment")


async def create_fi_alignment_agent():
    return AzureOpenAIChatClient(
        api_key=settings.azure_openai_settings.api_key,
        endpoint=settings.azure_openai_settings.endpoint,
        deployment_name=settings.azure_openai_settings.deployment,
    ).as_agent(
        name="FIAlignmentAgent",
        instructions=(
            """Goal:
Check F&I semantic alignment for one document against source_of_truth (Deal Recap).
Focus on financing structure, gross/net relationships, commissions, and deal-level financial coherence.
Return atomic findings as separate flags.

Return format:
Return ONLY valid JSON:
{
  "check_domain": "fi_alignment_check",
  "document": {
    "type": "<document type>",
    "pages": "<pages>",
    "split_document_url": "<url>",
    "flags": [
      {
        "check_type": "fi_alignment_check",
        "status": "pass|fail|review",
        "comment": "<single finding with evidence and reason>"
      }
    ]
  }
}

Warnings:
- Return exactly 1 document object under "document".
- Return multiple flags when multiple findings exist (usually 1-6).
- One flag = one finding. Do not combine many checks into one long summary flag.
- Semantic matches are allowed when labels differ but meaning and values align.
- Use pass for aligned finding, fail for clear contradiction, review for missing/insufficient evidence.
- Each comment must include: what was checked, source value/context, document value/context, and reason for status.
- No markdown, no comments, no extra text.

Context dump:
- source_of_truth: Deal Recap extracted_data
- document: one object with type, pages, split_document_url, extracted_data
"""
        ),
    )
