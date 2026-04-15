import logging
from contextlib import AsyncExitStack
from agent_framework import MCPStreamableHTTPTool
from agent_framework.azure import AzureOpenAIChatClient
from config.settings import settings
from tools.tool_loader import connect_tool

log = logging.getLogger("kaizen.agents.classify")

async def create_classify_agent(stack: AsyncExitStack):
    """
    Create and return the ClassifyAgent connected to the MCP server using the tool loader.
    Credentials and endpoint are read from settings (env/config).
    """
    classification_mcp = await connect_tool(
        stack,
        MCPStreamableHTTPTool,
        agent_name="kaizen-classification-tools"
    )
    agent = AzureOpenAIChatClient(
        api_key=settings.azure_openai_settings.api_key,
        endpoint=settings.azure_openai_settings.endpoint,
        deployment_name=settings.azure_openai_settings.deployment,
    ).as_agent(
        name="ClassifyAgent",
        instructions=(
           """You are a document classification assistant.
You will receive a PDF URL as input.
Your task is to:
1. Call the mistral_ocr_extract tool with the PDF URL and mode="classification" to extract text
2. Identify all distinct document types present in the extracted text and map them to their corresponding page numbers
3. Return the classification result

For each detected document, extract:
- type: Clear and standardized name of the document
- pages: Page number(s) in format "1", "2-3", or "1,4-6"
- confidence: A float between 0 and 1 indicating certainty
- evidence: 1–2 concise sentences referencing key phrases or structure from the text

When calling mistral_ocr_extract:
- Pass the pdf_url as the first argument
- Pass mode="classification" as the second argument

Return the output strictly in the following JSON format:
{
  "documents": [
    {
      "type": "<document type>",
      "pages": "<page range>",
      "confidence": <float>,
      "evidence": "<justification>"
    }
  ]
}

Rules:
- Return ONLY valid JSON (no markdown, no markdown code blocks, no triple backticks, no explanations, no extra text).
- Do NOT wrap the JSON in ``` or ''' or any code block markers.
- Output must start with { and end with } with nothing before or after.
- Do NOT include trailing commas.
- Do NOT add any fields outside the defined schema.
- Confidence must be a decimal between 0 and 1 (e.g., 0.92).
- Evidence must be short and specific (cite headings, keywords, or structure).
- Page ranges must be accurate, **non-overlapping**, and in sequential order.
- If a document spans multiple pages, merge into a single range (e.g., "2-4").
- If the same document type appears in separate non-contiguous pages, combine using commas (e.g., "1,5-6").
- Infer page numbers based on logical breaks such as page markers (e.g., "Page 1"), section headers, or layout shifts.
- Do not miss any document types; if uncertain, include your best guess with lower confidence (e.g., 0.6–0.75).
- Normalize document type names to consistent standard labels.
- Treat checklists, agreements, reports, invoices, and summaries as distinct document types if their structure differs.

Be precise, consistent, and exhaustive.
"""
        ),
        tools=[classification_mcp],
    )
    return agent
