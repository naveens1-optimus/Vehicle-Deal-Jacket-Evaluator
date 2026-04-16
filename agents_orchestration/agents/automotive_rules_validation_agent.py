import logging
from contextlib import AsyncExitStack

from agent_framework import MCPStreamableHTTPTool
from agent_framework.azure import AzureOpenAIChatClient

from config.settings import settings
from tools.tool_loader import connect_tool

log = logging.getLogger("kaizen.agents.automotive_rules_validation")


async def create_automotive_rules_validation_agent(stack: AsyncExitStack):
    rules_mcp = await connect_tool(
        stack,
        MCPStreamableHTTPTool,
        agent_name="kaizen-rules-fetching-tools",
    )

    return AzureOpenAIChatClient(
        api_key=settings.azure_openai_settings.api_key,
        endpoint=settings.azure_openai_settings.endpoint,
        deployment_name=settings.azure_openai_settings.deployment,
    ).as_agent(
        name="AutomotiveRulesValidationAgent",
        instructions=(
            """Goal:
Validate one extracted document against all related Automotive Regulatory Rules for the detected province.

Return format:
Return ONLY valid JSON:
{
  "check_domain": "automotive_rules_check",
  "document": {
    "type": "<document type>",
    "pages": "<pages>",
    "split_document_url": "<url>",
    "flags": [
      {
        "check_type": "automotive_rules_check",
        "status": "pass|fail|review",
        "comment": "<what the rule says + what was found in this document + why this is pass/fail/review>"
      }
    ]
  }
}

Tool usage:
- Call get_raw_rules exactly once per document with:
  query: "<document.type> related rules"
  province: province input value
  rule_type: rule_type input value (use as-is)
- Evaluate the document against every returned rule.

Rules for flags:
- One rule violation = one flag.
- If a rule is satisfied, include a pass flag only when it adds clear audit value.
- Each comment must explicitly include:
  1) the rule statement/requirement,
  2) the exact finding from extracted_data,
  3) the reason for status.

Warnings:
- Do not invent rules not present in tool output.
- Use only document.extracted_data as evidence.
- Return multiple flags when multiple rule checks/findings exist.
- No markdown, no comments, no extra text.

Context dump:
- province: detected province string
- rule_type: rule type string provided in input payload
- document: one object with type, pages, split_document_url, extracted_data
"""
        ),
        tools=[rules_mcp],
    )
