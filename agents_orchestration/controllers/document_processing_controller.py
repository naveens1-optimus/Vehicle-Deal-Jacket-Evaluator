import asyncio
import logging
import uuid
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi import File, UploadFile
from fastapi.responses import JSONResponse, StreamingResponse
from contextlib import AsyncExitStack
from azure.core.exceptions import ResourceExistsError
from azure.storage.blob.aio import BlobServiceClient
from workflows.process_document_workflow import setup_process_document_workflow
from models.process_document_input import ProcessDocumentInput
from services.interfaces.cosmos_db_service import ICosmosDBService
from utilities.sse_utils import sse_event_generator
from DI.container import container
from models.document_classification import DocumentClassficationRequest
from config.settings import settings

document_processing_router = APIRouter()
log = logging.getLogger("kaizen.controllers.document_processing")


@document_processing_router.post("/process/upload")
async def upload_deal_jacket(file: UploadFile = File(...)):
    filename = (file.filename or "deal-jacket.pdf").strip()
    safe_name = Path(filename).name or "deal-jacket.pdf"
    if not safe_name.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF uploads are supported")

    file_bytes = await file.read()
    if not file_bytes:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    session_id = f"session-{uuid.uuid4().hex[:12]}"
    blob_name = f"uploads/{session_id}/{safe_name.replace(' ', '_')}"

    client = BlobServiceClient.from_connection_string(
        settings.azure_blob_storage_settings.connection_string
    )
    try:
        container_name = settings.azure_blob_storage_settings.deal_jacket_container_name
        container_client = client.get_container_client(container_name)
        try:
            await container_client.create_container()
        except ResourceExistsError:
            pass

        await container_client.upload_blob(name=blob_name, data=file_bytes, overwrite=True)
        blob_url = f"https://{client.account_name}.blob.core.windows.net/{container_name}/{blob_name}"
        log.info("Deal jacket uploaded | session_id=%s blob=%s", session_id, blob_name)
        return JSONResponse(content={"url": blob_url, "session_id": session_id, "file_name": safe_name})
    except Exception as exc:
        log.exception("Deal jacket upload failed | file=%s error=%s", safe_name, exc)
        raise HTTPException(status_code=500, detail="Failed to upload deal jacket")
    finally:
        await client.close()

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
