from config.settings import settings
from fastmcp import FastMCP
from fastmcp.server.http import create_streamable_http_app
from tools.health import health
from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware



# Fast MCP server.
mcp = FastMCP("kaizen-mcp-server")



# Force configuration loading during server startup.
_ = settings

mcp.tool()(health)

app = create_streamable_http_app(
    server=mcp,
    streamable_http_path="/mcp",
    stateless_http=True,
    middleware=[
        Middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_methods=["*"],
            allow_headers=["*"],
        )
    ],
)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
