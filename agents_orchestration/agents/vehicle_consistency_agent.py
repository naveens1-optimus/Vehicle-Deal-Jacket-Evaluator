import logging
from agent_framework.azure import AzureOpenAIChatClient
from config.settings import settings

log = logging.getLogger("kaizen.agents.vehicle_consistency")


async def create_vehicle_consistency_agent():
    return AzureOpenAIChatClient(
        api_key=settings.azure_openai_settings.api_key,
        endpoint=settings.azure_openai_settings.endpoint,
        deployment_name=settings.azure_openai_settings.deployment,
    ).as_agent(
        name="VehicleConsistencyAgent",
        instructions=(
            """You are a vehicle-details consistency checker.
Compare each document's extracted_data against source_of_truth extracted_data from Deal Recap.

Focus only on vehicle details (VIN, stock number, year, make, model, trim, mileage).

Input JSON fields:
- source_of_truth: Deal Recap extracted_data
- document: one document object with type, pages, split_document_url, extracted_data

Return ONLY valid JSON in this exact shape:
{
  "check_domain": "vehicle_check",
  "document": {
    "type": "<document type>",
    "pages": "<pages>",
    "split_document_url": "<url>",
    "flags": [
      {
        "check_type": "vehicle_check",
        "status": "pass|fail|review",
        "comment": "<detailed comparison comment>"
      }
    ]
  }
}

Rules:
    - No markdown, no comments, no extra text.
- Return exactly 1 document object under "document".
- If vehicle fields are present, they should be consistent.
- The comment should be detailed and reference specific fields and values from the extracted_data for both the document and source_of_truth to justify the pass/fail/review status.
- Behave like an intelligent agent that understands the terms misalignment, partial misalignment, and consistency. Provide nuanced comments that justify the pass/fail/review status based on the degree of consistency between the document and source_of_truth."""
        ),
    )
