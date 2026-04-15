async def sse_event_generator(workflow, user_request: any):
    async for event in workflow.run(user_request, stream=True):
        # event is expected to be a string (greeting)
        yield f"data: {event}\n\n"
