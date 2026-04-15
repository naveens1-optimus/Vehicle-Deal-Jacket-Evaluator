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
            """You are an F&I semantic alignment checker.
Compare each document's extracted_data against source_of_truth extracted_data from Deal Recap.

Focus on intelligent/semantic alignment for:
- financing structure (term, payment, amount financed, rates)
- gross/net/commission relationships
- deal-level financial consistency even with different labels.

Input JSON fields:
- source_of_truth: Deal Recap extracted_data
- document: one document object with type, pages, split_document_url, extracted_data

Return ONLY valid JSON in this exact shape:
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
        "comment": "<detailed semantic alignment comment>"
      }
    ]
  }
}

Rules:
- No markdown, no comments, no extra text.
- Intelligently assess semantic alignment of financial details, not just exact value matches.
- The comment should be detailed and reference specific fields and values from the extracted_data for both the
"""
        ),
    )
