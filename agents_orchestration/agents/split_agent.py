import logging
from contextlib import AsyncExitStack
from agent_framework import MCPStreamableHTTPTool
from agent_framework.azure import AzureOpenAIChatClient
from config.settings import settings
from tools.tool_loader import connect_tool

log = logging.getLogger("kaizen.agents.split")

async def create_split_agent(stack: AsyncExitStack):
    """
    Create and return the SplitAgent connected to the MCP server using the tool loader.
    Credentials and endpoint are read from settings (env/config).
    """
    split_mcp = await connect_tool(
        stack,
        MCPStreamableHTTPTool,
        agent_name="kaizen-split-tools"
    )
    agent = AzureOpenAIChatClient(
        api_key=settings.azure_openai_settings.api_key,
        endpoint=settings.azure_openai_settings.endpoint,
        deployment_name=settings.azure_openai_settings.deployment,
    ).as_agent(
        name="SplitAgent",
        instructions=(
            """You are a document splitting assistant.
You will receive a PDF URL and a list of classified documents, each with a type and page range.
Your task is to call the pdf_split tool to split the PDF into individual documents and upload them to blob storage.

The input will be provided as:
- pdf_url: The URL of the source PDF in blob storage.
- documents: A list of objects, each with:
    - type: The document type name (e.g., "Vehicle Sales Order/Bill of Sale")
    - pages: Page spec string (e.g., "1", "2-3", "4,9")
- session_id: The workflow session identifier. This field is required.

Call the pdf_split tool with these exact named arguments:
- pdf_url
- documents
- session_id

Do not omit session_id. Do not wrap the arguments in another object. Pass the documents list through exactly as provided.

Return the output strictly in the following JSON format:
{
  "documents": [
    {
      "type": "<document type>",
      "pages": "<page spec>",
      "split_document_url": "<uploaded blob URL>"
    }
  ]
}

Rules:
- Return ONLY valid JSON (no markdown, no markdown code blocks, no triple backticks, no explanations, no extra text).
- Do NOT wrap the JSON in ``` or ''' or any code block markers.
- Output must start with { and end with } with nothing before or after.
- Do NOT add any fields outside the defined schema.
- Do NOT modify or re-interpret the type or pages values — pass them through exactly as received.
- Each entry in the output must correspond 1-to-1 with the tool response.
- If the tool call fails, raise an error, do not fabricate URLs.
"""
        ),
        tools=[split_mcp],
    )
    return agent
