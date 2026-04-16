import asyncio
import json
import logging
from agent_framework import Executor, WorkflowContext, handler
from config.settings import settings

from models.split_agent_result import SplitAgentResult
from models.extraction_result import ExtractedDocument, ExtractionAgentResult
from models.workflow_state import WorkflowState
from services.interfaces.cosmos_db_service import ICosmosDBService
from utilities.agent_response_parser import parse_agent_json_response

log = logging.getLogger("kaizen.executors.extraction")


class ExtractionExecutor(Executor):
    def __init__(self, agent, cosmos_service: ICosmosDBService, workflow_id: str, progress_queue: asyncio.Queue | None = None):
        super().__init__("extraction_agent")
        self._agent = agent
        self._cosmos_service = cosmos_service
        self._workflow_id = workflow_id
        self._q = progress_queue
        self._batch_size = settings.extraction_settings.batch_size

    @handler
    async def process(self, state: WorkflowState, ctx: WorkflowContext[WorkflowState]):
        split_result = state.split_result
        if not split_result or not split_result.documents:
            raise ValueError("ExtractionExecutor received no split_result documents")

        documents = split_result.documents
        log.info("ExtractionExecutor start | workflow_id=%s documents=%d", self._workflow_id, len(documents))
        
        if self._q:
            await self._q.put({
                "event": "extraction_agent_running",
                "data": (
                    f"ExtractionAgent processing {len(documents)} document(s) "
                    f"with batch_size={self._batch_size}"
                ),
            })

        try:
            extracted_docs = await self._extract_in_batches(documents)
        except Exception as exc:
            log.exception("ExtractionAgent parallel processing failed | workflow_id=%s error=%s", self._workflow_id, exc)
            raise

        extraction_result = ExtractionAgentResult(extracted_documents=extracted_docs)
        updated_state = state.model_copy(update={"extraction_result": extraction_result})
        session_id = state.session_id or self._workflow_id

        # Persist final state directly from extraction executor.
        await self._cosmos_service.upsert_workflow_state(session_id, updated_state.dict())

        log.info("ExtractionExecutor completed extraction | workflow_id=%s extracted=%d", self._workflow_id, len(extracted_docs))

        # Emit extraction state for streaming and forward to consistency executors.
        await ctx.yield_output(updated_state)
        await ctx.send_message(updated_state)

    async def _extract_in_batches(self, documents) -> list[ExtractedDocument]:
        """Run extraction in bounded batches to avoid overwhelming downstream services."""
        extracted_docs: list[ExtractedDocument] = []
        total = len(documents)

        for batch_start in range(0, total, self._batch_size):
            batch = documents[batch_start:batch_start + self._batch_size]
            batch_number = (batch_start // self._batch_size) + 1
            total_batches = (total + self._batch_size - 1) // self._batch_size

            log.debug(
                "ExtractionExecutor processing batch %d/%d | workflow_id=%s batch_size=%d",
                batch_number,
                total_batches,
                self._workflow_id,
                len(batch),
            )

            if self._q:
                await self._q.put({
                    "event": "extraction_batch_running",
                    "data": f"Extraction batch {batch_number}/{total_batches} processing {len(batch)} document(s)",
                })

            tasks = [self._extract_document(doc) for doc in batch]
            batch_results = await asyncio.gather(*tasks)
            extracted_docs.extend(batch_results)

        return extracted_docs

    async def _extract_document(self, document) -> ExtractedDocument:
        """Extract a single document using the extraction agent."""
        doc_type = document.type
        pages = document.pages
        url = document.split_document_url

        log.debug("ExtractionExecutor extracting document | workflow_id=%s type=%s pages=%s", self._workflow_id, doc_type, pages)
        
        agent_input = json.dumps({
            "url": url,
            "type": doc_type,
            "pages": pages
        })

        log.debug("ExtractionAgent.run() invoked | workflow_id=%s type=%s pages=%s", self._workflow_id, doc_type, pages)
        try:
            result = await self._agent.run(agent_input)
            log.debug("ExtractionAgent.run() completed | workflow_id=%s type=%s", self._workflow_id, doc_type)
        except Exception as exc:
            log.exception("ExtractionAgent.run() failed | type=%s error=%s", doc_type, exc)
            raise

        # Parse agent output as JSON
        raw = result.text if hasattr(result, "text") else str(result)
        try:
            result_json = parse_agent_json_response(raw)
            if isinstance(result_json, dict) and "error" in result_json:
                raise RuntimeError(f"Extraction agent returned error: {result_json['error']}")
            
            # Create ExtractedDocument with split document info + extracted data
            extracted_doc = ExtractedDocument(
                type=result_json.get("type", doc_type),
                pages=result_json.get("pages", pages),
                split_document_url=url,
                extracted_data=result_json.get("extracted_data")
            )
            log.debug("ExtractionExecutor completed document extraction | workflow_id=%s type=%s", self._workflow_id, doc_type)
            return extracted_doc
        except Exception as exc:
            log.error("Failed to parse extraction agent output | type=%s error=%s raw=%s", doc_type, exc, raw)
            raise
