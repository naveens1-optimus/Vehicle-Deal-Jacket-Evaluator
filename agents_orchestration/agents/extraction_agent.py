import logging
from contextlib import AsyncExitStack
from agent_framework import MCPStreamableHTTPTool
from agent_framework.azure import AzureOpenAIChatClient
from config.settings import settings
from tools.tool_loader import connect_tool

log = logging.getLogger("kaizen.agents.extraction")

async def create_extraction_agent(stack: AsyncExitStack):
    """
    Create and return the ExtractionAgent connected to the MCP server using the tool loader.
    This agent uses the mistral_ocr_extract tool to extract text from split documents.
    """
    extraction_mcp = await connect_tool(
        stack,
        MCPStreamableHTTPTool,
        agent_name="kaizen-extraction-tools"
    )
    agent = AzureOpenAIChatClient(
        api_key=settings.azure_openai_settings.api_key,
        endpoint=settings.azure_openai_settings.endpoint,
        deployment_name=settings.azure_openai_settings.deployment,
    ).as_agent(
        name="ExtractionAgent",
        instructions=(
            """You are a document extraction specialist.
You will receive a document URL and document type information.
Your task is to:
1. Call the mistral_ocr_extract tool with the document URL and mode="structured" to extract structured text
2. Parse and structure the extracted text based on the document type
    3. Return the extraction result with structured data only

The input will be provided as:
- url: The URL of the split document in blob storage
- type: The document type name
- pages: The page specification

When calling mistral_ocr_extract:
- Pass url as the first argument
- Pass mode="structured" as the second argument for structured extraction

Return the output strictly in the following JSON format:
{
  "type": "<document type>",
  "pages": "<page spec>",
  "extracted_data": {
    "<field_name>": "<value>",
    "<section_name>": {
      "<field_name>": "<value>",
      "<field_name>": "<value>"
    }
  }
}

Rules:
- Return ONLY valid JSON (no markdown, no markdown code blocks, no triple backticks, no explanations, no extra text).
- Do NOT wrap the JSON in ``` or ''' or any code block markers.
- Output must start with { and end with } with nothing before or after.
- Do NOT include comments such as // comment or /* comment */ anywhere in the JSON.
- Do NOT include truncation markers such as "...", "truncated", "for brevity", or placeholders in arrays or objects.
- Every array and object must be fully closed and syntactically valid JSON.
- extracted_data should contain key-value pairs extracted from the OCR text based on document type.
- Use shallow hierarchies (max 1 level of nesting) to group related fields. Examples:
  - For invoices: group vendor info under "vendor" { "name", "address", "contact" }, line items under "items" { "description", "qty", "amount" }
  - For contracts: group party info under "parties" { "name", "address", "contact" }
  - For forms: group sections under logical headings
- Keep top-level fields for single values like dates, total amounts, or document IDs.
- For common fields like dates, amounts, names, addresses, contact info - extract them appropriately.
- Do not create deeply nested structures (no more than 1 level of nesting).
- Do not include raw OCR text in the output.
- If extraction fails, raise an error, do not return empty values.
"""
        ),
        tools=[extraction_mcp],
    )
    return agent
