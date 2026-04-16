import asyncio
import json
import logging

from config.constants import SUPPORTED_RULES
from models.rules_validation_result import RuleValidationAgentResult, DocumentRuleValidationFlags
from models.workflow_state import WorkflowState
from utilities.agent_response_parser import parse_agent_json_response


def extract_rules_validation_inputs(
    state: WorkflowState,
    rule_type_key: str = "AUTOMOTIVE_RULE_TYPE",
    province_source_field: str = "province",
):
    extraction_result = state.extraction_result
    if not extraction_result or not extraction_result.extracted_documents:
        raise ValueError("Rules validation executor requires extraction_result")

    province_result = state.province_detection_result
    if not province_result:
        raise ValueError("Rules validation executor requires province_detection_result")

    province = getattr(province_result, province_source_field, None)
    if not province:
        raise ValueError(
            f"Rules validation executor requires province_detection_result.{province_source_field}"
        )
    rule_type = SUPPORTED_RULES[rule_type_key]

    documents = [
        {
            "type": d.type,
            "pages": d.pages,
            "split_document_url": d.split_document_url,
            "extracted_data": d.extracted_data,
        }
        for d in extraction_result.extracted_documents
    ]
    return province, rule_type, documents


async def run_rules_validation_per_document(
    *,
    agent,
    province: str,
    rule_type: str,
    documents: list[dict],
    check_domain: str,
    workflow_id: str,
    logger: logging.Logger,
) -> RuleValidationAgentResult:
    semaphore = asyncio.Semaphore(3)

    async def _run_single(document: dict) -> DocumentRuleValidationFlags:
        async with semaphore:
            payload = json.dumps(
                {
                    "province": province,
                    "rule_type": rule_type,
                    "document": document,
                }
            )
            logger.debug(
                "%s single-doc check start | workflow_id=%s type=%s pages=%s",
                check_domain,
                workflow_id,
                document.get("type"),
                document.get("pages"),
            )
            result = await agent.run(payload)
            raw = result.text if hasattr(result, "text") else str(result)
            parsed = parse_agent_json_response(raw)
            if not isinstance(parsed, dict):
                raise RuntimeError(f"{check_domain} agent returned non-object JSON")

            parsed_domain = parsed.get("check_domain") or check_domain
            single_doc = parsed.get("document")

            if single_doc is None:
                docs_list = parsed.get("documents")
                if isinstance(docs_list, list) and docs_list:
                    single_doc = docs_list[0]

            if single_doc is None:
                raise RuntimeError(f"{check_domain} agent returned no document result")

            doc_flags = DocumentRuleValidationFlags(**single_doc)
            if parsed_domain != check_domain:
                logger.warning(
                    "%s domain mismatch | workflow_id=%s expected=%s got=%s",
                    check_domain,
                    workflow_id,
                    check_domain,
                    parsed_domain,
                )
            return doc_flags

    tasks = [_run_single(document) for document in documents]
    doc_flags = await asyncio.gather(*tasks)
    return RuleValidationAgentResult(check_domain=check_domain, documents=doc_flags)
