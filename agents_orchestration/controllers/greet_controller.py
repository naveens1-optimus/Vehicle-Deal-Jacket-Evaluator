import asyncio
from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse
from contextlib import AsyncExitStack
from workflows.greet_workflow import setup_greet_workflow
from utilities.sse_utils import sse_event_generator

greet_router = APIRouter()

@greet_router.post("/greet/stream", response_class=StreamingResponse)
async def greet_stream(request: Request):
    data = await request.json()
    user_query = data.get("query", "Hello!")
    stack = AsyncExitStack()
    await stack.__aenter__()
    try:
        workflow = await setup_greet_workflow(stack)
        return StreamingResponse(
            sse_event_generator(workflow, user_query),
            media_type="text/event-stream"
        )
    except Exception as exc:
        await stack.__aexit__(type(exc), exc, exc.__traceback__)
        raise
