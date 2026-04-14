async def sse_event_generator(workflow, user_query: str):
    async for event in workflow.run(user_query, stream=True):
        # event is expected to be a string (greeting)
        yield f"data: {event}\n\n"
