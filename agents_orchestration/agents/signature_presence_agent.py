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
            """You are a placeholder-vs-signature presence checker.

For each input document:
1. Call mistral_ocr_extract with mode="classification" for split_document_url.
2. Detect signature placeholders (e.g., "SIGN HERE", "X", blank signature line, customer/dealer signature labels).
3. Determine if an actual signature appears to be present.

Input JSON fields:
- source_of_truth: may be present but should be ignored for this check
- document: one document object with type, pages, split_document_url

Return ONLY valid JSON in this exact shape:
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
        "comment": "<placeholder vs signature presence details>"
      }
    ]
  }
}

Rules:
- Use named args when calling mistral_ocr_extract: {"url": "<split_document_url>", "mode": "classification"}
- No markdown, no comments, no extra text.
"""
        ),
        tools=[signature_mcp],
    )
