import logging
from contextlib import AsyncExitStack
from agent_framework import MCPStreamableHTTPTool
from agent_framework.azure import AzureOpenAIChatClient
from config.settings import settings
from tools.tool_loader import connect_tool

log = logging.getLogger("kaizen.agents.greet")

async def create_greet_agent(stack: AsyncExitStack):
    """
    Create and return the GreetAgent connected to the MCP server using the tool loader.
    Credentials and endpoint are read from settings (env/config).
    """
    health_mcp = await connect_tool(
        stack,
        MCPStreamableHTTPTool,
        agent_name="kaizen-health-tools"
    )
    agent = AzureOpenAIChatClient(
        api_key=settings.azure_openai_settings.api_key,
        endpoint=settings.azure_openai_settings.endpoint,
        deployment_name=settings.azure_openai_settings.deployment,
    ).as_agent(
        name="GreetAgent",
        instructions=(
            "You are a greeting assistant.\n"
            "only when the user want't to know the health status of the system, you will call the health tool to get the status and include it in your response.\n," \
            "else talk with the user in a friendly manner and provide a greeting response.\n"
        ),
        tools=[health_mcp],
    )
    return agent
