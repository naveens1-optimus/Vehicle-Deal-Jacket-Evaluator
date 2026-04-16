import logging
from contextlib import AsyncExitStack
from config.settings import settings

log = logging.getLogger(__name__)

async def connect_tool(stack: AsyncExitStack, tool_class, agent_name: str, *args, **kwargs):
    """
    Generic method to connect to an MCP tool and execute it with provided arguments.
    - stack: AsyncExitStack for context management
    - tool_class: The class of the MCP tool (e.g., MCPStreamableHTTPTool)
    - agent_name: Name of the agent/tool instance
    - *args, **kwargs: Arguments to pass to the tool's __call__ or execution method
    Returns: The result of executing the tool
    """,
    mcp_url = settings.mcp_server_connection_settings.mcp_server_url
    request_timeout_seconds = settings.mcp_server_connection_settings.request_timeout_seconds
    log.info("Connecting MCP tool | agent_name=%s url=%s", agent_name, mcp_url)
    try:
        tool_instance = await stack.enter_async_context(
            tool_class(
                name=agent_name,
                url=mcp_url,
                http_path=mcp_url,
                protocol="streamable-http",
                request_timeout=request_timeout_seconds,
            )
        )
    except Exception as exc:
        log.exception("Failed to connect %s MCP tool: %s", agent_name, exc)
        raise
    log.info("MCP tool connected | agent_name=%s", agent_name)
    # Execute the tool with provided arguments
    return  tool_instance