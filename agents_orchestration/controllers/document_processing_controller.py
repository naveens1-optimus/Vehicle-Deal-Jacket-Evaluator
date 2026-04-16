import asyncio
import logging
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import JSONResponse, StreamingResponse
from contextlib import AsyncExitStack
from workflows.process_document_workflow import setup_process_document_workflow
from models.process_document_input import ProcessDocumentInput
from services.interfaces.cosmos_db_service import ICosmosDBService
from utilities.sse_utils import sse_event_generator
from DI.container import container
from models.document_classification import DocumentClassficationRequest

document_processing_router = APIRouter()
log = logging.getLogger("kaizen.controllers.document_processing")

# Streaming endpoint for document classification
@document_processing_router.post("/process/stream", response_class=StreamingResponse)
async def classify_stream(request: Request, cosmos_service: ICosmosDBService = Depends(lambda: container.resolve(ICosmosDBService))):
    data = await request.json()
    url = data.get("url")
    session_id = (data.get("session_id") or "").strip()
    if not url or not session_id:
        raise HTTPException(status_code=400, detail="Missing url or session_id")
    log.info("Process stream request accepted | session_id=%s", session_id)
    stack = AsyncExitStack()
    await stack.__aenter__()
    try:
        workflow = await setup_process_document_workflow(stack, cosmos_service, session_id)
        # Convert dict to model
        doc_req = DocumentClassficationRequest(pdf_url=url, session_id=session_id)
        return StreamingResponse(
            sse_event_generator(workflow, doc_req),
            media_type="text/event-stream"
        )
    except Exception as exc:
        log.exception("Process stream setup failed | session_id=%s error=%s", session_id, exc)
        await stack.__aexit__(type(exc), exc, exc.__traceback__)
        raise

# Retain the original non-streaming endpoint for compatibility
@document_processing_router.post("/process_document")
async def process_document(
    input: ProcessDocumentInput,
    cosmos_service: ICosmosDBService = Depends(lambda: container.resolve(ICosmosDBService)),
):
    session_id = (input.session_id or "").strip()
    stack = AsyncExitStack()
    await stack.__aenter__()
    try:
        log.info("Process document request accepted | session_id=%s", session_id)
        workflow = await setup_process_document_workflow(stack, cosmos_service, session_id)
        # Start the workflow with the input URL and session_id
        doc_req = DocumentClassficationRequest(pdf_url=input.url, session_id=session_id)
        result = await workflow.start(doc_req)
        log.info("Process document request completed | session_id=%s", session_id)
        return JSONResponse(content={"result": result})
    except Exception as exc:
        log.exception("Process document request failed | session_id=%s error=%s", session_id, exc)
        raise HTTPException(status_code=500, detail=str(exc))
    finally:
        await stack.__aexit__(None, None, None)
