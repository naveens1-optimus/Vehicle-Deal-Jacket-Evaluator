import os
import logging

from config.logging_config import configure_logging
from config.settings import settings
from fastmcp import FastMCP
from fastmcp.server.http import create_streamable_http_app
from tools.health import health
from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware
from tools.get_raw_rules import get_raw_rules
from tools.mistral_ocr import mistral_ocr_extract
from tools.pdf_split import pdf_split

configure_logging()
log = logging.getLogger("kaizen.mcp_server")

# Fast MCP server.
mcp = FastMCP("kaizen-mcp-server")



# Force configuration loading during server startup.
_ = settings

log.info("MCP Server initializing")

mcp.tool()(health)
mcp.tool()(mistral_ocr_extract)
mcp.tool()(pdf_split)
mcp.tool()(get_raw_rules)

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
    port = int(os.getenv("MCP_SERVER_PORT", "8050"))
    uvicorn.run(app, host="0.0.0.0", port=port)
