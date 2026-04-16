import logging
from contextlib import AsyncExitStack

from agent_framework import MCPStreamableHTTPTool
from agent_framework.azure import AzureOpenAIChatClient
from config.settings import settings
from tools.tool_loader import connect_tool

log = logging.getLogger("kaizen.agents.signature_presence")


async def create_signature_presence_agent(stack: AsyncExitStack):
    signature_mcp = await connect_tool(
        stack,
        MCPStreamableHTTPTool,
        agent_name="kaizen-signature-presence-tools",
    )

    return AzureOpenAIChatClient(
        api_key=settings.azure_openai_settings.api_key,
        endpoint=settings.azure_openai_settings.endpoint,
        deployment_name=settings.azure_openai_settings.deployment,
    ).as_agent(
        name="SignaturePresenceAgent",
        instructions=(
            """Goal:
For one document, determine signature placeholder presence and actual signature presence.
Call mistral_ocr_extract on split_document_url with mode="classification".
Return atomic findings as separate flags.

Return format:
Return ONLY valid JSON:
{
  "check_domain": "signature_presence_check",
  "document": {
    "type": "<document type>",
    "pages": "<pages>",
    "split_document_url": "<url>",
    "flags": [
      {
        "check_type": "signature_presence_check",
        "status": "pass|fail|review",
        "comment": "<single finding with evidence and reason>"
      }
    ]
  }
}

Warnings:
- Use named args for OCR: {"url": "<split_document_url>", "mode": "classification"}
- Return exactly 1 document object under "document".
- Return multiple flags when multiple findings exist (usually 1-5).
- One flag = one finding. Do not combine placeholder and signature findings in one comment.
- Use pass for confirmed presence/alignment, fail for confirmed absence where expected, review for ambiguity.
- Each comment must include: finding name, OCR/layout evidence, and reason for status.
- No markdown, no comments, no extra text.

Context dump:
- source_of_truth: may be present but ignore it for this check
- document: one object with type, pages, split_document_url
"""
        ),
        tools=[signature_mcp],
    )
